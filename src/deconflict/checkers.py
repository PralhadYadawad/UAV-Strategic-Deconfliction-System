"""
Conflict Checking Utilities Module

This module provides specialized conflict detection utilities that complement
the main conflict_checker module. It implements:

1. Discrete time-step conflict sampling between multiple trajectories
2. Analytic closest-approach calculations between trajectory segments
3. Utilities for finding segments and consolidating conflict events

These functions support both the primary conflict detection and the
path planning algorithms for deconfliction.
"""

from typing import List, Dict, Tuple, Optional
import math
from .trajectory import sample_trajectory, position_at_time

def euclidean(a: Dict, b: Dict) -> float:
    """
    Calculate 3D Euclidean distance between two positions.
    
    Args:
        a: First position with 'x', 'y', and optional 'z' keys
        b: Second position with 'x', 'y', and optional 'z' keys
        
    Returns:
        Distance in meters
    """
    dx = a['x'] - b['x']; dy = a['y'] - b['y']; dz = a.get('z', 0.0) - b.get('z', 0.0)
    return math.sqrt(dx*dx + dy*dy + dz*dz)

def sample_conflicts(primary_waypoints: List[Dict], primary_ts: List[float],
                     others: List[Dict], dt: float, safety_radius: float) -> List[Dict]:
    """
    Detect conflicts using discrete time sampling between trajectories.
    
    This function creates discretized trajectory samples and checks for
    conflicts between the primary UAV and other UAVs at each time step.
    
    Args:
        primary_waypoints: List of waypoint dictionaries for primary UAV
        primary_ts: List of timestamps for primary waypoints
        others: List of other UAV mission dictionaries with 'id', 'waypoints', 'timestamps'
        dt: Time step for sampling (seconds)
        safety_radius: Minimum safe distance between UAVs (meters)
        
    Returns:
        List of conflict records with time and position information
    """
    t_start = primary_ts[0]; t_end = primary_ts[-1]
    conflicts = []
    t = t_start
    while t <= t_end + 1e-9:
        ppos = position_at_time(primary_waypoints, primary_ts, t)
        for other in others:
            opos = position_at_time(other['waypoints'], other['timestamps'], t)
            d = euclidean(ppos, opos)
            if d <= safety_radius + 1e-9:
                conflicts.append({
                    't': t,
                    'position': ppos,
                    'other_id': other.get('id'),
                    'distance': d
                })
        t += dt
    return conflicts

def closest_point_between_segments(p0, p1, q0, q1):
    """
    Analytic closest approach between two line segments in 3D.
    Returns (t_param, s_param, closest_point_on_p, closest_point_on_q, distance)
    where t_param in [0,1] is param along p0->p1 and s_param in [0,1] for q0->q1.
    """
    u = (p1['x']-p0['x'], p1['y']-p0['y'], p1.get('z',0.0)-p0.get('z',0.0))
    v = (q1['x']-q0['x'], q1['y']-q0['y'], q1.get('z',0.0)-q0.get('z',0.0))
    w0 = (p0['x']-q0['x'], p0['y']-q0['y'], p0.get('z',0.0)-q0.get('z',0.0))
    a = dot(u,u); b = dot(u,v); c = dot(v,v); d = dot(u,w0); e = dot(v,w0)
    denom = a*c - b*b
    SMALL = 1e-9
    if denom < SMALL:
        t = 0.0
        s = (e / c) if c > SMALL else 0.0
    else:
        t = (b*e - c*d) / denom
        s = (a*e - b*d) / denom
    t_clamped = max(0.0, min(1.0, t))
    s_clamped = max(0.0, min(1.0, s))
    cp = {'x': p0['x'] + t_clamped * u[0], 'y': p0['y'] + t_clamped * u[1], 'z': p0.get('z',0.0) + t_clamped * u[2]}
    cq = {'x': q0['x'] + s_clamped * v[0], 'y': q0['y'] + s_clamped * v[1], 'z': q0.get('z',0.0) + s_clamped * v[2]}
    dist = euclidean(cp, cq)
    return t_clamped, s_clamped, cp, cq, dist

def dot(a, b):
    return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]

def find_segment_index_for_time(timestamps: List[float], t: float) -> int:
    if t <= timestamps[0]:
        return 0
    if t >= timestamps[-1]:
        return max(0, len(timestamps)-2)
    for i in range(len(timestamps)-1):
        if timestamps[i] <= t <= timestamps[i+1]:
            return i
    return max(0, len(timestamps)-2)

def refine_conflict_between_segments(primary_waypoints, primary_ts, other_waypoints, other_ts, p_seg_idx, o_seg_idx):
    p0 = primary_waypoints[p_seg_idx]; p1 = primary_waypoints[p_seg_idx+1]
    q0 = other_waypoints[o_seg_idx]; q1 = other_waypoints[o_seg_idx+1]
    t_param, s_param, cp, cq, dist = closest_point_between_segments(p0, p1, q0, q1)
    p_t0 = primary_ts[p_seg_idx]; p_t1 = primary_ts[p_seg_idx+1]
    q_t0 = other_ts[o_seg_idx]; q_t1 = other_ts[o_seg_idx+1]
    t_primary = p_t0 + t_param * (p_t1 - p_t0)
    t_other = q_t0 + s_param * (q_t1 - q_t0)
    t_est = 0.5*(t_primary + t_other)
    pos = {'x': 0.5*(cp['x'] + cq['x']), 'y': 0.5*(cp['y'] + cq['y']), 'z': 0.5*(cp.get('z',0.0) + cq.get('z',0.0))}
    return {'t': t_est, 'position': pos, 'distance': dist, 'primary_segment_index': p_seg_idx, 'other_segment_index': o_seg_idx}

def consolidate_and_refine_conflicts(primary_waypoints: List[Dict], primary_ts: List[float],
                                     others: List[Dict], raw_conflicts: List[Dict], dt: float, safety_radius: float) -> List[Dict]:
    if not raw_conflicts:
        return []
    by_other = {}
    for c in raw_conflicts:
        oid = c.get('other_id')
        by_other.setdefault(oid, []).append(c)
    refined = []
    for oid, conflicts in by_other.items():
        conflicts.sort(key=lambda x: x['t'])
        clusters = []
        current = [conflicts[0]]
        for c in conflicts[1:]:
            if c['t'] - current[-1]['t'] <= 2*dt + 1e-9:
                current.append(c)
            else:
                clusters.append(current)
                current = [c]
        clusters.append(current)
        other_entry = next((o for o in others if o.get('id')==oid), None)
        if other_entry is None:
            continue
        for cl in clusters:
            t_med = cl[len(cl)//2]['t']
            p_seg = find_segment_index_for_time(primary_ts, t_med)
            o_seg = find_segment_index_for_time(other_entry['timestamps'], t_med)
            try:
                refined_rec = refine_conflict_between_segments(primary_waypoints, primary_ts, other_entry['waypoints'], other_entry['timestamps'], p_seg, o_seg)
                refined_rec['other_id'] = oid
                if refined_rec['distance'] <= safety_radius + 1e-9:
                    refined.append(refined_rec)
            except Exception as e:
                sample = cl[len(cl)//2]
                refined.append({'t': sample['t'], 'position': sample['position'], 'distance': sample['distance'], 'other_id': oid,
                                'primary_segment_index': p_seg, 'other_segment_index': o_seg})
    return refined
