"""
UAV Deconfliction System Public API

This module provides a clean, high-level interface to the deconfliction system
functionality. It serves as the main entry point for the web application and
other client code, abstracting away the internal implementation details.

The module handles import compatibility for different execution contexts
(package installation vs. direct module usage).
"""

from typing import List, Dict, Any, Tuple

# Support both execution styles: importing as `src.interface` (Dash app) and running tests that may expect `deconflict.*` top-level
try:
    from src.deconflict.conflict_checker import check_missions  # type: ignore
    from src.deconflict.viz4d import animate_3d_with_conflicts  # type: ignore
    from src.deconflict.trajectory import compute_timestamps_for_mission, sample_trajectory  # type: ignore
except Exception:
    from deconflict.conflict_checker import check_missions  # type: ignore
    from deconflict.viz4d import animate_3d_with_conflicts  # type: ignore
    from deconflict.trajectory import compute_timestamps_for_mission, sample_trajectory  # type: ignore

def mission_to_samples(mission: Dict, dt: float = 0.5) -> List[Dict]:
    """
    Convert a mission definition to a sampled trajectory.
    
    Takes a mission dictionary with waypoints and converts it to a sequence
    of time-sampled positions for conflict detection and visualization.
    
    Args:
        mission: Mission dictionary with 'waypoints' and 'time_window' keys
        dt: Time step for sampling (in seconds)
        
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

def check_and_visualize(primary_mission: Dict, other_missions: List[Dict],
                        safety_radius: float = 5.0, dt: float = 0.5, out_mp4: str = 'out_conflict_mp4.mp4') -> Tuple[str, List[Dict]]:
    """
    Check missions for conflicts and generate a visualization.
    
    This comprehensive function performs conflict detection between the primary mission
    and other missions, then creates a visualization of the trajectories and any
    detected conflicts.
    
    Args:
        primary_mission: Mission dictionary for the primary UAV
        other_missions: List of mission dictionaries for other UAVs
        safety_radius: Minimum safe distance between UAVs (meters)
        dt: Time step for trajectory sampling (seconds)
        out_mp4: Output file path for animation (MP4 or GIF)
        
    Returns:
        Tuple of (status, conflict_records) where status is "clear" or "conflict detected"
    """
    primary_samples = mission_to_samples(primary_mission, dt=dt)
    others_samples_dict = {}
    for other in other_missions:
        oid = other.get('id', other.get('name', f'other_{len(others_samples_dict)}'))
        others_samples_dict[oid] = mission_to_samples(other, dt=dt)
    status, conflict_records = check_missions(primary_samples, others_samples_dict, safety_radius=safety_radius, time_window=dt, collapse_dt=max(1.0, 2*dt))
    for rec in conflict_records:
        if 'position_primary' not in rec and 'position_other' in rec:
            rec['position_primary'] = rec['position_other']
    try:
        animate_3d_with_conflicts(primary_samples, others_samples_dict, conflict_records, out_path=out_mp4, dt=dt, fps=15)  # Faster 15fps for quicker export
    except Exception as e:
        print("Warning: video generation failed:", e)
    return status, conflict_records


def check_mission(primary_mission: Dict, other_missions: List[Dict], safety_radius: float = 5.0, dt: float = 0.5) -> Tuple[str, List[Dict]]:
    """
    Check missions for conflicts without generating visualization.
    
    This is a compute-only version of check_and_visualize that performs
    conflict detection without generating an animation. Useful for quick
    checks and programmatic usage.
    
    Args:
        primary_mission: Mission dictionary for the primary UAV
        other_missions: List of mission dictionaries for other UAVs
        safety_radius: Minimum safe distance between UAVs (meters)
        dt: Time step for trajectory sampling (seconds)
        
    Returns:
        Tuple of (status, conflict_records) where status is "clear" or "conflict detected"
    """
    primary_samples = mission_to_samples(primary_mission, dt=dt)
    others_samples_dict = {}
    for other in other_missions:
        oid = other.get('id', other.get('name', f'other_{len(others_samples_dict)}'))
        others_samples_dict[oid] = mission_to_samples(other, dt=dt)
    status, conflict_records = check_missions(primary_samples, others_samples_dict, safety_radius=safety_radius, time_window=dt, collapse_dt=max(1.0, 2*dt))
    return status, conflict_records


def check_and_suggest(primary_mission: Dict, other_missions: List[Dict], safety_radius: float = 5.0, dt: float = 0.5) -> Dict[str, Any]:
    """
    Check for conflicts and suggest alternative conflict-free missions.
    
    This is the most comprehensive API function that not only detects conflicts
    but also generates alternative mission plans that avoid those conflicts.
    It serves as the central deconfliction service API.
    
    Args:
        primary_mission: Mission dictionary for the primary UAV
        other_missions: List of mission dictionaries for other UAVs
        safety_radius: Minimum safe distance between UAVs (meters)
        dt: Time step for trajectory sampling (seconds)
        
    Returns:
        Dictionary with:
            - status: "clear" or "conflict detected"
            - conflicts: List of conflict records
            - alternatives: List of alternative mission plans (if conflicts detected)
    """
    # Lazy import to avoid circular import on module load
    try:
        from src.deconflict.solver import suggest_alternatives  # type: ignore
    except Exception:
        from deconflict.solver import suggest_alternatives  # type: ignore
    response = suggest_alternatives(primary_mission, other_missions, safety_radius, dt)
    return response
