# Untangle Your Problem

A [Reflex](https://reflex.dev) (full-stack Python) port of the original React app.
It takes a tangled problem you type in and uses NVIDIA NIM (Llama 3.3 70B) to
break it down into clear, actionable steps.

## Prerequisites

- **Python 3.12** (the checked-in `.venv` points at `3.12.1` via pyenv)
- An **NVIDIA NIM API key** (`build.nvidia.com`)
- **Node.js** — Reflex installs/manages a frontend toolchain on first run

## 1. Set up the environment

A virtual environment already exists at `.venv`. If it's present, just activate it:

```bash
source .venv/bin/activate
```

If you're setting up from scratch (no `.venv`, or on another machine):

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`requirements.txt` pins the stack:

```
reflex==0.9.6.post1
httpx>=0.28
pydantic>=2.10
python-dotenv>=1.0
```

## 2. Configure the API key

Credentials are read from `.env.local` at the project root (loaded automatically
by `generate.py` via `python-dotenv`). Create it if it doesn't exist:

```bash
# .env.local
NVIDIA_NIM_API_KEY=nvapi-your-key-here
```

Either `NVIDIA_NIM_API_KEY` or `NIM_API_KEY` works — the app checks both.
Without a valid key the UI loads but generation requests will fail.

## 3. Run the app

From the project root, with the venv active:

```bash
reflex run
```

Or without activating the venv, call the binary directly:

```bash
.venv/bin/reflex run
```

First launch compiles the frontend and installs its dependencies, so give it a
minute. Once it's up:

- **Frontend (the UI):** http://localhost:3000
- **Backend (state/API):** http://localhost:8000

Reflex hot-reloads on save — edit a `.py` file and the browser refreshes.

### Useful variants

```bash
reflex run --env prod          # production build
reflex run --frontend-port 3001 --backend-port 8001   # custom ports
reflex run --loglevel debug    # verbose logs for debugging
```

## Project layout

```
rxconfig.py                              # Reflex config (app name, Tailwind theme, plugins)
requirements.txt                         # Python deps
.env.local                               # NVIDIA NIM API key (not committed)
reflex_untangle_your_problem/
  reflex_untangle_your_problem.py        # app entry / page composition
  components.py                           # UI components
  state.py                               # rx.State — app state & event handlers
  generate.py                            # NVIDIA NIM client (httpx, retry/backoff)
  creative.py                            # creative-mode prompt logic
  schema.py                              # typed data models
```

## Troubleshooting

- **`reflex: command not found`** — the venv isn't active. Use `source .venv/bin/activate`
  or call `.venv/bin/reflex` directly.
- **Generation returns nothing / 401** — check `.env.local` has a valid key.
- **503 from NIM** — the model can be briefly unavailable; the client already
  retries with backoff (`MAX_ATTEMPTS = 3`), so retry the request.
- **Stale frontend / weird build state** — stop the server, delete the `.web`
  build cache, and run again: `rm -rf .web && reflex run`.
- **Port already in use** — pass `--frontend-port` / `--backend-port` to move off 3000/8000.
