# Assignment Requirement Mapping

This section maps each assignment requirement to the corresponding feature/module in this codebase:

| Requirement | Implementation |
|-------------|----------------|
| Spatial Check | `conflict_checker.py`, `checkers.py` (3D Euclidean distance, safety radius) |
| Temporal Check | `conflict_checker.py`, `trajectory.py` (time window, sampling) |
| Conflict Explanation | Web UI, API, and backend return location, time, and involved drones |
| Query Interface | `interface.py` (Python API, REST endpoints) |
| Simulation & Visualization | `viz.py`, `viz4d.py`, Dash UI, GIF/MP4 export |
| 4D Visualization | `viz4d.py`, Results page animation |
| Edge Cases | Comprehensive test suite, see Testing Strategy |
| Scalability | See Scaling Considerations section |

---

# Usage Examples

## Example Input (JSON)
```
{
  "waypoints": [
    {"x": 0, "y": 0, "z": 10},
    {"x": 100, "y": 100, "z": 10}
  ],
  "time_window": [0.0, 60.0]
}
```

## Example Query (Python)
```python
from src.interface import check_and_suggest
primary = {"waypoints": [...], "time_window": [0, 60]}
others = [{...}, {...}]
result = check_and_suggest(primary, others)
print(result)  # {'status': 'conflict detected', 'conflicts': [...], 'alternatives': [...]}
```

## Example Output
```
{
  "status": "conflict detected",
  "conflicts": [
    {"location": {"x": 50, "y": 50, "z": 10}, "t": 30, "other_id": "ALPHA_SQUADRON"}
  ],
  "alternatives": [
    {"strategy": "time shift", "delay": 5.0, "waypoints": [...], "time_window": [5.0, 65.0]},
    {"strategy": "lateral detour", "waypoints": [...], "time_window": [0.0, 60.0]}
  ]
}
```

---

# Testing Instructions

To run all tests:
```bash
pytest tests/
```
Test coverage includes trajectory sampling, conflict detection, path planning, edge cases, and error handling. See the `tests/` directory for details.

---

# AI Tools Used

- **GitHub Copilot**: Used for code autocompletion, function stubs, and test generation.
- **Claude, Cursor AI, Windsurf, Replit**: Assisted with code review, debugging, and documentation drafts.
- **Validation**: All AI-generated code was reviewed, tested, and iteratively refined to ensure correctness and maintainability.

---

# Scalability Discussion (Summary)

To scale for thousands of drones:
- Use spatial partitioning (quadtrees/octrees) and temporal bucketing to reduce comparisons.
- Distribute conflict detection across multiple compute nodes (see proposed architecture in Scaling Considerations).
- Integrate real-time data ingestion (e.g., Kafka), and use optimized storage (e.g., PostGIS, TimescaleDB).
- Consider GPU acceleration and approximate algorithms for further speedup.

---

# Edge Cases Considered

- Single waypoint missions
- Overlapping start/end times
- Identical or parallel paths
- Altitude-only separation
- Zero-length segments
- High-speed and erratic movement
- Large numbers of waypoints or drones
- Invalid/malformed input

See the Testing Strategy and Comprehensive Test Suite sections for more details.
# UAV Strategic Deconfliction System

A comprehensive solution for detecting and resolving trajectory conflicts between multiple UAVs in shared airspace.

