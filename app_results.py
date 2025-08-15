"""
Results Page - UAV Strategic Deconfliction System

This module implements the results visualization interface for the UAV Deconfliction System.
It provides advanced 3D visualization capabilities:
- Interactive 3D animation of UAV trajectories
- Time-synchronized playback controls
- Conflict point highlighting and analysis
- Export options for sharing and reporting
- Detailed conflict information and metrics

The results page allows users to understand complex spatial and temporal
relationships between UAV flight paths and identify collision risks through
intuitive visual representations.
"""

import os
import json
import uuid
import threading
import time
import base64
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional, Union

import pandas as pd
import dash
from dash import Dash, html, dcc, Input, Output, State, callback_context, no_update, ALL
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
from flask import send_from_directory, request, jsonify

from src.interface import mission_to_samples, check_and_visualize, check_mission, check_and_suggest

# Initialize app
external_stylesheets = [
    dbc.themes.BOOTSTRAP,
    "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css",
    "https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Inter:wght@300;400;500;600;700&display=swap"
]

app = Dash(__name__, external_stylesheets=external_stylesheets)
server = app.server

OUT_DIR = Path("dash_out")
OUT_DIR.mkdir(exist_ok=True)

def load_analysis_results():
    """Load analysis results from file, with fallback to default data"""
    try:
        with open('analysis_results.json', 'r') as f:
            return json.load(f)
    except:
        print("No analysis results found, creating default data file")
        # Default data with more interesting trajectories
        default_data = {
            'status': 'clear',
            'conflicts': [],
            'primary_samples': [{'x': i, 'y': i, 'z': 5 + i/10, 't': i} for i in range(0, 100, 2)],
            'others_samples': {
                'drone_1': [{'x': 50 - i/2, 'y': i, 'z': 10 + i/5, 't': i} for i in range(0, 100, 2)]
            },
            'suggestion_samples': [],
            'all_alternatives': [],
            'dt': 0.5,
            'safety_radius': 5.0,
            'primary_mission': {},
            'others_missions': []
        }
        
        # Save the default data to file
        try:
            with open('analysis_results.json', 'w') as f:
                json.dump(default_data, f)
            print("Created default analysis_results.json file")
        except Exception as e:
            print(f"Error creating default file: {str(e)}")
            
        return default_data

