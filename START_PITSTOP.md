# 🚀 How to Start PitStop Full Stack

## The Issue
The backend authentication (DEV_MODE) isn't loading properly via background process.

## ✅ SOLUTION - Run Manually

### 1. Start Backend (Terminal 1)

Open PowerShell/CMD and run:
```bash
cd "c:\Users\Xenn\OneDrive\New folder"
.venv\Scripts\python start_api.py
```

You should see:
```
[DEBUG] DEV_MODE loaded: true
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete.
```

### 2. Test Backend Works

Open another terminal:
```bash
curl http://localhost:8000/health
curl http://localhost:8000/stats
```

Both should return JSON (not 401 errors).

### 3. Frontend is Already Running

Frontend is at: **http://localhost:5175**

Open it in your browser and you should see:
- Beautiful flow-based UI with dark theme
- Pipeline: Start → Intake → Analysis → Planning → Rewrite → Validation → Complete
- Health status badge
- COBOL code editor at bottom
- "Migrate" button

### 4. Test End-to-End

1. In the UI at http://localhost:5175
2. The COBOL code is already there
3. Click "🚀 Migrate" button
4. Watch the nodes light up as migration progresses!

---

## 🐛 If You Still See "Nothing Happening"

The UI might be cached. Try:
1. Hard refresh: `Ctrl + Shift + R` (Windows) or `Cmd + Shift + R` (Mac)
2. Open DevTools (F12) → Console tab → check for errors
3. Open DevTools → Network tab → see if requests are being made

---

## 📁 Files Created

- ✅ `start_api.py` - Starts backend with DEV_MODE=true
- ✅ `.env` - Has DEV_MODE=true
- ✅ `pitstop-ui/src/PitStopApp.tsx` - Beautiful UI connected to backend
- ✅ `pitstop-ui/src/api.ts` - API client
- ✅ Backend API at `src/pitstop/api/` - Full REST API

---

## 🎯 What Should Work

When you click "Migrate":
1. **Frontend** sends COBOL code to `POST /migrations`
2. **Backend** creates migration job with real AI
3. **Frontend** polls `GET /migrations/{id}/status`
4. **UI nodes** light up as phases complete
5. **Progress bar** shows 0% → 100%

---

## Quick Commands Reference

```bash
# Start backend
.venv\Scripts\python start_api.py

# Test backend
curl http://localhost:8000/health
curl http://localhost:8000/stats

# Frontend URL
http://localhost:5175
```

The frontend is **already running** in the background! Just open http://localhost:5175 in your browser.
