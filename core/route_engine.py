"""
Simulation Engine and State Machine.
Coordinates route interpolation, human dynamics, timing loops,
and event dispatches to GPS injectors.
"""
import time
import threading
from typing import Optional, Callable, Dict, Any, List
from core.gpx_parser import GPXRoute, parse_gpx
from core.human_dynamics import HumanRunnerModel, speed_to_pace_str


class SimulationState:
    STOPPED = "STOPPED"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    FINISHED = "FINISHED"


class RouteSimulationEngine:
    def __init__(self, route: GPXRoute, config: Dict[str, Any]):
        self.route = route
        self.config = config

        self.runner_model = HumanRunnerModel(
            target_pace=config.get("target_pace", "05:30"),
            pace_variance_percent=config.get("pace_variance_percent", 6.0),
            gps_jitter_radius_m=config.get("gps_jitter_radius_meters", 2.2),
            time_jitter_s=config.get("time_jitter_seconds", 0.08),
            elevation_jitter_m=config.get("elevation_jitter_meters", 0.3),
            base_interval_s=config.get("update_interval_seconds", 1.0),
        )

        self.auto_loop = config.get("auto_loop", True)

        # Simulation state
        self.state = SimulationState.STOPPED
        self.distance_traveled_m = 0.0
        self.elapsed_time_s = 0.0
        self.start_wall_time: Optional[float] = None
        self.last_tick_time: Optional[float] = None

        # Current location payload
        self.current_location: Dict[str, Any] = {}
        self.lap_count = 1

        # Threading
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._pause_event.set()  # Not paused initially

        # Callbacks
        self._location_listeners: List[Callable[[Dict[str, Any]], None]] = []

    def register_listener(self, listener: Callable[[Dict[str, Any]], None]):
        """Register a callback for every location update tick."""
        self._location_listeners.append(listener)

    def set_pace(self, new_pace: str):
        """Change pace dynamically during the run."""
        self.runner_model.set_target_pace(new_pace)
        self.config["target_pace"] = new_pace

    def set_jitter(self, radius_m: float, time_jitter_s: float = None):
        """Update jitter parameters dynamically."""
        self.runner_model.gps_jitter_radius_m = radius_m
        self.config["gps_jitter_radius_meters"] = radius_m
        if time_jitter_s is not None:
            self.runner_model.time_jitter_s = time_jitter_s
            self.config["time_jitter_seconds"] = time_jitter_s

    def start(self):
        """Start or resume the simulation loop."""
        if self.state == SimulationState.RUNNING:
            return

        if self.state == SimulationState.PAUSED:
            self.resume()
            return

        self.state = SimulationState.RUNNING
        self._stop_event.clear()
        self._pause_event.set()
        self.distance_traveled_m = 0.0
        self.elapsed_time_s = 0.0
        self.lap_count = 1
        self.start_wall_time = time.time()
        self.last_tick_time = self.start_wall_time

        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def pause(self):
        """Pause the simulation without resetting progress."""
        if self.state == SimulationState.RUNNING:
            self.state = SimulationState.PAUSED
            self._pause_event.clear()

    def resume(self):
        """Resume running after pause."""
        if self.state == SimulationState.PAUSED:
            self.state = SimulationState.RUNNING
            self.last_tick_time = time.time()
            self._pause_event.set()

    def stop(self):
        """Stop simulation completely and reset position."""
        self.state = SimulationState.STOPPED
        self._stop_event.set()
        self._pause_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.5)

    def jump_to_percentage(self, percent: float):
        """Jump to a specific point along the route (0.0 - 100.0)."""
        fraction = max(0.0, min(100.0, percent)) / 100.0
        self.distance_traveled_m = fraction * self.route.total_distance_m

    def _run_loop(self):
        """Main ticking loop running in background thread."""
        while not self._stop_event.is_set():
            # Wait if paused
            self._pause_event.wait()
            if self._stop_event.is_set():
                break

            step_interval = self.runner_model.next_step_interval()
            time.sleep(step_interval)

            if not self._pause_event.is_set() or self._stop_event.is_set():
                continue

            # Update speeds and distance
            speed_mps = self.runner_model.update_speed()
            delta_distance = speed_mps * step_interval
            self.distance_traveled_m += delta_distance
            self.elapsed_time_s += step_interval

            # Handle looping or route completion
            route_dist = self.route.total_distance_m
            if self.distance_traveled_m >= route_dist:
                if self.auto_loop:
                    self.lap_count += int(self.distance_traveled_m // route_dist)
                    self.distance_traveled_m = self.distance_traveled_m % route_dist
                else:
                    self.distance_traveled_m = route_dist
                    self._emit_tick(speed_mps)
                    self.state = SimulationState.FINISHED
                    break

            self._emit_tick(speed_mps)

    def _emit_tick(self, speed_mps: float):
        """Compute realistic position with jitter and broadcast to listeners."""
        # 1. Base interpolation along GPX
        base_lat, base_lon, base_ele, base_bearing = self.route.get_interpolated_point(
            self.distance_traveled_m
        )

        # 2. Add realistic human and sensor dynamics
        jitter_lat, jitter_lon, accuracy = self.runner_model.apply_gps_jitter(
            base_lat, base_lon, base_bearing
        )
        jitter_ele = self.runner_model.apply_elevation_jitter(base_ele)
        human_bearing = self.runner_model.calculate_human_bearing(base_bearing)
        cadence = self.runner_model.estimate_cadence(speed_mps)

        # 3. Running metrics
        avg_speed_mps = self.distance_traveled_m / self.elapsed_time_s if self.elapsed_time_s > 0 else speed_mps
        current_pace_str = speed_to_pace_str(speed_mps)
        avg_pace_str = speed_to_pace_str(avg_speed_mps)
        progress_pct = (self.distance_traveled_m / self.route.total_distance_m) * 100.0 if self.route.total_distance_m > 0 else 0.0

        remaining_dist_m = max(0.0, self.route.total_distance_m - self.distance_traveled_m)
        eta_s = remaining_dist_m / speed_mps if speed_mps > 0 else 0.0

        self.current_location = {
            "lat": round(jitter_lat, 7),
            "lon": round(jitter_lon, 7),
            "altitude": jitter_ele,
            "bearing": human_bearing,
            "speed": round(speed_mps, 2),
            "speed_kmh": round(speed_mps * 3.6, 1),
            "accuracy": accuracy,
            "cadence": cadence,
            "current_pace": current_pace_str,
            "avg_pace": avg_pace_str,
            "target_pace": self.runner_model.target_pace_str,
            "distance_m": round(self.distance_traveled_m, 1),
            "distance_km": round(self.distance_traveled_m / 1000.0, 2),
            "total_distance_km": round(self.route.total_distance_m / 1000.0, 2),
            "elapsed_s": int(self.elapsed_time_s),
            "elapsed_formatted": self._format_seconds(int(self.elapsed_time_s)),
            "eta_s": int(eta_s),
            "eta_formatted": self._format_seconds(int(eta_s)),
            "progress_percent": round(progress_pct, 1),
            "lap": self.lap_count,
            "state": self.state,
            "timestamp_ms": int(time.time() * 1000),
        }

        # Dispatch to all listeners
        for listener in self._location_listeners:
            try:
                listener(self.current_location)
            except Exception as e:
                print(f"[Engine] Listener callback error: {e}")

    @staticmethod
    def _format_seconds(seconds: int) -> str:
        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60
        if h > 0:
            return f"{h:02d}:{m:02d}:{s:02d}"
        return f"{m:02d}:{s:02d}"

    def get_status(self) -> Dict[str, Any]:
        """Return snapshot of current engine status."""
        if not self.current_location:
            # Generate initial position if stopped
            p0 = self.route.points[0] if self.route.points else (0.0, 0.0, 15.0)
            return {
                "lat": p0[0],
                "lon": p0[1],
                "altitude": p0[2],
                "bearing": 0.0,
                "speed": 0.0,
                "speed_kmh": 0.0,
                "accuracy": 3.0,
                "cadence": 0,
                "current_pace": self.runner_model.target_pace_str,
                "avg_pace": self.runner_model.target_pace_str,
                "target_pace": self.runner_model.target_pace_str,
                "distance_m": 0.0,
                "distance_km": 0.0,
                "total_distance_km": round(self.route.total_distance_m / 1000.0, 2),
                "elapsed_s": 0,
                "elapsed_formatted": "00:00",
                "eta_s": 0,
                "eta_formatted": "--:--",
                "progress_percent": 0.0,
                "lap": 1,
                "state": self.state,
                "timestamp_ms": int(time.time() * 1000),
            }
        return self.current_location
