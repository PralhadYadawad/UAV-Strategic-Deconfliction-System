"""
Planning Page - UAV Strategic Deconfliction System

This module implements the mission planning interface for the UAV Deconfliction System.
It provides a comprehensive UI for:
- Creating and editing UAV mission plans
- Setting waypoints and flight parameters
- Running conflict detection analysis
- Visualizing potential conflicts
- Exploring alternative conflict-free mission plans

The planning page is the primary workspace for users to design and validate
their UAV operations before execution.
"""

import os
import json
import uuid
import threading
import time
import base64
from pathlib import Path
from typing import Dict, List, Any, Tuple, Optional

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

# Aerospace styling
app.index_string = '''
<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>UAV Strategic Deconfliction - Planning</title>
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
            
            .form-control {
                background: rgba(15, 23, 42, 0.8);
                border: 1px solid rgba(99, 102, 241, 0.3);
                color: #e2e8f0;
                border-radius: 10px;
                padding: 12px;
            }
            
            .form-control:focus {
                background: rgba(15, 23, 42, 0.9);
                border-color: #6366f1;
                box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1);
                color: #e2e8f0;
            }
            
            .page-container {
                padding: 2rem;
                max-width: 1400px;
                margin: 0 auto;
                min-height: 100vh;
            }
            
            .status-success { color: #10b981; font-weight: bold; }
            .status-warning { color: #f59e0b; font-weight: bold; }
            .status-danger { color: #ef4444; font-weight: bold; }
            
            .upload-area {
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
                height: 100%;
                color: #94a3b8;
                transition: all 0.3s ease;
            }
            
            .upload-area:hover {
                color: #6366f1;
                background-color: rgba(99, 102, 241, 0.1) !important;
            }
            
            .btn-outline-primary {
                border-color: rgba(99, 102, 241, 0.5);
                color: #6366f1;
                background: transparent;
            }
            
            .btn-outline-primary:hover, .btn-outline-primary.active {
                background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%);
                border-color: #6366f1;
                color: white;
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
    html.Div([
        html.H1("MISSION PLANNING", className="hero-title orbitron"),
        html.P("Configure drone missions and analyze potential conflicts", 
              style={"fontSize": "1.2rem", "textAlign": "center", "color": "#94a3b8", "marginBottom": "3rem"}),
        
        dbc.Row([
            dbc.Col([
                html.Div([
                    html.H4([html.I(className="fas fa-plane me-2"), "EXISTING AIRSPACE"], className="orbitron mb-4"),
                    
                    # Toggle between upload and manual input
                    dbc.ButtonGroup([
                        dbc.Button("📝 MANUAL INPUT", id="others-manual-btn", className="btn btn-outline-primary", active=True),
                        dbc.Button("📁 UPLOAD FILE", id="others-upload-btn", className="btn btn-outline-primary")
                    ], className="mb-3 w-100"),
                    
                    # Manual input area
                    html.Div([
                        dcc.Textarea(
                            id='others-input',
                            value='[\n  {\n    "id": "ALPHA_SQUADRON",\n    "waypoints": [\n      {"x": 0, "y": 100, "z": 10},\n      {"x": 100, "y": 0, "z": 15}\n    ],\n    "time_window": [0.0, 60.0]\n  }\n]',
                            className="form-control",
                            style={"height": "200px", "fontFamily": "monospace", "fontSize": "0.9rem"}
                        )
                    ], id="others-manual-div"),
                    
                    # File upload area
                    html.Div([
                        dcc.Upload(
                            id='others-upload',
                            children=html.Div([
                                html.I(className="fas fa-cloud-upload-alt fa-2x mb-2"),
                                html.P("Drag & Drop or Click to Upload JSON", className="mb-0")
                            ], className="upload-area"),
                            style={
                                'width': '100%',
                                'height': '200px',
                                'lineHeight': '200px',
                                'borderWidth': '2px',
                                'borderStyle': 'dashed',
                                'borderColor': 'rgba(99, 102, 241, 0.5)',
                                'borderRadius': '10px',
                                'textAlign': 'center',
                                'backgroundColor': 'rgba(15, 23, 42, 0.3)',
                                'cursor': 'pointer'
                            },
                            multiple=False
                        )
                    ], id="others-upload-div", style={"display": "none"})
                ], className="glow-card")
            ], width=6),
            
            dbc.Col([
                html.Div([
                    html.H4([html.I(className="fas fa-plus-circle me-2"), "NEW MISSION"], className="orbitron mb-4"),
                    
                    # Toggle between upload and manual input
                    dbc.ButtonGroup([
                        dbc.Button("📝 MANUAL INPUT", id="primary-manual-btn", className="btn btn-outline-primary", active=True),
                        dbc.Button("📁 UPLOAD FILE", id="primary-upload-btn", className="btn btn-outline-primary")
                    ], className="mb-3 w-100"),
                    
                    # Manual input area
                    html.Div([
                        dcc.Textarea(
                            id='primary-input',
                            value='{\n  "waypoints": [\n    {"x": 0, "y": 0, "z": 5},\n    {"x": 100, "y": 100, "z": 20}\n  ],\n  "time_window": [0.0, 60.0]\n}',
                            className="form-control",
                            style={"height": "200px", "fontFamily": "monospace", "fontSize": "0.9rem"}
                        )
                    ], id="primary-manual-div"),
                    
                    # File upload area
                    html.Div([
                        dcc.Upload(
                            id='primary-upload',
                            children=html.Div([
                                html.I(className="fas fa-cloud-upload-alt fa-2x mb-2"),
                                html.P("Drag & Drop or Click to Upload JSON", className="mb-0")
                            ], className="upload-area"),
                            style={
                                'width': '100%',
                                'height': '200px',
                                'lineHeight': '200px',
                                'borderWidth': '2px',
                                'borderStyle': 'dashed',
                                'borderColor': 'rgba(99, 102, 241, 0.5)',
                                'borderRadius': '10px',
                                'textAlign': 'center',
                                'backgroundColor': 'rgba(15, 23, 42, 0.3)',
                                'cursor': 'pointer'
                            },
                            multiple=False
                        )
                    ], id="primary-upload-div", style={"display": "none"})
                ], className="glow-card")
            ], width=6)
        ]),
        
        html.Div([
            dbc.Row([
                dbc.Col([
                    html.Label("SAFETY RADIUS (m)", className="orbitron"),
                    dcc.Input(id='safety-radius', type='number', value=5.0, className="form-control mb-3")
                ], width=6),
                dbc.Col([
                    html.Label("TIME RESOLUTION (s)", className="orbitron"),
                    dcc.Input(id='dt-input', type='number', value=0.5, step=0.1, className="form-control mb-3")
                ], width=6)
            ]),
            
            dbc.Row([
                dbc.Col([
                    html.Button(
                        [html.I(className="fas fa-search me-2"), "ANALYZE CONFLICTS"],
                        id="run-deconflict",
                        className="cyber-btn w-100 mb-3",
                        style={"padding": "15px"}
                    )
                ], width=12)
            ]),
            
            html.Div(id='analysis-status', className="mt-3"),
            
            dbc.Row([
                dbc.Col([
                    html.A(
                        html.Button(
                            [html.I(className="fas fa-arrow-left me-2"), "BACK TO HOME"],
                            className="btn btn-secondary me-3",
                            style={"borderRadius": "25px", "padding": "10px 30px"}
                        ),
                        href="http://localhost:8053",
                        target="_self"
                    )
                ], width=12)
            ], className="mt-4")
        ], className="glow-card")
        
    ], className="page-container")
], fluid=True)

# Store results globally to pass to results page
ANALYSIS_RESULTS = {}

# Toggle callbacks for input methods
@app.callback(
    [Output('others-manual-div', 'style'),
     Output('others-upload-div', 'style'),
     Output('others-manual-btn', 'active'),
     Output('others-upload-btn', 'active')],
    [Input('others-manual-btn', 'n_clicks'),
     Input('others-upload-btn', 'n_clicks')],
    prevent_initial_call=True
)
def toggle_others_input(manual_clicks, upload_clicks):
    ctx = callback_context
    if not ctx.triggered:
        return {"display": "block"}, {"display": "none"}, True, False
    
    button_id = ctx.triggered[0]['prop_id'].split('.')[0]
    
    if button_id == 'others-upload-btn':
        return {"display": "none"}, {"display": "block"}, False, True
    else:
        return {"display": "block"}, {"display": "none"}, True, False

@app.callback(
    [Output('primary-manual-div', 'style'),
     Output('primary-upload-div', 'style'),
     Output('primary-manual-btn', 'active'),
     Output('primary-upload-btn', 'active')],
    [Input('primary-manual-btn', 'n_clicks'),
     Input('primary-upload-btn', 'n_clicks')],
    prevent_initial_call=True
)
def toggle_primary_input(manual_clicks, upload_clicks):
    ctx = callback_context
    if not ctx.triggered:
        return {"display": "block"}, {"display": "none"}, True, False
    
    button_id = ctx.triggered[0]['prop_id'].split('.')[0]
    
    if button_id == 'primary-upload-btn':
        return {"display": "none"}, {"display": "block"}, False, True
    else:
        return {"display": "block"}, {"display": "none"}, True, False

# File upload callbacks
@app.callback(
    Output('others-input', 'value'),
    [Input('others-upload', 'contents')],
    [State('others-upload', 'filename')],
    prevent_initial_call=True
)
def upload_others_file(contents, filename):
    if contents is not None:
        try:
            # Decode uploaded file
            content_type, content_string = contents.split(',')
            decoded = base64.b64decode(content_string)
            
            if filename.endswith('.json'):
                # Parse JSON content
                json_data = json.loads(decoded.decode('utf-8'))
                return json.dumps(json_data, indent=2)
            else:
                return "Error: Please upload a JSON file"
        except Exception as e:
            return f"Error parsing file: {str(e)}"
    
    return no_update

@app.callback(
    Output('primary-input', 'value'),
    [Input('primary-upload', 'contents')],
    [State('primary-upload', 'filename')],
    prevent_initial_call=True
)
def upload_primary_file(contents, filename):
    if contents is not None:
        try:
            # Decode uploaded file
            content_type, content_string = contents.split(',')
            decoded = base64.b64decode(content_string)
            
            if filename.endswith('.json'):
                # Parse JSON content
                json_data = json.loads(decoded.decode('utf-8'))
                return json.dumps(json_data, indent=2)
            else:
                return "Error: Please upload a JSON file"
        except Exception as e:
            return f"Error parsing file: {str(e)}"
    
    return no_update

# Analysis callback
@app.callback(
    Output('analysis-status', 'children'),
    [Input('run-deconflict', 'n_clicks')],
    [State('primary-input', 'value'),
     State('others-input', 'value'),
     State('safety-radius', 'value'),
     State('dt-input', 'value')],
    prevent_initial_call=True
)
def analyze_mission_callback(n_clicks, primary_text, others_text, srad, dt):
    if not n_clicks:
        return ""
    
    try:
        print(f"Analyzing mission with {n_clicks} clicks")
        
        primary = json.loads(primary_text) if primary_text else {}
        others = json.loads(others_text) if others_text else []
        
        if not primary:
            return html.Div("❌ PRIMARY MISSION REQUIRED", className="status-danger")
        
        # Run analysis with optimized parameters
        safety_radius = float(srad or 5.0)
        dt_val = max(1.0, float(dt or 0.5))  # Use at least 1.0s intervals for faster processing
        
        status_result, conflicts = check_mission(primary, others, safety_radius=safety_radius, dt=dt_val)
        primary_samples = mission_to_samples(primary, dt=dt_val)
        others_samples = {o.get('id', f"drone_{i}"): mission_to_samples(o, dt=dt_val) 
                         for i, o in enumerate(others)}
        
        # Generate suggested alternatives if there are conflicts
        suggestion_samples = []
        suggested_mission = None
        suggestions = None
        if conflicts:
            try:
                suggestions = check_and_suggest(primary, others, safety_radius=safety_radius, dt=dt_val)
                if suggestions and 'alternatives' in suggestions and suggestions['alternatives']:
                    # Use the first alternative as the suggested mission
                    suggested_mission = suggestions['alternatives'][0]['mission']
                    suggestion_samples = mission_to_samples(suggested_mission, dt=dt_val)
                    print(f"Generated {len(suggestion_samples)} suggestion samples from {len(suggestions['alternatives'])} alternatives")
            except Exception as e:
                print(f"Error generating suggestions: {e}")
        
        # Store results in a JSON file for the results page to access
        global ANALYSIS_RESULTS
        ANALYSIS_RESULTS = {
            'status': status_result,
            'conflicts': conflicts,
            'primary_samples': primary_samples,
            'others_samples': others_samples,
            'suggestion_samples': suggestion_samples,
            'suggested_mission': suggested_mission,
            'all_alternatives': suggestions.get('alternatives', []) if conflicts and suggestions else [],
            'dt': dt_val,
            'safety_radius': safety_radius,
            'primary_mission': primary,
            'others_missions': others
        }
        
        # Save to file for results page
        with open('analysis_results.json', 'w') as f:
            json.dump(ANALYSIS_RESULTS, f)
        
        if status_result == 'clear':
            status_div = html.Div([
                html.Div("✅ NO CONFLICTS DETECTED", className="status-success"),
                html.Br(),
                html.A(
                    html.Button(
                        [html.I(className="fas fa-chart-line me-2"), "VIEW RESULTS"],
                        className="cyber-btn mt-2",
                        style={"padding": "10px 20px"}
                    ),
                    href="http://localhost:8055",
                    target="_self"
                )
            ])
        else:
            status_div = html.Div([
                html.Div(f"⚠️ {len(conflicts)} CONFLICTS DETECTED", className="status-warning"),
                html.Br(),
                html.A(
                    html.Button(
                        [html.I(className="fas fa-chart-line me-2"), "VIEW RESULTS"],
                        className="cyber-btn mt-2",
                        style={"padding": "10px 20px"}
                    ),
                    href="http://localhost:8055",
                    target="_self"
                )
            ])
        
        return status_div
        
    except Exception as e:
        print(f"Analysis error: {e}")
        return html.Div(f"❌ ANALYSIS ERROR: {str(e)}", className="status-danger")

if __name__ == '__main__':
    try:
        app.run(debug=True, host='0.0.0.0', port=8054)
    except TypeError:
        app.run_server(debug=True, host='0.0.0.0', port=8054)
