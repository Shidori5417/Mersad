@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>&1
    if errorlevel 1 (
        python -m venv .venv || exit /b 1
    ) else (
        py -3 -m venv .venv || exit /b 1
    )
)
".venv\Scripts\python.exe" -c "import mcp" 2>nul || (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || exit /b 1
)
if not defined MIRSAD_TRANSPORT set "MIRSAD_TRANSPORT=streamable-http"
".venv\Scripts\python.exe" -m mirsad.mcp_server
