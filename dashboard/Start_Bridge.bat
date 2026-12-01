@echo off
rem Starts the serial bridge for the receiver (use when the dashboard's port list is empty).
rem Optional: Start_Bridge.bat COM4
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0serial_bridge.ps1" %1