def build_plotly_animation(primary_samples: List[Dict], others_samples: Dict[str, List[Dict]], conflict_records: List[Dict], time_value: float = 0, suggestion_samples: List[Dict] = None):
    """Build optimized animated 3D plotly figure with Play/Pause controls in the same style as exported GIF"""
    if not primary_samples:
        return {}
    
    # Modern color palette matching the exported GIF
    color_list = ['#FF6B35', '#00C9FF', '#FFE66D', '#FF006E', '#8338EC', '#3A86FF']
    drone_names = ['Alpha', 'Bravo', 'Charlie', 'Delta', 'Echo', 'Foxtrot']
    
    # Optimize by reducing sample density for display
    def downsample_points(samples, max_points=100):
        if len(samples) <= max_points:
            return samples
        step = len(samples) // max_points
        return samples[::step]
    
    p_df = pd.DataFrame(downsample_points(primary_samples))
    others_dfs = {oid: pd.DataFrame(downsample_points(samps)) for oid, samps in (others_samples or {}).items()}
    
    # Reduce animation frames for better performance
    times = sorted(p_df['t'].unique())[::2]  # Take every 2nd time point
    frames = []
    max_x = max([p_df['x'].max()] + [df['x'].max() for df in others_dfs.values()]) if others_dfs else p_df['x'].max()
    max_y = max([p_df['y'].max()] + [df['y'].max() for df in others_dfs.values()]) if others_dfs else p_df['y'].max()
    max_z = max([p_df['z'].max()] + [df['z'].max() for df in others_dfs.values()]) if others_dfs else p_df['z'].max()
    
    # Create initial data with enhanced styling
    # Primary trajectory with glow effect (dual lines)
    initial_data = [
        # Main cyan trajectory line
        go.Scatter3d(
            x=p_df['x'], y=p_df['y'], z=p_df['z'], 
            mode='lines', 
            name='Primary Drone', 
            line=dict(width=6, color='cyan'), 
            opacity=0.6
        ),
        # Glow effect (white outline)
        go.Scatter3d(
            x=p_df['x'], y=p_df['y'], z=p_df['z'], 
            mode='lines', 
            name='Primary Glow', 
            line=dict(width=10, color='white'), 
            opacity=0.3,
            showlegend=False
        )
    ]
    
    # Add other drones with styling from exported GIF
    for idx, (oid, df) in enumerate(others_dfs.items()):
        drone_color = color_list[idx % len(color_list)]
        drone_name = drone_names[idx % len(drone_names)]
        
        # Main trajectory
        initial_data.append(
            go.Scatter3d(
                x=df['x'], y=df['y'], z=df['z'], 
                mode='lines', 
                name=f'Drone {drone_name}', 
                line=dict(width=4, color=drone_color, dash='dash'), 
                opacity=0.7
            )
        )
        
        # Glow effect
        initial_data.append(
            go.Scatter3d(
                x=df['x'], y=df['y'], z=df['z'], 
                mode='lines', 
                name=f'Drone {drone_name} Glow', 
                line=dict(width=8, color='white', dash='dash'), 
                opacity=0.2,
                showlegend=False
            )
        )
    
    # Add conflict markers with enhanced styling
    conflict_x, conflict_y, conflict_z = [], [], []
    for rec in conflict_records or []:
        pos = rec.get('position_primary') or rec.get('position') or rec.get('position_other')
        if pos:
            conflict_x.append(pos.get('x', 0.0))
            conflict_y.append(pos.get('y', 0.0))
            conflict_z.append(pos.get('z', 0.0))
    
    if conflict_x:
        initial_data.append(
            go.Scatter3d(
                x=conflict_x, y=conflict_y, z=conflict_z, 
                mode='markers', 
                name='⚠️ CONFLICT', 
                marker=dict(
                    size=20, 
                    color='red', 
                    symbol='x',
                    line=dict(color='yellow', width=3)
                ), 
                opacity=1.0
            )
        )
    
    # Create animation frames - one for each time point
    current_time_idx = 0
    # Make sure we have at least one time point
    if not times:
        # Add a default time point if list is empty
        times = [0.0]
        
    for i, t in enumerate(times):
        if time_value and abs(t - time_value) < abs(times[current_time_idx] - time_value):
            current_time_idx = i
            
        frame_data = []
        
        # Add primary position marker
        p_rows = p_df[p_df['t'] <= t]
        if not p_rows.empty:
            p_row = p_rows.iloc[-1]
            frame_data.append(
                go.Scatter3d(
                    x=[p_row['x']], y=[p_row['y']], z=[p_row['z']], 
                    mode='markers', 
                    marker=dict(size=15, color='cyan', symbol='circle', 
                               line=dict(color='white', width=2)), 
                    name='Primary Active',
                    showlegend=False
                )
            )
            
            # Add trajectory up to current time
            frame_data.append(
                go.Scatter3d(
                    x=p_rows['x'], y=p_rows['y'], z=p_rows['z'], 
                    mode='lines', 
                    line=dict(width=6, color='cyan'), 
                    opacity=0.6,
                    showlegend=False
                )
            )
            
            # Glow effect
            frame_data.append(
                go.Scatter3d(
                    x=p_rows['x'], y=p_rows['y'], z=p_rows['z'], 
                    mode='lines', 
                    line=dict(width=10, color='white'), 
                    opacity=0.3,
                    showlegend=False
                )
            )
        
        # Add other drone positions
        for idx, (oid, df) in enumerate(others_dfs.items()):
            drone_color = color_list[idx % len(color_list)]
            o_rows = df[df['t'] <= t]
            
            if not o_rows.empty:
                o_row = o_rows.iloc[-1]
                frame_data.append(
                    go.Scatter3d(
                        x=[o_row['x']], y=[o_row['y']], z=[o_row['z']], 
                        mode='markers', 
                        marker=dict(size=12, color=drone_color, symbol='diamond',
                                   line=dict(color='white', width=2)), 
                        name=f'{oid} Active',
                        showlegend=False
                    )
                )
                
                # Add trajectory up to current time
                frame_data.append(
                    go.Scatter3d(
                        x=o_rows['x'], y=o_rows['y'], z=o_rows['z'], 
                        mode='lines', 
                        line=dict(width=4, color=drone_color, dash='dash'), 
                        opacity=0.7,
                        showlegend=False
                    )
                )
                
                # Glow effect
                frame_data.append(
                    go.Scatter3d(
                        x=o_rows['x'], y=o_rows['y'], z=o_rows['z'], 
                        mode='lines', 
                        line=dict(width=8, color='white', dash='dash'), 
                        opacity=0.2,
                        showlegend=False
                    )
                )
        
        # Add conflict markers for current time
        cx, cy, cz = [], [], []
        for rec in (conflict_records or []):
            t_est = rec.get('t_est', rec.get('t', 0.0))
            dt = 1.0  # Time window to show conflicts
            if abs(t_est - t) <= dt:
                pos = rec.get('position_primary') or rec.get('position_other') or rec.get('position')
                if pos:
                    cx.append(pos.get('x', 0.0))
                    cy.append(pos.get('y', 0.0))
                    cz.append(pos.get('z', 0.0))
        
        if cx:
            frame_data.append(
                go.Scatter3d(
                    x=cx, y=cy, z=cz, 
                    mode='markers', 
                    marker=dict(
                        size=20, 
                        color='red', 
                        symbol='cross',
                        line=dict(color='yellow', width=3)
                    ), 
                    name='Conflict',
                    showlegend=False
                )
            )
        
        # Add time and progress indicators as text annotations
        frames.append(go.Frame(data=frame_data, name=str(t)))
    
    # Add time indicator annotation
    annotations = [
        dict(
            x=0.02, y=0.02,
            xref='paper', yref='paper',
            text=f'⏱️ Time: {times[current_time_idx]:.1f}s',
            showarrow=False,
            font=dict(size=14, color='white', family='Arial, sans-serif', weight='bold'),
            bgcolor='rgba(0,0,0,0.8)',
            bordercolor='cyan',
            borderwidth=2,
            borderpad=5,
            opacity=0.9
        ),
        dict(
            x=0.98, y=0.02,
            xref='paper', yref='paper',
            text=f'📊 Progress: {(current_time_idx + 1) / len(times) * 100:.1f}%',
            showarrow=False,
            font=dict(size=12, color='white', family='Arial, sans-serif', weight='bold'),
            bgcolor='rgba(0,0,0,0.8)',
            bordercolor='lime',
            borderwidth=2,
            borderpad=5,
            opacity=0.9,
            align='right'
        )
    ]
    
    # Create enhanced dark theme layout
    layout = go.Layout(
        scene=dict(
            xaxis=dict(
                range=[0, max_x + 20],
                title=dict(text='X Position (m)', font=dict(size=14, color='white', weight='bold')),
                backgroundcolor='rgb(10, 10, 20)',
                gridcolor='gray',
                showbackground=True,
                zerolinecolor='gray'
            ),
            yaxis=dict(
                range=[0, max_y + 20],
                title=dict(text='Y Position (m)', font=dict(size=14, color='white', weight='bold')),
                backgroundcolor='rgb(10, 10, 20)',
                gridcolor='gray',
                showbackground=True,
                zerolinecolor='gray'
            ),
            zaxis=dict(
                range=[0, max_z + 20],
                title=dict(text='Z Position (m)', font=dict(size=14, color='white', weight='bold')),
                backgroundcolor='rgb(10, 10, 20)',
                gridcolor='gray',
                showbackground=True,
                zerolinecolor='gray'
            ),
            camera=dict(eye=dict(x=1.5, y=1.5, z=1.2)),
            aspectmode='cube'
        ),
        updatemenus=[dict(
            type='buttons',
            showactive=False,
            buttons=[
                dict(
                    label='▶️ Play',
                    method='animate',
                    args=[None, {"frame": {"duration": 125, "redraw": True}, "fromcurrent": True, "transition": {"duration": 50}}]
                ),
                dict(
                    label='⏸ Pause',
                    method='animate',
                    args=[[None], {"frame": {"duration": 0, "redraw": False}, "mode": "immediate"}]
                ),
                dict(
                    label='⏮ Reset',
                    method='animate',
                    args=[[times[0]], {"frame": {"duration": 0, "redraw": True}, "mode": "immediate"}]
                )
            ],
            direction='right',
            pad={"r": 10, "t": 10},
            x=0.1,
            y=0.05,
            bgcolor='rgba(0,0,0,0.8)',
            bordercolor='white',
            borderwidth=2,
            font=dict(size=12, color='white')
        )],
        sliders=[dict(
            active=current_time_idx,
            steps=[dict(
                method='animate',
                args=[[str(t)], {"frame": {"duration": 0, "redraw": True}, "mode": "immediate"}],
                label=f"{t:.1f}s"
            ) for t in times],
            pad={"b": 10, "t": 50},
            len=0.9,
            x=0.1,
            y=0,
            currentvalue=dict(
                visible=True,
                prefix="Time: ",
                xanchor="right",
                font=dict(size=12, color='cyan')
            ),
            transition={"duration": 300, "easing": "cubic-in-out"},
            bgcolor='rgba(0,0,0,0.5)',
            tickcolor='cyan',
            font=dict(color='white')
        )],
        annotations=annotations,
        paper_bgcolor='rgb(10, 10, 30)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='#e2e8f0'),
        title=dict(
            text="3D Drone Trajectory Visualization",
            font=dict(color='white', size=20, weight='bold', family='Arial, sans-serif'),
            x=0.5,
            y=0.95
        ),
        legend=dict(
            x=0.02,
            y=0.98,
            bgcolor='rgba(0,0,0,0.8)',
            bordercolor='white',
            borderwidth=1,
            font=dict(size=12, color='white')
        ),
        margin=dict(l=0, r=0, b=0, t=40)
    )
    
    return go.Figure(data=initial_data, layout=layout, frames=frames)

