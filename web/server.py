"""
Web Server and REST/SSE API for Termux GPS Running Spoof.
Provides mobile web control interface and real-time location streaming.
"""
import os
import json
import time
import queue
from typing import Dict, Any, Optional
from flask import Flask, request, jsonify, Response, send_from_directory, render_template

from core.route_engine import RouteSimulationEngine, SimulationState
from core.gpx_parser import parse_gpx, GPXRoute
from injector.file_exporter import export_realistic_gpx


def create_app(engine: RouteSimulationEngine, config: Dict[str, Any], injector_manager=None) -> Flask:
    static_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
    app = Flask(__name__, static_folder=static_folder, static_url_path="")

    # SSE client queues
    listeners_queues = []

    def on_location_tick(location_data: Dict[str, Any]):
        msg = f"data: {json.dumps(location_data)}\n\n"
        dead_queues = []
        for q in listeners_queues:
            try:
                q.put_nowait(msg)
            except Exception:
                dead_queues.append(q)
        for dq in dead_queues:
            if dq in listeners_queues:
                listeners_queues.remove(dq)

    engine.register_listener(on_location_tick)

    @app.route("/")
    def index():
        return send_from_directory(static_folder, "index.html")

    @app.route("/api/status", methods=["GET"])
    def get_status():
        return jsonify(engine.get_status())

    @app.route("/api/route", methods=["GET"])
    def get_route():
        pts = [[p[0], p[1], p[2]] for p in engine.route.points]
        return jsonify({
            "name": engine.route.name,
            "total_distance_m": engine.route.total_distance_m,
            "total_distance_km": round(engine.route.total_distance_m / 1000.0, 2),
            "bounds": engine.route.bounds,
            "points": pts,
        })

    @app.route("/api/stream")
    def sse_stream():
        def event_stream():
            q = queue.Queue(maxsize=30)
            listeners_queues.append(q)
            # Send initial state
            initial_data = f"data: {json.dumps(engine.get_status())}\n\n"
            yield initial_data

            try:
                while True:
                    msg = q.get()
                    yield msg
            except GeneratorExit:
                if q in listeners_queues:
                    listeners_queues.remove(q)

        return Response(event_stream(), mimetype="text/event-stream")

    @app.route("/api/start", methods=["POST"])
    def start_sim():
        engine.start()
        return jsonify({"success": True, "state": engine.state})

    @app.route("/api/pause", methods=["POST"])
    def pause_sim():
        engine.pause()
        return jsonify({"success": True, "state": engine.state})

    @app.route("/api/resume", methods=["POST"])
    def resume_sim():
        engine.resume()
        return jsonify({"success": True, "state": engine.state})

    @app.route("/api/stop", methods=["POST"])
    def stop_sim():
        engine.stop()
        return jsonify({"success": True, "state": engine.state})

    @app.route("/api/pace", methods=["POST"])
    def set_pace():
        data = request.get_json() or {}
        pace = data.get("pace")
        if not pace:
            return jsonify({"error": "Missing pace parameter"}), 400
        try:
            engine.set_pace(str(pace))
            return jsonify({"success": True, "target_pace": engine.runner_model.target_pace_str})
        except Exception as e:
            return jsonify({"error": str(e)}), 400

    @app.route("/api/jitter", methods=["POST"])
    def set_jitter():
        data = request.get_json() or {}
        gps_radius = float(data.get("gps_jitter_radius_meters", engine.runner_model.gps_jitter_radius_m))
        time_jitter = float(data.get("time_jitter_seconds", engine.runner_model.time_jitter_s))
        pace_var = float(data.get("pace_variance_percent", engine.runner_model.pace_variance_ratio * 100.0))

        engine.set_jitter(gps_radius, time_jitter)
        engine.runner_model.pace_variance_ratio = pace_var / 100.0

        return jsonify({
            "success": True,
            "gps_jitter_radius_meters": gps_radius,
            "time_jitter_seconds": time_jitter,
            "pace_variance_percent": pace_var,
        })

    @app.route("/api/jump", methods=["POST"])
    def jump_percentage():
        data = request.get_json() or {}
        pct = float(data.get("percent", 0.0))
        engine.jump_to_percentage(pct)
        return jsonify({"success": True, "progress_percent": pct})

    @app.route("/api/upload_gpx", methods=["POST"])
    def upload_gpx():
        if "file" not in request.files:
            return jsonify({"error": "No file uploaded"}), 400
        f = request.files["file"]
        if not f.filename.endswith(".gpx"):
            return jsonify({"error": "Only .gpx files are allowed"}), 400

        upload_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sample_routes")
        os.makedirs(upload_dir, exist_ok=True)
        save_path = os.path.join(upload_dir, f.filename)
        f.save(save_path)

        try:
            new_route = parse_gpx(save_path)
            was_running = (engine.state == SimulationState.RUNNING)
            engine.stop()
            engine.route = new_route
            config["gpx_file"] = save_path
            if was_running:
                engine.start()
            return jsonify({
                "success": True,
                "name": new_route.name,
                "distance_km": round(new_route.total_distance_m / 1000.0, 2),
            })
        except Exception as e:
            return jsonify({"error": f"Failed to parse GPX: {str(e)}"}), 400

    @app.route("/api/export_gpx", methods=["POST"])
    def export_gpx():
        data = request.get_json() or {}
        laps = int(data.get("laps", 1))
        pace = data.get("pace", engine.runner_model.target_pace_str)

        output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "exported_runs")
        os.makedirs(output_dir, exist_ok=True)
        filename = f"run_{int(time.time())}.gpx"
        out_path = os.path.join(output_dir, filename)

        export_realistic_gpx(
            route=engine.route,
            output_path=out_path,
            target_pace=pace,
            pace_variance_percent=engine.runner_model.pace_variance_ratio * 100.0,
            gps_jitter_radius_m=engine.runner_model.gps_jitter_radius_m,
            elevation_jitter_m=engine.runner_model.elevation_jitter_m,
            laps=laps,
        )

        return send_from_directory(output_dir, filename, as_attachment=True)

    @app.route("/location", methods=["GET"])
    def current_location_endpoint():
        """Lightweight endpoint for Android mock location clients or Tasker."""
        loc = engine.get_status()
        return jsonify({
            "lat": loc["lat"],
            "lon": loc["lon"],
            "altitude": loc["altitude"],
            "speed": loc["speed"],
            "bearing": loc["bearing"],
            "accuracy": loc["accuracy"],
            "timestamp": loc["timestamp_ms"],
        })

    return app
