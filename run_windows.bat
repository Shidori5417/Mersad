@echo off
setlocal
REM MIRSAD server launcher for Windows — double-click or run from cmd.
cd /d "%~dp0" || exit /b 1
if not exist .venv (
    echo Creating virtual environment... >&2
    py -m venv .venv >&2 || exit /b 1
    .venv\Scripts\pip install -r requirements.txt >&2 || exit /b 1
)
if not defined MIRSAD_DB set "MIRSAD_DB=%USERPROFILE%\mirsad.db"
if not defined MIRSAD_TRANSPORT set "MIRSAD_TRANSPORT=streamable-http"
.venv\Scripts\python -m mirsad.mcp_server
if /i not "%MIRSAD_TRANSPORT%"=="stdio" pause
