"""
Trajectory Management Module

This module provides core functionality for handling UAV trajectories:
- Time-parameterized trajectory generation from waypoints
- Position interpolation between waypoints
- Trajectory sampling for discrete-time analysis

The functions here form the foundation for all trajectory-based operations
in the deconfliction system, providing a consistent representation of
UAV movements through 3D space over time.
"""

from typing import List, Dict, Tuple, Optional
import math

def compute_timestamps_for_mission(waypoints: List[Dict], T_start: float, T_end: float) -> List[float]:
    """
    Compute timestamps for each waypoint based on 3D distance.
    
    Takes a sequence of waypoints and assigns timestamps to each such that:
    1. The first waypoint is at T_start
    2. The last waypoint is at T_end
    3. Intermediate waypoints have timestamps proportional to segment lengths
    
    Args:
        waypoints: List of waypoint dicts with 'x', 'y', and optional 'z' keys
        T_start: Starting time in seconds
        T_end: Ending time in seconds
    
    Returns:
        List of timestamps (same length as waypoints)
    
    Example:
        >>> waypoints = [{'x': 0, 'y': 0}, {'x': 10, 'y': 0}, {'x': 10, 'y': 10}]
        >>> compute_timestamps_for_mission(waypoints, 0, 60)
        [0.0, 30.0, 60.0]
    """
    if len(waypoints) == 0:
        return []
    if len(waypoints) == 1:
        return [T_start]
    # compute segment lengths
    lengths = []
    for i in range(len(waypoints)-1):
        a = waypoints[i]; b = waypoints[i+1]
        dx = b['x'] - a['x']; dy = b['y'] - a['y']
        dz = b.get('z', 0.0) - a.get('z', 0.0)
        lengths.append(math.sqrt(dx*dx+dy*dy+dz*dz))
    total = sum(lengths)
    if total == 0:
        # all waypoints same position
        return [T_start + 0.0 for _ in waypoints]
    timestamps = [T_start]
    accum = 0.0
    duration = T_end - T_start
    for L in lengths:
        accum += L
        timestamps.append(T_start + (accum/total)*duration)
    return timestamps

def interpolate_segment(p0: Dict, p1: Dict, t0: float, t1: float, t: float) -> Dict:
    """
    Perform linear interpolation between two waypoints at a specific time.
    
    Calculates the position at time t by linearly interpolating between
    positions p0 and p1. The interpolation is clamped to [0,1] range.
    
    Args:
        p0: Starting point dictionary with 'x', 'y', 'z' keys
        p1: Ending point dictionary with 'x', 'y', 'z' keys
        t0: Start time of segment
        t1: End time of segment
        t: Time at which to interpolate
        
    Returns:
        Dictionary with interpolated 'x', 'y', 'z' position
    """
    if t1 == t0:
        alpha = 0.0
    else:
        alpha = (t - t0) / (t1 - t0)
    alpha = max(0.0, min(1.0, alpha))
    x = p0['x'] + alpha*(p1['x'] - p0['x'])
    y = p0['y'] + alpha*(p1['y'] - p0['y'])
    z = p0.get('z', 0.0) + alpha*(p1.get('z', 0.0) - p0.get('z', 0.0))
    return {'x': x, 'y': y, 'z': z}

def sample_trajectory(waypoints: List[Dict], timestamps: List[float], dt: float) -> List[Tuple[float, float, float, float]]:
    """
    Sample a trajectory at regular time intervals.
    
    Creates a discretized representation of a continuous trajectory by sampling
    at regular time intervals. This is crucial for conflict detection algorithms
    that operate on discrete time steps.
    
    Args:
        waypoints: List of waypoint dictionaries with 'x', 'y', and optional 'z' keys
        timestamps: List of timestamps corresponding to each waypoint
        dt: Time step for sampling (in seconds)
        
    Returns:
        List of tuples (time, x, y, z) representing the sampled trajectory
        
    Raises:
        ValueError: If dt is not positive
    """
    if len(waypoints) == 0:
        return []
    if len(waypoints) == 1:
        return [(timestamps[0], waypoints[0]['x'], waypoints[0]['y'], waypoints[0].get('z', 0.0))]
    t0 = timestamps[0]; t1 = timestamps[-1]
    if dt <= 0:
        raise ValueError("dt must be > 0")
    samples = []
    t = t0
    # ensure last sample includes t1
    while t < t1 - 1e-9:
        # find segment
        for i in range(len(timestamps)-1):
            if timestamps[i] <= t <= timestamps[i+1] + 1e-9:
                p = interpolate_segment(waypoints[i], waypoints[i+1], timestamps[i], timestamps[i+1], t)
                samples.append((t, p['x'], p['y'], p['z']))
                break
        t += dt
    # add final point
    p = waypoints[-1]
    samples.append((t1, p['x'], p['y'], p.get('z', 0.0)))
    return samples

def position_at_time(waypoints: List[Dict], timestamps: List[float], t: float) -> Dict:
    """
    Calculate the UAV position at any specific time.
    
    Determines the position by finding the appropriate segment for the given time
    and interpolating between waypoints. Handles edge cases by clamping to the
    start/end positions.
    
    Args:
        waypoints: List of waypoint dictionaries with 'x', 'y', and optional 'z' keys
        timestamps: List of timestamps corresponding to each waypoint
        t: The time at which to compute the position
        
    Returns:
        Dictionary with 'x', 'y', 'z' position at time t
    """
    if len(waypoints) == 0:
        return {'x': 0.0, 'y': 0.0, 'z': 0.0}
    if len(waypoints) == 1:
        return {'x': waypoints[0]['x'], 'y': waypoints[0]['y'], 'z': waypoints[0].get('z', 0.0)}
    if t <= timestamps[0]:
        return {'x': waypoints[0]['x'], 'y': waypoints[0]['y'], 'z': waypoints[0].get('z', 0.0)}
    if t >= timestamps[-1]:
        return {'x': waypoints[-1]['x'], 'y': waypoints[-1]['y'], 'z': waypoints[-1].get('z', 0.0)}
    for i in range(len(timestamps)-1):
        if timestamps[i] <= t <= timestamps[i+1]:
            p = interpolate_segment(waypoints[i], waypoints[i+1], timestamps[i], timestamps[i+1], t)
            return p
    # fallback
    return {'x': waypoints[-1]['x'], 'y': waypoints[-1]['y'], 'z': waypoints[-1].get('z', 0.0)}