def build_conflict_details(results_data):
    """Build conflict details text with actual alternate paths"""
    if not results_data:
        return html.Pre("No analysis data available.", 
                      style={"whiteSpace": "pre-wrap", "fontSize": "0.9rem", "fontFamily": "monospace"})
    
    conflicts = results_data.get('conflicts', [])
    status = results_data.get('status', 'unknown')
    suggested_mission = results_data.get('suggested_mission', None)
    suggestion_samples = results_data.get('suggestion_samples', [])
    
    lines = [f"Mission Status: {status.upper()}"]
    lines.append(f"Total Conflicts: {len(conflicts)}")
    lines.append("")
    
    if conflicts:
        lines.append("CONFLICT DETAILS:")
        lines.append("-" * 40)
        for i, conflict in enumerate(conflicts, 1):
            lines.append(f"Conflict {i}:")
            lines.append(f"  Time: {conflict.get('time', conflict.get('t_est', 'Unknown'))}s")
            lines.append(f"  Distance: {conflict.get('distance', 0):.2f}m")
            other_id = conflict.get('other_id', 'Unknown')
            lines.append(f"  Other Drone: {other_id}")
            pos = conflict.get('position_primary') or conflict.get('position') or {}
            lines.append(f"  Location: ({pos.get('x', 0):.1f}, {pos.get('y', 0):.1f}, {pos.get('z', 0):.1f})")
            lines.append("")
        
        # Display all generated alternate paths if available
        lines.append("GENERATED ALTERNATE PATHS:")
        lines.append("-" * 40)
        
        all_alternatives = results_data.get('all_alternatives', [])
        if all_alternatives:
            for i, alt in enumerate(all_alternatives, 1):
                alt_mission = alt.get('mission', {})
                alt_type = alt.get('type', 'unknown')
                
                lines.append(f"🟢 ALTERNATIVE {i} - {alt_type.upper().replace('_', ' ')}:")
                
                # Add specific strategy info
                if alt_type == 'time_shift':
                    delay = alt.get('delay_seconds', 0)
                    lines.append(f"   Strategy: Delay mission start by {delay}s")
                elif alt_type == 'altitude_change':
                    lines.append(f"   Strategy: Modify altitude profile")
                else:
                    lines.append(f"   Strategy: {alt_type.replace('_', ' ').title()}")
                
                if 'waypoints' in alt_mission:
                    waypoints = alt_mission['waypoints']
                    lines.append(f"   Waypoints ({len(waypoints)}):")
                    for j, wp in enumerate(waypoints):
                        lines.append(f"     {j+1}. ({wp.get('x', 0):.1f}, {wp.get('y', 0):.1f}, {wp.get('z', 0):.1f})")
                
                # Time window if available
                if 'time_window' in alt_mission:
                    tw = alt_mission['time_window']
                    lines.append(f"   Time Window: {tw[0]:.1f}s - {tw[1]:.1f}s")
                
                lines.append("")
            
            lines.append("📋 IMPLEMENTATION INSTRUCTIONS:")
            lines.append("   1. Choose one of the alternative routes above")
            lines.append("   2. Replace original waypoints with selected alternative")
            lines.append("   3. Update mission timing as specified")
            lines.append("   4. Re-run analysis to verify conflict resolution")
            lines.append("   5. Proceed with modified mission plan")
            lines.append("")
            
        elif suggested_mission and 'waypoints' in suggested_mission:
            # Fallback to single suggested mission format
            waypoints = suggested_mission['waypoints']
            lines.append("🟢 RECOMMENDED ALTERNATIVE ROUTE:")
            lines.append(f"   Strategy: {suggested_mission.get('strategy', 'Optimized')}")
            lines.append(f"   Waypoints ({len(waypoints)}):")
            for j, wp in enumerate(waypoints):
                lines.append(f"     {j+1}. ({wp.get('x', 0):.1f}, {wp.get('y', 0):.1f}, {wp.get('z', 0):.1f})")
            
            # Time window if available
            if 'time_window' in suggested_mission:
                tw = suggested_mission['time_window']
                lines.append(f"   Time Window: {tw[0]:.1f}s - {tw[1]:.1f}s")
            
            lines.append(f"   Total Samples: {len(suggestion_samples)}")
            lines.append("")
            
            lines.append("📋 IMPLEMENTATION INSTRUCTIONS:")
            lines.append("   1. Replace original waypoints with suggested route")
            lines.append("   2. Update mission timing as specified")
            lines.append("   3. Re-run analysis to verify conflict resolution")
            lines.append("   4. Proceed with modified mission plan")
            lines.append("")
            
        else:
            lines.append("❌ No viable alternatives found automatically")
            lines.append("   Manual mission replanning required:")
            lines.append("   • Consider altitude adjustments (+10m)")
            lines.append("   • Add lateral detour waypoints")
            lines.append("   • Delay mission start time (5-15s)")
            lines.append("   • Coordinate with other mission operators")
            lines.append("")
            
    else:
        lines.append("✅ No conflicts detected - airspace is clear!")
        lines.append("")
        lines.append("MISSION APPROVED:")
        lines.append("- Primary path is optimal")
        lines.append("- No deconfliction required")
        lines.append("- Proceed with planned route")
    
    result_text = "\n".join(lines)
    return html.Pre(result_text, 
                  style={"whiteSpace": "pre-wrap", "fontSize": "0.9rem", "fontFamily": "monospace"})

