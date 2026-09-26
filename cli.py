"""
Interactive CLI for Termux GPS Running Spoof.
Displays live dashboard in terminal with real-time stats and keyboard controls.
"""
import sys
import time
import os
import threading
from typing import Dict, Any

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
from core.route_engine import RouteSimulationEngine, SimulationState


class TerminalDashboard:
    def __init__(self, engine: RouteSimulationEngine):
        self.engine = engine
        self._is_active = False

    def start(self):
        self._is_active = True
        self.engine.start()

        print("\033[2J\033[H", end="")  # Clear screen
        print("🏃 Starting Termux GPS Running Spoof...")
        print("Type commands below: [p]ause, [r]esume, [s]top, [+] faster, [-] slower, [pace MM:SS], [q]uit\n")

        # Start input listener thread
        input_thread = threading.Thread(target=self._input_loop, daemon=True)
        input_thread.start()

        # Display update loop
        try:
            while self._is_active:
                self._render()
                time.sleep(0.8)
        except KeyboardInterrupt:
            print("\nExiting...")
        finally:
            self.engine.stop()
            self._is_active = False

    def _render(self):
        loc = self.engine.get_status()
        state = loc.get("state", "STOPPED")

        state_color = {
            "RUNNING": "\033[92m",  # Green
            "PAUSED": "\033[93m",   # Yellow
            "STOPPED": "\033[91m",  # Red
            "FINISHED": "\033[96m", # Cyan
        }.get(state, "\033[0m")

        # Move cursor to top home
        output = [
            "\033[H",
            "\033[1;36m====================================================\033[0m",
            f"   \033[1;37m🏃 TERMUX GPS RUNNING SPOOF\033[0m   |   Status: {state_color}[{state}]\033[0m",
            "\033[1;36m====================================================\033[0m",
            f" \033[1mRoute:\033[0m      {self.engine.route.name[:32]}",
            f" \033[1mPace:\033[0m       \033[1;32m{loc.get('current_pace', '--:--')}\033[0m /km  (Target: {loc.get('target_pace', '--:--')} | Avg: {loc.get('avg_pace', '--:--')})",
            f" \033[1mDistance:\033[0m   \033[1;33m{loc.get('distance_km', 0.0):.2f}\033[0m / {loc.get('total_distance_km', 0.0):.2f} km  [{self._progress_bar(loc.get('progress_percent', 0.0))}] {loc.get('progress_percent', 0.0):.1f}%",
            f" \033[1mSpeed:\033[0m      {loc.get('speed_kmh', 0.0):.1f} km/h   |  \033[1mCadence:\033[0m {loc.get('cadence', 0)} spm",
            f" \033[1mGPS Pos:\033[0m    Lat: {loc.get('lat', 0.0):.6f}, Lon: {loc.get('lon', 0.0):.6f}",
            f" \033[1mAccuracy:\033[0m   ±{loc.get('accuracy', 0.0):.1f} m     |  \033[1mHeading:\033[0m {int(loc.get('bearing', 0.0))}°",
            f" \033[1mElapsed:\033[0m    {loc.get('elapsed_formatted', '00:00')}    |  \033[1mETA:\033[0m {loc.get('eta_formatted', '--:--')}   |  \033[1mLap:\033[0m {loc.get('lap', 1)}",
            "\033[1;36m----------------------------------------------------\033[0m",
            " \033[90mCommands: [p]ause | [r]esume | [+] -10s | [-] +10s | [q]uit\033[0m",
            "\033[1;36m====================================================\033[0m",
            "> ",
        ]
        sys.stdout.write("\n".join(output))
        sys.stdout.flush()

    @staticmethod
    def _progress_bar(pct: float, width: int = 15) -> str:
        filled = int((pct / 100.0) * width)
        filled = max(0, min(width, filled))
        return "\033[32m" + "█" * filled + "\033[90m" + "░" * (width - filled) + "\033[0m"

    def _input_loop(self):
        while self._is_active:
            try:
                if sys.platform == "win32":
                    import msvcrt
                    if msvcrt.kbhit():
                        ch = msvcrt.getch()
                        if ch in (b'\x00', b'\xe0'):
                            ch2 = msvcrt.getch()
                            if ch2 == b'H':  # Mũi tên lên -> nhanh hơn
                                self._adjust_pace(-10)
                            elif ch2 == b'P':  # Mũi tên xuống -> chậm hơn
                                self._adjust_pace(10)
                            continue
                        char = ch.decode("utf-8", errors="ignore").lower()
                        if char in ['+', '=']:
                            self._adjust_pace(-10)
                        elif char in ['-', '_']:
                            self._adjust_pace(10)
                        elif char == 'p' or char == ' ':
                            if self.engine.state == SimulationState.RUNNING:
                                self.engine.pause()
                            else:
                                self.engine.resume()
                        elif char == 'q':
                            self._is_active = False
                            break
                    time.sleep(0.05)
                    continue

                line = sys.stdin.readline()
                if not line:
                    break
                cmd = line.strip().lower()
                if cmd in ["q", "quit", "exit"]:
                    self._is_active = False
                    break
                elif cmd in ["p", "pause"]:
                    self.engine.pause()
                elif cmd in ["r", "resume"]:
                    self.engine.resume()
                elif cmd in ["s", "stop"]:
                    self.engine.stop()
                elif cmd == "+":
                    self._adjust_pace(-10)
                elif cmd == "-":
                    self._adjust_pace(10)
                elif cmd.startswith("pace "):
                    val = cmd.split(" ", 1)[1].strip()
                    try:
                        self.engine.set_pace(val)
                    except Exception as e:
                        print(f"Error: {e}")
                elif cmd.startswith("jitter "):
                    val = float(cmd.split(" ", 1)[1].strip())
                    self.engine.set_jitter(val)
            except Exception:
                break

    def _adjust_pace(self, delta_s: int):
        cur = self.engine.runner_model.target_pace_str
        parts = cur.split(":")
        total_s = int(parts[0]) * 60 + int(parts[1]) + delta_s
        total_s = max(120, min(900, total_s))
        m = total_s // 60
        s = total_s % 60
        new_pace = f"{m:02d}:{s:02d}"
        self.engine.set_pace(new_pace)
