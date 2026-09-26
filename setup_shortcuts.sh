#!/data/data/com.termux/files/usr/bin/bash
# Setup ultra-short aliases, home screen widgets, and keyboard shortcuts for Termux

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASHRC="$HOME/.bashrc"
SHORTCUTS_DIR="$HOME/.shortcuts"
TERMUX_CONFIG_DIR="$HOME/.termux"

echo "===================================================="
echo "  ⚡ CÀI ĐẶT PHÍM TẮT & TIỆN ÍCH NHANH CHO TERMUX"
echo "===================================================="

# 1. Cấp quyền thực thi cho các file trong dự án
chmod +x "$PROJECT_DIR/menu.sh"
chmod +x "$PROJECT_DIR/main.py"
chmod +x "$PROJECT_DIR/install.sh"

# 2. Thêm Aliases vào ~/.bashrc
echo "[1/4] Thiết lập các lệnh gõ tắt vào ~/.bashrc..."

# Xóa cấu hình cũ nếu có
if [ -f "$BASHRC" ]; then
    sed -i '/# START TERMUX_GPS_RUN_ALIASES/,/# END TERMUX_GPS_RUN_ALIASES/d' "$BASHRC"
fi

cat << 'EOF' >> "$BASHRC"
# START TERMUX_GPS_RUN_ALIASES
# Phím tắt cho Termux GPS Running Spoof
export GPS_RUN_DIR="__PROJECT_DIR__"

alias run="cd $GPS_RUN_DIR && bash menu.sh"
alias run-web="cd $GPS_RUN_DIR && python main.py"
alias run-cli="cd $GPS_RUN_DIR && python main.py --cli"
alias run-bk="cd $GPS_RUN_DIR && python main.py --gpx sample_routes/hust_stadium_loop.gpx --pace 05:45"
alias run-5k="cd $GPS_RUN_DIR && python main.py --gpx sample_routes/5km_city_park.gpx --pace 05:30"
alias run-10k="cd $GPS_RUN_DIR && python main.py --gpx sample_routes/10km_lake_loop.gpx --pace 05:15"
alias run-root="cd $GPS_RUN_DIR && su -c \"python main.py --injector root --gpx sample_routes/hust_stadium_loop.gpx --pace 05:45\""
alias run-stop="pkill -f 'python main.py' && echo 'Đã dừng toàn bộ tiến trình GPS Running Spoof.'"

# Banner chào mừng khi mở Termux
echo -e "\033[1;36m====================================================\033[0m"
echo -e "\033[1;32m  🏃 GPS RUN SPOOF SẴN SÀNG! \033[0m"
echo -e "  👉 Gõ \033[1;33mrun\033[0m      : Mở Menu điều khiển số [1-8]"
echo -e "  👉 Gõ \033[1;33mrun-bk\033[0m   : Chạy ngay SVĐ Bách Khoa (Pace 05:45 iCTSV)"
echo -e "  👉 Gõ \033[1;33mrun-web\033[0m  : Chạy Web Dashboard & Bản đồ"
echo -e "  👉 Gõ \033[1;33mrun-stop\033[0m : Dừng chạy ngay lập tức"
echo -e "\033[1;36m====================================================\033[0m"
# END TERMUX_GPS_RUN_ALIASES
EOF

# Thay thế biến đường dẫn thật
sed -i "s|__PROJECT_DIR__|$PROJECT_DIR|g" "$BASHRC"

# 3. Tạo phím tắt Widget trên Màn Hình Chính Android (~/.shortcuts/)
echo "[2/4] Thiết lập Widget 1 chạm trên màn hình chính Android..."
mkdir -p "$SHORTCUTS_DIR"

cat << EOF > "$SHORTCUTS_DIR/Run_Web_Dashboard.sh"
#!/data/data/com.termux/files/usr/bin/bash
cd "$PROJECT_DIR"
(sleep 2 && termux-open-url http://localhost:8080 || am start -a android.intent.action.VIEW -d http://localhost:8080) &
python main.py
EOF
chmod +x "$SHORTCUTS_DIR/Run_Web_Dashboard.sh"

cat << EOF > "$SHORTCUTS_DIR/Run_5km_HoanKiem.sh"
#!/data/data/com.termux/files/usr/bin/bash
cd "$PROJECT_DIR"
(sleep 2 && termux-open-url http://localhost:8080 || am start -a android.intent.action.VIEW -d http://localhost:8080) &
python main.py --gpx sample_routes/5km_city_park.gpx --pace 05:30
EOF
chmod +x "$SHORTCUTS_DIR/Run_5km_HoanKiem.sh"

cat << EOF > "$SHORTCUTS_DIR/Stop_GPS_Run.sh"
#!/data/data/com.termux/files/usr/bin/bash
pkill -f "python main.py"
EOF
chmod +x "$SHORTCUTS_DIR/Stop_GPS_Run.sh"

# 4. Cấu hình thanh phím ảo Termux Extra Keys
echo "[3/4] Cấu hình thanh phím ảo nhanh trên bàn phím Termux..."
mkdir -p "$TERMUX_CONFIG_DIR"
TERMUX_PROP="$TERMUX_CONFIG_DIR/termux.properties"

if [ -f "$TERMUX_PROP" ]; then
    cp "$TERMUX_PROP" "$TERMUX_PROP.bak"
fi

cat << 'EOF' >> "$TERMUX_PROP"

# Phím ảo nhanh cho GPS Run Spoof
extra-keys = [ \
  ['ESC', 'CTRL', 'ALT', 'TAB', 'UP', 'DOWN'], \
  [{macro: "run\n", display: "RUN-MENU"}, {macro: "run-web\n", display: "WEB"}, {macro: "run-cli\n", display: "CLI"}, {macro: "run-stop\n", display: "STOP"}, 'LEFT', 'RIGHT'] \
]
EOF

echo "[4/4] Áp dụng cấu hình bàn phím..."
if command -v termux-reload-settings >/dev/null 2>&1; then
    termux-reload-settings
fi

echo ""
echo "===================================================="
echo "  ✅ HOÀN TẤT THIẾT LẬP PHÍM TẮT!"
echo "===================================================="
echo ""
echo "Từ giờ mỗi khi vào Termux bạn chỉ cần:"
echo "  1. Gõ: run         (Mở menu bấm số 1, 2, 3...)"
echo "  2. Hoặc gõ: run-web (Mở web điều khiển và tự mở Chrome)"
echo "  3. Hoặc bấm trực tiếp nút [RUN-MENU] hay [WEB] trên thanh phím ảo trên bàn phím!"
echo "  4. Nếu cài app 'Termux:Widget' từ F-Droid, bạn có thể đưa icon ra màn hình chính, chỉ 1 chạm là chạy!"
echo "===================================================="