# Aerospace styling
app.index_string = '''
<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>UAV Strategic Deconfliction - Results</title>
        {%favicon%}
        {%css%}
        <style>
            body {
                background: linear-gradient(135deg, #0a0e1a 0%, #1a1d3a 50%, #0f172a 100%);
                color: #e2e8f0;
                font-family: 'Inter', sans-serif;
                margin: 0;
                padding: 0;
                overflow-x: hidden;
            }
            
            body::before {
                content: '';
                position: fixed;
                top: 0;
                left: 0;
                width: 100%;
                height: 100%;
                background-image: 
                    radial-gradient(2px 2px at 20px 30px, rgba(99, 102, 241, 0.3), transparent),
                    radial-gradient(2px 2px at 40px 70px, rgba(59, 130, 246, 0.2), transparent),
                    radial-gradient(1px 1px at 90px 40px, rgba(147, 51, 234, 0.2), transparent),
                    radial-gradient(1px 1px at 130px 80px, rgba(99, 102, 241, 0.1), transparent);
                background-repeat: repeat;
                background-size: 200px 200px;
                z-index: -1;
                animation: starfield 60s linear infinite;
            }
            
            @keyframes starfield {
                0% { transform: translateY(0px); }
                100% { transform: translateY(-200px); }
            }
            
            .orbitron { font-family: 'Orbitron', monospace; }
            
            .hero-title {
                font-size: 3rem;
                font-weight: 900;
                text-align: center;
                background: linear-gradient(135deg, #00d4ff 0%, #6366f1 50%, #a855f7 100%);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                text-shadow: 0 0 30px rgba(99, 102, 241, 0.5);
                margin-bottom: 1rem;
            }
            
            .glow-card {
                background: rgba(30, 41, 59, 0.6);
                border: 1px solid rgba(99, 102, 241, 0.3);
                border-radius: 20px;
                padding: 2rem;
                backdrop-filter: blur(10px);
                box-shadow: 0 8px 32px rgba(99, 102, 241, 0.1);
                transition: all 0.3s ease;
                margin-bottom: 2rem;
            }
            
            .glow-card:hover {
                border-color: rgba(99, 102, 241, 0.6);
                box-shadow: 0 12px 40px rgba(99, 102, 241, 0.2);
                transform: translateY(-2px);
            }
            
            .cyber-btn {
                background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%);
                border: none;
                color: white;
                padding: 15px 30px;
                border-radius: 25px;
                font-weight: 600;
                font-size: 1rem;
                cursor: pointer;
                transition: all 0.3s ease;
                box-shadow: 0 4px 15px rgba(99, 102, 241, 0.3);
                text-transform: uppercase;
                letter-spacing: 1px;
            }
            
            .cyber-btn:hover {
                transform: translateY(-2px);
                box-shadow: 0 8px 25px rgba(99, 102, 241, 0.4);
                background: linear-gradient(135deg, #5b21b6 0%, #7c3aed 100%);
            }
            
            .status-success {
                color: #10b981;
                font-weight: 600;
                font-size: 1rem;
            }
            
            .status-danger {
                color: #ef4444;
                font-weight: 600;
                font-size: 1rem;
            }
            
            .status-warning {
                color: #f59e0b;
                font-weight: 600;
                font-size: 1rem;
            }
            
            .page-container {
                padding: 2rem;
                max-width: 1400px;
                margin: 0 auto;
                min-height: 100vh;
            }
        </style>
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>
'''

