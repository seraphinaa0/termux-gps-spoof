"""
Broadcast Intent Injector for Android.
Sends location updates via Android 'am broadcast' command.
Works with custom companion apps, Tasker, Automate, or Mock Location receivers.
"""
import subprocess
import shutil
from typing import Dict, Any
from injector.base import BaseInjector


class BroadcastInjector(BaseInjector):
    def __init__(self, config: Dict[str, Any]):
        super().__init__("broadcast", config)
        self.action = config.get("broadcast_action", "com.termux.gpsmock.UPDATE_LOCATION")
        self.use_root = config.get("use_root", False)
        self.am_cmd = "termux-am" if shutil.which("termux-am") else "am"

    def start(self) -> bool:
        self.is_active = True
        return True

    def inject(self, loc: Dict[str, Any]) -> bool:
        if not self.is_active:
            return False

        lat = loc["lat"]
        lon = loc["lon"]
        alt = loc.get("altitude", 15.0)
        speed = loc.get("speed", 0.0)
        bearing = loc.get("bearing", 0.0)
        acc = loc.get("accuracy", 3.0)
        time_ms = loc.get("timestamp_ms", 0)

        # Build am broadcast command
        args = [
            self.am_cmd, "broadcast",
            "-a", self.action,
            "--ef", "lat", str(lat),
            "--ef", "lon", str(lon),
            "--ef", "altitude", str(alt),
            "--ef", "speed", str(speed),
            "--ef", "bearing", str(bearing),
            "--ef", "accuracy", str(acc),
            "--el", "time", str(time_ms),
        ]

        if self.use_root and shutil.which("su"):
            full_cmd = ["su", "-c", " ".join(args)]
        else:
            full_cmd = args

        try:
            subprocess.run(
                full_cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
                timeout=1.0,
            )
            return True
        except Exception as e:
            return False

    def stop(self):
        self.is_active = False
