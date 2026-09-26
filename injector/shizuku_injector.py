"""
Shizuku / ADB (rish) Location Injector.
For non-rooted Android devices with Shizuku enabled.
Uses 'rish' or 'adb shell' to send mock locations with elevated ADB permissions.
"""
import subprocess
import shutil
import os
from typing import Dict, Any
from injector.base import BaseInjector


class ShizukuInjector(BaseInjector):
    def __init__(self, config: Dict[str, Any]):
        super().__init__("shizuku", config)
        self.cmd_prefix = []
        self.provider_name = config.get("provider_name", "gps")

    def start(self) -> bool:
        # Check for rish (Shizuku shell tool) or adb
        if shutil.which("rish"):
            self.cmd_prefix = ["rish", "-c"]
            print("[ShizukuInjector] Detected 'rish' (Shizuku).")
        elif shutil.which("adb"):
            self.cmd_prefix = ["adb", "shell"]
            print("[ShizukuInjector] Detected 'adb'.")
        else:
            print("[ShizukuInjector] Neither 'rish' nor 'adb' found.")
            return False

        # Test command execution
        try:
            test_cmd = self.cmd_prefix + ["id"]
            res = subprocess.run(test_cmd, capture_output=True, text=True, timeout=3.0)
            if "uid=" in res.stdout:
                self.is_active = True
                print(f"[ShizukuInjector] Shell connection verified: {res.stdout.strip()}")
                return True
        except Exception as e:
            print(f"[ShizukuInjector] Verification failed: {e}")

        return False

    def inject(self, loc: Dict[str, Any]) -> bool:
        if not self.is_active or not self.cmd_prefix:
            return False

        lat = loc["lat"]
        lon = loc["lon"]
        alt = loc.get("altitude", 15.0)
        speed = loc.get("speed", 0.0)
        bearing = loc.get("bearing", 0.0)
        acc = loc.get("accuracy", 3.0)

        # Broadcast via ADB shell or cmd location
        shell_cmd = (
            f"cmd location set-test-provider-location {self.provider_name} "
            f"--location {lat},{lon} 2>/dev/null || "
            f"am broadcast -a com.termux.gpsmock.UPDATE_LOCATION "
            f"--ef lat {lat} --ef lon {lon} --ef altitude {alt} --ef speed {speed} --ef bearing {bearing} --ef accuracy {acc}"
        )

        full_cmd = self.cmd_prefix + [shell_cmd]

        try:
            subprocess.run(
                full_cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
                timeout=1.0,
            )
            return True
        except Exception:
            return False

    def stop(self):
        self.is_active = False