# App layout
app.layout = dbc.Container([
    dcc.Interval(id='refresh-interval', interval=10000, n_intervals=0),  # Auto-refresh every 10 seconds
    html.Div([
        html.H1("MISSION ANALYSIS", className="hero-title orbitron"),
        html.P("Real-time conflict detection and trajectory visualization", 
              style={"fontSize": "1.2rem", "textAlign": "center", "color": "#94a3b8", "marginBottom": "3rem"}),
        
        html.Div([
            dcc.Graph(
                id='plot-output',
                style={'height': '80vh'},
                config={'displayModeBar': True, 'displaylogo': False}
            )
        ], className="glow-card mb-4"),
        
        html.Div([
            html.H5("CONFLICT ANALYSIS", className="orbitron mb-3"),
            html.Div(
                id='conflict-details',
                style={
                    'whiteSpace': 'pre-wrap',
                    'maxHeight': '300px',
                    'overflowY': 'auto',
                    'fontFamily': 'monospace',
                    'fontSize': '0.9rem',
                    'backgroundColor': 'rgba(15, 23, 42, 0.8)',
                    'padding': '20px',
                    'borderRadius': '10px',
                    'border': '1px solid rgba(99, 102, 241, 0.3)'
                }
            )
        ], className="glow-card"),
        
        dbc.Row([
            dbc.Col([
                html.Button(
                    [html.I(className="fas fa-file-image me-2"), "EXPORT GIF"],
                    id="export-gif-btn",
                    className="cyber-btn w-100",
                    style={"padding": "15px", "marginBottom": "10px"}
                )
            ], width=6),
            dbc.Col([
                html.Button(
                    [html.I(className="fas fa-sync-alt me-2"), "REFRESH DATA"],
                    id="manual-refresh-btn",
                    className="cyber-btn w-100",
                    style={"padding": "15px", "marginBottom": "10px"}
                )
            ], width=6),
        ], className="mb-3"),
        
        dbc.Row([
            dbc.Col([
                html.A(
                    html.Button(
                        [html.I(className="fas fa-arrow-left me-2"), "NEW ANALYSIS"],
                        className="cyber-btn w-100",
                        style={"padding": "15px"}
                    ),
                    href="http://localhost:8054",
                    target="_self"
                )
            ], width=6),
            dbc.Col([
                html.A(
                    html.Button(
                        [html.I(className="fas fa-home me-2"), "HOME"],
                        className="cyber-btn w-100",
                        style={"padding": "15px"}
                    ),
                    href="http://localhost:8053",
                    target="_self"
                )
            ], width=6)
        ], className="mt-4"),
        
        # Hidden div for export status
        html.Div(id="export-status", className="mt-3")
        
    ], className="page-container")
], fluid=True)

