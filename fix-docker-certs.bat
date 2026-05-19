@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo === Step 1: Creating directory structure ===
set DOCKER_CERTS=%USERPROFILE%\.docker\certs.d

if not exist "%DOCKER_CERTS%\registry-1.docker.io" mkdir "%DOCKER_CERTS%\registry-1.docker.io"
if not exist "%DOCKER_CERTS%\docker.m.daocloud.io" mkdir "%DOCKER_CERTS%\docker.m.daocloud.io"
if not exist "%DOCKER_CERTS%\hub-mirror.c.163.com" mkdir "%DOCKER_CERTS%\hub-mirror.c.163.com"

echo Directories created at: %DOCKER_CERTS%
echo.

echo === Step 2: Running PowerShell certificate extractor ===
powershell -ExecutionPolicy Bypass -File "%~dp0fix-docker-certs.ps1"

echo.
echo === Done ===
echo Please restart Docker Desktop and test again.
echo.
pause
