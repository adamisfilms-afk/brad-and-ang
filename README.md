# Brad or Angelina

A Contexto-style guessing game for famous people. There's a secret person. Guess anyone born since 1900, and each guess gets a **rank** showing how close it is to the secret (#1 is the secret). Every board starts with two free anchor guesses, **Brad Pitt** and **Angelina Jolie**.

Closeness is the cosine similarity between embeddings (`BAAI/bge-small-en-v1.5`) of each person's Wikipedia introduction.

- **Pool:** the top 12,000 people born in 1900 or later, ranked by Pantheon 2.0's Historical Popularity Index (from Elizabeth II and Muhammad Ali to Billie Eilish). Change `MIN_BIRTH_YEAR` / `POOL_SIZE` in `pipeline/config.py`.
- **Secrets:** drawn from the 1,500 most famous, so the answer is always someone a player can know.
- **Daily** puzzle (same for everyone, UTC date) and unlimited **Practice** games.
- The secret never reaches the browser. Game IDs are opaque (`d-2026-12-09`, `p-<random>`), and the server derives the secret from them.

## Run locally

```bash
python3.13 -m venv .venv && source .venv/bin/activate
pip install -r pipeline/requirements.txt -r backend/requirements.txt

# 1. Build data (one-off, about 15 min; every step is cached and resumable)
cd pipeline
python 01_build_pool.py       # downloads Pantheon CSV, keeps top POOL_SIZE
python 02_fetch_extracts.py   # Wikipedia lead text for everyone
python 03_embed.py            # embeddings.npy + people.json + meta.json
python smoke_test.py          # quality gate (Brad's neighbours, Henry/Arsenal, …)
python smoke_test.py --probe "Serena Williams"
cd ..

# 2. Frontend
cd frontend && npm install && npm run build && cd ..

# 3. Serve (API + built frontend on one port)
cd backend && uvicorn main:app --port 8000
```

Open http://localhost:8000. For frontend hot-reload, run `npm run dev` in `frontend/`; it proxies `/api` to port 8000.

## Swapping the model / pool size

Edit `pipeline/config.py` (`MODEL_NAME`, `POOL_SIZE`, `SECRET_POOL_SIZE`, `LONG_TEXT_MODE`), then re-run the relevant steps: 01–03 for pool changes, 03 for model changes.

## API

| Endpoint | Purpose |
|---|---|
| `GET /api/health` | model, count, build time |
| `GET /api/people` | compact list for client-side autocomplete |
| `GET /api/autocomplete?q=` | server-side search (optional) |
| `GET /api/daily` / `GET /api/practice` | get a game ID |
| `POST /api/guess {game, guessId}` | `{rank, total, isWin, …}` |
| `GET /api/hint?game&best&exclude` | a person about halfway between your best rank and #1 |
| `GET /api/reveal?game` | answer + closest 100 (after win/give-up) |

## Deploy

### Vercel (recommended)

Import the GitHub repo in Vercel and leave the defaults. `vercel.json` already configures everything:
- the frontend is built from `frontend/` and served from the CDN;
- `/api/*` is rewritten to `api/index.py`, a Python function that wraps the FastAPI app in `backend/`;
- `data/people.json`, `meta.json` and `embeddings.npy` are bundled with the function;
- the root `requirements.txt` contains only the runtime dependencies (fastapi, numpy). The pipeline's dependencies live in `pipeline/requirements.txt` and are never installed on Vercel.

Set the environment variable **`SECRET_SALT`** to a random string, or anyone can compute the daily answers from this public repo. To update the data, re-run the pipeline locally, then commit and push the new `data/` files.

### Docker

`docker build -t brad-or-angelina . && docker run -p 8000:8000 brad-or-angelina`. This produces one container (about 60 MB of data plus a slim Python image) that runs on Fly.io, Render or Railway. Set `SECRET_SALT` to change the daily sequence. To host the frontend separately, set `VITE_API_BASE_URL` at build time and `CORS_ORIGINS` on the backend.

## Attribution

People data: [Pantheon 2.0](https://pantheon.world) (CC BY 4.0). Descriptions: Wikipedia (CC BY-SA 4.0).