# Callbacks for dynamic data loading with caching
_last_file_mtime = 0
_cached_results = None

@app.callback(
    [Output('plot-output', 'figure'), Output('conflict-details', 'children')],
    [Input('refresh-interval', 'n_intervals'), Input('manual-refresh-btn', 'n_clicks')],
    prevent_initial_call=False  # Allow initial call
)
def update_analysis_display(n_intervals, manual_refresh):
    """Update both plot and conflict details with fresh data (with caching)"""
    global _last_file_mtime, _cached_results
    
    # Check if file has been modified
    try:
        current_mtime = os.path.getmtime('analysis_results.json')
        if current_mtime == _last_file_mtime and _cached_results is not None:
            # Use cached results if file hasn't changed
            return _cached_results
        _last_file_mtime = current_mtime
    except:
        pass
    
    # Load fresh analysis results
    analysis_results = load_analysis_results()
    
    # Update plot
    figure = build_plotly_animation(
        analysis_results.get('primary_samples', []),
        analysis_results.get('others_samples', {}),
        analysis_results.get('conflicts', []),
        0,
        analysis_results.get('suggestion_samples', [])
    )
    
    # Update conflict details - now returns HTML elements
    conflict_details = build_conflict_details(analysis_results)
    
    # Cache the results
    _cached_results = (figure, conflict_details)
    
    return figure, conflict_details

