"""
Legacy Visualization Module

This module contains basic 2D and animation visualization functions that have
been largely superseded by the more advanced viz4d module. It is maintained
for backward compatibility and as a fallback for simpler visualization needs.

Note: For new development, prefer using the viz4d module which provides more
comprehensive 3D+time visualizations and better export capabilities.
"""
from typing import List, Dict, Tuple, Any, Optional
import matplotlib.pyplot as plt
import os
from matplotlib import animation
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa

def plot_2d_trajectories(primary_samples: List, others_samples: Dict, conflicts: List, out_path: str) -> None:
    """
    Create a 2D plot of trajectories and conflicts.
    
    Generates a static 2D (top-down) view of flight paths with conflict points highlighted.
    
    Args:
        primary_samples: List of (t,x,y,z) tuples for primary UAV
        others_samples: Dict mapping UAV IDs to their trajectory samples
        conflicts: List of conflict records
        out_path: Path to save the output image
        
    Returns:
        None - saves plot to the specified path
    """
    fig, ax = plt.subplots(figsize=(8,6))
    xs = [p[1] for p in primary_samples]; ys = [p[2] for p in primary_samples]
    ax.plot(xs, ys, '-o', label='primary', linewidth=2)
    for oid, samples in others_samples.items():
        xs = [p[1] for p in samples]; ys = [p[2] for p in samples]
        ax.plot(xs, ys, '--', label=f'other:{oid}', alpha=0.8)
    for c in conflicts:
        pos = c['position']
        ax.scatter(pos['x'], pos['y'], c='red', s=80, marker='x')
        ax.annotate(f"{c['other_id']} @ {c['t']:.1f}s", (pos['x'], pos['y']), textcoords="offset points", xytext=(5,5))
    ax.set_xlabel('x (m)'); ax.set_ylabel('y (m)')
    ax.set_title('2D Trajectories with Conflicts (red X)')
    ax.legend()
    plt.grid(True)
    fig.tight_layout()
    plt.savefig(out_path)
    plt.close(fig)

def make_animation(primary_samples: List, others_samples: Dict, conflicts: List, 
                out_gif_path: str, dt: float = 0.5, fps: int = 5) -> None:
    """
    Create a 2D animated visualization of trajectories over time.
    
    Generates a time-stepped animation showing UAV movements and conflicts.
    This is a simplified version compared to the viz4d module's 3D animations.
    
    Args:
        primary_samples: List of (t,x,y,z) tuples for primary UAV
        others_samples: Dict mapping UAV IDs to their trajectory samples
        conflicts: List of conflict records
        out_gif_path: Path to save the output GIF
        dt: Time step between animation frames (seconds)
        fps: Frames per second for the animation
        
    Returns:
        None - saves animation to the specified path
    """
    # Calculate bounds for consistent plotting area
    all_x = [p[1] for p in primary_samples]
    all_y = [p[2] for p in primary_samples]
    for s in others_samples.values():
        all_x += [p[1] for p in s]
        all_y += [p[2] for p in s]
    xmin,xmax = min(all_x)-10, max(all_x)+10
    ymin,ymax = min(all_y)-10, max(all_y)+10
    
    # Set up the figure and plotting elements
    fig, ax = plt.subplots(figsize=(6,6))
    ax.set_xlabel('x (m)'); ax.set_ylabel('y (m)')
    ax.set_xlim(xmin, xmax); ax.set_ylim(ymin, ymax)
    lines = {}
    p_line, = ax.plot([], [], '-o', label='primary')
    other_lines = {}
    for oid in others_samples.keys():
        ln, = ax.plot([], [], '--', label=f'other:{oid}')
        other_lines[oid] = ln
    scat = ax.scatter([], [], s=80)
    ax.legend()
    times = [s[0] for s in primary_samples]
    def init():
        p_line.set_data([], [])
        for ln in other_lines.values():
            ln.set_data([], [])
        scat.set_offsets(np.empty((0,2)))
        return [p_line] + list(other_lines.values()) + [scat]
    def animate(i):
        t = times[i]
        xs = [p[1] for p in primary_samples[:i+1]]; ys = [p[2] for p in primary_samples[:i+1]]
        p_line.set_data(xs, ys)
        for oid, samples in others_samples.items():
            idx = min(i, len(samples)-1)
            xs = [p[1] for p in samples[:idx+1]]; ys = [p[2] for p in samples[:idx+1]]
            other_lines[oid].set_data(xs, ys)
        pts = []
        for c in conflicts:
            if abs(c['t'] - t) <= 1.5 * dt:
                pts.append((c['position']['x'], c['position']['y']))
        if pts:
            scat.set_offsets(pts)
        else:
            scat.set_offsets(np.empty((0,2)))
        return [p_line] + list(other_lines.values()) + [scat]
    anim = animation.FuncAnimation(fig, animate, frames=len(times), init_func=init, interval=200, blit=True)
    try:
        anim.save(out_gif_path, writer='pillow', fps=fps)
    except Exception as e:
        try:
            anim.save(out_gif_path.replace('.gif', '.mp4'), writer='ffmpeg', fps=fps)
        except Exception:
            raise
    plt.close(fig)
