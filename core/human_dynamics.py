"""
Human Running Dynamics and Realistic GPS Noise Engine.
Simulates natural runner behavior: pace drift, Gaussian GPS jitter,
interval timing jitter, heading sway, and sensor accuracy fluctuation.
"""
import math
import random
from typing import Tuple, Optional


def parse_pace_string(pace_str: str) -> float:
    """
    Parse a pace string like '05:30', '5:15', or a float like 5.5 (min/km)
    into speed in meters per second (m/s).
    """
    if isinstance(pace_str, (int, float)):
        seconds_per_km = float(pace_str) * 60.0
    else:
        parts = str(pace_str).strip().split(":")
        if len(parts) == 2:
            minutes = float(parts[0])
            seconds = float(parts[1])
            seconds_per_km = minutes * 60.0 + seconds
        else:
            seconds_per_km = float(parts[0]) * 60.0

    if seconds_per_km <= 0:
        raise ValueError("Pace must be greater than 0")

    # speed = 1000 meters / seconds_per_km
    return 1000.0 / seconds_per_km


def speed_to_pace_str(speed_mps: float) -> str:
    """
    Convert speed in meters/second to pace string 'MM:SS' min/km.
    """
    if speed_mps <= 0.05:
        return "--:--"
    seconds_per_km = 1000.0 / speed_mps
    minutes = int(seconds_per_km // 60)
    seconds = int(seconds_per_km % 60)
    return f"{minutes:02d}:{seconds:02d}"


class HumanRunnerModel:
    """
    Stateful model that simulates human runner physiological and GPS hardware noise.
    """

    def __init__(
        self,
        target_pace: str = "05:30",
        pace_variance_percent: float = 6.0,
        gps_jitter_radius_m: float = 2.2,
        time_jitter_s: float = 0.08,
        elevation_jitter_m: float = 0.3,
        base_interval_s: float = 1.0,
    ):
        self.target_pace_str = target_pace
        self.base_speed_mps = parse_pace_string(target_pace)
        self.pace_variance_ratio = pace_variance_percent / 100.0
        self.gps_jitter_radius_m = gps_jitter_radius_m
        self.time_jitter_s = time_jitter_s
        self.elevation_jitter_m = elevation_jitter_m
        self.base_interval_s = base_interval_s

        # Internal state for smooth random walk (Ornstein-Uhlenbeck process)
        self.current_speed_mps = self.base_speed_mps
        self.speed_drift_velocity = 0.0
        self.accuracy_m = 3.2
        self.last_bearing = 0.0

    def set_target_pace(self, target_pace: str):
        """Update target pace on the fly."""
        self.target_pace_str = target_pace
        self.base_speed_mps = parse_pace_string(target_pace)

    def next_step_interval(self) -> float:
        """
        Calculate next time step interval with realistic micro-jitter.
        Real GPS callbacks are not perfectly periodic.
        """
        jitter = random.gauss(0.0, self.time_jitter_s * 0.5)
        # Clamp interval between 0.7x and 1.3x of base interval
        return max(0.5 * self.base_interval_s, self.base_interval_s + jitter)

    def update_speed(self) -> float:
        """
        Smoothly drift current speed around base speed using a mean-reverting process.
        Avoids abrupt jumps while creating natural human pace variation.
        """
        # Theta: speed of reversion to mean; Sigma: volatility
        theta = 0.12
        sigma = self.base_speed_mps * (self.pace_variance_ratio * 0.4)
        
        # Mean reversion calculation
        reversion = theta * (self.base_speed_mps - self.current_speed_mps)
        shock = random.gauss(0.0, sigma)
        
        self.current_speed_mps += reversion + shock

        # Ensure speed stays within realistic bounds (e.g. +/- 20% of base)
        min_speed = self.base_speed_mps * (1.0 - max(0.15, self.pace_variance_ratio * 2.5))
        max_speed = self.base_speed_mps * (1.0 + max(0.15, self.pace_variance_ratio * 2.5))
        self.current_speed_mps = max(min_speed, min(max_speed, self.current_speed_mps))

        return self.current_speed_mps

    def apply_gps_jitter(
        self, lat: float, lon: float, bearing_deg: float
    ) -> Tuple[float, float, float]:
        """
        Apply Gaussian noise orthogonal and parallel to heading direction.
        Returns: (jittered_lat, jittered_lon, horizontal_accuracy_m)
        """
        if self.gps_jitter_radius_m <= 0.0:
            return lat, lon, 3.0

        # Along-track noise (forward/backward drift)
        along_noise = random.gauss(0.0, self.gps_jitter_radius_m * 0.4)
        # Cross-track noise (lateral sway/reflection)
        cross_noise = random.gauss(0.0, self.gps_jitter_radius_m * 0.6)

        bearing_rad = math.radians(bearing_deg)
        # Heading vector (North, East)
        u_north = math.cos(bearing_rad)
        u_east = math.sin(bearing_rad)

        # Normal vector (perpendicular)
        n_north = -math.sin(bearing_rad)
        n_east = math.cos(bearing_rad)

        # Total displacement in meters
        d_north = along_noise * u_north + cross_noise * n_north
        d_east = along_noise * u_east + cross_noise * n_east

        # Convert meters to degrees
        earth_r = 6371000.0
        delta_lat = (d_north / earth_r) * (180.0 / math.pi)
        delta_lon = (d_east / (earth_r * math.cos(math.radians(lat)))) * (180.0 / math.pi)

        # Realistic accuracy fluctuation between 2.5m and 5.0m
        self.accuracy_m = max(2.2, min(6.0, self.accuracy_m + random.gauss(0.0, 0.15)))

        return lat + delta_lat, lon + delta_lon, round(self.accuracy_m, 2)

    def apply_elevation_jitter(self, base_ele: float) -> float:
        """
        Apply subtle barometric/GPS altitude fluctuation.
        """
        if self.elevation_jitter_m <= 0.0:
            return base_ele
        noise = random.gauss(0.0, self.elevation_jitter_m)
        return round(base_ele + noise, 2)

    def calculate_human_bearing(self, true_bearing: float) -> float:
        """
        Simulate body sway / hand movement sway around true bearing.
        """
        # Runner hand/pocket sway ~ +/- 2.5 degrees
        sway = random.gauss(0.0, 2.5)
        bearing = (true_bearing + sway + 360.0) % 360.0
        self.last_bearing = bearing
        return round(bearing, 1)

    def estimate_cadence(self, speed_mps: float) -> int:
        """
        Estimate step cadence (steps per minute) based on running speed.
        Normal running cadence is around 155 - 180 spm.
        """
        base_cadence = 145.0 + speed_mps * 9.0
        cadence_noise = random.gauss(0.0, 2.0)
        return int(max(120, min(205, base_cadence + cadence_noise)))
