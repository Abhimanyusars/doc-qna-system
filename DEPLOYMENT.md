# Deploy Guide — Git + Go Live

This app has two parts:
- **Backend** (FastAPI + ML models) → needs **≥ 2 GB RAM** (Render Starter or Railway)
- **Frontend** (React) → free on **Vercel**

Recommended stack: **GitHub → Render (API) + Vercel (UI)**

---

## Part 1 — Push code to GitHub

### Step 1: Create a GitHub repository

1. Go to [github.com/new](https://github.com/new)
2. Name it e.g. `doc-qna-system`
3. Set visibility to **Public** (or Private)
4. Do **not** add README, .gitignore, or license (we already have them)
5. Click **Create repository**

### Step 2: Initialize Git locally

Open a terminal in the project folder and run:

```bash
cd "/Users/abhimanyusarswat/Doc QnA System"

git init
git add .
git status   # confirm .env is NOT listed (secrets must stay local)
git commit -m "Initial commit: RAG document Q&A system"
```

> **Important:** Never commit `backend/.env` — it contains your API keys. It is already in `.gitignore`.

### Step 3: Connect and push to GitHub

Replace `YOUR_USERNAME` with your GitHub username:

```bash
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/doc-qna-system.git
git push -u origin main
```

If prompted, sign in with GitHub (or use a [Personal Access Token](https://github.com/settings/tokens) as the password).

---

## Part 2 — Deploy the backend (Render)

The backend runs HuggingFace models locally, so use at least **2 GB RAM**.

### Step 4: Create a Render Web Service

1. Sign up at [render.com](https://render.com) (connect GitHub)
2. Click **New +** → **Web Service**
3. Connect your `doc-qna-system` repo
4. Configure:

| Setting | Value |
|---------|-------|
| **Name** | `doc-qna-api` |
| **Root Directory** | `backend` |
| **Runtime** | Docker |
| **Instance Type** | Starter (2 GB RAM) — free tier (512 MB) will crash |
| **Health Check Path** | `/health` |

5. Add **Environment Variables**:

| Key | Value |
|-----|-------|
| `GROQ_API_KEY` | your Groq key |
| `LLM_PROVIDER` | `groq` |
| `CORS_ORIGINS` | `https://YOUR-FRONTEND.vercel.app` (update after Step 6) |

6. Click **Create Web Service**
7. Wait ~10–15 min for first deploy (downloads ML models)
8. Copy your backend URL, e.g. `https://doc-qna-api.onrender.com`

### Step 5: Verify backend

```bash
curl https://doc-qna-api.onrender.com/health
```

Expected: `"llm_configured": true`

---

## Part 3 — Deploy the frontend (Vercel)

### Step 6: Deploy on Vercel

1. Sign up at [vercel.com](https://vercel.com) (connect GitHub)
2. Click **Add New → Project**
3. Import your `doc-qna-system` repo
4. Configure:

| Setting | Value |
|---------|-------|
| **Root Directory** | `frontend` |
| **Framework Preset** | Vite |
| **Build Command** | `npm run build` |
| **Output Directory** | `dist` |

5. Add **Environment Variable**:

| Key | Value |
|-----|-------|
| `VITE_API_URL` | `https://doc-qna-api.onrender.com` (your Render URL, no trailing slash) |

6. Click **Deploy**
7. Copy your Vercel URL, e.g. `https://doc-qna-system.vercel.app`

### Step 7: Link frontend ↔ backend (CORS)

1. Go back to **Render** → your web service → **Environment**
2. Update `CORS_ORIGINS` to your exact Vercel URL:
   ```
   https://doc-qna-system.vercel.app
   ```
3. Save — Render will redeploy automatically

### Step 8: Test live app

1. Open your Vercel URL
2. Sidebar should show **LLM: groq** (green)
3. Upload a PDF → ask a question

---

## Part 4 — Ongoing updates

After code changes:

```bash
git add .
git commit -m "Describe your change"
git push
```

- **Vercel** redeploys the frontend automatically on push to `main`
- **Render** redeploys the backend automatically on push to `main`

---

## Alternative platforms

| Platform | Backend | Frontend | Notes |
|----------|---------|----------|-------|
| **Railway** | Docker from `backend/` | — | Easy Docker deploy, ~$5/mo usage |
| **Fly.io** | `fly launch` in backend | — | Set VM to 2 GB RAM |
| **Netlify** | — | Same as Vercel | Use `VITE_API_URL` env var |

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| LLM shows "Not configured" | Add `GROQ_API_KEY` in Render env vars, redeploy |
| CORS error in browser | Add exact Vercel URL to `CORS_ORIGINS` on Render |
| Backend crashes on start | Upgrade to 2 GB RAM instance (models need memory) |
| Slow first query | Normal — models load on first request (~30s cold start on Render free sleep) |
| 502 after idle | Render free tier sleeps; first request wakes it (~30s) |

---

## Security checklist

- [ ] `.env` is in `.gitignore` (never pushed)
- [ ] API keys only in Render/Vercel dashboard, not in code
- [ ] Rotate Groq key if it was ever exposed
- [ ] Add production URL to `CORS_ORIGINS` (don't use `*`)

---

## Quick reference

```
GitHub repo     →  source of truth
Render          →  https://doc-qna-api.onrender.com  (backend)
Vercel          →  https://doc-qna-system.vercel.app (frontend)
```

Add both URLs to your resume/portfolio when live.
