@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul
title Smart Door - Trinh chay Flask
cd /d "%~dp0"
set "LOG_DIR=%~dp0log\app_runs"
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%" >nul 2>&1
set "PYTHON="
where py >nul 2>&1
if not errorlevel 1 (
    py -3 -c "import sys; assert sys.version_info >= (3,10)" >nul 2>&1
    if not errorlevel 1 set "PYTHON=py -3"
)
if not defined PYTHON (
    where python >nul 2>&1
    if not errorlevel 1 (
        python -c "import sys; assert sys.version_info >= (3,10)" >nul 2>&1
        if not errorlevel 1 set "PYTHON=python"
    )
)
if not defined PYTHON (
    cls
    color 0C
    echo [LOI] Khong tim thay Python 3.10 tro len.
    echo Hay cai Python va chon "Add python.exe to PATH".
    pause
    exit /b 1
)

:menu
cls
color 0B
echo ================================================================
echo       SMART DOOR IoT ^| TRINH CHAY FLASK
echo ================================================================
echo Python: !PYTHON!
echo Thu muc: %~dp0
echo.
echo [1] Chay app.py va xem log truc tiep
echo [2] Mo log cua lan chay gan nhat
echo [3] Mo thu muc log
echo [4] Kiem tra Python
echo [5] Mo cai dat Mobile Hotspot cua Windows
echo [0] Thoat
echo.
set "CHOICE="
set /p "CHOICE=Nhap lua chon: "
if errorlevel 1 exit /b 0
if "!CHOICE!"=="1" goto run_app
if "!CHOICE!"=="2" goto view_log
if "!CHOICE!"=="3" start "Thu muc log" explorer "%LOG_DIR%" & goto menu
if "!CHOICE!"=="4" goto check_python
if "!CHOICE!"=="5" start "" "ms-settings:network-mobilehotspot" & goto menu
if "!CHOICE!"=="0" exit /b 0
goto menu

:run_app
set "STAMP=%date:~-4%%date:~3,2%%date:~0,2%_%time:~0,2%%time:~3,2%%time:~6,2%"
set "STAMP=!STAMP: =0!"
set "LOG_FILE=%LOG_DIR%\app_!STAMP!.log"
set "LATEST_LOG=%LOG_DIR%\latest.log"
cls
color 0A
echo ================================================================
echo       APP DANG CHAY - LOG TRUC TIEP
echo ================================================================
echo Dang kiem tra thu vien Python...
echo Neu thieu, BAT se tu dong cai dat mot lan.
%PYTHON% -c "import flask, werkzeug, cv2, numpy, joblib, sklearn, firebase_admin; assert hasattr(cv2, 'FaceDetectorYN')" >nul 2>&1
if errorlevel 1 (
    echo Dang cai cac thu vien can thiet, vui long cho...
    %PYTHON% -m pip install --disable-pip-version-check flask werkzeug opencv-contrib-python numpy joblib scikit-learn firebase-admin
    if errorlevel 1 (
        color 0C
        echo [LOI] Khong cai duoc thu vien Python.
        echo Hay kiem tra Internet hoac chay lenh:
        echo %PYTHON% -m pip install flask werkzeug opencv-contrib-python numpy joblib scikit-learn firebase-admin
        pause
        goto menu
    )
    echo Da cai xong thu vien.
)
echo.
echo Link cuc bo: http://localhost:5000/login
echo IP laptop tren Wi-Fi chinh de nhap vao trang cau hinh ESP32:
powershell -NoProfile -Command "Get-NetIPAddress -InterfaceAlias 'Wi-Fi' -AddressFamily IPv4 -ErrorAction SilentlyContinue ^| Where-Object { $_.AddressState -eq 'Preferred' } ^| ForEach-Object { $_.IPAddress }"
echo Neu dung Mobile Hotspot thi dung IP cua adapter hotspot, thuong la 192.168.137.1.
echo Log: !LOG_FILE!
echo Nhan Ctrl+C de dung app.
echo ----------------------------------------------------------------
%PYTHON% -u app.py 2^>^&1 ^| powershell -NoProfile -ExecutionPolicy Bypass -Command "$input | Tee-Object -FilePath '!LOG_FILE!' -Append"
set "APP_EXIT=!errorlevel!"
copy /y "!LOG_FILE!" "!LATEST_LOG!" >nul 2>&1
echo.
if not "!APP_EXIT!"=="0" (
    color 0C
    echo [LOI] app.py da dung voi ma loi !APP_EXIT!.
    echo Xem loi trong: !LOG_FILE!
) else echo [THONG BAO] App da dung.
pause
goto menu

:view_log
cls
if not exist "%LOG_DIR%\latest.log" (echo Chua co log. Hay chay app truoc.) else type "%LOG_DIR%\latest.log"
echo.
pause
goto menu

:check_python
cls
echo ===== KIEM TRA MOI TRUONG PYTHON =====
%PYTHON% --version
%PYTHON% -c "import sys; print('Executable:', sys.executable); print('Version:', sys.version)"
pause
goto menu
