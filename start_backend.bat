@echo off
set DEV_MODE=true
cd "c:\Users\Xenn\OneDrive\New folder"
.venv\Scripts\python -m uvicorn pitstop.api.app:app --host 0.0.0.0 --port 8000 --reload
