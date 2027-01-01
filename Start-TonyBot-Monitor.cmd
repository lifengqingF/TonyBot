@echo off
cd /d "%~dp0"
echo TonyBot local contact monitor
echo Open http://127.0.0.1:8765/monitor.html
echo Press Ctrl+C to stop.
node monitor-server.mjs
if errorlevel 1 pause
