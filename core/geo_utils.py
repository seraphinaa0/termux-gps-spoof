"""
Geographical calculation utilities for GPS route simulation.
Includes Haversine distance, bearings, waypoint interpolation, and coordinate offsets.
"""
import math
from typing import Tuple, List

EARTH_RADIUS = 6371000.0  # Earth's radius in meters


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great circle distance between two points on Earth in meters.
    """
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (math.sin(delta_phi / 2.0) ** 2 +
         math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2)
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))

    return EARTH_RADIUS * c


def calculate_bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate initial compass bearing from point 1 to point 2 in degrees (0 - 360).
    """
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_lambda = math.radians(lon2 - lon1)

    y = math.sin(delta_lambda) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(delta_lambda)
    initial_bearing = math.atan2(y, x)

    # Normalize to 0-360
    compass_bearing = (math.degrees(initial_bearing) + 360.0) % 360.0
    return compass_bearing


def destination_point(lat: float, lon: float, distance_m: float, bearing_deg: float) -> Tuple[float, float]:
    """
    Given a starting point, distance in meters and bearing in degrees,
    calculate the destination point (lat, lon).
    """
    if distance_m <= 0.0:
        return lat, lon

    angular_dist = distance_m / EARTH_RADIUS
    bearing_rad = math.radians(bearing_deg)
    phi1 = math.radians(lat)
    lambda1 = math.radians(lon)

    sin_phi2 = (math.sin(phi1) * math.cos(angular_dist) +
                math.cos(phi1) * math.sin(angular_dist) * math.cos(bearing_rad))
    phi2 = math.asin(sin_phi2)

    y = math.sin(bearing_rad) * math.sin(angular_dist) * math.cos(phi1)
    x = math.cos(angular_dist) - math.sin(phi1) * math.sin(phi2)
    lambda2 = lambda1 + math.atan2(y, x)

    # Normalize longitude to -180 .. +180
    lon2 = (math.degrees(lambda2) + 540.0) % 360.0 - 180.0
    lat2 = math.degrees(phi2)

    return lat2, lon2


def add_meter_offset(lat: float, lon: float, dx_east_m: float, dy_north_m: float) -> Tuple[float, float]:
    """
    Add local Cartesian meter offsets (East, North) to a WGS84 coordinate.
    """
    d_lat = (dy_north_m / EARTH_RADIUS) * (180.0 / math.pi)
    d_lon = (dx_east_m / (EARTH_RADIUS * math.cos(math.radians(lat)))) * (180.0 / math.pi)
    return lat + d_lat, lon + d_lon


def interpolate_points(lat1: float, lon1: float, ele1: float,
                       lat2: float, lon2: float, ele2: float,
                       fraction: float) -> Tuple[float, float, float]:
    """
    Interpolate linearly between two coordinates with elevation given fraction 0.0 -> 1.0.
    """
    fraction = max(0.0, min(1.0, fraction))
    lat = lat1 + (lat2 - lat1) * fraction
    lon = lon1 + (lon2 - lon1) * fraction
    ele = ele1 + (ele2 - ele1) * fraction
    return lat, lon, ele
