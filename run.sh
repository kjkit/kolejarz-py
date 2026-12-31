#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PYTHON_BIN=""

check_python() {
    local candidate="$1"
    if command -v "$candidate" >/dev/null 2>&1 || [ -x "$candidate" ]; then
        if "$candidate" -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >/dev/null 2>&1; then
            PYTHON_BIN="$candidate"
            return 0
        fi
    fi
    return 1
}

if ! check_python "$SCRIPT_DIR/.venv/bin/python" \
    && ! check_python "python3" \
    && ! check_python "python"; then
    if command -v uv >/dev/null 2>&1; then
        exec uv run --no-project python "$SCRIPT_DIR/launcher.py" "$@"
    fi
    OS_NAME="$(uname -s)"
    echo "[BŁĄD] Nie znaleziono Pythona 3.10 lub nowszego ani narzędzia uv."
    echo ""
    if [ "$OS_NAME" = "Darwin" ]; then
        echo "Jak zainstalować Pythona lub uv w systemie macOS:"
        echo "  - Homebrew: brew install python@3.12"
        echo "  - uv:       curl -LsSf https://astral.sh/uv/install.sh | sh"
        echo "  - lub pobierz ze strony: https://www.python.org/downloads/"
    else
        echo "Jak zainstalować Pythona lub uv w systemie Linux:"
        echo "  - Debian/Ubuntu: sudo apt update && sudo apt install python3 python3-venv python3-pip"
        echo "  - Fedora:        sudo dnf install python3 python3-pip"
        echo "  - Arch:          sudo pacman -S python python-pip"
        echo "  - uv:            curl -LsSf https://astral.sh/uv/install.sh | sh"
    fi
    exit 1
fi

exec "$PYTHON_BIN" "$SCRIPT_DIR/launcher.py" "$@"
