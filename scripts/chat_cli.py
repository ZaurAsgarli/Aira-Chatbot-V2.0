"""
Interactive Aira 2.0 chat client.

- Uses synchronous httpx (reliable with input() on Windows).
- If no server on localhost:8000, starts uvicorn as a child process and waits for /health.
"""
from __future__ import annotations

import atexit
import os
import subprocess
import sys
import time
from pathlib import Path

import httpx

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BASE_URL = os.environ.get("AIRA_CLI_URL", "http://127.0.0.1:8000").rstrip("/")
CHAT_TIMEOUT = float(os.environ.get("AIRA_CLI_TIMEOUT", "120"))

_server_proc: subprocess.Popen | None = None


def _stop_spawned_server() -> None:
    global _server_proc
    if _server_proc is None:
        return
    if _server_proc.poll() is not None:
        _server_proc = None
        return
    _server_proc.terminate()
    try:
        _server_proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        _server_proc.kill()
    _server_proc = None


def _server_responds(client: httpx.Client) -> bool:
    try:
        r = client.get(f"{BASE_URL}/health", timeout=3.0)
        return r.status_code == 200
    except httpx.RequestError:
        return False


def ensure_server_running(wait_s: float = 60.0) -> bool:
    """Return True if /health is OK (already running or we spawned uvicorn)."""
    with httpx.Client() as client:
        if _server_responds(client):
            return True

    global _server_proc
    print("Server 8000 portunda tapılmadı — uvicorn avtomatik işə salınır...")
    print(f"(Layihə qovluğu: {PROJECT_ROOT})\n")

    creationflags = 0
    if sys.platform == "win32":
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    try:
        _server_proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "src.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8000",
            ],
            cwd=str(PROJECT_ROOT),
            env={**os.environ},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            creationflags=creationflags,
        )
    except OSError as e:
        print(f"Serveri işə sala bilmədim: {e}\n")
        print("Əl ilə işə salın:\n")
        print(f"  cd {PROJECT_ROOT}")
        print("  python run.py")
        print("  və ya: python -m uvicorn src.main:app --host 127.0.0.1 --port 8000\n")
        return False

    atexit.register(_stop_spawned_server)

    deadline = time.monotonic() + wait_s
    with httpx.Client() as client:
        while time.monotonic() < deadline:
            if _server_proc.poll() is not None:
                err = b""
                if _server_proc.stderr:
                    err = _server_proc.stderr.read() or b""
                print(f"Uvicorn prosesi dayandı (kod {_server_proc.returncode}).")
                if err.strip():
                    print(err.decode(errors="replace")[:4000])
                return False
            if _server_responds(client):
                print("✅ Server hazırdır.\n")
                return True
            time.sleep(0.35)

    print("Server cavab vermədi (/health gözlənti bitdi).")
    print("Port 8000 məşğul ola bilər — run.py və ya başqa uvicorn söndürün və yenidən cəhd edin.\n")
    _stop_spawned_server()
    return False


def main() -> None:
    print("=" * 50)
    print("🤖 Aira 2.0 CLI Tester (Builder Mode)")
    print("Çıxmaq üçün: exit | quit | q")
    print("=" * 50 + "\n")

    if not ensure_server_running():
        sys.exit(1)

    session_id = os.environ.get("AIRA_CLI_SESSION", "test_cli_session")
    user_id = os.environ.get("AIRA_CLI_USER", "cli_dev_02")

    with httpx.Client(timeout=CHAT_TIMEOUT) as client:
        while True:
            try:
                msg = input("Siz: ").strip()
            except EOFError:
                print("\nSistemdən çıxılır...")
                break

            if msg.lower() in {"exit", "quit", "q"}:
                print("Sistemdən çıxılır...")
                break
            if not msg:
                continue

            payload = {"user_id": user_id, "message": msg, "session_id": session_id}

            try:
                print("Aira analiz edir...\n")
                resp = client.post(f"{BASE_URL}/chat", json=payload)
                resp.raise_for_status()
                data = resp.json()

                print(f"Aira:\n{data.get('response', '')}\n")
                if data.get("chips"):
                    print(f"💡 Chips: {', '.join(data['chips'])}\n")
                iid = data.get("interaction_id")
                if iid:
                    print(f"[interaction_id: {iid}]")
                print("-" * 50 + "\n")

            except httpx.ConnectError:
                print(
                    "XƏTA: Serverə qoşulmaq olmadı.\n"
                    "Əmin olun ki, Aira 8000 portunda işləyir:\n"
                    f"  cd {PROJECT_ROOT}\n"
                    "  python run.py\n"
                )
            except httpx.HTTPStatusError as e:
                print(f"HTTP xətası: {e.response.status_code} — {e.response.text[:500]}\n")
            except Exception as e:
                print(f"Xəta: {e}\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nÇıxış edildi.")
