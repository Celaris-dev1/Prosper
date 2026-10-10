@echo off
rem Double-click to install Prosper: finds or installs Python, then adds a Prosper icon to your Desktop and Start menu and starts it.
powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0scripts\windows\install.ps1"
