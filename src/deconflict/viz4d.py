"""
3D+Time Visualization Module

This module provides advanced visualization capabilities for UAV trajectories
and conflicts in 3D space over time. It generates animated visualizations that
show the movement of multiple UAVs and highlights potential conflict points.

Features:
- 3D trajectory animation with time playback
- Conflict visualization with markers and annotations
- Export to GIF or MP4 formats
- Customizable visual styling and camera angles

The visualizations help users understand complex spatial and temporal
relationships between UAV flight paths and identify collision risks.
"""
from typing import List, Dict, Tuple, Any, Optional, Union
import matplotlib
# Use non-GUI backend to avoid Tkinter/thread errors during background rendering
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import animation
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
import numpy as np
import os


def _as_row(sample: Any) -> Tuple[float, float, float, float]:
    """
    Normalize a trajectory sample into a standard (t, x, y, z) format.
    
    Handles different input formats (tuples, lists, dictionaries) and
    ensures consistent typing for visualization functions.
    
    Args:
        sample: Trajectory sample in tuple (t,x,y,z) or dict format
        
    Returns:
        Tuple of (time, x, y, z) with float values
    """
    if isinstance(sample, (list, tuple)) and len(sample) >= 4:
        return float(sample[0]), float(sample[1]), float(sample[2]), float(sample[3])
    if isinstance(sample, dict):
        return float(sample.get('t', 0.0)), float(sample.get('x', 0.0)), float(sample.get('y', 0.0)), float(sample.get('z', 0.0))
    raise ValueError("Unsupported sample format; expected tuple(t,x,y,z) or dict with t,x,y,z")


def _normalize_samples(samples: List[Any]) -> np.ndarray:
    """Return numpy array of shape (N, 4) columns [t, x, y, z]."""
    if not samples:
        return np.zeros((0, 4), dtype=float)
    rows = [_as_row(s) for s in samples]
    return np.array(rows, dtype=float)


def _collect_bounds(primary_arr: np.ndarray, others_dict: Dict[str, np.ndarray]) -> Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]]:
    xs = [primary_arr[:, 1]] + [arr[:, 1] for arr in others_dict.values() if arr.size]
    ys = [primary_arr[:, 2]] + [arr[:, 2] for arr in others_dict.values() if arr.size]
    zs = [primary_arr[:, 3]] + [arr[:, 3] for arr in others_dict.values() if arr.size]
    x_all = np.concatenate(xs) if xs else np.array([0.0])
    y_all = np.concatenate(ys) if ys else np.array([0.0])
    z_all = np.concatenate(zs) if zs else np.array([0.0])
    pad = 10.0
    return (float(x_all.min() - pad), float(x_all.max() + pad)), (float(y_all.min() - pad), float(y_all.max() + pad)), (float(z_all.min() - pad), float(z_all.max() + pad))


def _conflict_points_at_time(conflicts: List[Dict], t: float, dt: float) -> Tuple[List[float], List[float], List[float]]:
    cx, cy, cz = [], [], []
    for c in conflicts or []:
        t_est = c.get('t_est', c.get('t', 0.0))
        if abs(t_est - t) <= 1.5 * dt:
            pos = c.get('position') or c.get('position_primary') or c.get('median_position_p') or {}
            cx.append(float(pos.get('x', 0.0)))
            cy.append(float(pos.get('y', 0.0)))
            cz.append(float(pos.get('z', 0.0)))
    return cx, cy, cz


