"""
Conflict Resolution Module

This module implements strategies for resolving detected conflicts between UAV
trajectories. It proposes alternative flight plans that avoid potential collisions
using several complementary approaches.

Deconfliction Strategies:
- time_shift: Delay mission start time to avoid temporal coincidence
- lateral_detour: Modify path with offset waypoints around conflict areas
- altitude_change: Adjust altitude at conflict points for vertical separation
- conflict_avoidance: Use enhanced path planning around obstacles

The module evaluates multiple strategies and returns viable alternatives
that maintain mission objectives while ensuring safety.
"""
from __future__ import annotations

from .alternative_path import suggest_alternative_path
from typing import Dict, List, Any, Tuple
import math

try:
    from src.deconflict.conflict_checker import check_missions  # type: ignore
    from src.deconflict.trajectory import compute_timestamps_for_mission  # type: ignore
    from src.deconflict.checkers import find_segment_index_for_time  # type: ignore
    from src.deconflict.trajectory import sample_trajectory  # type: ignore
except Exception:  # pragma: no cover
    from deconflict.conflict_checker import check_missions  # type: ignore
    from deconflict.trajectory import compute_timestamps_for_mission  # type: ignore
    from deconflict.checkers import find_segment_index_for_time  # type: ignore
    from deconflict.trajectory import sample_trajectory  # type: ignore


def _mission_to_samples(mission: Dict[str, Any], dt: float):
    """
    Convert a mission definition to a sampled trajectory.
    
    Extracts waypoints and timestamps from the mission data structure and
    converts them to a uniformly sampled trajectory for conflict checking.
    
    Args:
        mission: Mission dictionary with waypoints and time information
        dt: Time step for trajectory sampling
        
    Returns:
        List of position samples with 't', 'x', 'y', 'z' keys
    """
    waypoints = mission['waypoints']
    if 'timestamps' in mission:
        ts = mission['timestamps']
    elif any('t' in wp for wp in waypoints):
        ts = [wp['t'] for wp in waypoints]
    else:
        ts = compute_timestamps_for_mission(waypoints, mission['time_window'][0], mission['time_window'][1])
    samples = sample_trajectory(waypoints, ts, dt)
    return [{'t': s[0], 'x': s[1], 'y': s[2], 'z': s[3]} for s in samples]


def _evaluate(primary: Dict[str, Any], others: List[Dict[str, Any]], safety_radius: float, dt: float) -> Tuple[str, List[Dict[str, Any]]]:
    """
    Evaluate a candidate mission against others for conflicts.
    
    This is a helper function used by deconfliction strategies to check if
    a proposed alternative mission is conflict-free.
    
    Args:
        primary: Primary mission definition with waypoints
        others: List of other mission definitions to check against
        safety_radius: Minimum safe distance between UAVs (meters)
        dt: Time step for trajectory sampling
        
    Returns:
        Tuple of (status, conflicts) where status is "clear" or "conflict detected"
    """
    p_samples = _mission_to_samples(primary, dt=dt)
    others_samples = {}
    for other in others:
        oid = other.get('id', other.get('name', f"other_{len(others_samples)}"))
        others_samples[oid] = _mission_to_samples(other, dt=dt)
    return check_missions(p_samples, others_samples, safety_radius=safety_radius, time_window=dt, collapse_dt=max(1.0, 2*dt))


