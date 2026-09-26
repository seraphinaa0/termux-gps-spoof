# ⚡ Hướng Dẫn Thao Tác Nhanh Bằng Phím Tắt Trên Termux (Không Cần Gõ Nhiều)

Tài liệu này hướng dẫn các cách thao tác nhanh nhất trên điện thoại để bạn **không bao giờ phải gõ những dòng lệnh dài dòng hay chuyển thư mục phức tạp**.

---

## 🚀 Bước 1: Kích Hoạt Phím Tắt (Chỉ làm 1 lần duy nhất)

Mở Termux và chạy lệnh sau:
```bash
cd termux-gps-spoof
bash setup_shortcuts.sh
```

---

## 🎯 4 Cách Thao Tác Siêu Nhanh

---

### CÁCH 1: Gõ đúng 3 chữ `run` để mở Menu Bấm Số (Dễ Nhất)
Từ bất kỳ thư mục nào trong Termux, bạn chỉ cần gõ:
```bash
run
```
Màn hình sẽ hiển thị menu số trực quan:

```text
====================================================
   🏃 TERMUX GPS RUN SPOOF - MENU ĐIỀU KHIỂN NHANH
====================================================
 Chọn thao tác nhanh bằng cách bấm số [1-7]:

  [1] 🌐 Chạy Web Dashboard (Tự động mở Chrome điện thoại)
  [2] 💻 Chạy CLI Dashboard (Điều khiển trực tiếp trên Termux)
  [3] ⚡ Chạy nhanh 5km (Hồ Hoàn Kiếm, Pace 05:30)
  [4] ⚡ Chạy nhanh 10km (Hồ Tây, Pace 05:15)
  [5] 📥 Xuất file GPX chạy thật (Để upload thẳng Strava Web)
  [6] 🛡️ Chạy chế độ Root / Su (Bypass app chống gian lận)
  [7] ⚙️  Cài đặt lại / Cập nhật thư viện (Install/Update)
  [0] ❌ Thoát
----------------------------------------------------
 👉 Nhập lựa chọn của bạn (mặc định 1): _
```
👉 Bạn chỉ việc bấm số **`1`** (hoặc chỉ cần ấn **Enter**) là hệ thống sẽ khởi chạy và **tự động mở luôn trình duyệt Chrome** trên điện thoại vào trang bản đồ điều khiển!

---

### CÁCH 2: Dùng Lệnh Tắt 1 Dòng (Aliases)

Bạn có thể gõ các lệnh ngắn sau ở bất kỳ đâu trong Termux:

| Lệnh gõ tắt | Hành động thực hiện |
|---|---|
| `run` | Mở menu số lựa chọn như ở Cách 1 |
| `run-web` | Bật ngay Web Dashboard và tự động mở Chrome |
| `run-cli` | Mở ngay bảng đồng hồ tốc độ/pace trong màn hình Termux |
| `run-5k` | Bắt đầu chạy ngay tuyến 5km Hồ Hoàn Kiếm (Pace 05:30) |
| `run-10k` | Bắt đầu chạy ngay tuyến 10km Hồ Tây (Pace 05:15) |
| `run-root` | Khởi động bằng quyền Root (`su`) |
| `run-stop` | **Dừng khẩn cấp:** Tắt sạch toàn bộ tiến trình giả lập GPS |

---

### CÁCH 3: Chạm Vào Nút Ảo Trên Bàn Phím Termux (Extra Keys)

Sau khi chạy `setup_shortcuts.sh`, ngay phía trên bàn phím ảo của Termux sẽ xuất hiện một hàng phím chức năng tiện dụng:

```text
[RUN-MENU]   [WEB]   [CLI]   [STOP]   [CTRL]   [ESC]
```

* Chạm ngón tay vào **`[RUN-MENU]`**: Tự động mở menu số.
* Chạm ngón tay vào **`[WEB]`**: Tự động chạy web server và bật Chrome.
* Chạm ngón tay vào **`[STOP]`**: Tắt toàn bộ chạy ngầm.

*(Không cần gõ bất cứ phím chữ cái nào trên bàn phím!)*

---

### CÁCH 4: Tạo Icon 1 Chạm Trên Màn Hình Chính Điện Thoại (Widget)
*Không cần mở Termux, chỉ cần chạm icon ngoài màn hình chính Android như mở 1 game/ứng dụng bình thường!*

1. Cài app **Termux:Widget** từ F-Droid (hoặc cùng nguồn với bản Termux bạn đang dùng).
2. Ra ngoài **Màn hình chính điện thoại** -> Nhấn giữ vào khoảng trống -> Chọn mục **Tiện ích (Widgets)**.
3. Kéo xuống tìm **Termux:Widget** -> chọn kéo widget ra màn hình.
4. Một danh sách phím tắt sẽ hiện ra, bạn chỉ cần chọn:
   * `Run_Web_Dashboard.sh`: Chạm 1 cái là server tự chạy và Chrome tự mở!
   * `Run_5km_HoanKiem.sh`: Chạm 1 cái là tự chạy 5km!
   * `Stop_GPS_Run.sh`: Chạm 1 cái là dừng ngay lập tức!

---

## 💡 Phím Tắt Khi Đang Trong Màn Hình CLI (Terminal)

Nếu bạn đang xem màn hình số liệu trực tiếp trong Termux (`run-cli` hoặc chọn số 2):
* Bấm **`+`** rồi Enter: Tăng tốc chạy nhanh hơn (giảm pace 10 giây/km).
* Bấm **`-`** rồi Enter: Chạy chậm lại (tăng pace 10 giây/km).
* Bấm **`p`** rồi Enter: Tạm dừng chạy (Pause).
* Bấm **`r`** rồi Enter: Tiếp tục chạy (Resume).
* Bấm **`q`** rồi Enter: Thoát ra ngoài.
