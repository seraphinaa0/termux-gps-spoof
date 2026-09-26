"""
LDPlayer 9 GPS and Cadence/Step Injector for Windows.
Directly injects realistic GPS coordinates and simulates footsteps
into LDPlayer Android Emulator via ldconsole IPC (no phone shaking needed!).
"""
import os
import time
import threading
import subprocess
from typing import Dict, Any, Optional

from injector.base import BaseInjector


class LDPlayerInjector(BaseInjector):
    """
    Location and Step Injector tailored for LDPlayer 9 on Windows.
    Injects GPS via `ldconsole locate --LLI <lon>,<lat>`
    and simulates footsteps via `ldconsole rock` in sync with running cadence.
    """

    DEFAULT_PATHS = [
        r"C:\LDPlayer\LDPlayer9\ldconsole.exe",
        r"D:\LDPlayer\LDPlayer9\ldconsole.exe",
        r"E:\LDPlayer\LDPlayer9\ldconsole.exe",
    ]

    def __init__(self, config: Dict[str, Any]):
        super().__init__("ldplayer", config)
        self.ldconsole_path = self._find_ldconsole(config.get("ldplayer_path"))
        self.index = config.get("emulator_index", 0)
        self.auto_shake = config.get("auto_shake", True)

        self.current_cadence = 160  # steps per minute
        self.total_simulated_steps = 0
        self.is_running = False

        self._shake_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

    def _find_ldconsole(self, custom_path: Optional[str]) -> str:
        if custom_path and os.path.exists(custom_path):
            return custom_path

        for path in self.DEFAULT_PATHS:
            if os.path.exists(path):
                return path

        return r"C:\LDPlayer\LDPlayer9\ldconsole.exe"

    def start(self) -> bool:
        if not os.path.exists(self.ldconsole_path):
            print(f"[LDPlayerInjector] Error: ldconsole.exe not found at: {self.ldconsole_path}")
            return False

        print(f"[LDPlayerInjector] Connected to LDPlayer Console: {self.ldconsole_path}")
        self.is_active = True
        self.is_running = True
        self._stop_event.clear()

        # Start background footstep simulation thread
        if self.auto_shake:
            self._shake_thread = threading.Thread(target=self._cadence_shake_loop, daemon=True)
            self._shake_thread.start()
            print("[LDPlayerInjector] Auto-Pedometer (Cadence Shake) engine started.")

        return True

    def _cadence_shake_loop(self):
        """
        Background loop that periodically rocks the virtual accelerometer.
        One physical rock swing corresponds to ~2 step sensor peaks (left & right).
        """
        while not self._stop_event.is_set():
            if not self.is_running:
                time.sleep(0.5)
                continue

            # Calculate interval based on cadence
            cadence = max(100, min(190, self.current_cadence))
            # 1 rock = ~2 steps
            interval = max(0.4, (60.0 / cadence) * 1.5)

            try:
                subprocess.run(
                    [self.ldconsole_path, "rock", "--index", str(self.index)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=2.0
                )
                self.total_simulated_steps += 2
            except Exception:
                pass

            time.sleep(interval)

    def inject(self, location: Dict[str, Any]) -> bool:
        if not self.is_active:
            return False

        lat = location.get("lat")
        lon = location.get("lon")
        speed = location.get("speed", 0.0)
        self.current_cadence = location.get("cadence", 160)

        if lat is None or lon is None:
            return False

        try:
            # LDPlayer locate uses Longitude first, then Latitude: --LLI <lon>,<lat>
            subprocess.run(
                [
                    self.ldconsole_path,
                    "locate",
                    "--index", str(self.index),
                    "--LLI", f"{lon},{lat}"
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=2.0
            )
            return True
        except Exception as e:
            print(f"[LDPlayerInjector] Inject error: {e}")
            return False

    def stop(self):
        self.is_running = False
        self.is_active = False
        self._stop_event.set()
        if self._shake_thread and self._shake_thread.is_alive():
            self._shake_thread.join(timeout=1.0)
        print(f"[LDPlayerInjector] Stopped. Total simulated steps: {self.total_simulated_steps}")
