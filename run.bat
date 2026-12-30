@echo off
title XNK Document Checker Mini App
cd /d D:\Ai\xnk-checker-app

echo ===================================================
echo     KHOI DONG TRO LY KIEM TRA CHUNG TU XNK
echo ===================================================
echo.

echo [1/3] Kiem tra va giai phong cong 8000 neu bi chiem dung...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8000 ^| findstr LISTENING') do (
    echo Phat hien tien trinh cu PID %%a dang chiem cong 8000, dang giai phong...
    taskkill /F /PID %%a >nul 2>&1
)

echo [2/3] Tu dong mo trinh duyet...
start http://localhost:8000

echo [3/3] Dang khoi chay may chu backend...
echo Nhan Ctrl + C de dung ung dung.
echo ===================================================
echo.

python main.py
pause
