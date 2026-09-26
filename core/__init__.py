"""
Core modules for GPS route simulation and human running dynamics.
"""
from core.geo_utils import haversine_distance, calculate_bearing, destination_point
from core.human_dynamics import HumanRunnerModel, parse_pace_string, speed_to_pace_str
from core.gpx_parser import GPXRoute, parse_gpx
from core.route_engine import RouteSimulationEngine, SimulationState

__all__ = [
    "haversine_distance",
    "calculate_bearing",
    "destination_point",
    "HumanRunnerModel",
    "parse_pace_string",
    "speed_to_pace_str",
    "GPXRoute",
    "parse_gpx",
    "RouteSimulationEngine",
    "SimulationState",
]
