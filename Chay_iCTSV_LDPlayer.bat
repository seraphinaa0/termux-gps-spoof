@echo off
chcp 65001 >nul
title HUST iCTSV Auto-Runner - LDPlayer 9

echo ======================================================================
echo    TRINH TU DONG CHAY BO VA BOM BUOC CHAN iCTSV (LDPLAYER 9)
echo    Danh rieng cho sinh vien Dai hoc Bach Khoa Ha Noi (HUST)
echo ======================================================================
echo.
echo  Tuyen duong mac dinh: Cung duong Ha Noi (Hanoi_Running.gpx - 11.3 km)
echo.
echo  [1] Chay 3.1 km cung duong Ha Noi (Chuan chi tieu ngay - Pace 06:30)
echo  [2] Chay 5.0 km cung duong Ha Noi
echo  [3] Chay du 10.000 buoc chan (~7.5 km)
echo  [4] Chay TOAN BO lo trinh Ha Noi (11.3 km)
echo.
echo  --- TUY CHON KHAC ---
echo  [5] Chuyen sang chay vong San van dong Bach Khoa (hust_stadium_loop.gpx)
echo  [6] Tu nhap so km va file GPX tuy y
echo.
echo  PHIM TAT DIEU KHIEN KHI DANG CHAY (BAM LA AN NGAY):
echo     [+] Tang toc  /  [-] Giam toc  /  [Space] Tam dung  /  [Q] Dung va Luu
echo.
set /p opt="Chon che do [1-6] (Nhan Enter de chon [1]): "

if "%opt%"=="2" (
    python run_hust_ictsv.py --km 5.0 --pace 06:30
) else if "%opt%"=="3" (
    python run_hust_ictsv.py --steps 10000 --pace 06:30
) else if "%opt%"=="4" (
    python run_hust_ictsv.py --full --pace 06:30
) else if "%opt%"=="5" (
    python run_hust_ictsv.py --stadium --km 3.1 --pace 06:30
) else if "%opt%"=="6" (
    set /p custom_gpx="Nhap file GPX (nhan Enter de dung Hanoi_Running.gpx): "
    set /p custom_km="Nhap so km muon chay (vi du 3.5): "
    if "%custom_gpx%"=="" (
        python run_hust_ictsv.py --km %custom_km% --pace 06:30
    ) else (
        python run_hust_ictsv.py --gpx "%custom_gpx%" --km %custom_km% --pace 06:30
    )
) else (
    python run_hust_ictsv.py --km 3.1 --pace 06:30
)

echo.
echo ======================================================================
echo    Hoan tat bai chay!
echo ======================================================================
pause
