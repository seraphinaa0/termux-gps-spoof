"""
Root Android Location Injector.
Uses root permissions (su) to inject mock location updates directly into Android's
LocationManager service or via app_process.
"""
import subprocess
import shutil
import os
from typing import Dict, Any, Optional
from injector.base import BaseInjector


class RootInjector(BaseInjector):
    def __init__(self, config: Dict[str, Any]):
        super().__init__("root", config)
        self.provider_name = config.get("provider_name", "gps")
        self.has_root = False
        self.dex_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "android_provider",
            "MockLocation.dex"
        )

    def start(self) -> bool:
        if not shutil.which("su"):
            print("[RootInjector] 'su' command not found. Root access is required.")
            self.is_active = False
            return False

        # Test root execution
        try:
            res = subprocess.run(
                ["su", "-c", "id"],
                capture_output=True,
                text=True,
                timeout=3.0
            )
            if "uid=0" in res.stdout:
                self.has_root = True
                self.is_active = True
                print("[RootInjector] Root access verified (uid=0).")
                self._enable_test_provider()
                return True
            else:
                print(f"[RootInjector] Root denied or not uid=0: {res.stdout}")
                return False
        except Exception as e:
            print(f"[RootInjector] Error checking root: {e}")
            return False

    def _enable_test_provider(self):
        """Enable test provider via shell command."""
        # Optional: enable GPS test provider if supported by Android version
        setup_cmds = f"""
        cmd location set-test-provider-enabled {self.provider_name} true 2>/dev/null || true
        """
        try:
            subprocess.run(["su", "-c", setup_cmds], timeout=2.0)
        except Exception:
            pass

    def inject(self, loc: Dict[str, Any]) -> bool:
        if not self.is_active or not self.has_root:
            return False

        lat = loc["lat"]
        lon = loc["lon"]
        alt = loc.get("altitude", 15.0)
        speed = loc.get("speed", 0.0)
        bearing = loc.get("bearing", 0.0)
        acc = loc.get("accuracy", 3.0)

        # Method 1: If MockLocation.dex is available, run via app_process
        if os.path.exists(self.dex_path):
            cmd = f"CLASSPATH={self.dex_path} app_process /system/bin com.termux.gpsmock.MockLocationInjector {lat} {lon} {alt} {speed} {bearing} {acc}"
        else:
            # Method 2: Broadcast to Mock Location receiver or cmd location
            cmd = (
                f"cmd location set-test-provider-location {self.provider_name} "
                f"--location {lat},{lon} 2>/dev/null || "
                f"am broadcast -a com.termux.gpsmock.UPDATE_LOCATION "
                f"--ef lat {lat} --ef lon {lon} --ef altitude {alt} --ef speed {speed} --ef bearing {bearing} --ef accuracy {acc}"
            )

        try:
            subprocess.run(
                ["su", "-c", cmd],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
                timeout=1.0,
            )
            return True
        except Exception:
            return False

    def stop(self):
        if self.has_root:
            try:
                subprocess.run(
                    ["su", "-c", f"cmd location set-test-provider-enabled {self.provider_name} false 2>/dev/null || true"],
                    timeout=1.0
                )
            except Exception:
                pass
        self.is_active = False
