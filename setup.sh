#!/usr/bin/env bash
# SANA-WM Local Environment Setup
# Run this on your WSL Ubuntu machine to set up the local orchestration environment.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="${SCRIPT_DIR}/.venv"

echo "=== SANA-WM Orchestration Framework Setup ==="

# Check Python version
PYTHON_BIN=""
for py in python3.11 python3.10 python3; do
    if command -v "$py" &>/dev/null; then
        PYTHON_BIN="$py"
        break
    fi
done

if [ -z "$PYTHON_BIN" ]; then
    echo "ERROR: Python 3.10+ is required but not found."
    exit 1
fi

PY_VERSION=$("$PYTHON_BIN" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "Using Python $PY_VERSION ($PYTHON_BIN)"

# Create virtual environment
if [ ! -d "$VENV_DIR" ]; then
    echo "Creating virtual environment at $VENV_DIR ..."
    "$PYTHON_BIN" -m venv "$VENV_DIR"
fi

# Activate and install
source "${VENV_DIR}/bin/activate"
pip install --upgrade pip setuptools wheel
pip install -r "${SCRIPT_DIR}/requirements.txt"

# Create output directory
mkdir -p "${SCRIPT_DIR}/outputs"

# Create .env template if it doesn't exist
if [ ! -f "${SCRIPT_DIR}/.env" ]; then
    cat > "${SCRIPT_DIR}/.env" <<'EOF'
# SANA-WM Configuration
# RunPod SSH connection
RUNPOD_HOST=
RUNPOD_PORT=22
RUNPOD_USER=root
RUNPOD_SSH_KEY=~/.ssh/id_ed25519

# HuggingFace (for gated models)
HF_TOKEN=

# Optional: RunPod API
# RUNPOD_API_KEY=
EOF
    echo "Created .env template — fill in your RunPod connection details."
fi

echo ""
echo "=== Setup complete ==="
echo "Activate with:  source .venv/bin/activate"
echo "Run with:       python main.py --help"
