"""
GPX Parser with fallback support for standard xml.etree.ElementTree.
Extracts tracks, routes, waypoints, elevations, and cumulative distances.
"""
import os
import xml.etree.ElementTree as ET
from typing import List, Tuple, Dict, Any, Optional
from core.geo_utils import haversine_distance


class GPXRoute:
    def __init__(
        self,
        name: str,
        points: List[Tuple[float, float, float]],  # (lat, lon, ele)
        total_distance_m: float,
        cumulative_distances: List[float],
        bounds: Dict[str, float],
    ):
        self.name = name
        self.points = points
        self.total_distance_m = total_distance_m
        self.cumulative_distances = cumulative_distances
        self.bounds = bounds

    def get_interpolated_point(self, distance_along_m: float) -> Tuple[float, float, float, float]:
        """
        Given a distance along the route, find the exact position (lat, lon, ele, bearing)
        by interpolating between adjacent trackpoints.
        """
        from core.geo_utils import interpolate_points, calculate_bearing

        if not self.points:
            return 0.0, 0.0, 0.0, 0.0

        if distance_along_m <= 0.0 or len(self.points) == 1:
            p0 = self.points[0]
            p1 = self.points[1] if len(self.points) > 1 else self.points[0]
            bearing = calculate_bearing(p0[0], p0[1], p1[0], p1[1])
            return p0[0], p0[1], p0[2], bearing

        if distance_along_m >= self.total_distance_m:
            p_last = self.points[-1]
            p_prev = self.points[-2] if len(self.points) > 1 else p_last
            bearing = calculate_bearing(p_prev[0], p_prev[1], p_last[0], p_last[1])
            return p_last[0], p_last[1], p_last[2], bearing

        # Binary search for interval
        low = 0
        high = len(self.cumulative_distances) - 1

        while low <= high:
            mid = (low + high) // 2
            if self.cumulative_distances[mid] <= distance_along_m:
                idx = mid
                low = mid + 1
            else:
                high = mid - 1

        next_idx = min(idx + 1, len(self.points) - 1)
        if idx == next_idx:
            p = self.points[idx]
            return p[0], p[1], p[2], 0.0

        segment_start_dist = self.cumulative_distances[idx]
        segment_len = self.cumulative_distances[next_idx] - segment_start_dist

        if segment_len <= 0.001:
            fraction = 0.0
        else:
            fraction = (distance_along_m - segment_start_dist) / segment_len

        p1 = self.points[idx]
        p2 = self.points[next_idx]

        lat, lon, ele = interpolate_points(p1[0], p1[1], p1[2], p2[0], p2[1], p2[2], fraction)
        bearing = calculate_bearing(p1[0], p1[1], p2[0], p2[1])

        return lat, lon, ele, bearing


def parse_gpx(file_path: str) -> GPXRoute:
    """
    Parse a GPX file and return a GPXRoute object with pre-computed distances.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"GPX file not found: {file_path}")

    # Try using gpxpy if installed
    try:
        import gpxpy
        with open(file_path, "r", encoding="utf-8") as f:
            gpx = gpxpy.parse(f)

        points: List[Tuple[float, float, float]] = []
        name = gpx.name or os.path.basename(file_path)

        for track in gpx.tracks:
            if not name and track.name:
                name = track.name
            for segment in track.segments:
                for pt in segment.points:
                    ele = pt.elevation if pt.elevation is not None else 15.0
                    points.append((pt.latitude, pt.longitude, ele))

        # If no trackpoints, check routes
        if not points:
            for route in gpx.routes:
                for pt in route.points:
                    ele = pt.elevation if pt.elevation is not None else 15.0
                    points.append((pt.latitude, pt.longitude, ele))

        # If still no points, check waypoints
        if not points:
            for pt in gpx.waypoints:
                ele = pt.elevation if pt.elevation is not None else 15.0
                points.append((pt.latitude, pt.longitude, ele))

    except ImportError:
        # Fallback to XML ElementTree parser
        tree = ET.parse(file_path)
        root = tree.getroot()
        namespace = ""
        if root.tag.startswith("{"):
            namespace = root.tag.split("}")[0] + "}"

        name_elem = root.find(f".//{namespace}name")
        name = name_elem.text if name_elem is not None and name_elem.text else os.path.basename(file_path)

        points = []
        # Find all trkpt, rtept, or wpt
        for tag in ["trkpt", "rtept", "wpt"]:
            for pt in root.iter(f"{namespace}{tag}"):
                lat = float(pt.attrib["lat"])
                lon = float(pt.attrib["lon"])
                ele_elem = pt.find(f"{namespace}ele")
                ele = float(ele_elem.text) if ele_elem is not None and ele_elem.text else 15.0
                points.append((lat, lon, ele))
            if points:
                break

    if not points:
        raise ValueError(f"No coordinates found in GPX file: {file_path}")

    # Compute cumulative distances and bounds
    cumulative_distances: List[float] = [0.0]
    total_dist = 0.0

    min_lat = points[0][0]
    max_lat = points[0][0]
    min_lon = points[0][1]
    max_lon = points[0][1]

    for i in range(1, len(points)):
        p_prev = points[i - 1]
        p_curr = points[i]

        d = haversine_distance(p_prev[0], p_prev[1], p_curr[0], p_curr[1])
        total_dist += d
        cumulative_distances.append(total_dist)

        min_lat = min(min_lat, p_curr[0])
        max_lat = max(max_lat, p_curr[0])
        min_lon = min(min_lon, p_curr[1])
        max_lon = max(max_lon, p_curr[1])

    bounds = {
        "min_lat": min_lat,
        "max_lat": max_lat,
        "min_lon": min_lon,
        "max_lon": max_lon,
        "center_lat": (min_lat + max_lat) / 2.0,
        "center_lon": (min_lon + max_lon) / 2.0,
    }

    return GPXRoute(
        name=name,
        points=points,
        total_distance_m=total_dist,
        cumulative_distances=cumulative_distances,
        bounds=bounds,
    )
