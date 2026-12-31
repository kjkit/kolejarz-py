#!/usr/bin/env python3
"""Wieloplatformowy launcher dla Kolejarz Python (Windows / Linux / macOS).

Sprawdza wersję Pythona, opcjonalnie tworzy i używa lokalnego środowiska `.venv`,
weryfikuje pakiety z `requirements.txt`, doinstalowuje brakujące zależności
i uruchamia `main.py`.
"""

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from typing import List, Optional, Tuple

MIN_PYTHON: Tuple[int, int] = (3, 10)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VENV_DIR = os.path.join(BASE_DIR, ".venv")
REQUIREMENTS_FILE = os.path.join(BASE_DIR, "requirements.txt")
MAIN_SCRIPT = os.path.join(BASE_DIR, "main.py")


def _print_python_install_help() -> None:
    system = platform.system()
    print(f"[BŁĄD] Wymagany jest Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} lub nowszy.")
    print(f"       Wykryto: Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    print("\nJak zainstalować Pythona:")
    if system == "Windows":
        print("  - Pobierz z https://www.python.org/downloads/ (zaznacz 'Add python.exe to PATH')")
        print("  - lub w terminalu: winget install Python.Python.3.12")
    elif system == "Darwin":
        print("  - Homebrew: brew install python@3.12")
        print("  - lub pobierz z https://www.python.org/downloads/")
    else:
        print("  - Debian/Ubuntu: sudo apt update && sudo apt install python3 python3-venv python3-pip")
        print("  - Fedora:        sudo dnf install python3 python3-pip")
        print("  - Arch:          sudo pacman -S python python-pip")


def _get_venv_python() -> str:
    if platform.system() == "Windows":
        return os.path.join(VENV_DIR, "Scripts", "python.exe")
    return os.path.join(VENV_DIR, "bin", "python")


def _parse_requirements(path: str) -> List[Tuple[str, str, str]]:
    """Zwraca listę krotek (nazwa_pakietu, operator, wymagana_wersja)."""
    reqs: List[Tuple[str, str, str]] = []
    if not os.path.exists(path):
        return reqs
    pattern = re.compile(r"^\s*([A-Za-z0-9_.\-]+)\s*(?:(>=|<=|==|!=|>|<)\s*([A-Za-z0-9_.\-]+))?")
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.split("#", 1)[0].strip()
            if not line or line.startswith("-"):
                continue
            match = pattern.match(line)
            if match:
                name = match.group(1)
                op = match.group(2) or ""
                ver = match.group(3) or ""
                reqs.append((name, op, ver))
    return reqs


def _probe_environment(python_exe: str, reqs: List[Tuple[str, str, str]]) -> Optional[dict]:
    """Sprawdza wersję Pythona oraz zainstalowane pakiety w docelowym interpreterze."""
    probe_code = r"""
import importlib.metadata as md
import json
import re
import sys

def parse_ver(v):
    nums = [int(x) for x in re.findall(r"\d+", v)]
    return tuple(nums) if nums else (0,)

def cmp_ver(inst, op, req):
    a, b = parse_ver(inst), parse_ver(req)
    n = max(len(a), len(b))
    a += (0,) * (n - len(a))
    b += (0,) * (n - len(b))
    if op == ">=": return a >= b
    if op == "<=": return a <= b
    if op == "==": return a == b
    if op == "!=": return a != b
    if op == ">":  return a > b
    if op == "<":  return a < b
    return True

reqs = json.loads(sys.argv[1])
installed = {}
missing = []
for name, op, req_ver in reqs:
    try:
        inst_ver = md.version(name)
        installed[name] = inst_ver
        if op and req_ver and not cmp_ver(inst_ver, op, req_ver):
            missing.append(f"{name}{op}{req_ver} (zainstalowano {inst_ver})")
    except md.PackageNotFoundError:
        missing.append(f"{name}{op}{req_ver}" if op and req_ver else name)

print(json.dumps({
    "python": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
    "installed": installed,
    "missing": missing,
}))
"""
    try:
        proc = subprocess.run(
            [python_exe, "-c", probe_code, json.dumps(reqs)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            return None
        return json.loads(proc.stdout.strip())
    except (OSError, ValueError, json.JSONDecodeError):
        return None


def _ensure_pip(python_exe: str) -> bool:
    check = subprocess.run(
        [python_exe, "-m", "pip", "--version"],
        capture_output=True,
        text=True,
    )
    if check.returncode == 0:
        return True
    print("Brak modułu pip — próba instalacji przez ensurepip...")
    ens = subprocess.run([python_exe, "-m", "ensurepip", "--upgrade"])
    return ens.returncode == 0


def _install_requirements(
    python_exe: str,
    upgrade: bool = False,
    uv_bin: Optional[str] = None,
) -> bool:
    if not os.path.exists(REQUIREMENTS_FILE):
        print(f"[BŁĄD] Nie znaleziono pliku wymagań: {REQUIREMENTS_FILE}")
        return False

    if uv_bin:
        cmd = [uv_bin, "pip", "install", "--python", python_exe]
        if upgrade:
            cmd.append("--upgrade")
        cmd.extend(["-r", REQUIREMENTS_FILE])
        print("Instalowanie brakujących pakietów przez uv (requirements.txt)...")
        proc = subprocess.run(cmd, cwd=BASE_DIR)
        if proc.returncode == 0:
            return True
        print("[INFO] Instalacja przez uv nie powiodła się — przełączanie na pip...")

    if not _ensure_pip(python_exe):
        print("[BŁĄD] Nie udało się uruchomić ani zainstalować modułu pip.")
        return False

    cmd = [python_exe, "-m", "pip", "install"]
    if upgrade:
        cmd.append("--upgrade")
    cmd.extend(["-r", REQUIREMENTS_FILE])

    print("Instalowanie brakujących pakietów przez pip (requirements.txt)...")
    proc = subprocess.run(cmd, cwd=BASE_DIR)
    return proc.returncode == 0


def _resolve_target_python(
    no_venv: bool,
    reqs: List[Tuple[str, str, str]],
    uv_bin: Optional[str] = None,
) -> Optional[str]:
    if no_venv:
        return sys.executable

    venv_python = _get_venv_python()
    if os.path.exists(venv_python):
        return venv_python

    if uv_bin:
        print(f"Tworzenie wirtualnego środowiska przez uv: {VENV_DIR}")
        uv_proc = subprocess.run([uv_bin, "venv", "--python", ">=3.10", VENV_DIR], cwd=BASE_DIR)
        if uv_proc.returncode == 0 and os.path.exists(venv_python):
            return venv_python
        print("[INFO] Nie udało się utworzyć .venv przez uv — przełączanie na python -m venv...")

    print(f"Tworzenie wirtualnego środowiska: {VENV_DIR}")
    proc = subprocess.run([sys.executable, "-m", "venv", VENV_DIR], cwd=BASE_DIR)
    if proc.returncode == 0 and os.path.exists(venv_python):
        return venv_python

    # Fallback: jeśli bieżący interpreter ma już wszystkie pakiety, użyj go
    current_probe = _probe_environment(sys.executable, reqs)
    if current_probe and not current_probe["missing"]:
        print("[INFO] Nie udało się utworzyć .venv, ale bieżący Python ma już wszystkie wymagane pakiety.")
        return sys.executable

    print("[BŁĄD] Nie udało się utworzyć lokalnego środowiska wirtualnego (.venv).")
    if platform.system() == "Linux":
        print("       Zainstaluj pakiet venv, np.: sudo apt install python3-venv")
    print("       Możesz też uruchomić z flagą --no-venv, aby użyć systemowego Pythona.")
    return None


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--no-install", action="store_true")
    parser.add_argument("--no-venv", action="store_true")
    parser.add_argument("--no-uv", action="store_true")
    parser.add_argument("--reinstall", action="store_true")
    parser.add_argument("--launcher-help", action="store_true")
    args, forwarded_args = parser.parse_known_args()

    if args.launcher_help:
        print("Użycie: python launcher.py [opcje launchera] [opcje aplikacji]")
        print("\nOpcje launchera:")
        print("  --check-only     Sprawdź środowisko (i ewentualnie doinstaluj pakiety), nie uruchamiaj gry")
        print("  --no-install     Nie instaluj brakujących pakietów (zakończ błędem, jeśli czegoś brakuje)")
        print("  --no-venv        Użyj bieżącego Pythona zamiast lokalnego .venv")
        print("  --no-uv          Wymuś użycie standardowego venv + pip zamiast uv")
        print("  --reinstall      Wymuś ponowną instalację/aktualizację pakietów z requirements.txt")
        print("  --launcher-help  Wyświetl tę pomoc")
        print("\nPozostałe argumenty (np. --debug) są przekazywane bezpośrednio do main.py.")
        return 0

    if sys.version_info < MIN_PYTHON:
        _print_python_install_help()
        return 1

    uv_bin = None if args.no_uv else shutil.which("uv")
    backend = "uv" if uv_bin else "pip"

    reqs = _parse_requirements(REQUIREMENTS_FILE)
    target_python = _resolve_target_python(args.no_venv, reqs, uv_bin=uv_bin)
    if not target_python:
        return 1

    probe = _probe_environment(target_python, reqs)
    if probe is None:
        print(f"[BŁĄD] Nie udało się sprawdzić środowiska dla: {target_python}")
        return 1

    needs_install = bool(probe["missing"]) or args.reinstall
    if needs_install:
        if probe["missing"]:
            print("Brakujące lub nieaktualne pakiety: " + ", ".join(probe["missing"]))
        if args.no_install:
            print("[BŁĄD] Instalacja pominięta (--no-install).")
            return 1
        if not _install_requirements(target_python, upgrade=args.reinstall, uv_bin=uv_bin):
            print("[BŁĄD] Instalacja pakietów zakończyła się niepowodzeniem.")
            return 1
        probe = _probe_environment(target_python, reqs)
        if probe is None or probe["missing"]:
            missing_str = ", ".join(probe["missing"]) if probe else "nieznany błąd weryfikacji"
            print(f"[BŁĄD] Po instalacji nadal brakuje pakietów: {missing_str}")
            return 1

    pkgs_summary = ", ".join(f"{name} {ver}" for name, ver in probe["installed"].items())
    if pkgs_summary:
        print(f"[OK] Środowisko gotowe [{backend}] (Python {probe['python']}, {pkgs_summary})")
    else:
        print(f"[OK] Środowisko gotowe [{backend}] (Python {probe['python']})")

    if args.check_only:
        return 0

    if not os.path.exists(MAIN_SCRIPT):
        print(f"[BŁĄD] Nie znaleziono pliku aplikacji: {MAIN_SCRIPT}")
        return 1

    proc = subprocess.run([target_python, MAIN_SCRIPT, *forwarded_args], cwd=BASE_DIR)
    if proc.returncode != 0 and platform.system() == "Linux":
        print("\n[WSKAZÓWKA] Jeśli aplikacja Qt6 nie uruchomiła się w systemie Linux, sprawdź biblioteki systemowe:")
        print("  Debian/Ubuntu: sudo apt install libxcb-cursor0 libegl1 libgl1 libxkbcommon-x11-0")
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
