"""
Alternative Path Planning Module

This module implements algorithms for generating alternative UAV flight paths
that avoid detected conflicts. It provides:

1. Region-based avoidance planning for known conflict areas
2. Waypoint insertion and modification strategies
3. Path optimization with minimal deviation from original mission

The module supports both simple detours and more sophisticated path planning
based on conflict avoidance regions.
"""

from typing import List, Dict, Optional
import math

def suggest_alternative_path(primary: Dict, conflicts: List[Dict], offset: float = 10.0, 
                           avoid_regions: Optional[List[Dict]] = None) -> Dict:
    """
    Generate an alternative flight path that avoids conflict regions.
    
    Creates a modified mission plan with adjusted waypoints that maintain
    the original mission objectives while avoiding potential collisions.
    
    Args:
        primary: Primary mission with waypoints and time window
        conflicts: List of detected conflicts from conflict_checker
        offset: Base offset distance in meters for avoidance
        avoid_regions: Optional list of regions to avoid, each with 'center' and 'radius'
        
    Returns:
        Modified mission dictionary with updated waypoints
    """
    waypoints = primary['waypoints']
    
    # If avoid_regions are specified, use them to determine smart avoidance
    if avoid_regions:
        alt_waypoints = _avoid_specific_regions(waypoints, avoid_regions, offset)
    else:
        # Fallback: simple perpendicular offset
        alt_waypoints = [{'x': wp['x'], 'y': wp['y'] + offset, 'z': wp.get('z', 0.0)} for wp in waypoints]
    
    alt_mission = primary.copy()
    alt_mission['waypoints'] = alt_waypoints
    return alt_mission


def _avoid_specific_regions(waypoints: List[Dict], avoid_regions: List[Dict], base_offset: float) -> List[Dict]:
    """
    Modify waypoints to avoid specific circular regions by creating detour waypoints.
    """
    if not avoid_regions:
        return waypoints
    
    alt_waypoints = []
    
    for i in range(len(waypoints)):
        current_wp = waypoints[i]
        next_wp = waypoints[i + 1] if i + 1 < len(waypoints) else None
        
        # Add current waypoint (potentially modified to avoid regions)
        new_wp = _push_waypoint_from_regions(current_wp, avoid_regions, base_offset)
        alt_waypoints.append(new_wp)
        
        # If there's a next waypoint, check if path intersects any avoid region
        if next_wp:
            intersecting_regions = _find_path_intersections(new_wp, next_wp, avoid_regions)
            if intersecting_regions:
                # Insert detour waypoints to go around the region
                detour_points = _create_detour_around_region(new_wp, next_wp, intersecting_regions[0], base_offset)
                alt_waypoints.extend(detour_points)
    
    return alt_waypoints


def _push_waypoint_from_regions(waypoint: Dict, avoid_regions: List[Dict], base_offset: float) -> Dict:
    """Push a waypoint away from avoid regions if it's too close."""
    new_wp = {'x': waypoint['x'], 'y': waypoint['y'], 'z': waypoint.get('z', 0.0)}
    
    for region in avoid_regions:
        center = region.get('center', {})
        radius = region.get('radius', 10.0)
        cx, cy = center.get('x', 0), center.get('y', 0)
        
        dx = new_wp['x'] - cx
        dy = new_wp['y'] - cy
        dist = math.sqrt(dx*dx + dy*dy)
        
        if dist < radius + base_offset:
            if dist > 0:
                factor = (radius + base_offset + 5.0) / dist
                new_wp['x'] = cx + dx * factor
                new_wp['y'] = cy + dy * factor
            else:
                new_wp['y'] += radius + base_offset + 5.0
    
    return new_wp


def _find_path_intersections(wp1: Dict, wp2: Dict, avoid_regions: List[Dict]) -> List[Dict]:
    """Find regions that intersect with the path between two waypoints."""
    intersecting = []
    
    for region in avoid_regions:
        center = region.get('center', {})
        radius = region.get('radius', 10.0)
        cx, cy = center.get('x', 0), center.get('y', 0)
        
        # Check if line segment from wp1 to wp2 intersects circle
        if _line_intersects_circle(wp1['x'], wp1['y'], wp2['x'], wp2['y'], cx, cy, radius):
            intersecting.append(region)
    
    return intersecting


def _line_intersects_circle(x1: float, y1: float, x2: float, y2: float, 
                          cx: float, cy: float, radius: float) -> bool:
    """Check if line segment intersects with circle."""
    # Distance from circle center to line segment
    dx = x2 - x1
    dy = y2 - y1
    
    if dx == 0 and dy == 0:
        # Degenerate case: single point
        return math.sqrt((x1 - cx)**2 + (y1 - cy)**2) <= radius
    
    # Parameter t for closest point on line to circle center
    t = max(0, min(1, ((cx - x1) * dx + (cy - y1) * dy) / (dx * dx + dy * dy)))
    
    # Closest point on line segment
    closest_x = x1 + t * dx
    closest_y = y1 + t * dy
    
    # Distance from circle center to closest point
    dist = math.sqrt((closest_x - cx)**2 + (closest_y - cy)**2)
    
    return dist <= radius


def _create_detour_around_region(wp1: Dict, wp2: Dict, region: Dict, base_offset: float) -> List[Dict]:
    """Create detour waypoints to go around a conflict region."""
    center = region.get('center', {})
    radius = region.get('radius', 10.0)
    cx, cy = center.get('x', 0), center.get('y', 0)
    
    # Calculate perpendicular direction to the path
    dx = wp2['x'] - wp1['x']
    dy = wp2['y'] - wp1['y']
    path_length = math.sqrt(dx*dx + dy*dy)
    
    if path_length == 0:
        return []
    
    # Normalize path direction
    path_x = dx / path_length
    path_y = dy / path_length
    
    # Perpendicular direction (rotate 90 degrees)
    perp_x = -path_y
    perp_y = path_x
    
    # Detour distance
    detour_dist = radius + base_offset + 10.0
    
    # Find midpoint of path
    mid_x = (wp1['x'] + wp2['x']) / 2
    mid_y = (wp1['y'] + wp2['y']) / 2
    
    # Determine which side to detour (away from circle center)
    to_center_x = cx - mid_x
    to_center_y = cy - mid_y
    
    # Choose perpendicular direction that goes away from center
    if (perp_x * to_center_x + perp_y * to_center_y) > 0:
        perp_x = -perp_x
        perp_y = -perp_y
    
    # Create detour waypoint
    detour_wp = {
        'x': mid_x + perp_x * detour_dist,
        'y': mid_y + perp_y * detour_dist,
        'z': wp1.get('z', 0.0)
    }
    
    return [detour_wp]


def suggest_conflict_free_path(primary: Dict, other_missions: List[Dict], 
                             conflict_hints: Optional[List[Dict]] = None,
                             safety_radius: float = 5.0) -> Dict:
    """
    High-level function to suggest a conflict-free path given known conflict areas.
    
    Args:
        primary: Primary mission
        other_missions: Other missions to avoid
        conflict_hints: List of conflict regions with 'center' {x,y,z} and 'radius'
        safety_radius: Safety buffer
    """
    # Extract conflict regions from hints if provided
    avoid_regions = conflict_hints or []
    
    # Generate alternative using region avoidance
    alt_mission = suggest_alternative_path(primary, [], offset=safety_radius*2, avoid_regions=avoid_regions)
    
    return alt_mission
