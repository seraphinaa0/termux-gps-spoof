"""
Realistic GPX / TCX Activity File Exporter.
Generates genuine-looking running activity files with simulated ISO 8601 timestamps,
Gaussian GPS jitter, pace drift, elevation fluctuations, and cadence.
Ideal for manual import into Strava, Garmin, UpRace, or Nike Run Club.
"""
import os
import datetime
from typing import Dict, Any, Optional
from core.gpx_parser import GPXRoute
from core.human_dynamics import HumanRunnerModel, speed_to_pace_str


def export_realistic_gpx(
    route: GPXRoute,
    output_path: str,
    target_pace: str = "05:30",
    pace_variance_percent: float = 6.0,
    gps_jitter_radius_m: float = 2.2,
    elevation_jitter_m: float = 0.3,
    start_time: Optional[datetime.datetime] = None,
    laps: int = 1,
) -> str:
    """
    Export a simulated running track to a realistic GPX file.
    """
    if start_time is None:
        start_time = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=1)

    model = HumanRunnerModel(
        target_pace=target_pace,
        pace_variance_percent=pace_variance_percent,
        gps_jitter_radius_m=gps_jitter_radius_m,
        elevation_jitter_m=elevation_jitter_m,
        base_interval_s=1.0,
    )

    total_route_dist = route.total_distance_m
    total_target_dist = total_route_dist * max(1, laps)

    gpx_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<gpx version="1.1" creator="TermuxRunningGPSSpoof" xmlns="http://www.topografix.com/GPX/1/1"',
        '  xmlns:gpxtpx="http://www.garmin.com/xmlschemas/TrackPointExtension/v1">',
        '  <metadata>',
        f'    <name>{route.name} (Simulated Run)</name>',
        f'    <time>{start_time.strftime("%Y-%m-%dT%H:%M:%SZ")}</time>',
        '  </metadata>',
        '  <trk>',
        f'    <name>{route.name}</name>',
        '    <type>running</type>',
        '    <trkseg>',
    ]

    current_dist = 0.0
    current_time = start_time
    tick = 0

    while current_dist < total_target_dist:
        step_interval = model.next_step_interval()
        speed_mps = model.update_speed()
        delta_d = speed_mps * step_interval
        current_dist += delta_d
        current_time += datetime.timedelta(seconds=step_interval)

        # Distance within current lap
        lap_dist = current_dist % total_route_dist if total_route_dist > 0 else 0.0

        base_lat, base_lon, base_ele, base_bearing = route.get_interpolated_point(lap_dist)
        jitter_lat, jitter_lon, acc = model.apply_gps_jitter(base_lat, base_lon, base_bearing)
        jitter_ele = model.apply_elevation_jitter(base_ele)
        cadence = model.estimate_cadence(speed_mps)

        time_str = current_time.strftime("%Y-%m-%dT%H:%M:%SZ")

        gpx_lines.append(f'      <trkpt lat="{jitter_lat:.7f}" lon="{jitter_lon:.7f}">')
        gpx_lines.append(f'        <ele>{jitter_ele:.1f}</ele>')
        gpx_lines.append(f'        <time>{time_str}</time>')
        gpx_lines.append('        <extensions>')
        gpx_lines.append('          <gpxtpx:TrackPointExtension>')
        gpx_lines.append(f'            <gpxtpx:speed>{speed_mps:.2f}</gpxtpx:speed>')
        gpx_lines.append(f'            <gpxtpx:cadence>{cadence}</gpxtpx:cadence>')
        gpx_lines.append('          </gpxtpx:TrackPointExtension>')
        gpx_lines.append('        </extensions>')
        gpx_lines.append('      </trkpt>')

        tick += 1

    gpx_lines.extend([
        '    </trkseg>',
        '  </trk>',
        '</gpx>',
    ])

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(gpx_lines))

    return output_path
