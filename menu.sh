#!/data/data/com.termux/files/usr/bin/bash
# Interactive Quick Launcher Menu for Termux GPS Running Spoof

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Color Codes
CYAN='\033[1;36m'
GREEN='\033[1;32m'
YELLOW='\033[1;33m'
RED='\033[1;31m'
PURPLE='\033[1;35m'
BLUE='\033[1;34m'
NC='\033[0m' # No Color
BOLD='\033[1m'

open_browser() {
    local url="http://localhost:8080"
    sleep 1.5
    if command -v termux-open-url >/dev/null 2>&1; then
        termux-open-url "$url"
    elif command -v am >/dev/null 2>&1; then
        am start -a android.intent.action.VIEW -d "$url" >/dev/null 2>&1
    fi
}

show_menu() {
    clear
    echo -e "${CYAN}====================================================${NC}"
    echo -e "   ${BOLD}🏃 TERMUX GPS RUN SPOOF - MENU ĐIỀU KHIỂN NHANH${NC}"
    echo -e "${CYAN}====================================================${NC}"
    echo -e " ${BOLD}Chọn thao tác nhanh bằng cách bấm số [1-7]:${NC}\n"
    
    echo -e "  ${GREEN}[1]${NC} 🌐 ${BOLD}Chạy Web Dashboard${NC} (Tự động mở Chrome điện thoại)"
    echo -e "  ${GREEN}[2]${NC} 💻 ${BOLD}Chạy CLI Dashboard${NC} (Điều khiển trực tiếp trên Termux)"
    echo -e "  ${YELLOW}[3]${NC} ⚡ ${BOLD}Chạy nhanh 5km${NC} (Hồ Hoàn Kiếm, Pace 05:30)"
    echo -e "  ${YELLOW}[4]${NC} ⚡ ${BOLD}Chạy nhanh 10km${NC} (Hồ Tây, Pace 05:15)"
    echo -e "  ${YELLOW}[5]${NC} 🎓 ${BOLD}Chạy SVĐ Bách Khoa - iCTSV${NC} (~2.4km, Pace 05:45 chuẩn)"
    echo -e "  ${PURPLE}[6]${NC} 📥 ${BOLD}Xuất file GPX chạy thật${NC} (Để upload thẳng Strava Web)"
    echo -e "  ${BLUE}[7]${NC} 🛡️ ${BOLD}Chạy chế độ Root / Su${NC} (Bypass app chống gian lận)"
    echo -e "  ${CYAN}[8]${NC} ⚙️  ${BOLD}Cài đặt lại / Cập nhật thư viện${NC} (Install/Update)"
    echo -e "  ${RED}[0]${NC} ❌ ${BOLD}Thoát${NC}"
    echo -e "${CYAN}----------------------------------------------------${NC}"
    echo -ne " ${BOLD}👉 Nhập lựa chọn của bạn (mặc định 1): ${NC}"
}

while true; do
    show_menu
    read -r choice
    choice=${choice:-1}

    case "$choice" in
        1)
            echo -e "\n${GREEN}[*] Đang khởi động Web Dashboard...${NC}"
            echo -e "${YELLOW}[*] Đang tự động mở trình duyệt Chrome: http://localhost:8080${NC}"
            open_browser &
            python main.py
            break
            ;;
        2)
            echo -e "\n${GREEN}[*] Đang mở CLI Terminal Dashboard...${NC}"
            python main.py --cli
            break
            ;;
        3)
            echo -e "\n${YELLOW}[*] Khởi động tuyến 5km Hồ Hoàn Kiếm (Pace 05:30)...${NC}"
            open_browser &
            python main.py --gpx sample_routes/5km_city_park.gpx --pace 05:30
            break
            ;;
        4)
            echo -e "\n${YELLOW}[*] Khởi động tuyến 10km Hồ Tây (Pace 05:15)...${NC}"
            open_browser &
            python main.py --gpx sample_routes/10km_lake_loop.gpx --pace 05:15
            break
            ;;
        5)
            echo -e "\n${YELLOW}[*] Khởi động tuyến SVĐ Bách Khoa (~2.4km, Pace 05:45 chuẩn iCTSV)...${NC}"
            open_browser &
            python main.py --gpx sample_routes/hust_stadium_loop.gpx --pace 05:45
            break
            ;;
        6)
            echo -e "\n${PURPLE}--- XUẤT FILE GPX HOÀN CHỈNH ---${NC}"
            echo -ne "Nhập Pace (ví dụ 05:15 hoặc 05:45): "
            read -r pace_in
            pace_in=${pace_in:-"05:45"}

            echo -ne "Số vòng chạy (Laps - ví dụ 1 hoặc 2): "
            read -r laps_in
            laps_in=${laps_in:-1}

            out_file="run_$(date +%Y%m%d_%H%M%S).gpx"
            echo -e "${GREEN}[*] Đang tính toán dữ liệu & xuất file: $out_file ...${NC}"
            python main.py --gpx sample_routes/hust_stadium_loop.gpx --export "$out_file" --pace "$pace_in" --laps "$laps_in"
            echo -e "${GREEN}[+] Đã lưu tại: $SCRIPT_DIR/$out_file${NC}"
            echo -e "👉 Bạn có thể tải file này lên web."
            echo -e "\nBấm Enter để quay lại menu..."; read -r
            ;;
        7)
            echo -e "\n${BLUE}[*] Chạy chế độ Root Location Injector...${NC}"
            if command -v su >/dev/null 2>&1; then
                su -c "cd $SCRIPT_DIR && python main.py --injector root --gpx sample_routes/hust_stadium_loop.gpx --pace 05:45"
            else
                echo -e "${RED}[!] Thiết bị chưa có quyền root hoặc không tìm thấy lệnh 'su'.${NC}"
                echo -e "Bấm Enter để quay lại menu..."; read -r
            fi
            break
            ;;
        8)
            echo -e "\n${CYAN}[*] Đang cập nhật và cài đặt thư viện...${NC}"
            bash install.sh
            echo -e "\nCài đặt xong. Bấm Enter để tiếp tục..."; read -r
            ;;
        0)
            echo -e "\n${RED}Tạm biệt! 👋${NC}\n"
            exit 0
            ;;
        *)
            echo -e "\n${RED}[!] Lựa chọn không hợp lệ, vui lòng thử lại.${NC}"
            sleep 1
            ;;
    esac
done