# GIF Export callback
@app.callback(
    Output('export-status', 'children'),
    [Input('export-gif-btn', 'n_clicks')],
    prevent_initial_call=True
)
def export_gif_animation(n_clicks):
    """Export the 3D animation as GIF using matplotlib"""
    if not n_clicks:
        return ""
    
    try:
        print("🎬 Starting GIF export...")
        
        # Load current analysis results
        analysis_results = load_analysis_results()
        if not analysis_results:
            return html.Div("❌ No data available for export", className="status-danger")
        
        print("✅ Analysis results loaded successfully")
        
        primary_samples = analysis_results.get('primary_samples', [])
        others_samples = analysis_results.get('others_samples', {})
        conflicts = analysis_results.get('conflicts', [])
        
        if not primary_samples:
            return html.Div("❌ No trajectory data available", className="status-danger")
        
        print(f"📊 Data loaded: {len(primary_samples)} primary samples, {len(others_samples)} other UAVs")
        
        # Import matplotlib for GIF creation
        import matplotlib.pyplot as plt
        import matplotlib.animation as animation
        import numpy as np
        from mpl_toolkits.mplot3d import Axes3D
        
        # Create 3D matplotlib figure with dark background exactly like the original
        plt.style.use('dark_background')
        fig = plt.figure(figsize=(12, 9), dpi=100, facecolor='black')
        ax = fig.add_subplot(111, projection='3d', facecolor='black')
        
        # Get all positions for axis limits
        all_x = [s['x'] for s in primary_samples]
        all_y = [s['y'] for s in primary_samples]
        all_z = [s['z'] for s in primary_samples]
        
        for samples in others_samples.values():
            all_x.extend([s['x'] for s in samples])
            all_y.extend([s['y'] for s in samples])
            all_z.extend([s['z'] for s in samples])
        
        # Set axis limits with padding
        padding = 20
        ax.set_xlim(min(all_x) - padding, max(all_x) + padding)
        ax.set_ylim(min(all_y) - padding, max(all_y) + padding) 
        ax.set_zlim(min(all_z) - padding, max(all_z) + padding)
        
        # Enhanced styling for professional look - exactly like original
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
        
        # Draw full trajectories with glow effect
        ax.plot([s['x'] for s in primary_samples], [s['y'] for s in primary_samples], [s['z'] for s in primary_samples], 
                '-', color='cyan', alpha=0.6, linewidth=3, label='Primary Drone')
        # Glow effect for primary
        ax.plot([s['x'] for s in primary_samples], [s['y'] for s in primary_samples], [s['z'] for s in primary_samples], 
                '-', color='white', alpha=0.3, linewidth=6)
        
        # Modern color palette exactly as original
        color_list = ['#FF6B35', '#00C9FF', '#FFE66D', '#FF006E', '#8338EC', '#3A86FF']
        drone_names = ['Alpha', 'Bravo', 'Charlie', 'Delta', 'Echo', 'Foxtrot']
        
        # Draw other drones trajectories
        for idx, (oid, samples) in enumerate(others_samples.items()):
            drone_color = color_list[idx % len(color_list)]
            drone_name = drone_names[idx % len(drone_names)]
            # Main trajectory
            ax.plot([s['x'] for s in samples], [s['y'] for s in samples], [s['z'] for s in samples], 
                    '--', color=drone_color, alpha=0.7, linewidth=2.5, label=f'Drone {drone_name}')
            # Glow effect
            ax.plot([s['x'] for s in samples], [s['y'] for s in samples], [s['z'] for s in samples], 
                    '--', color='white', alpha=0.2, linewidth=5)
        
        # Initialize active position markers
        primary_scatter = ax.scatter([], [], [], s=120, c='cyan', marker='o', edgecolors='white', 
                                   linewidth=2, alpha=0.9, label='Primary Active')
        
        other_scatters = {}
        for idx, oid in enumerate(others_samples.keys()):
            drone_color = color_list[idx % len(color_list)]
            drone_name = drone_names[idx % len(drone_names)]
            other_scatters[oid] = ax.scatter([], [], [], s=100, c=drone_color, marker='^', 
                                          edgecolors='white', linewidth=2, alpha=0.9, 
                                          label=f'{drone_name} Active')
        
        # Enhanced conflict marker
        conflict_scatter = ax.scatter([], [], [], s=200, c='red', marker='X', 
                                    edgecolors='yellow', linewidth=3, alpha=0.9, 
                                    label='⚠️ CONFLICT')
        
        # Enhanced legend with better positioning
        ax.legend(loc='upper left', bbox_to_anchor=(0.02, 0.98), fontsize=12, frameon=True, 
                 fancybox=True, shadow=True, framealpha=0.9, facecolor='black', edgecolor='white')
        
        # Add timestamp and progress indicator
        time_text = ax.text2D(0.02, 0.02, '', transform=ax.transAxes, fontsize=14, 
                            color='white', weight='bold', bbox=dict(boxstyle="round,pad=0.3", 
                            facecolor='black', alpha=0.8, edgecolor='cyan'))
        
        progress_text = ax.text2D(0.98, 0.02, '', transform=ax.transAxes, fontsize=12, 
                                color='white', ha='right', weight='bold',
                                bbox=dict(boxstyle="round,pad=0.3", facecolor='black', 
                                alpha=0.8, edgecolor='lime'))
        
        print("📐 Figure setup complete, creating animation...")
        
        # Get times from primary samples
        times = [s['t'] for s in primary_samples]
        
        # Get the nearest index for a given time
        def _nearest_index(samples, t_val):
            if not samples:
                return 0
            return min(range(len(samples)), key=lambda i: abs(samples[i]['t'] - t_val))
        
        # Animation function similar to original
        def animate(i):
            # Use a reasonable step for smoother animation
            frame_step = max(1, len(times) // 150)
            total_frames = len(times[::frame_step])
            actual_i = min(i * frame_step, len(times) - 1)
            t = times[actual_i]
            
            # Update timestamp and progress
            time_text.set_text(f'⏱️ Time: {t:.1f}s')
            progress = (i + 1) / total_frames * 100
            progress_text.set_text(f'📊 Progress: {progress:.1f}%')
            
            # Update primary drone position
            px, py, pz = primary_samples[actual_i]['x'], primary_samples[actual_i]['y'], primary_samples[actual_i]['z']
            primary_scatter._offsets3d = ([px], [py], [pz])
            
            # Update other drones positions
            for oid, samples in others_samples.items():
                if samples:
                    idx = _nearest_index(samples, t)
                    ox, oy, oz = samples[idx]['x'], samples[idx]['y'], samples[idx]['z']
                    other_scatters[oid]._offsets3d = ([ox], [oy], [oz])
                else:
                    other_scatters[oid]._offsets3d = ([], [], [])
            
            # Update conflict markers
            cx, cy, cz = [], [], []
            dt = 1.0  # Time window for conflict visibility
            for conflict in conflicts:
                t_est = conflict.get('t_est', conflict.get('t', 0))
                if abs(t_est - t) <= dt:
                    pos = conflict.get('position_primary') or conflict.get('position', {})
                    if pos:
                        cx.append(pos.get('x', 0))
                        cy.append(pos.get('y', 0))
                        cz.append(pos.get('z', 0))
            conflict_scatter._offsets3d = (cx, cy, cz)
            
            return [primary_scatter, conflict_scatter, time_text, progress_text] + list(other_scatters.values())
        
        # Create animation with the exact name format as the original
        frame_step = max(1, len(times) // 150)  # Limit to ~150 frames for smooth animation
        sampled_times = times[::frame_step]
        print(f"🎞️ Creating {len(sampled_times)} frames...")
        
        # Create animation with same parameters as original
        anim = animation.FuncAnimation(fig, animate, frames=len(sampled_times), 
                                     interval=1000.0/10, blit=False)
        
        # Save as GIF with original filename format
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        gif_filename = f"uav_trajectory_animation_{timestamp}.gif"
        gif_path = OUT_DIR / gif_filename
        
        # Make sure the directory exists
        if not OUT_DIR.exists():
            OUT_DIR.mkdir(parents=True)
            
        print(f"💾 Saving GIF to: {gif_path}")
        
        # Use pillow writer with same settings as original
        anim.save(str(gif_path), writer='pillow', fps=8)
        plt.close(fig)
        
        print("✅ GIF export completed successfully!")
        
        return html.Div([
            html.Div("✅ GIF ANIMATION EXPORTED", className="status-success"),
            html.Div(f"📁 Saved as: {gif_filename}", style={"fontSize": "0.9rem", "marginTop": "5px"}),
            html.Div(f"🎞️ {len(sampled_times)} frames, 8 FPS", style={"fontSize": "0.8rem", "color": "#94a3b8", "marginTop": "5px"})
        ])
            
    except Exception as e:
        print(f"❌ GIF export failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return html.Div(f"❌ EXPORT FAILED: {str(e)}", className="status-danger")

if __name__ == '__main__':
    try:
        app.run(debug=True, host='0.0.0.0', port=8055)
    except TypeError:
        app.run_server(debug=True, host='0.0.0.0', port=8055)
