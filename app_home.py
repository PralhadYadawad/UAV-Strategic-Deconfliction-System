"""
Home Page - UAV Strategic Deconfliction System

This module implements the landing page for the UAV Deconfliction System web interface.
It provides a welcoming interface with navigation to the planning and results pages,
system information, and a quick overview of the application's capabilities.

The home page serves as the entry point for users and helps them understand
the purpose and functionality of the system.
"""

import dash
from dash import Dash, html, dcc, Input, Output, callback_context, no_update
import dash_bootstrap_components as dbc

# Initialize app with consistent styling across all pages
external_stylesheets = [
    dbc.themes.BOOTSTRAP,
    "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css",
    "https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Inter:wght@300;400;500;600;700&display=swap"
]

app = Dash(__name__, external_stylesheets=external_stylesheets)
server = app.server
app.index_string = '''
<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>UAV Strategic Deconfliction - Home</title>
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
                font-size: 4rem;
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
            
            .page-container {
                padding: 4rem 2rem;
                max-width: 1400px;
                margin: 0 auto;
                min-height: 100vh;
                display: flex;
                flex-direction: column;
                justify-content: center;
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
        html.H1("UAV STRATEGIC DECONFLICTION", className="hero-title orbitron"),
        html.P("Advanced 4D Airspace Management & Conflict Resolution System", 
              style={"fontSize": "1.5rem", "textAlign": "center", "color": "#94a3b8", "marginBottom": "3rem"}),
        
        dbc.Row([
            dbc.Col([
                html.Div([
                    html.I(className="fas fa-cube fa-3x mb-3", style={"color": "#00d4ff"}),
                    html.H4("4D Analysis", className="orbitron"),
                    html.P("Real-time spatio-temporal conflict detection")
                ], className="glow-card text-center")
            ], width=4),
            dbc.Col([
                html.Div([
                    html.I(className="fas fa-route fa-3x mb-3", style={"color": "#6366f1"}),
                    html.H4("Smart Routing", className="orbitron"),
                    html.P("Smart alternative path suggestions")
                ], className="glow-card text-center")
            ], width=4),
            dbc.Col([
                html.Div([
                    html.I(className="fas fa-video fa-3x mb-3", style={"color": "#10b981"}),
                    html.H4("HD Visualization", className="orbitron"),
                    html.P("Professional MP4 exports with 3D visualization")
                ], className="glow-card text-center")
            ], width=4)
        ], className="mb-5"),
        
        html.Div([
            html.A(
                html.Button(
                    [html.I(className="fas fa-rocket me-2"), "INITIATE MISSION PLANNING"],
                    className="cyber-btn",
                    style={"fontSize": "1.2rem", "padding": "20px 50px"}
                ),
                href="http://localhost:8054",
                target="_self"
            )
        ], className="text-center")
        
    ], className="page-container")
], fluid=True)

if __name__ == '__main__':
    try:
        app.run(debug=True, host='0.0.0.0', port=8053)
    except TypeError:
        app.run_server(debug=True, host='0.0.0.0', port=8053)
