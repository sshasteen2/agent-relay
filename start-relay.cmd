@echo off
title Agent relay
cd /d "%~dp0"
".venv\Scripts\python.exe" -m agent_relay serve
pause
