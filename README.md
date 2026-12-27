# NEPSE Hub Auto-Poller Backend (FastAPI)

Automatically fetches your licensed/authorized NEPSE upstream JSON API during Nepal market hours (Sun–Thu, 10:30 AM – 3:00 PM NST) and serves a CORS-enabled HTTPS endpoint for **NEPSE Hub**.

## 1. Run Locally
```bash
pip install -r requirements.txt
export UPSTREAM_NEPSE_API_URL="https://your-licensed-nepse-provider/prices"
export POLL_SECONDS=30
uvicorn main:app --host 0.0.0.0 --port 8000
```
Test in your browser: `http://localhost:8000/today-prices`

## 2. Deploy Free / Low-Cost (Render or Railway)
1. Upload these 3 files (`main.py`, `requirements.txt`, `README.md`) to a GitHub repo.
2. Create a new **Web Service** on [Render](https://render.com) or [Railway](https://railway.app).
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
3. Add Environment Variables:
   - `UPSTREAM_NEPSE_API_URL`: Your authorized/licensed NEPSE API URL
   - `UPSTREAM_API_KEY`: (optional) API token if your provider requires Bearer auth
   - `POLL_SECONDS`: `30`

## 3. Connect to NEPSE Hub
1. Open **NEPSE Hub** → **Profile** tab → **Custom Live API Connector**.
2. Paste: `https://<your-deployed-service>/today-prices`
3. Select **Every 30 seconds** and tap **Connect & Start Auto-Sync**.
