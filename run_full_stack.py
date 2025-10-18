#!/usr/bin/env python3
"""
Run the full PitStop stack: Backend API + Frontend UI
"""

import os
import sys
import subprocess
import time
from pathlib import Path

def main():
    root = Path(__file__).parent

    print("=" * 70)
    print("STARTING PITSTOP FULL STACK")
    print("=" * 70)

    # Start backend API
    print("\n[1/2] Starting FastAPI backend on http://localhost:8000...")
    backend_cmd = [
        sys.executable, "-m", "uvicorn",
        "pitstop.api.app:app",
        "--host", "0.0.0.0",
        "--port", "8000",
        "--reload"
    ]

    backend = subprocess.Popen(
        backend_cmd,
        cwd=root,
        env={**os.environ, "DEV_MODE": "true"}
    )

    # Wait for backend to start
    time.sleep(2)

    # Start frontend
    print("\n[2/2] Starting Vite frontend on http://localhost:5173...")
    frontend_cmd = ["npm", "run", "dev"]

    frontend = subprocess.Popen(
        frontend_cmd,
        cwd=root / "pitstop-ui",
        shell=True
    )

    print("\n" + "=" * 70)
    print("PITSTOP IS RUNNING!")
    print("=" * 70)
    print("\nBackend API:  http://localhost:8000")
    print("API Docs:     http://localhost:8000/docs")
    print("Frontend UI:  http://localhost:5173")
    print("\nPress Ctrl+C to stop both servers...")
    print("=" * 70 + "\n")

    try:
        # Wait for processes
        backend.wait()
        frontend.wait()
    except KeyboardInterrupt:
        print("\n\nStopping servers...")
        backend.terminate()
        frontend.terminate()
        backend.wait()
        frontend.wait()
        print("Stopped.")

if __name__ == "__main__":
    main()
