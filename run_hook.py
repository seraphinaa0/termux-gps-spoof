import subprocess
import time
import sys

def main():
    print("[*] Launching Frida hook on iCTSV...")
    p = subprocess.Popen(
        ["frida", "-U", "-n", "ictsv", "-l", "pedometer_hook.js"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace"
    )

    try:
        while True:
            line = p.stdout.readline()
            if not line:
                if p.poll() is not None:
                    print(f"[-] Frida exited with code {p.returncode}")
                    break
                time.sleep(0.1)
                continue
            print(line.strip())
    except KeyboardInterrupt:
        print("\n[*] Stopping hook...")
        p.terminate()

if __name__ == "__main__":
    main()
