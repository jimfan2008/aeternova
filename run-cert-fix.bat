@echo off
chcp 65001 >nul
cd /d "E:\code\aeternova"

echo ========================================
echo  Docker Certificate Fix - Auto
echo ========================================
echo.
echo Starting certificate extraction...
echo Logging to: E:\code\aeternova\docker-cert-fix-log.txt
echo.

powershell -ExecutionPolicy Bypass -NoProfile -File "E:\code\aeternova\extract-certs.ps1"

echo.
echo ========================================
echo  Done!
echo ========================================
echo.
echo Log file: E:\code\aeternova\docker-cert-fix-log.txt
echo.
echo Next steps:
echo 1. Restart Docker Desktop
echo 2. Run: docker pull hello-world
echo 3. Check log file for details
echo.
pause
