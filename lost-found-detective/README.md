# Lost & Found Detective (Findly)

An AI-powered Lost & Found platform built with a **Layered Architecture** across a React + Vite frontend, a FastAPI Python backend, and Supabase PostgreSQL + Storage.

## Layered Architecture

### Backend (`backend/app/`)
- **Presentation Layer (`app/api/`)**: FastAPI routes (`health.py`, `items.py`, `matches.py`, `verification.py`, `recovery.py`) and dependency injection (`dependencies.py`). Handles HTTP validation and status mapping only.
- **Service Layer (`app/services/`)**: Business workflows (`item_service.py`, `matching_service.py`, `verification_service.py`, `recovery_service.py`, `health_service.py`) independent of FastAPI and database details.
- **Repository Layer (`app/repositories/`)**: Supabase PostgREST (`item_repository.py`) and Storage (`storage_repository.py`) data access only.
- **Models & Schemas (`app/models/`, `app/schemas/`)**: Domain entities (`ItemEntity`, `VisionFeatures`) and Pydantic request/response contracts.
- **AI / Matching Layer (`app/ai/`)**: Modular image feature extraction (`image_analyzer.py`), description similarity (`text_analyzer.py`), context & visual comparison (`similarity_engine.py`), explainable weighted scoring (`match_scorer.py`), and private-clue verification (`clue_verifier.py`).
- **Core & Utils (`app/core/`, `app/utils/`)**: Environment configuration (`config.py`), `sb_secret_` / legacy JWT header handling (`supabase.py`), domain exceptions (`exceptions.py`), logging (`logging.py`), and helpers (`helpers.py`).

### Frontend (`frontend/src/`)
- **Pages (`pages/`)**: `Dashboard.jsx`, `ReportLost.jsx`, `ReportFound.jsx`, `Matches.jsx`, `MatchExplanation.jsx`, `OwnershipVerification.jsx`, `RecoveryConfirmation.jsx`.
- **Components (`components/`)**: Reusable UI organized into `common/`, `layout/`, `items/`, and `matches/`.
- **Services (`services/`)**: Centralized HTTP client (`api.js`) and domain services (`itemService.js`, `matchService.js`, `verificationService.js`, `recoveryService.js`).
- **Context & Hooks (`context/`, `hooks/`)**: `DetectiveContext.jsx`, `useItems.js`, and `useInvestigation.js`.
- **Config & Utils (`config/`, `utils/`)**: `env.js` and `formatters.js`.

> **Lightweight ML Note:** By default, the backend uses `tfidf-hybrid` + perceptual hashing (`pHash` + weighted RGB) so it runs smoothly on Render's 512 MB free tier. Set `ENABLE_SENTENCE_TRANSFORMERS=true` if deploying with sufficient RAM and `sentence-transformers` installed.

---

## 1. Supabase Setup
1. Create a project at [supabase.com](https://supabase.com).
2. Open **SQL Editor** and execute `supabase/schema.sql`.
3. Open **Storage**, create a bucket named `items`, and mark it **Public**.
4. Open **Project Settings → API** and copy:
   - **Project URL** (`SUPABASE_URL`)
   - **Secret key** (`sb_secret_...`) or legacy `service_role` key (`SUPABASE_SERVICE_ROLE_KEY`).
   > **Important:** Do **not** use `sb_publishable_...` for `SUPABASE_SERVICE_ROLE_KEY`. The backend sends `apikey` without `Authorization: Bearer` when an `sb_secret_...` key is detected so Supabase does not reject it as an invalid JWT.

---

## 2. Run Locally

### Backend (FastAPI)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # Windows (or cp .env.example .env on macOS/Linux)
uvicorn app.main:app --reload --port 8000
```
- Health check: `http://localhost:8000/health`
- API docs: `http://localhost:8000/docs`
- Backend tests: `python tests/test_layered_backend.py`

### Frontend (React + Vite)
```bash
cd frontend
npm install
copy .env.example .env   # Windows (or cp .env.example .env on macOS/Linux)
npm run dev
```
Ensure `frontend/.env` sets `VITE_API_URL=http://localhost:8000`.

---

## 3. Cloud Deployment

### Render (Backend)
- **Root Directory:** `backend`
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path:** `/health`
- **Environment Variables:** `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_BUCKET=items`, `FRONTEND_ORIGIN=https://YOUR-VERCEL-APP.vercel.app`, `ENABLE_SENTENCE_TRANSFORMERS=false`, `INVESTIGATOR_ACCESS_CODE`, `AUTH_TOKEN_SECRET`

### Vercel (Frontend)
- **Root Directory:** `frontend`
- **Framework Preset:** `Vite`
- **Build Command:** `npm run build`
- **Output Directory:** `dist`
- **Environment Variable:** `VITE_API_URL=https://YOUR-RENDER-SERVICE.onrender.com`
