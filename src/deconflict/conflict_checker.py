"""
Conflict Detection Core Module

This module implements the primary conflict detection algorithm between
multiple UAV trajectories. It analyzes sampled trajectories to identify
potential collisions based on spatial proximity and temporal coincidence.

The module uses a sliding time window approach to efficiently detect conflicts
without requiring perfect time alignment between trajectory samples.
"""

import math
from typing import List, Dict, Tuple, Any

# Configuration constants
DEFAULT_SAFETY_RADIUS = 5.0  # meters - minimum safe distance between UAVs
DEFAULT_TIME_WINDOW = 1.0    # seconds tolerance for "same time" conflicts

def euclidean3(a: Dict[str, float], b: Dict[str, float]) -> float:
    """
    Calculate 3D Euclidean distance between two positions.
    
    Args:
        a: First position with 'x', 'y', and optional 'z' keys
        b: Second position with 'x', 'y', and optional 'z' keys
        
    Returns:
        Distance in meters
    """
    dx = a['x'] - b['x']
    dy = a['y'] - b['y']
    dz = a.get('z', 0.0) - b.get('z', 0.0)
    return math.sqrt(dx*dx + dy*dy + dz*dz)

def _pairwise_check_samples(primary_samples: List[Dict[str, float]],
                            other_samples: List[Dict[str, float]],
                            safety_radius: float,
                            time_window: float) -> List[Dict[str, Any]]:
    """
    Check for conflicts between two sampled trajectories.
    
    Implements a sliding time window algorithm to efficiently detect conflicts:
    1. Only compares samples within the same time window
    2. Records conflicts when UAVs are closer than safety_radius
    
    Args:
        primary_samples: List of position samples with 't', 'x', 'y', 'z' keys for primary UAV
        other_samples: List of position samples with 't', 'x', 'y', 'z' keys for other UAV
        safety_radius: Minimum safe distance in meters
        time_window: Maximum time difference to consider for conflict detection
        
    Returns:
        List of conflict records with time and position information
    """
    raw = []
    i = 0
    j = 0
    n = len(primary_samples)
    m = len(other_samples)
    while i < n and j < m:
        p = primary_samples[i]
        q = other_samples[j]
        dt = p['t'] - q['t']
        if abs(dt) <= time_window:
            d = euclidean3(p, q)
            if d <= safety_radius + 1e-9:
                raw.append({
                    't_p': p['t'],
                    't_q': q['t'],
                    't': 0.5*(p['t'] + q['t']),
                    'position_p': {'x': p['x'], 'y': p['y'], 'z': p.get('z', 0.0)},
                    'position_q': {'x': q['x'], 'y': q['y'], 'z': q.get('z', 0.0)},
                    'distance': d
                })
            if p['t'] <= q['t']:
                i += 1
            else:
                j += 1
        else:
            if p['t'] < q['t']:
                i += 1
            else:
                j += 1
    return raw

def consolidate_samples_to_events(raw_samples: List[Dict[str, Any]],
                                  safety_radius: float,
                                  collapse_dt: float = 1.0) -> List[Dict[str, Any]]:
    if not raw_samples:
        return []
    raw = sorted(raw_samples, key=lambda r: r['t'])
    events = []
    cur = [raw[0]]
    for r in raw[1:]:
        if r['t'] - cur[-1]['t'] <= collapse_dt:
            cur.append(r)
        else:
            times = [x['t'] for x in cur]
            dists = [x['distance'] for x in cur]
            pos_p = cur[len(cur)//2]['position_p']
            pos_q = cur[len(cur)//2]['position_q']
            events.append({
                't_start': times[0],
                't_end': times[-1],
                't': times[len(times)//2],
                'min_distance': min(dists),
                'median_position_p': pos_p,
                'median_position_q': pos_q,
                'samples': cur
            })
            cur = [r]
    if cur:
        times = [x['t'] for x in cur]
        dists = [x['distance'] for x in cur]
        pos_p = cur[len(cur)//2]['position_p']
        pos_q = cur[len(cur)//2]['position_q']
        events.append({
            't_start': times[0],
            't_end': times[-1],
            't': times[len(times)//2],
            'min_distance': min(dists),
            'median_position_p': pos_p,
            'median_position_q': pos_q,
            'samples': cur
        })
    return [e for e in events if e['min_distance'] <= safety_radius + 1e-9]

def format_conflict_records(events: List[Dict[str, Any]], other_id: str) -> List[Dict[str, Any]]:
    out = []
    for e in events:
        out.append({
            'other_id': other_id,
            't_start': e['t_start'],
            't_end': e['t_end'],
            't_est': e['t'],
            'min_distance_m': round(e['min_distance'], 3),
            'position_primary': e['median_position_p'],
            'position_other': e['median_position_q'],
            'num_samples': len(e['samples'])
        })
    return out

def check_missions(primary_samples: List[Dict[str, float]],
                   other_flights: Dict[str, List[Dict[str, float]]],
                   safety_radius: float = DEFAULT_SAFETY_RADIUS,
                   time_window: float = DEFAULT_TIME_WINDOW,
                   collapse_dt: float = 1.0) -> Tuple[str, List[Dict[str, Any]]]:
    """
    Main conflict detection function for multiple UAV missions.
    
    Checks a primary UAV trajectory against multiple other trajectories 
    to identify all potential conflicts.
    
    Args:
        primary_samples: Sampled trajectory for primary UAV
        other_flights: Dictionary mapping UAV IDs to their sampled trajectories
        safety_radius: Minimum safe distance between UAVs (in meters)
        time_window: Time tolerance for conflict detection (in seconds)
        collapse_dt: Time window for consolidating nearby conflicts into events
        
    Returns:
        Tuple containing:
            - Status string: "clear" or "conflict detected"
            - List of conflict events with detailed information
            
    Example:
        >>> status, conflicts = check_missions(primary_traj, other_trajs)
        >>> if status == "conflict detected":
        >>>     print(f"Found {len(conflicts)} conflicts")
    """
    all_conflicts = []
    for other_id, other_samples in other_flights.items():
        raw = _pairwise_check_samples(primary_samples, other_samples, safety_radius, time_window)
        events = consolidate_samples_to_events(raw, safety_radius, collapse_dt=collapse_dt)
        recs = format_conflict_records(events, other_id)
        all_conflicts.extend(recs)
    status = "clear" if not all_conflicts else "conflict detected"
    return status, all_conflicts
