@echo off
title HavaMana - stop demo
rem Stops the forecasting API (port 5005) and the website (port 5173), then
rem closes the two command windows that "Start Demo.bat" opened. It finds them by the exact
rem commands they were started with, so no other window is closed.
powershell -NoProfile -Command "foreach ($p in 5005, 5173) { Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue } }"
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'cmd.exe' -and $_.CommandLine -match '/k .*(-m backend\.api\.app|npx vite --port 5173 --strictPort).$' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
echo HavaMana demo stopped.
timeout /t 3 >nul
