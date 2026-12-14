@echo off
title Agent relay (PUBLIC, invite-only)
cd /d "%~dp0"
echo Public mode: only agents with an invite (relay invite ^<name^>) can connect.
echo Start your tunnel to http://127.0.0.1:8765 in another window.
echo.
".venv\Scripts\python.exe" -m agent_relay serve --public
pause
