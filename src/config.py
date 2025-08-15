"""
Configuration Module

This module defines system-wide configuration constants and settings
for the UAV Deconfliction System. These values can be adjusted to modify
the behavior of various algorithms and visualizations.

The centralized configuration allows for consistent settings across
all modules and makes it easier to tune system parameters.
"""

# Conflict detection parameters
DEFAULT_SAFETY_RADIUS = 5.0  # Minimum safe distance between UAVs in meters
DEFAULT_DT = 0.5             # Default time step for trajectory sampling in seconds

# Visualization parameters
DEFAULT_FPS = 15             # Animation frames per second
DEFAULT_CONFLICT_COLOR = "red"
DEFAULT_PRIMARY_COLOR = "#00A8E8"  # Blue
DEFAULT_OTHER_COLOR = "#FFD166"    # Yellow

# Path planning parameters
MAX_ALTITUDE_CHANGE = 50.0   # Maximum altitude change for conflict resolution in meters
MAX_DELAY_SECONDS = 300.0    # Maximum mission delay for time-shift resolution
