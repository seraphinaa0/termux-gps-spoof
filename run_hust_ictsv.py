#!/usr/bin/env python3
"""
🏃 HUST iCTSV Auto-Runner & Step Spoofer for LDPlayer 9
------------------------------------------------------
Tự động mô phỏng chạy bộ và bơm bước chân ảo cho sinh viên Bách Khoa Hà Nội (HUST).
- Hỗ trợ mọi file GPX: Sân vận động Bách Khoa, Cung đường Hà Nội (Hanoi_Running.gpx),...
- Tốc độ Pace chuẩn: 06:30 min/km (~9.2 km/h - chuẩn thể thao, an toàn chống ban)
- Bơm trực tiếp bước chân vào luồng Flutter EventSink của iCTSV (Không cần lắc tay!)
"""
import os
import sys
import time
import math
import subprocess
import threading
import argparse

# Thiết lập encoding utf-8 cho console Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

import shutil
from typing import Optional

from core.gpx_parser import parse_gpx

ADB_PATH = ""
LDCONSOLE_PATH = ""
DEVICE = ""

def find_adb() -> str:
    """Ưu tiên ADB trong PATH hệ thống để đồng bộ version với Frida, tránh xung đột server port 5037."""
    path_adb = shutil.which("adb")
    if path_adb and os.path.exists(path_adb):
        return path_adb
    for p in [r"C:\LDPlayer\LDPlayer9\adb.exe", r"D:\LDPlayer\LDPlayer9\adb.exe", r"E:\LDPlayer\LDPlayer9\adb.exe"]:
        if os.path.exists(p):
            return p
    return "adb"

def find_ldconsole() -> str:
    for p in [r"C:\LDPlayer\LDPlayer9\ldconsole.exe", r"D:\LDPlayer\LDPlayer9\ldconsole.exe", r"E:\LDPlayer\LDPlayer9\ldconsole.exe"]:
        if os.path.exists(p):
            return p
    return r"C:\LDPlayer\LDPlayer9\ldconsole.exe"