def propose_time_shift(primary: Dict[str, Any], others: List[Dict[str, Any]], safety_radius: float, dt: float,
                       max_delay: float = 300.0, step: float = 5.0) -> Tuple[Dict[str, Any] | None, float]:
    """
    Propose time-shifted mission to avoid conflicts.
    
    This strategy delays the entire mission by incremental time steps
    until a conflict-free schedule is found or the maximum delay is reached.
    
    Args:
        primary: Primary mission definition with waypoints
        others: List of other mission definitions to check against
        safety_radius: Minimum safe distance between UAVs (meters)
        dt: Time step for trajectory sampling
        max_delay: Maximum allowable delay in seconds
        step: Time increment for each delay attempt
        
    Returns:
        Tuple of (modified_mission, delay_seconds) or (None, 0) if no solution found
    """
    t0, t1 = primary['time_window']
    for delay in [i * step for i in range(int(max_delay // step) + 1)]:
        candidate = {
            **primary,
            'time_window': [t0 + delay, t1 + delay],
            'timestamps': compute_timestamps_for_mission(primary['waypoints'], t0 + delay, t1 + delay)
        }
        status, conflicts = _evaluate(candidate, others, safety_radius, dt)
        if status == 'clear':
            return candidate, delay
    return None, 0.0

def suggest_alternatives(primary: Dict, others: List[Dict], safety_radius: float = 5.0, dt: float = 0.5) -> Dict[str, Any]:
    # 1. Check original mission
    status, conflicts = _evaluate(primary, others, safety_radius, dt)
    result = {'status': status, 'conflicts': conflicts, 'alternatives': []}
    if status == 'conflict detected':
        # 2. Convert conflicts to avoid regions for smart path planning
        avoid_regions = []
        for conflict in conflicts:
            # Create circular avoid region around conflict location
            pos = conflict.get('position_primary') or conflict.get('position', {})
            if pos:
                avoid_regions.append({
                    'center': {'x': pos.get('x', 0), 'y': pos.get('y', 0), 'z': pos.get('z', 0)},
                    'radius': safety_radius * 3  # Buffer around conflict
                })
        
        # 3. Use enhanced path planning if we have conflict locations
        if avoid_regions:
            from src.deconflict.alternative_path import suggest_conflict_free_path
            try:
                alt_mission = suggest_conflict_free_path(primary, others, avoid_regions, safety_radius)
                alt_status, alt_conflicts = _evaluate(alt_mission, others, safety_radius, dt)
                if alt_status == 'clear':
                    result['alternatives'].append({'type': 'conflict_avoidance', 'mission': alt_mission})
                    return result
            except Exception:
                pass  # Fallback to simple offset if enhanced method fails
        
        # 4. Fallback: simple offset path
        alt_mission = suggest_alternative_path(primary, conflicts, offset=safety_radius*2)
        alt_status, alt_conflicts = _evaluate(alt_mission, others, safety_radius, dt)
        if alt_status == 'clear':
            result['alternatives'].append({'type': 'lateral_detour', 'mission': alt_mission})
    return result


def _unit_perp_2d(dx: float, dy: float) -> Tuple[float, float]:
    # perpendicular in XY plane
    nx, ny = -dy, dx
    n = math.hypot(nx, ny)
    if n == 0:
        return 0.0, 0.0
    return nx / n, ny / n


def propose_lateral_detour(primary: Dict[str, Any], others: List[Dict[str, Any]], conflicts: List[Dict[str, Any]],
                           safety_radius: float, dt: float, factor: float = 1.5, attempts: int = 3) -> Dict[str, Any] | None:
    """Insert a detour waypoint around the first conflict position."""
    if not conflicts:
        return None
    # pick first conflict
    c = sorted(conflicts, key=lambda r: r.get('t_est', r.get('t', 0.0)))[0]
    t_conf = float(c.get('t_est', c.get('t', 0.0)))
    pos = c.get('position_primary') or c.get('position') or {}
    # compute current timestamps
    if 'timestamps' not in primary:
        primary_ts = compute_timestamps_for_mission(primary['waypoints'], primary['time_window'][0], primary['time_window'][1])
    else:
        primary_ts = primary['timestamps']
    seg_idx = find_segment_index_for_time(primary_ts, t_conf)
    if seg_idx >= len(primary['waypoints']) - 1:
        seg_idx = max(0, len(primary['waypoints']) - 2)
    a = primary['waypoints'][seg_idx]
    b = primary['waypoints'][seg_idx + 1]
    dx, dy = (b['x'] - a['x']), (b['y'] - a['y'])
    ux, uy = _unit_perp_2d(dx, dy)
    if ux == 0.0 and uy == 0.0:
        return None
    for k in range(attempts):
        mag = safety_radius * factor * (1.0 + 0.5 * k)
        for sign in (+1.0, -1.0):
            detour_wp = {'x': pos.get('x', a['x']) + sign * mag * ux,
                         'y': pos.get('y', a['y']) + sign * mag * uy,
                         'z': pos.get('z', a.get('z', 0.0))}
            new_wps = primary['waypoints'][:seg_idx + 1] + [detour_wp] + primary['waypoints'][seg_idx + 1:]
            candidate = {
                **primary,
                'waypoints': new_wps,
                'timestamps': compute_timestamps_for_mission(new_wps, primary['time_window'][0], primary['time_window'][1])
            }
            status2, _ = _evaluate(candidate, others, safety_radius, dt)
            if status2 == 'clear':
                return candidate
    return None


def propose_altitude_change(primary: Dict[str, Any], others: List[Dict[str, Any]], conflicts: List[Dict[str, Any]],
                            safety_radius: float, dt: float, climb_factor: float = 2.0) -> Dict[str, Any] | None:
    if not conflicts:
        return None
    c = sorted(conflicts, key=lambda r: r.get('t_est', r.get('t', 0.0)))[0]
    t_conf = float(c.get('t_est', c.get('t', 0.0)))
    if 'timestamps' not in primary:
        primary_ts = compute_timestamps_for_mission(primary['waypoints'], primary['time_window'][0], primary['time_window'][1])
    else:
        primary_ts = primary['timestamps']
    seg_idx = find_segment_index_for_time(primary_ts, t_conf)
    # create a small climb at conflict segment
    new_wps = []
    for i, wp in enumerate(primary['waypoints']):
        wp_new = dict(wp)
        if i == seg_idx or i == seg_idx + 1:
            wp_new['z'] = wp.get('z', 0.0) + climb_factor * safety_radius
        new_wps.append(wp_new)
    candidate = {
        **primary,
        'waypoints': new_wps,
        'timestamps': compute_timestamps_for_mission(new_wps, primary['time_window'][0], primary['time_window'][1])
    }
    status2, _ = _evaluate(candidate, others, safety_radius, dt)
    return candidate if status2 == 'clear' else None


def suggest_alternatives(primary: Dict[str, Any], others: List[Dict[str, Any]], safety_radius: float, dt: float,
                         max_delay: float = 300.0, delay_step: float = 5.0) -> Dict[str, Any]:
    """Return dict with status, conflicts, and alternatives (if any)."""
    status, conflicts = _evaluate(primary, others, safety_radius, dt)
    result: Dict[str, Any] = {'status': status, 'conflicts': conflicts, 'alternatives': []}
    if status == 'clear':
        return result
    # 1) time shift
    shifted, delay = propose_time_shift(primary, others, safety_radius, dt, max_delay=max_delay, step=delay_step)
    if shifted is not None:
        result['alternatives'].append({'type': 'time_shift', 'delay_seconds': delay, 'mission': shifted})
    # 2) lateral detour
    detour = propose_lateral_detour(primary, others, conflicts, safety_radius, dt)
    if detour is not None:
        result['alternatives'].append({'type': 'lateral_detour', 'mission': detour})
    # 3) altitude change
    alt = propose_altitude_change(primary, others, conflicts, safety_radius, dt)
    if alt is not None:
        result['alternatives'].append({'type': 'altitude_change', 'mission': alt})
    return result