## Table of Contents
- [Overview](#overview)
- [Technical Stack](#technical-stack)
- [System Architecture](#system-architecture)
- [Setup Instructions](#setup-instructions)
- [Usage Guide](#usage-guide)
- [Design Decisions & Architectural Choices](#design-decisions--architectural-choices)
- [Spatial and Temporal Conflict Detection](#spatial-and-temporal-conflict-detection)
- [Testing Strategy](#testing-strategy)
- [Scaling Considerations](#scaling-considerations)
- [Module Documentation](#module-documentation)

## Overview

The UAV Strategic Deconfliction System is designed to identify potential collisions between multiple UAV flight paths and propose alternative conflict-free trajectories. The system provides a web-based interface for:

- Creating and editing UAV mission plans
- Running conflict detection analysis
- Visualizing trajectories and conflicts in 3D+time
- Generating alternative flight paths to avoid collisions

This tool enables drone operators and airspace managers to plan and validate UAV operations before execution, enhancing safety and efficiency in shared airspace.

### Core Features

- **Spatial Conflict Detection**: 3D Euclidean distance-based collision avoidance with configurable safety radius
- **Temporal Analysis**: Time-window overlap detection ensuring no drone conflicts at same location and time
- **4D Simulation**: Full spatio-temporal conflict visualization (3D space + time evolution)
- **Alternative Path Suggestions**: Intelligent conflict avoidance using time-shifts, lateral detours, and altitude changes
- **Multi-Drone Support**: Handles complex scenarios with multiple concurrent drone operations

## Technical Stack

### Core Technologies
- **Python 3.8+**: Primary programming language
- **NumPy**: Numerical computing for trajectory calculations
- **Matplotlib**: Basic 2D visualization and animation export
- **Plotly**: Interactive 3D visualization

### Web Application
- **Dash**: Web application framework for interactive UI
- **Dash Bootstrap Components**: UI component library
- **Flask**: Web server (utilized by Dash)

### Integration Interfaces
- **Web Application**: Full-featured Dash interface for interactive mission planning
- **REST API**: `/api/check` and `/api/suggest` endpoints for system integration
- **Command-Line Interface**: Batch processing and automation support
- **Python Package**: Direct library integration for custom applications

### Development Tools
- **Type Hints**: Python type annotations for improved code quality
- **Docstrings**: Comprehensive documentation for all modules and functions

## System Architecture

The system follows a modular architecture with clear separation of concerns:

```
UAV Strategic Deconfliction System
├── Core Libraries (src/)
│   ├── Interface Layer (interface.py)
│   ├── Configuration (config.py)
│   └── Deconfliction Algorithms (deconflict/)
│       ├── Trajectory Management (trajectory.py)
│       ├── Conflict Detection (conflict_checker.py, checkers.py)
│       ├── Path Planning (alternative_path.py, solver.py)
│       └── Visualization (viz.py, viz4d.py)
└── Web Applications
    ├── Home Page (app_home.py)
    ├── Planning Interface (app_planning.py)
    ├── Results Visualization (app_results.py)
    └── Multi-App Launcher (launcher.py)
```

The architecture implements a layered approach:
1. **Core Algorithm Layer**: Trajectory analysis, conflict detection, and path planning
2. **Interface Layer**: High-level API abstracting core functionality
3. **Presentation Layer**: Web-based UI for user interaction

## Setup Instructions

### Prerequisites
- Python 3.8 or higher
- pip package manager

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/pralhadyadawad/uav-deconfliction.git
   cd uav-deconfliction
   ```

2. Install the package and dependencies:
   ```bash
   pip install -e .
   ```

   This will install all required dependencies defined in `setup.py`.

### Running the Application

Launch the web application using the launcher script:

```bash
python launcher.py
```

This will start all three web application components on different ports:
- Home Page: http://localhost:8050
- Planning Interface: http://localhost:8051
- Results Visualization: http://localhost:8052

Your default web browser should open automatically to the Home Page.

## Usage Guide

### 1. Create UAV Missions
- Navigate to the Planning Interface
- Use the 3D map to place waypoints
- Set mission parameters (start time, UAV type, etc.)
- Add multiple UAV missions as needed

### 2. Run Conflict Detection
- Click "Run Conflict Detection" to analyze all missions
- The system will identify potential collisions based on spatial proximity and temporal coincidence

### 3. Visualize Results
- Navigate to the Results page to view detailed 3D+time visualizations
- Use the playback controls to analyze UAV movements over time
- Conflict points are highlighted in the visualization

### 4. Generate Alternative Paths
- Select a mission with conflicts
- Click "Generate Alternatives" to see conflict-free path options
- Choose and apply the preferred alternative

## Design Decisions & Architectural Choices

### Modular Structure
The system employs a highly modular structure with clear separation of concerns. This approach offers several advantages:

1. **Maintainability**: Each module has a single responsibility, making it easier to update and extend functionality.
2. **Testability**: Isolated components can be tested independently.
3. **Flexibility**: Different conflict detection or path planning algorithms can be swapped in without affecting other parts of the system.

### Algorithm Selection
For trajectory management and conflict detection, we prioritized algorithms that balance accuracy with computational efficiency:

1. **Trajectory Representation**: Time-parameterized 3D paths with piecewise linear interpolation between waypoints.
2. **Conflict Detection**: Sliding time window approach with discrete sampling and spatial proximity checks.
3. **Path Planning**: Combination of temporal shifts, lateral detours, and altitude changes.

These choices allow for reasonably accurate conflict detection while maintaining real-time performance for interactive use.

### Web Application Architecture
The multi-app approach (separate Dash applications for different functions) was chosen to:

1. **Isolate Callback Chains**: Prevent callback conflicts between different functional areas.
2. **Improve Maintainability**: Each app focuses on a specific user workflow.
3. **Enable Independent Development**: Different teams can work on different application components.

### Type System and Documentation
Comprehensive type hints and docstrings were implemented throughout the codebase to:

1. **Improve Code Quality**: Catch type-related bugs early.
2. **Enhance Developer Experience**: Provide better IDE support and autocompletion.
3. **Facilitate Maintenance**: Make code more self-documenting for future developers.

## Spatial and Temporal Conflict Detection

The system implements a dual-phase approach to conflict detection:

### Spatial Proximity Checking
1. **Safety Radius**: Each UAV is surrounded by a configurable safety radius (default: 5 meters).
2. **Distance Calculation**: 3D Euclidean distance between UAV positions is calculated.
3. **Conflict Threshold**: A conflict is detected when the distance between any two UAVs is less than the sum of their safety radii.

Implementation:
```python
def is_conflict(pos1, pos2, safety_radius):
    """Check if two positions are in conflict based on safety radius."""
    distance = math.sqrt(
        (pos1['x'] - pos2['x'])**2 + 
        (pos1['y'] - pos2['y'])**2 + 
        (pos1['z'] - pos2['z'])**2
    )
    return distance < (safety_radius * 2)
```

### Temporal Coincidence
1. **Trajectory Sampling**: UAV trajectories are sampled at regular time intervals (default: 0.5 seconds).
2. **Time Window Matching**: Samples from different UAVs are matched based on temporal proximity.
3. **Sliding Window**: A sliding time window approach accommodates trajectories with different sampling rates.

Implementation:
```python
def find_temporal_matches(samples1, samples2, time_window=1.0):
    """Find temporally matching samples between two trajectories."""
    matches = []
    for s1 in samples1:
        for s2 in samples2:
            if abs(s1['t'] - s2['t']) < time_window:
                matches.append((s1, s2))
    return matches
```

### Combined Spatio-Temporal Analysis
The core conflict detection algorithm combines these approaches:

1. Find temporally coincident samples between all trajectory pairs
2. Check spatial proximity for each temporally matched sample pair
3. Identify conflict regions where both temporal and spatial conditions are met
4. Consolidate nearby conflicts into conflict zones with time ranges

This approach effectively identifies potential collisions while filtering out situations where UAVs occupy the same space at different times or are in temporal coincidence but spatially separated.

## Testing Strategy

### Unit Testing
- **Trajectory Functions**: Tests for interpolation accuracy and boundary conditions
- **Conflict Detection**: Tests with known conflict scenarios and edge cases
- **Path Planning**: Tests for alternative path generation and validation

### Integration Testing
- **End-to-End Workflows**: Testing the complete pipeline from mission creation to conflict resolution
- **Visualization Verification**: Ensuring visualizations correctly represent conflicts

### Comprehensive Test Suite
- **50+ test scenarios** covering:
  - Trajectory function accuracy
  - Conflict detection edge cases
  - Performance and scalability
  - Integration testing
  - Error handling validation
- **pytest Configuration**: Professional testing setup with conftest.py
- **Performance Tests**: Stress testing for multiple drones

### Edge Cases Handled
1. **Near-Miss Scenarios**: UAVs passing very close but still outside safety radius
2. **Parallel Trajectories**: UAVs flying parallel paths at similar altitudes
3. **Crossing Trajectories**: UAVs with intersecting paths but different timing
4. **Multi-Point Conflicts**: Multiple conflict points along a single trajectory pair
5. **Velocity Discontinuities**: Sudden changes in speed or direction at waypoints
6. **Boundary Conditions**: Start/end of missions and first/last waypoints
7. **Altitude-Only Conflicts**: UAVs at same lat/long but different altitudes

### Validation Approach
For each test case, we validate:
- False positives: Incorrectly identified conflicts
- False negatives: Missed actual conflicts
- Conflict time accuracy: Precision of conflict time prediction
- Alternative path quality: Deviation from original mission

## Comprehensive Test Suite

Our rigorous testing approach ensures the reliability and accuracy of the UAV deconfliction system across various scenarios and edge cases.

### Test Case Categories

#### 1. Basic Trajectory Tests
- **Linear Trajectory Accuracy**: Validates interpolation and sampling of straight-line paths
- **Curved Trajectory Approximation**: Tests how well linear approximations model curved paths
- **Speed Consistency**: Ensures consistent velocity calculations between waypoints
- **Altitude Profiling**: Confirms accurate vertical profile modeling

#### 2. Conflict Detection Scenarios

##### Spatial Tests
- **Direct Collision**: UAVs on perfect collision course
- **Near-Miss Threshold Testing**: Paths that come within ±0.1m of safety radius
- **Safety Radius Validation**: Systematic testing of different safety radius values
- **Vertical Separation Testing**: Conflicts resolved by minimum altitude differences
- **Dynamic Safety Radius**: Tests with UAV-specific safety parameters based on size/payload

##### Temporal Tests
- **Perfect Temporal Alignment**: UAVs arriving at intersection exactly simultaneously
- **Millisecond Offset Tests**: Testing temporal resolution with tiny offsets
- **Long Duration Proximity**: UAVs flying parallel paths for extended periods
- **Time Discontinuity Handling**: UAVs with irregular temporal sampling

##### Multi-Drone Complexity
- **Three-Way Conflict**: Multiple UAVs converging on same point
- **Cascade Effect Testing**: One conflict resolution creating new conflicts
- **Densely Packed Scenarios**: 10+ UAVs in confined airspace
- **Swarm Behavior**: Tightly grouped UAVs moving as a formation

#### 3. Edge Case Testing

- **Boundary Collisions**: Conflicts occurring exactly at waypoints
- **Zero-Length Segments**: Handling consecutive identical waypoints
- **Extreme Altitude Differences**: Testing vertical separation limits
- **Ultra-High Speed**: Testing extreme velocity scenarios
- **Erratic Movement**: Rapid direction and altitude changes
- **Retrograde Motion**: UAVs temporarily flying backward
- **Stationary UAVs**: Handling hovering drones
- **Non-Convex Safety Regions**: Testing oddly shaped protection zones
- **Coordinate System Boundaries**: Testing at coordinate extremes

#### 4. Pathological Cases

- **Identical Trajectories**: Two UAVs following exactly the same path
- **Oscillating Proximity**: UAVs repeatedly entering and exiting conflict zones
- **Extreme Time Range**: Missions spanning several days
- **Microscopic Movements**: Tiny sub-meter movements
- **Temporal Aliasing**: Sampling rate causing missed conflicts
- **Numerical Stability**: Testing with coordinates requiring high precision
- **Max Waypoint Test**: Missions with 1000+ waypoints
- **Minimal Data Test**: Missions with just two waypoints

#### 5. Performance Testing

- **Scalability Testing**: Evaluating performance with increasing drone counts (10, 100, 1000)
- **Memory Consumption**: Tracking memory usage during large-scale simulations
- **CPU Utilization**: Profiling processor usage during conflict detection
- **Optimization Validation**: Comparing optimized vs. naive implementation performance
- **Concurrency Testing**: Evaluating parallel processing capabilities
- **Response Time Testing**: Measuring time to detect conflicts in real-time scenarios

### Test Automation Framework

Our automated testing infrastructure includes:

#### Pytest Configuration
- **Fixture-Based Setup**: Reusable test environments and scenarios
- **Parameterized Testing**: Data-driven tests covering numerous variations
- **Test Categorization**: Tests organized by complexity and execution time
- **Continuous Integration**: Automated execution on code changes

#### Test Coverage
- **Line Coverage**: >90% of core algorithm code
- **Branch Coverage**: >85% of decision paths
- **Function Coverage**: 100% of public API functions

#### Performance Benchmarking
- **Regression Testing**: Comparing performance against baseline metrics
- **Stress Testing**: Evaluating system under extreme loads
- **Long-Duration Testing**: System stability over extended operations

### Error Handling and Robustness Testing

The following tests verify the system's ability to handle problematic inputs and edge conditions:

- **Invalid Input Handling**: Testing with malformed waypoint data
- **Coordinate System Validation**: Ensuring correct handling of different units/systems
- **Garbage Collection**: Verifying memory management during large operations
- **Exception Recovery**: Testing system recovery after intentional failures
- **Thread Safety**: Validating concurrent operation correctness
- **Input Fuzzing**: Random perturbation of input data to find edge cases
- **Resource Exhaustion**: Testing behavior when system resources are limited

### QA Process Integration

Our quality assurance workflow ensures continuous improvement:

1. **Automated Unit Tests**: Run on every code change
2. **Integration Testing**: Evaluates system components working together
3. **Regression Suite**: Ensures previously fixed issues don't reappear
4. **Periodic Full-System Testing**: Complete end-to-end validation
5. **User Scenario Testing**: Tests based on real-world use cases
6. **Peer Review Process**: All test cases reviewed by multiple developers
7. **Bug-Driven Test Expansion**: New tests created for each discovered issue

This comprehensive testing approach provides confidence in the system's ability to correctly identify conflicts in diverse operational scenarios while maintaining high performance and reliability.

## Scaling Considerations

To scale the system to handle tens of thousands of drones, several enhancements would be required:

### Algorithmic Optimizations
1. **Spatial Partitioning**: Implement quadtrees or octrees to efficiently filter potential conflicts by region
2. **Temporal Bucketing**: Group trajectory samples into time buckets to reduce comparison complexity
3. **Hierarchical Conflict Detection**: Multi-level approach starting with coarse checks before detailed analysis

### System Architecture Enhancements
1. **Distributed Computing**: Partition the conflict detection workload across multiple nodes
2. **Stream Processing**: Implement a streaming architecture to handle continuous updates to trajectories
3. **Database Integration**: Store and index trajectories for efficient querying and retrieval

### Performance Improvements
1. **C++/Cython Implementation**: Rewrite performance-critical components in faster languages
2. **GPU Acceleration**: Use GPU computing for parallel conflict detection
3. **Approximate Algorithms**: Employ probabilistic algorithms that trade perfect accuracy for speed at scale

### Real-World Data Handling
1. **Telemetry Integration**: Process real-time position updates from UAVs
2. **Weather Impact Modeling**: Account for wind and weather effects on trajectories
3. **Uncertainty Handling**: Incorporate position uncertainty in conflict detection

### Proposed Architecture for Scale
```
High-Scale UAV Deconfliction System
├── Data Ingestion Layer (Kafka/RabbitMQ)
├── Preprocessing Service (Apache Spark)
├── Spatial Index (PostGIS/Redis Geospatial)
├── Distributed Conflict Detection (Kubernetes cluster)
├── Alternative Path Generation Service
├── Results Database (TimescaleDB)
└── Web Application (horizontally scaled)
```

This architecture would allow the system to scale horizontally as the number of UAVs increases while maintaining acceptable performance characteristics.

## Module Documentation

### Core Libraries

#### Interface Layer (`interface.py`)
The public API that serves as the main entry point for the web application and other client code. It abstracts away internal implementation details and provides a clean, high-level interface to the deconfliction system functionality.

#### Configuration (`config.py`)
Defines system-wide configuration constants and settings for the UAV Deconfliction System. These values can be adjusted to modify the behavior of various algorithms and visualizations.

### Deconfliction Algorithms

#### Trajectory Management (`trajectory.py`)
Provides core functionality for handling UAV trajectories, including time-parameterized trajectory generation from waypoints, position interpolation between waypoints, and trajectory sampling for discrete-time analysis.

#### Conflict Detection (`conflict_checker.py`)
Implements the primary conflict detection algorithm between multiple UAV trajectories. It analyzes sampled trajectories to identify potential collisions based on spatial proximity and temporal coincidence.

#### Conflict Checking Utilities (`checkers.py`)
Provides specialized conflict detection utilities that complement the main conflict_checker module, including discrete time-step conflict sampling, analytic closest-approach calculations, and utilities for finding segments and consolidating conflict events.

#### Conflict Resolution (`solver.py`)
Implements strategies for resolving detected conflicts between UAV trajectories. It proposes alternative flight plans that avoid potential collisions using several complementary approaches.

#### Path Planning (`alternative_path.py`)
Implements algorithms for generating alternative UAV flight paths that avoid detected conflicts, including:

1. **Region-based avoidance planning**: Defines conflict regions to avoid
2. **Waypoint insertion and modification strategies**: Adds new waypoints to detour around conflicts
3. **Path optimization with minimal deviation**: Minimizes changes to the original mission
4. **Conflict region hints**: Supports specifying regions to avoid when generating paths

Example API usage for conflict region hints:
```json
POST /api/suggest
{
  "primary": {
    "waypoints": [
      {"x": 0, "y": 0, "z": 10},
      {"x": 100, "y": 0, "z": 10}
    ],
    "time_window": [0, 100]
  },
  "conflict_hints": [
    {
      "center": {"x": 50, "y": 0, "z": 10},
      "radius": 15
    }
  ]
}
```

#### Visualization (`viz.py` and `viz4d.py`)
Provides visualization capabilities for UAV trajectories and conflicts, from basic 2D animations to advanced 3D+time visualizations with playback controls and conflict highlighting.

### Web Application

#### Home Page (`app_home.py`)
Implements the landing page for the UAV Deconfliction System web interface, providing navigation to the planning and results pages, system information, and an overview of the application's capabilities.

#### Planning Interface (`app_planning.py`)
Implements the mission planning interface for the UAV Deconfliction System, allowing users to create and edit UAV mission plans, set waypoints and flight parameters, and run conflict detection analysis.

#### Results Visualization (`app_results.py`)
Implements the results visualization interface with advanced 3D visualization capabilities, including:
- Interactive 3D animation of UAV trajectories
- Time-synchronized playback controls
- Conflict point highlighting and analysis
- Export options for sharing and reporting
- Enhanced MP4 video generation with professional styling (dark theme, glow effects, timestamps)
- Detailed conflict information and metrics

#### Multi-App Launcher (`launcher.py`)
Serves as the main entry point for the UAV Deconfliction System, launching all three web application components on different ports to eliminate callback conflicts between Dash applications.
