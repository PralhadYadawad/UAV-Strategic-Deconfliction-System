"""
UAV Strategic Deconfliction System - Multi-App Launcher

This module serves as the main entry point for the UAV Deconfliction System.
It launches all three web application components (Home, Planning, Results)
on different ports to eliminate callback conflicts between Dash applications.

The launcher manages the lifecycle of all application components and provides
a unified interface for the user to access the system.
"""

import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from typing import List, Tuple, Optional

def run_app(script_name: str, port: int) -> Optional[subprocess.Popen]:
    """
    Start a Dash application in a subprocess.
    
    Args:
        script_name: Path to the Python script that runs the Dash app
        port: Port number on which the app will run
        
    Returns:
        Subprocess handle or None if startup failed
    """
    try:
        return subprocess.Popen([
            sys.executable, script_name
        ], cwd=Path(__file__).parent)
    except Exception as e:
        print(f"Failed to start {script_name}: {e}")
        return None

def main() -> None:
    """
    Main entry point for the UAV Strategic Deconfliction System.
    
    This function:
    1. Launches all three application components
    2. Displays access URLs to the user
    3. Handles graceful shutdown on keyboard interrupt
    """
    print("🚀 UAV Strategic Deconfliction System")
    print("=" * 50)
    
    # Application configuration
    apps: List[Tuple[str, int, str]] = [
        ("app_home.py", 8053, "Home Page"),
        ("app_planning.py", 8054, "Planning Page"),
        ("app_results.py", 8055, "Results Page")
    ]
    
    processes = []
    
    for script, port, name in apps:
        print(f"Starting {name} on port {port}...")
        proc = run_app(script, port)
        if proc:
            processes.append((proc, name, port))
            time.sleep(2)  # Give each app time to start
    
    if processes:
        print("\n✅ All applications started successfully!")
        print("\n🌐 Access URLs:")
        print(f"   🏠 Home:     http://localhost:8053")
        print(f"   📋 Planning: http://localhost:8054") 
        print(f"   📊 Results:  http://localhost:8055")
        print("\n🔄 Navigation Flow:")
        print("   Home → Planning → Results → Planning → Home")
        print("\n⚠️  Press Ctrl+C to stop all applications")
        
        # Open the home page
        time.sleep(3)
        webbrowser.open("http://localhost:8053")
        
        try:
            # Keep running until interrupted
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n\n🛑 Shutting down all applications...")
            for proc, name, port in processes:
                try:
                    proc.terminate()
                    print(f"   Stopped {name}")
                except:
                    pass
            print("✅ All applications stopped")
    else:
        print("❌ Failed to start applications")

if __name__ == "__main__":
    main()
