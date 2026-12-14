#!/data/data/com.termux/files/usr/bin/bash
# MIRSAD server launcher for Termux (Android) / Linux.
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
    echo "Creating virtual environment..."
    python -m venv .venv
    .venv/bin/pip install -r requirements.txt
fi
export MIRSAD_DB="${MIRSAD_DB:-$HOME/mirsad.db}"
export MIRSAD_TRANSPORT="${MIRSAD_TRANSPORT:-streamable-http}"
exec .venv/bin/python -m mirsad.mcp_server
