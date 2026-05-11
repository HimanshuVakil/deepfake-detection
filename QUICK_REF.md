# Quick Reference Card

## 🚀 Fastest Way to Run in VS Code

### Copy & Paste These Commands

**Setup (One Time):**
```bash
cd /Users/himanshu/deepfake-detection
chmod +x setup.sh
./setup.sh
```

**Then in Two Separate VS Code Terminals:**

**Terminal 1 - Backend:**
```bash
cd /Users/himanshu/deepfake-detection/backend
source venv/bin/activate
uvicorn app.main:app --reload
```

**Terminal 2 - Frontend:**
```bash
cd /Users/himanshu/deepfake-detection/frontend
npm run dev
```

**Then Open:**
- http://localhost:3000 (Frontend)
- http://localhost:8000/docs (API Docs)

---

## ✅ Verify Everything Works

```bash
# Test 1: Python & venv
source /Users/himanshu/deepfake-detection/backend/venv/bin/activate
cd /Users/himanshu/deepfake-detection/backend
python -c "import fastapi; print('OK')"

# Test 2: Backend
curl http://localhost:8000

# Test 3: Frontend
curl http://localhost:3000
```

---

## 🛑 Quick Fixes

| Problem | Solution |
|---------|----------|
| Port 8000 in use | `lsof -ti:8000 \| xargs kill -9` |
| Port 3000 in use | `lsof -ti:3000 \| xargs kill -9` |
| venv error | `cd backend && python3 -m venv venv` |
| npm error | `cd frontend && npm install` |
| Missing modules | `pip install -r requirements.txt` |
| CORS error | Check backend is running |

---

## 📂 Important Paths

```
Project: /Users/himanshu/deepfake-detection/
Backend: /Users/himanshu/deepfake-detection/backend/
Frontend: /Users/himanshu/deepfake-detection/frontend/
venv: /Users/himanshu/deepfake-detection/backend/venv/
```

---

## 🌐 Endpoints

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| API Docs (Swagger) | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |

---

Need help? See **VSCODE_SETUP.md** for detailed troubleshooting.