def animate_3d(primary_samples: List[Any],
               others_samples: Dict[str, List[Any]],
               conflicts: List[Dict],
               out_path: str,
               dt: float = 0.5,
               fps: int = 10) -> None:
    """Create a 3D animation of trajectories with conflicts highlighted.

    primary_samples: list of (t,x,y,z) or dicts
    others_samples: dict mapping id -> list of (t,x,y,z) or dicts
    conflicts: list of conflict dicts with time and position information
    out_path: output video path (.mp4 preferred) or .gif fallback
    """
    p_arr = _normalize_samples(primary_samples)
    o_arrs = {oid: _normalize_samples(samps) for oid, samps in (others_samples or {}).items()}

    if p_arr.size == 0:
        raise ValueError("primary_samples is empty")

    # times drive frames from primary
    times = p_arr[:, 0].tolist()
    (xmin, xmax), (ymin, ymax), (zmin, zmax) = _collect_bounds(p_arr, o_arrs)

    # Enhanced figure with optimized DPI and professional styling for faster export
    plt.style.use('dark_background')  # Dark theme for modern look
    fig = plt.figure(figsize=(12, 9), dpi=100, facecolor='black')
    ax = fig.add_subplot(111, projection='3d', facecolor='black')
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)
    ax.set_zlim(zmin, zmax)
    
    # Enhanced styling for professional look
    ax.set_xlabel('X Position (m)', fontsize=14, color='white', weight='bold')
    ax.set_ylabel('Y Position (m)', fontsize=14, color='white', weight='bold')
    ax.set_zlabel('Z Position (m)', fontsize=14, color='white', weight='bold')
    ax.set_title('3D Drone Trajectory Visualization', fontsize=18, color='white', weight='bold', pad=20)
    
    # Grid and axis styling
    ax.grid(True, alpha=0.3, color='gray')
    ax.xaxis.pane.fill = False
    ax.yaxis.pane.fill = False
    ax.zaxis.pane.fill = False
    ax.xaxis.pane.set_edgecolor('gray')
    ax.yaxis.pane.set_edgecolor('gray')
    ax.zaxis.pane.set_edgecolor('gray')
    ax.xaxis.pane.set_alpha(0.1)
    ax.yaxis.pane.set_alpha(0.1)
    ax.zaxis.pane.set_alpha(0.1)

    # Enhanced trajectory paths with glow effect
    ax.plot(p_arr[:, 1], p_arr[:, 2], p_arr[:, 3], '-', color='cyan', alpha=0.6, linewidth=3, label='Primary Drone')
    ax.plot(p_arr[:, 1], p_arr[:, 2], p_arr[:, 3], '-', color='white', alpha=0.3, linewidth=6)  # Glow effect
    
    color_list = ['#FF6B35', '#00C9FF', '#FFE66D', '#FF006E', '#8338EC', '#3A86FF']  # Modern color palette
    drone_names = ['Alpha', 'Bravo', 'Charlie', 'Delta', 'Echo', 'Foxtrot']
    for idx, (oid, arr) in enumerate(o_arrs.items()):
        if arr.size:
            drone_color = color_list[idx % len(color_list)]
            drone_name = drone_names[idx % len(drone_names)]
            # Main trajectory
            ax.plot(arr[:, 1], arr[:, 2], arr[:, 3], '--', color=drone_color, alpha=0.7, linewidth=2.5, label=f'Drone {drone_name}')
            # Glow effect
            ax.plot(arr[:, 1], arr[:, 2], arr[:, 3], '--', color='white', alpha=0.2, linewidth=5)

    # Enhanced active position markers with larger, more visible markers
    primary_scatter = ax.scatter([], [], [], s=120, c='cyan', marker='o', edgecolors='white', linewidth=2, alpha=0.9, label='Primary Active')
    other_scatters = {}
    for idx, oid in enumerate(o_arrs.keys()):
        drone_color = color_list[idx % len(color_list)]
        drone_name = drone_names[idx % len(drone_names)]
        other_scatters[oid] = ax.scatter([], [], [], s=100, c=drone_color, marker='^', 
                                       edgecolors='white', linewidth=2, alpha=0.9, label=f'{drone_name} Active')
    
    # Enhanced conflict marker
    conflict_scatter = ax.scatter([], [], [], s=200, c='red', marker='X', 
                                edgecolors='yellow', linewidth=3, alpha=0.9, label='⚠️ CONFLICT')
    
    # Enhanced legend with better positioning
    ax.legend(loc='upper left', bbox_to_anchor=(0.02, 0.98), fontsize=12, frameon=True, 
              fancybox=True, shadow=True, framealpha=0.9, facecolor='black', edgecolor='white')
    
    # Add timestamp and progress indicator
    time_text = ax.text2D(0.02, 0.02, '', transform=ax.transAxes, fontsize=14, 
                         color='white', weight='bold', bbox=dict(boxstyle="round,pad=0.3", 
                         facecolor='black', alpha=0.8, edgecolor='cyan'))
    progress_text = ax.text2D(0.98, 0.02, '', transform=ax.transAxes, fontsize=12, 
                            color='white', ha='right', weight='bold',
                            bbox=dict(boxstyle="round,pad=0.3", facecolor='black', alpha=0.8, edgecolor='lime'))

    # map from time to nearest index per other
    def _nearest_index(arr: np.ndarray, tval: float) -> int:
        if arr.size == 0:
            return 0
        return int(np.argmin(np.abs(arr[:, 0] - tval)))

    def init():
        primary_scatter._offsets3d = ([], [], [])
        for sc in other_scatters.values():
            sc._offsets3d = ([], [], [])
        conflict_scatter._offsets3d = ([], [], [])
        time_text.set_text('')
        progress_text.set_text('')
        return [primary_scatter, conflict_scatter, time_text, progress_text] + list(other_scatters.values())

    def animate(i: int):
        # Use sampled times for faster rendering
        frame_step = max(1, len(times) // 150)
        total_sampled_frames = len(times[::frame_step])
        actual_i = min(i * frame_step, len(times) - 1)
        t = times[actual_i]
        # Update timestamp and progress
        time_text.set_text(f'⏱️ Time: {t:.1f}s')
        progress = (i + 1) / total_sampled_frames * 100
        progress_text.set_text(f'📊 Progress: {progress:.1f}%')
        
        # primary
        px, py, pz = p_arr[actual_i, 1], p_arr[actual_i, 2], p_arr[actual_i, 3]
        primary_scatter._offsets3d = ([px], [py], [pz])
        # others
        for oid, arr in o_arrs.items():
            j = _nearest_index(arr, t)
            if arr.size:
                ox, oy, oz = arr[j, 1], arr[j, 2], arr[j, 3]
                other_scatters[oid]._offsets3d = ([ox], [oy], [oz])
            else:
                other_scatters[oid]._offsets3d = ([], [], [])
        # conflicts
        cx, cy, cz = _conflict_points_at_time(conflicts, t, dt)
        conflict_scatter._offsets3d = (cx, cy, cz)
        return [primary_scatter, conflict_scatter, time_text, progress_text] + list(other_scatters.values())

    # Sample fewer frames for faster export while maintaining smooth motion
    frame_step = max(1, len(times) // 150)  # Limit to ~150 frames max for speed
    sampled_times = times[::frame_step]
    
    anim = animation.FuncAnimation(fig, animate, init_func=init, frames=len(sampled_times), interval=1000.0 / max(fps, 1), blit=False)

    # Enhanced MP4 export with optimized speed/quality balance
    out_dir = os.path.dirname(out_path) or '.'
    os.makedirs(out_dir, exist_ok=True)
    
    # Optimized ffmpeg settings for faster export with good quality
    ffmpeg_writer = animation.FFMpegWriter(fps=fps, bitrate=4000, codec='h264', 
                                         extra_args=['-pix_fmt', 'yuv420p', '-preset', 'medium', '-crf', '20'])
    
    try:
        print(f"🎬 Creating optimized MP4 video: {out_path}")
        print(f"📊 Frames: {len(sampled_times)}, FPS: {fps}, Resolution: 12x9@100dpi")
        anim.save(out_path, writer=ffmpeg_writer, progress_callback=lambda i, n: print(f"\r🎞️ Progress: {i+1}/{n} frames ({(i+1)/n*100:.1f}%)", end="") if i % 10 == 0 else None)
        print(f"\n✅ Video saved successfully: {out_path}")
    except Exception as e:
        print(f"⚠️ MP4 failed ({e}), trying GIF fallback...")
        alt = out_path
        if not alt.lower().endswith('.gif'):
            alt = os.path.splitext(out_path)[0] + '.gif'
        anim.save(alt, writer='pillow', fps=min(fps, 15))  # Limit GIF fps for file size
        print(f"✅ GIF saved: {alt}")
    plt.close(fig)


def animate_3d_with_conflicts(primary_samples: List[Any],
                              others_samples: Dict[str, List[Any]],
                              conflict_records: List[Dict],
                              out_path: str,
                              dt: float = 0.5,
                              fps: int = 10) -> None:
    """Alias that calls animate_3d; kept for compatibility with interface.py."""
    animate_3d(primary_samples, others_samples, conflict_records, out_path, dt=dt, fps=fps)

