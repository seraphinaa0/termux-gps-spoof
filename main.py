#!/usr/bin/env python3
"""
Termux GPS Running Spoof - Main Entry Point.
Runs the realistic running simulation engine, injectors, and Web/CLI interfaces.
"""
import os
import sys
import json
import argparse
from typing import Dict, Any

from core.gpx_parser import parse_gpx
from core.route_engine import RouteSimulationEngine
from injector import (
    RootInjector,
    ShizukuInjector,
    BroadcastInjector,
    MockServerInjector,
    LDPlayerInjector,
    export_realistic_gpx,
)
from cli import TerminalDashboard


def load_config(config_path: str = "config.json") -> Dict[str, Any]:
    default_config = {
        "gpx_file": "sample_routes/5km_city_park.gpx",
        "target_pace": "05:30",
        "pace_variance_percent": 6.0,
        "gps_jitter_radius_meters": 2.2,
        "time_jitter_seconds": 0.08,
        "elevation_jitter_meters": 0.3,
        "update_interval_seconds": 1.0,
        "injector": "mock_server",
        "server_host": "0.0.0.0",
        "server_port": 8080,
        "auto_loop": True,
    }
    if os.path.exists(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                default_config.update(data)
        except Exception as e:
            print(f"Warning: could not read {config_path}: {e}")
    return default_config


def create_injector(injector_type: str, config: Dict[str, Any]):
    inj_type = injector_type.lower()
    if inj_type == "root":
        return RootInjector(config)
    elif inj_type == "shizuku":
        return ShizukuInjector(config)
    elif inj_type == "broadcast":
        return BroadcastInjector(config)
    elif inj_type == "ldplayer":
        return LDPlayerInjector(config)
    else:
        return MockServerInjector(config)


def main():
    parser = argparse.ArgumentParser(description="Termux GPS Running Spoof Engine")
    parser.add_argument("--gpx", type=str, help="Path to input GPX file")
    parser.add_argument("--pace", type=str, help="Target pace (e.g. '05:30' or '5:15')")
    parser.add_argument("--jitter", type=float, help="GPS jitter radius in meters (e.g. 2.2)")
    parser.add_argument("--injector", type=str, choices=["mock_server", "root", "shizuku", "broadcast", "ldplayer"], help="Location injector backend")
    parser.add_argument("--port", type=int, help="Web UI port (default: 8080)")
    parser.add_argument("--cli", action="store_true", help="Launch interactive CLI dashboard")
    parser.add_argument("--export", type=str, help="Export realistic GPX to file and exit")
    parser.add_argument("--laps", type=int, default=1, help="Number of laps for simulation or export")

    args = parser.parse_args()

    # Load configuration
    cfg = load_config()

    if args.gpx:
        cfg["gpx_file"] = args.gpx
    if args.pace:
        cfg["target_pace"] = args.pace
    if args.jitter is not None:
        cfg["gps_jitter_radius_meters"] = args.jitter
    if args.injector:
        cfg["injector"] = args.injector
    if args.port:
        cfg["server_port"] = args.port

    # Resolve GPX path
    gpx_file = cfg["gpx_file"]
    if not os.path.isabs(gpx_file):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        gpx_file = os.path.join(base_dir, gpx_file)

    if not os.path.exists(gpx_file):
        print(f"Error: GPX file not found at: {gpx_file}")
        sys.exit(1)

    print(f"[*] Parsing GPX route: {gpx_file}")
    route = parse_gpx(gpx_file)
    print(f"[+] Route loaded: '{route.name}' - Total Distance: {route.total_distance_m / 1000.0:.2f} km")

    # Offline export mode
    if args.export:
        print(f"[*] Exporting realistic GPX to: {args.export} (Pace: {cfg['target_pace']}, Laps: {args.laps})...")
        export_realistic_gpx(
            route=route,
            output_path=args.export,
            target_pace=cfg["target_pace"],
            pace_variance_percent=cfg["pace_variance_percent"],
            gps_jitter_radius_m=cfg["gps_jitter_radius_meters"],
            elevation_jitter_m=cfg["elevation_jitter_meters"],
            laps=args.laps,
        )
        print(f"[+] Successfully exported: {args.export}")
        return

    # Initialize simulation engine
    engine = RouteSimulationEngine(route, cfg)

    # Initialize injector
    injector = create_injector(cfg["injector"], cfg)
    if injector.start():
        print(f"[+] Injector [{injector.name}] initialized successfully.")
        engine.register_listener(injector.inject)
    else:
        print(f"[!] Warning: Injector [{injector.name}] failed to start. Falling back to in-memory mock server.")
        fallback = MockServerInjector(cfg)
        fallback.start()
        engine.register_listener(fallback.inject)

    # CLI mode vs Web mode
    if args.cli:
        dashboard = TerminalDashboard(engine)
        dashboard.start()
    else:
        # Default: Web UI mode
        try:
            from web.server import create_app
        except ImportError:
            print("[!] Flask is not installed. To run the Web Dashboard, please install it with:")
            print("    pip install flask")
            print("\n[*] Switching automatically to interactive CLI mode...")
            dashboard = TerminalDashboard(engine)
            dashboard.start()
            return

        app = create_app(engine, cfg, injector)
        port = cfg["server_port"]
        host = cfg.get("server_host", "0.0.0.0")

        print("\n" + "=" * 56)
        print("   🏃 TERMUX GPS RUNNING SPOOF SERVER STARTED")
        print("=" * 56)
        print(f"  * Web Dashboard:   http://localhost:{port}")
        print(f"  * Network Access:  http://127.0.0.1:{port}")
        print(f"  * Mock API:        http://127.0.0.1:{port}/location")
        print(f"  * Initial Route:   {route.name} ({route.total_distance_m / 1000.0:.2f} km)")
        print(f"  * Target Pace:     {cfg['target_pace']} min/km")
        print(f"  * GPS Jitter:      ±{cfg['gps_jitter_radius_meters']} m")
        print("=" * 56)
        print("👉 Open the URL above in Chrome on your phone to control!\n")

        app.run(host=host, port=port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