def get_active_device(adb_bin: str) -> Optional[str]:
    """
    Tự động tìm thiết bị LDPlayer đang ở trạng thái 'device' (online).
    Tự động phát hiện và dọn dẹp kết nối zombie nếu gặp 'offline'.
    """
    def parse_devices():
        res = subprocess.run([adb_bin, "devices"], capture_output=True, text=True)
        online, offline = [], []
        for line in res.stdout.strip().split("\n")[1:]:
            parts = line.strip().split()
            if len(parts) >= 2:
                if parts[1] == "device":
                    online.append(parts[0])
                elif parts[1] == "offline":
                    offline.append(parts[0])
        return online, offline

    # 1. Thử kết nối TCP 127.0.0.1:5555 nếu chưa kết nối
    subprocess.run([adb_bin, "connect", "127.0.0.1:5555"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    online, offline = parse_devices()

    if online:
        for d in online:
            if "5554" in d or "5555" in d:
                return d
        return online[0]

    # 2. Nếu thiết bị bị kẹt trạng thái 'offline', thực hiện reset kết nối sạch sẽ
    if offline:
        print(f"⚠️ Phát hiện ADB bị treo kết nối 'offline' ({offline}). Đang tự động dọn dẹp và kết nối lại...")
        for d in offline:
            if ":" in d:
                subprocess.run([adb_bin, "disconnect", d], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run([adb_bin, "kill-server"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)
        subprocess.run([adb_bin, "start-server"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)
        subprocess.run([adb_bin, "connect", "127.0.0.1:5555"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)

        online, _ = parse_devices()
        if online:
            for d in online:
                if "5554" in d or "5555" in d:
                    return d
            return online[0]

    return None

# Giới hạn Pace hợp lệ theo luật chống gian lận (Anti-Cheat) của iCTSV HUST
MIN_PACE_SECONDS = 240   # 04:00 min/km (~15.0 km/h) - Nhanh nhất cho phép
MAX_PACE_SECONDS = 840   # 14:00 min/km (~4.3 km/h)  - Chậm nhất cho phép
PACE_STEP = 15           # Mỗi lần bấm [+] hoặc [-] thay đổi 15 giây Pace

def parse_pace_to_seconds(pace_str: str) -> int:
    """Chuyển chuỗi Pace 'MM:SS' thành tổng số giây."""
    try:
        parts = str(pace_str).strip().split(":")
        m = int(parts[0])
        s = int(parts[1]) if len(parts) > 1 else 0
        secs = m * 60 + s
        return max(MIN_PACE_SECONDS, min(MAX_PACE_SECONDS, secs))
    except Exception:
        return 390  # Mặc định 06:30

def format_pace(seconds: int) -> str:
    """Chuyển số giây thành chuỗi Pace 'MM:SS'."""
    m = int(seconds) // 60
    s = int(seconds) % 60
    return f"{m:02d}:{s:02d}"

def get_key_nonblocking():
    """Đọc 1 phím bấm không chặn (non-blocking) trên Windows."""
    if sys.platform == "win32":
        try:
            import msvcrt
            if msvcrt.kbhit():
                ch = msvcrt.getch()
                if ch in (b'\x00', b'\xe0'):
                    # Phím mũi tên hoặc phím chức năng mở rộng
                    ch2 = msvcrt.getch()
                    if ch2 == b'H':
                        return "up"
                    elif ch2 == b'P':
                        return "down"
                    return None
                try:
                    return ch.decode("utf-8", errors="ignore").lower()
                except Exception:
                    return None
        except Exception:
            return None
    return None

def check_ldplayer() -> bool:
    """Kiểm tra và thiết lập kết nối tới LDPlayer và frida-server."""
    global DEVICE, ADB_PATH, LDCONSOLE_PATH
    ADB_PATH = find_adb()
    LDCONSOLE_PATH = find_ldconsole()

    dev = get_active_device(ADB_PATH)
    if not dev:
        print("❌ Không tìm thấy thiết bị LDPlayer nào đang online ('device')!")
        print("👉 Hướng dẫn khắc phục nhanh:")
        print("   1. Mở Cài đặt LDPlayer ➔ Cài đặt khác (Other) ➔ Gỡ lỗi ADB: chọn 'Mở kết nối cục bộ'.")
        print("   2. Đảm bảo LDPlayer 9 đã khởi động xong vào màn hình chính Android.")
        print("   3. Khởi động lại LDPlayer 9 và chạy lại tool.")
        return False

    DEVICE = dev
    print(f"[*] Kết nối ADB thành công: {DEVICE} (ADB: {ADB_PATH})")

    # Kiểm tra frida-server
    ps_res = subprocess.run([ADB_PATH, "-s", DEVICE, "shell", "pidof frida-server"], capture_output=True, text=True)
    if not ps_res.stdout.strip():
        print("[*] Đang khởi động frida-server trên LDPlayer...")
        subprocess.run(
            [ADB_PATH, "-s", DEVICE, "shell", "su -c 'nohup /data/local/tmp/frida-server >/dev/null 2>&1 &'"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        time.sleep(2)

    # Đảm bảo màn hình LDPlayer luôn sáng (không bị tắt/ngủ làm đứng bước chân và km)
    subprocess.run([ADB_PATH, "-s", DEVICE, "shell", "input keyevent 224"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) # Bật màn hình nếu đang ngủ
    subprocess.run([ADB_PATH, "-s", DEVICE, "shell", "svc power stayon true"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run([ADB_PATH, "-s", DEVICE, "shell", "settings put system screen_off_timeout 2147483647"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run([ADB_PATH, "-s", DEVICE, "shell", "settings put global stay_on_while_plugged_in 7"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
    return True

def resolve_gpx_path(gpx_arg: str, base_dir: str) -> str:
    """Tìm đường dẫn file GPX linh hoạt (tương đối, tuyệt đối, hoặc trong sample_routes)."""
    candidates = [
        gpx_arg,
        os.path.join(base_dir, gpx_arg),
        os.path.join(base_dir, "sample_routes", gpx_arg),
        os.path.join(base_dir, "sample_routes", os.path.basename(gpx_arg))
    ]
    for path in candidates:
        if os.path.exists(path):
            return os.path.abspath(path)
    return ""

def main():
    parser = argparse.ArgumentParser(description="HUST iCTSV Auto-Runner & Step Spoofer")
    parser.add_argument("--gpx", type=str, default="sample_routes/Hanoi_Running.gpx", help="File GPX lộ trình (mặc định: sample_routes/Hanoi_Running.gpx)")
    parser.add_argument("--hanoi", action="store_true", help="Chạy cung đường Hà Nội (Hanoi_Running.gpx)")
    parser.add_argument("--stadium", action="store_true", help="Chuyển sang chạy vòng Sân vận động Bách Khoa")
    parser.add_argument("--km", type=float, default=3.1, help="Mục tiêu quãng đường km (mặc định: 3.1 km)")
    parser.add_argument("--full", action="store_true", help="Chạy trọn vẹn toàn bộ độ dài của file GPX")
    parser.add_argument("--steps", type=int, default=None, help="Mục tiêu số bước chân")
    parser.add_argument("--pace", type=str, default="06:30", help="Tốc độ Pace (min/km, mặc định: 06:30)")
    parser.add_argument("--no-auto-click", action="store_true", help="Không tự bấm nút Bắt đầu chạy trên màn hình")
    args = parser.parse_args()

    base_dir = os.path.dirname(os.path.abspath(__file__))

    # Phím tắt chọn lộ trình
    if args.stadium:
        args.gpx = "sample_routes/hust_stadium_loop.gpx"
    elif args.hanoi:
        args.gpx = "sample_routes/Hanoi_Running.gpx"

    # Tìm file GPX
    gpx_file = resolve_gpx_path(args.gpx, base_dir)
    if not gpx_file:
        print(f"❌ Không tìm thấy file GPX: {args.gpx}")
        sys.exit(1)

    # 1. Parse route GPX
    print("=" * 68)
    print("🏃 TRÌNH TỰ ĐỘNG CHẠY BỘ & BƠM BƯỚC CHÂN iCTSV (LDPLAYER 9)")
    print("   Trường Đại học Bách Khoa Hà Nội (HUST)")
    print("=" * 68)

    try:
        route = parse_gpx(gpx_file)
    except Exception as e:
        print(f"❌ Lỗi khi đọc file GPX ({gpx_file}): {e}")
        sys.exit(1)

    route_len_km = route.total_distance_m / 1000.0

    # Xác định mục tiêu km
    if args.full:
        target_km = route_len_km
    elif args.steps is not None and args.steps > 0:
        target_km = round(args.steps * 0.75 / 1000.0, 2)
    elif args.km is not None and args.km > 0:
        target_km = args.km
    else:
        target_km = 3.1

    target_distance_m = target_km * 1000.0

    # Điểm xuất phát của Route
    start_lat, start_lon, _, _ = route.get_interpolated_point(0.0)

    # Khởi tạo Pace
    initial_pace_seconds = parse_pace_to_seconds(args.pace)
    current_pace_seconds = initial_pace_seconds
    speed_mps = 1000.0 / current_pace_seconds

    print(f"📍 Tuyến đường:        {route.name} ({os.path.basename(gpx_file)})")
    print(f"📏 Độ dài tuyến GPX:   {route_len_km:.2f} km ({len(route.points):,} điểm tọa độ)")
    print(f"🚩 Điểm xuất phát:     Lat {start_lat:.6f}, Lon {start_lon:.6f}")
    print(f"🎯 Mục tiêu chạy:      {target_km:.2f} km (~{int(target_distance_m / 0.75):,} bước)")
    print(f"⚡ Tốc độ Pace:        {format_pace(current_pace_seconds)} min/km (Vận tốc ~{speed_mps*3.6:.1f} km/h)")
    print("-" * 68)
    print("⌨️  PHÍM TẮT ĐIỀU KHIỂN TRỰC TIẾP KHI ĐANG CHẠY (BẤM LÀ ĂN NGAY):")
    print("   [+] hoặc [W] hoặc [↑] : ⚡ TĂNG TỐC (Pace -15s, chạy nhanh hơn)")
    print("   [-] hoặc [S] hoặc [↓] : 🐢 GIẢM TỐC (Pace +15s, chạy chậm lại)")
    print("   [Space] hoặc [P]      : ⏸️ TẠM DỪNG / TIẾP TỤC CHẠY")
    print("   [R]                   : 🔄 ĐẶT LẠI TỐC ĐỘ BAN ĐẦU")
    print("   [Q]                   : 🏁 DỪNG BÀI CHẠY SỚM & LƯU KẾT QUẢ")
    print("=" * 68)

    if not check_ldplayer():
        sys.exit(1)

    # Đặt GPS LDPlayer về ngay vạch xuất phát trước khi bấm bắt đầu chạy!
    subprocess.run(
        [LDCONSOLE_PATH, "locate", "--index", "0", "--LLI", f"{start_lon:.6f},{start_lat:.6f}"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    print(f"[*] Đã dịch chuyển GPS giả lập về điểm xuất phát: {start_lat:.6f}, {start_lon:.6f}")

    # 2. Khởi động Frida Hook ngầm (Pedometer Spoofer)
    hook_script = os.path.join(base_dir, "pedometer_hook.js")
    print(f"[*] Đang nạp bộ giả lập bước chân (Frida Hook vào thiết bị {DEVICE})...")
    frida_proc = subprocess.Popen(
        ["frida", "-D", DEVICE, "-n", "ictsv", "-l", hook_script],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace"
    )
    time.sleep(3)

    # 3. Tự động tương tác màn hình iCTSV
    if not args.no_auto_click:
        print("[*] Đang kiểm tra giao diện iCTSV trên LDPlayer...")
        # Bấm nút bắt đầu nếu đang ở màn hình Tổng quan (1530, 830)
        subprocess.run([ADB_PATH, "-s", DEVICE, "shell", "input tap 1530 830"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(2)
        # Bấm nút Play màu xanh lá (799, 833)
        subprocess.run([ADB_PATH, "-s", DEVICE, "shell", "input tap 799 833"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)

    print(f"\n🚀 ĐÃ KÍCH HOẠT THÀNH CÔNG! BẮT ĐẦU CHẠY THEO ROUTE: {route.name}...")
    print("👉 Bạn có thể theo dõi trên LDPlayer và dùng phím tắt [+], [-], [P], [Q] bên dưới:\n")

    # 4. Vòng lặp mô phỏng GPS và bắt phím tắt tương tác
    total_distance_m = 0.0
    active_running_time = 0.0
    is_paused = False
    stopped_by_user = False

    TICK_INTERVAL = 1.0   # Cập nhật GPS mỗi 1 giây
    POLL_INTERVAL = 0.05  # Quét phím bấm mỗi 50ms (phản hồi tức thì)
    last_gps_time = time.time()

    try:
        while total_distance_m < target_distance_m:
            now = time.time()

            # 1. Bắt phím tắt ngay lập tức (không cần gõ Enter)
            key = get_key_nonblocking()
            if key:
                if key in ('+', '=', 'w', 'up'):
                    # Tăng tốc (giảm thời gian chạy 1 km)
                    if current_pace_seconds > MIN_PACE_SECONDS:
                        current_pace_seconds = max(MIN_PACE_SECONDS, current_pace_seconds - PACE_STEP)
                        speed_mps = 1000.0 / current_pace_seconds
                        speed_kmh = speed_mps * 3.6
                        print(f"\n⚡ [TĂNG TỐC] ➔ Pace {format_pace(current_pace_seconds)} min/km (~{speed_kmh:.1f} km/h)")
                    else:
                        print(f"\n⚠️ [GIỚI HẠN] Đã đạt tốc độ tối đa an toàn của iCTSV (Pace 04:00 min/km ~15 km/h)!")
                elif key in ('-', '_', 's', 'down'):
                    # Giảm tốc (tăng thời gian chạy 1 km)
                    if current_pace_seconds < MAX_PACE_SECONDS:
                        current_pace_seconds = min(MAX_PACE_SECONDS, current_pace_seconds + PACE_STEP)
                        speed_mps = 1000.0 / current_pace_seconds
                        speed_kmh = speed_mps * 3.6
                        print(f"\n🐢 [GIẢM TỐC] ➔ Pace {format_pace(current_pace_seconds)} min/km (~{speed_kmh:.1f} km/h)")
                    else:
                        print(f"\n⚠️ [GIỚI HẠN] Đã đạt tốc độ tối thiểu hợp lệ của iCTSV (Pace 14:00 min/km ~4.3 km/h)!")
                elif key in (' ', 'p'):
                    # Tạm dừng / Tiếp tục
                    is_paused = not is_paused
                    if is_paused:
                        print("\n⏸️ [TẠM DỪNG] Đã tạm dừng bài chạy. (Nhấn [Space] hoặc [P] để tiếp tục)")
                    else:
                        print(f"\n▶️ [TIẾP TỤC] Đang chạy tiếp với Pace {format_pace(current_pace_seconds)} min/km.")
                        last_gps_time = time.time()
                elif key == 'r':
                    # Đặt lại Pace ban đầu
                    current_pace_seconds = initial_pace_seconds
                    speed_mps = 1000.0 / current_pace_seconds
                    speed_kmh = speed_mps * 3.6
                    print(f"\n🔄 [RESET PACE] Đã đặt lại Pace ban đầu: {format_pace(current_pace_seconds)} min/km (~{speed_kmh:.1f} km/h)")
                elif key in ('q', 'x'):
                    # Dừng bài chạy sớm
                    stopped_by_user = True
                    print(f"\n🏁 [DỪNG BÀI CHẠY] Người dùng đã yêu cầu dừng chạy.")
                    break

            # 2. Xử lý chu kỳ GPS mỗi 1 giây
            elapsed_tick = now - last_gps_time
            if elapsed_tick >= TICK_INTERVAL:
                last_gps_time = now

                if not is_paused:
                    move_dist = speed_mps * elapsed_tick
                    total_distance_m += move_dist
                    active_running_time += elapsed_tick

                    # Lấy tọa độ nội suy chính xác dọc theo route
                    # Nếu vượt quá chiều dài route thì tự động lặp vòng
                    dist_along_route = total_distance_m % route.total_distance_m
                    cur_lat, cur_lon, ele, bearing = route.get_interpolated_point(dist_along_route)

                    # Gửi GPS vào LDPlayer (Longitude trước, sau đó Latitude)
                    subprocess.run(
                        [LDCONSOLE_PATH, "locate", "--index", "0", "--LLI", f"{cur_lon:.6f},{cur_lat:.6f}"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL
                    )

                # Vẽ Dashboard tại chỗ
                minutes = int(active_running_time // 60)
                seconds = int(active_running_time % 60)
                approx_steps = int(total_distance_m / 0.75)
                progress_pct = min(100.0, (total_distance_m / target_distance_m) * 100.0)
                bar_len = 16
                filled = int(bar_len * progress_pct / 100.0)
                bar = "█" * filled + "░" * (bar_len - filled)
                lap_num = int(total_distance_m // route.total_distance_m) + 1
                curr_pace_str = format_pace(current_pace_seconds)
                curr_speed_kmh = (1000.0 / current_pace_seconds) * 3.6

                if is_paused:
                    status_line = (
                        f"\r⏸️ [{bar}] {progress_pct:5.1f}% | "
                        f"{total_distance_m/1000.0:4.2f}/{target_km:.2f} km | "
                        f"~{approx_steps:,} bước | "
                        f"TẠM DỪNG | "
                        f"Pace: {curr_pace_str} | "
                        f"[Space/P] Tiếp tục  "
                    )
                else:
                    status_line = (
                        f"\r🏃 [{bar}] {progress_pct:5.1f}% | "
                        f"{total_distance_m/1000.0:4.2f}/{target_km:.2f} km | "
                        f"~{approx_steps:,} bước | "
                        f"Vòng {lap_num} | "
                        f"{minutes:02d}:{seconds:02d} | "
                        f"Pace {curr_pace_str} ({curr_speed_kmh:.1f}km/h) | "
                        f"[+]Tăng [-]Giảm [P]Dừng [Q]Lưu  "
                    )

                sys.stdout.write(status_line)
                sys.stdout.flush()

            time.sleep(POLL_INTERVAL)

        # Kết thúc vòng lặp
        approx_steps = int(total_distance_m / 0.75)
        minutes = int(active_running_time // 60)
        seconds = int(active_running_time % 60)

        if not stopped_by_user and total_distance_m >= target_distance_m:
            print("\n\n🎉 CHÚC MỪNG! ĐÃ HOÀN THÀNH MỤC TIÊU BÀI CHẠY!")
        else:
            print("\n\n🏁 BÀI CHẠY ĐÃ DỪNG LẠI!")

        print("=" * 68)
        print(f"📊 THỐNG KÊ KẾT QUẢ BÀI CHẠY:")
        print(f"   - Quãng đường:          {total_distance_m/1000.0:.2f} km")
        print(f"   - Số bước chân ảo:      ~{approx_steps:,} bước")
        print(f"   - Thời gian thực chạy:  {minutes:02d}:{seconds:02d}")
        print(f"   - Tốc độ Pace cuối:     {format_pace(current_pace_seconds)} min/km (~{(1000.0/current_pace_seconds)*3.6:.1f} km/h)")
        print("=" * 68)
        print("👉 HƯỚNG DẪN LƯU BÀI TRÊN iCTSV:")
        print("   1. Mở màn hình iCTSV trên LDPlayer.")
        print("   2. Bấm nút [Tạm dừng] (màu cam/vàng).")
        print("   3. Bấm giữ nút [Dừng] (màu đỏ).")
        print("   4. Bấm nút [Hoàn thành] để lưu bài chạy vào hệ thống HUST!")
        print("=" * 68)

    except KeyboardInterrupt:
        print("\n\n🛑 Nhận tín hiệu ngắt (Ctrl+C).")
        print("👉 Hãy mở app iCTSV và bấm [Dừng] -> [Hoàn thành] để lưu kết quả.")
    finally:
        frida_proc.terminate()
        print("[*] Đã tắt bộ nạp giả lập. Hoàn tất!")

if __name__ == "__main__":
    main()
