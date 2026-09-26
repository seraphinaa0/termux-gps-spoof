#!/data/data/com.termux/files/usr/bin/bash
# One-click installation script for Termux on Android

set -e

echo "===================================================="
echo "  🏃 Cài Đặt Termux GPS Running Spoof"
echo "===================================================="

echo "[1/4] Cập nhật gói phần mềm Termux..."
pkg update -y

echo "[2/4] Cài đặt Python, Git và các công cụ cần thiết..."
pkg install -y python git clang libxml2 libxslt tsu

echo "[3/4] Cài đặt các thư viện Python..."
pip install --upgrade pip
pip install -r requirements.txt

echo "[4/4] Cấp quyền thực thi và tạo các phím tắt siêu nhanh..."
chmod +x main.py
chmod +x menu.sh
chmod +x setup_shortcuts.sh
chmod +x install.sh
if [ -f "android_provider/build_dex.sh" ]; then
    chmod +x android_provider/build_dex.sh
fi

# Tự động cài đặt phím tắt
bash setup_shortcuts.sh

echo ""
echo "===================================================="
echo "  ✅ CÀI ĐẶT HOÀN TẤT!"
echo "===================================================="
echo ""
echo "Từ giờ khi mở Termux, bạn chỉ cần gõ 1 chữ:"
echo "     run"
echo "để mở menu điều khiển bấm số [1], [2], [3] cực kỳ tiện lợi!"
echo "===================================================="
