# 🏃 Termux GPS Running Spoof (Mô Phỏng Chạy Bộ Thực Tế)

> ### 🎓 HƯỚNG DẪN DÀNH CHO SINH VIÊN BÁCH KHOA (HUST) - CHẠY iCTSV TRÊN GIẢ LẬP LDPLAYER 9
> **Không cần lắc tay!** Tự động bơm bước chân trực tiếp vào iCTSV và mô phỏng chạy chuẩn:
> * Tuyến 1: **Sân vận động Bách Khoa** (`sample_routes/hust_stadium_loop.gpx` - vòng sân 400m)
> * Tuyến 2: **Cung đường phố Hà Nội** (`sample_routes/Hanoi_Running.gpx` - 11.3 km)
> 1. Mở **LDPlayer 9** trên PC và đăng nhập vào ứng dụng **iCTSV** (ở màn hình *Tổng quan*).
> 2. Chạy 1-click bằng file: [`Chay_iCTSV_LDPlayer.bat`](file:///e:/termux-gps-spoof/Chay_iCTSV_LDPlayer.bat) (hoặc gõ `python run_hust_ictsv.py --hanoi`).
> 3. Chọn chế độ chạy mong muốn (Menu 1-7).
> 4. Script sẽ tự động dịch chuyển GPS tới vạch xuất phát, bấm chạy, cập nhật bước chân và GPS theo từng mét của route. Khi hoàn thành, bấm nút Lưu trên app iCTSV là xong!

---

Hệ thống giả lập di chuyển GPS cho các ứng dụng chạy bộ (Strava, Nike Run Club, Garmin Connect, UpRace, vRace, iCTSV...) chạy trực tiếp trên **Termux** (Android) hoặc **Giả lập LDPlayer 9** (PC).

Dự án được thiết kế chuyên biệt để tạo ra dữ liệu GPS **giống người thật 100%**, loại bỏ hoàn toàn các dấu hiệu bất thường mà thuật toán chống gian lận (Anti-Cheat / Heuristic Filters) của các app thể thao thường quét:
* **Không đi thẳng tắp một cách hoàn hảo:** Tích hợp nhiễu Gaussian Jitter (độ lệch ngang/dọc đường chạy).
* **Không giữ pace cố định đến từng mili-giây:** Mô phỏng quá trình dao động vận tốc tự nhiên (Pace Random Walk / Drift), mệt mỏi, nhịp thở.
* **Độ trễ thời gian thực tế (Time Drift):** Cung cấp độ lệch giữa các nhịp gửi GPS của phần cứng.
* **Góc hướng & độ lắc người (Body Sway Bearing):** Tự động tính toán hướng di chuyển kèm độ rung lắc khi cầm điện thoại chạy.
* **Sinh nhịp bước chân (Cadence):** Tự động tính toán số bước chân/phút (150 - 185 spm) phù hợp với tốc độ chạy.

---

## 🌟 Tính Năng Nổi Bật

1. **Giao diện Web Dashboard (Mobile-First Glassmorphism):**
   * Mở trực tiếp trên Google Chrome của điện thoại: `http://localhost:8080`.
   * Bản đồ tương tác Leaflet hiển thị tuyến đường GPX với hiệu ứng neon phát sáng.
   * Icon vận động viên di chuyển trực quan theo thời gian thực kèm vòng tròn hiển thị bán kính sai số GPS (Accuracy Radar).
   * Bảng số liệu: Pace hiện tại, Pace trung bình, Pace mục tiêu, Quãng đường, Vận tốc (km/h), Cadence (spm), Thời gian đã chạy, Thời gian dự kiến hoàn thành (ETA), Vòng chạy (Lap).
   * Bộ nút điều khiển nhanh: Start / Pause / Stop, tăng giảm Pace (`-30s`, `-10s`, `+10s`, `+30s`).
   * Thanh trượt điều chỉnh độ lệch GPS (Jitter) và độ biến thiên Pace trực tiếp khi đang chạy.
   * Hỗ trợ nạp file GPX tùy ý từ bộ nhớ máy điện thoại.

2. **Chế độ dòng lệnh CLI (Terminal Dashboard):**
   * Hiển thị bảng dashboard ANSI sống động ngay trong màn hình Termux.
   * Điều khiển trực tiếp bằng phím tắt (`p`: tạm dừng, `r`: tiếp tục, `+`: chạy nhanh hơn, `-`: chạy chậm lại, `q`: thoát).

3. **Xuất file GPX Chạy Thật (Offline Activity Exporter):**
   * Tự động sinh ra file `.gpx` hoàn chỉnh có sẵn mốc thời gian ISO 8601, cao độ, cadence, sai số GPS và nhịp pace tự nhiên.
   * Tải về và tải lên trực tiếp tính năng "Upload Activity" trên trang web Strava / Garmin mà không cần bật app chạy trên máy!

4. **Đa dạng cơ chế Inject tọa độ vào Android:**
   * **Mock Server (REST & SSE):** Mọi app mock location hoặc script có thể lấy tọa độ tại `http://127.0.0.1:8080/location`.
   * **Root (`su`):** Inject trực tiếp vào Android Location Service qua `app_process` / `cmd location`.
   * **Shizuku / ADB (`rish`):** Dành cho máy không root nhưng bật Shizuku qua Wireless Debugging.
   * **Broadcast Intent:** Bắn tọa độ qua Android `am broadcast` tới các app nhận mock.

---

## 📁 Cấu Trúc Dự Án

```
termux-gps-spoof/
├── config.json                     # Cấu hình mặc định (Pace, Jitter, Port, File GPX)
├── requirements.txt                # Thư viện Python
├── install.sh                      # Script cài đặt tự động 1-click cho Termux
├── main.py                         # File thực thi chính
├── cli.py                          # Giao diện dòng lệnh Terminal Dashboard
├── core/
│   ├── geo_utils.py                # Tính khoảng cách Haversine, Bearing, nội suy tọa độ
│   ├── human_dynamics.py           # Thuật toán mô phỏng chuyển động người thật & nhiễu GPS
│   ├── gpx_parser.py               # Bộ đọc và phân tích file GPX
│   └── route_engine.py             # Bộ đếm nhịp và quản lý trạng thái mô phỏng
├── injector/
│   ├── base.py                     # Lớp cơ sở cho các bộ Inject
│   ├── mock_server_injector.py     # Cung cấp API nội bộ cho Android
│   ├── root_injector.py            # Inject qua quyền Root (su)
│   ├── shizuku_injector.py         # Inject qua Shizuku / ADB shell
│   ├── broadcast_injector.py       # Inject qua Android Broadcast Intent
│   └── file_exporter.py            # Xuất file GPX chạy thật (Offline mode)
├── android_provider/
│   ├── MockLocationInjector.java   # Mã nguồn Java cho app_process
│   └── build_dex.sh                # Script biên dịch ra DEX
├── sample_routes/
│   ├── 5km_city_park.gpx           # Tuyến mẫu 5km Hồ Hoàn Kiếm (3 vòng)
│   └── 10km_lake_loop.gpx          # Tuyến mẫu 10km Hồ Tây
└── web/
    ├── server.py                   # Flask REST API & SSE Server
    └── static/
        ├── index.html              # Giao diện Web Glassmorphism
        ├── style.css               # Thiết kế Dark Mode hiện đại
        └── app.js                  # Xử lý bản đồ và realtime streaming
```

---

## 🚀 Hướng Dẫn Cài Đặt Trên Termux (Android)

### Bước 1: Chuẩn bị Termux
Nếu chưa có Termux, bạn tải bản mới nhất từ **F-Droid** (không nên tải từ Google Play do bản Play Store đã ngừng cập nhật).

Mở Termux và chạy lệnh cấp quyền bộ nhớ:
```bash
termux-setup-storage
```

### Bước 2: Tải dự án và chạy cài đặt tự động
Di chuyển vào thư mục dự án và chạy:
```bash
cd termux-gps-spoof
bash install.sh
```
*Script sẽ tự động cập nhật gói, cài đặt Python, Clang và các thư viện cần thiết.*

---

## 🏃 Hướng Dẫn Sử Dụng

### 1. Chạy Web Dashboard (Khuyên dùng - Trực quan nhất)
Chạy lệnh:
```bash
python main.py
```
Sau đó, mở trình duyệt **Chrome** trên điện thoại và truy cập địa chỉ:
```
http://localhost:8080
```
Tại đây bạn có thể:
- Nhấn **START RUN** để bắt đầu mô phỏng.
- Nhìn thấy vị trí người chạy di chuyển theo cung đường thật.
- Điều chỉnh Pace nhanh hoặc kéo thanh trượt để đổi độ lệch GPS.
- Nạp file GPX bất kỳ của bạn từ bộ nhớ điện thoại.

### 2. Chạy Giao diện Dòng lệnh (CLI Terminal Mode)
Nếu không muốn mở trình duyệt, bạn có thể chạy chế độ CLI trực tiếp:
```bash
python main.py --cli
```
* Bấm `+` để tăng tốc độ (giảm pace 10 giây/km).
* Bấm `-` để giảm tốc độ (tăng pace 10 giây/km).
* Gõ `pace 05:15` để đặt pace mục tiêu là 5 phút 15 giây/km.
* Bấm `p` để Pause, `r` để Resume, `q` để thoát.

### 3. Xuất file GPX chạy thật (Offline Mode - Tiện lợi nhất)
Bạn không cần treo máy chạy theo thời gian thực! Bạn có thể tạo ngay 1 file GPX có sẵn timestamps, độ trễ và nhịp bước chân để tải lên web Strava/Garmin:
```bash
python main.py --export my_activity.gpx --pace 05:15 --laps 1
```
* Sau khi lệnh chạy xong, file `my_activity.gpx` sẽ được tạo ra với đầy đủ dữ liệu thực tế.

---

## 🛡️ Hướng Dẫn Thiết Lập Mock Location Trên Android (Tránh Phát Hiện)

Khi sử dụng chế độ live spoofing (mở app chạy bộ để app tự đếm km):

### Cách 1: Thiết bị đã Root (Magisk / KernelSU / APatch) - 100% Hiệu Quả
1. Cài đặt **LSPosed**.
2. Cài đặt module **Hide Mock Location** (hoặc *Mock Mock Locations* / *Smali Patcher*).
3. Trong module, chọn app chạy bộ của bạn (Strava, Nike, Garmin,...). Module này sẽ xóa cờ `isFromMockProvider()`, khiến ứng dụng nhận diện vị trí giả lập thành **tín hiệu vệ tinh GPS phần cứng thật**.
4. Chạy tool với cờ root:
   ```bash
   python main.py --injector root
   ```

### Cách 2: Thiết bị không Root - Dùng qua App Mock Location Companion
1. Bật **Developer Options (Tùy chọn nhà phát triển)** trên Android:
   * Vào `Cài đặt` -> `Thông tin điện thoại` -> Chạm 7 lần vào `Số bản dựng (Build number)`.
2. Vào `Tùy chọn nhà phát triển` -> tìm mục **Chọn ứng dụng vị trí giả (Select mock location app)** -> chọn app mock location yêu thích của bạn (ví dụ: *GPS JoyStick*, *Fake GPS Routes*, hoặc *Lockito*).
3. Thiết lập app mock location nhận luồng tọa độ từ tool qua endpoint:
   `http://localhost:8080/location`

---

## ⚙️ Các Tham Số Tinh Chỉnh

| Tham số | Ý nghĩa | Giá trị khuyên dùng |
|---|---|---|
| `target_pace` | Pace mục tiêu (phút:giây trên 1 km) | `05:30` - `06:00` |
| `pace_variance_percent` | Tỷ lệ biến thiên pace tự nhiên của con người | `5.0%` - `8.0%` |
| `gps_jitter_radius_meters` | Bán kính nhiễu Gaussian tọa độ GPS | `1.5m` - `3.0m` |
| `time_jitter_seconds` | Độ lệch thời gian giữa các nhịp gửi | `0.05s` - `0.10s` |
| `elevation_jitter_meters` | Sai số cao độ vệ tinh | `0.2m` - `0.5m` |
| `auto_loop` | Tự động lặp lại vòng lặp khi chạy hết tuyến GPX | `true` |
