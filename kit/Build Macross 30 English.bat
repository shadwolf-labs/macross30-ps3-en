@echo off
title Macross 30 English v1.1
if "%~1"=="" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0files\build.ps1"
) else (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0files\build.ps1" -Iso "%~1"
)
echo.
pause
