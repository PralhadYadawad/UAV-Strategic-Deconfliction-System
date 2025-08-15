"""
UAV Strategic Deconfliction System - Package Setup

This module defines the package structure and dependencies for installation
via pip or other Python package managers.
"""

from setuptools import setup, find_packages

setup(
    name='uav_deconflict',
    version='1.0.0',
    packages=find_packages(where='src'),
    package_dir={'': 'src'},
    install_requires=[
        'matplotlib',
        'numpy',
        'pillow',
        'dash',
        'dash-bootstrap-components',
        'plotly',
    ],
    author='Pralhad R Yadawad',
    description='UAV Strategic Deconfliction Service',
    long_description="""
        A comprehensive system for detecting and resolving conflicts between UAV flight paths.
        Features include 3D visualization, conflict detection algorithms, and automated
        conflict resolution strategies.
    """,
    classifiers=[
        'Development Status :: 5 - Production/Stable',
        'Intended Audience :: Aviation',
        'Programming Language :: Python :: 3',
        'Topic :: Scientific/Engineering :: Visualization',
    ],
    entry_points={
        'console_scripts': [
            'uav-deconflict=launcher:main',
        ],
    },
)
