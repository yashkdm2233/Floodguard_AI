# FLOODGUARD AI

Hyperlocal flood prediction and disaster-response dashboard prototype for selected Mumbai localities.

## Technology

- React, Vite, Tailwind CSS, React Router, Recharts, Leaflet
- FastAPI, SQLAlchemy, SQLite
- Scikit-learn Random Forest, Pandas, Joblib
- NetworkX

## Run

From the project root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

In another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## API

- `GET /api/health`
- `GET /api/localities`
- `GET /api/dashboard`
- `POST /api/predict`
- `GET /api/predictions`
- `POST /api/reports`
- `GET /api/reports`
- `PUT /api/reports/{id}/verify`
- `PUT /api/reports/{id}/reject`
- `GET /api/alerts`
- `POST /api/simulation`
- `GET /api/locality-history/{locality}`
- `POST /api/locality-learning/update`
- `GET /api/impact-chain/{road_id}`

## Data and model limitations

This prototype uses clearly labelled demonstration values in `backend/dataset/flood_dataset.csv`. It is not a real-time flood forecast or an operational emergency system. Alert messages and route suggestions are demonstration outputs, not verified public warnings or live road closure data. The locality-learning adjustment is transparent and does not retrain the Random Forest model. SQLite persists local data in `backend/floodguard.db`.
