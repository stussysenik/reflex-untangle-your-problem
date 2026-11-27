# Untangle Your Problem

A tangled paragraph goes in; an ordered list of actions comes out.

**Reviewed 2026-11-27** · 2026-07-01 → 2026-07-19 · 10 commits

- **What it is** — A Reflex port of a React app that asks Cerebras Llama 3.3 70B to break a problem into steps.
- **Focus** — Getting usable structured answers from a model call without a fragile parsing layer.
- **Learning outcome** — Type a messy problem and read a clean step list, with generation that survives brief API failures.
- **Innovation** — Model output is coerced to deterministic JSON and stripped of formatting wrappers, letting a plain Reflex state handler consume it directly.
- **Build** — 18 days, 10 commits

## Screenshots / evidence

No captured visual surface — a single-prompt app with no screenshots committed.

## Run

```bash
source .venv/bin/activate
python3.12 -m venv .venv
pip install -r requirements.txt
reflex run
.venv/bin/reflex run
```

## Details

- `CEREBRAS_API_KEY` lives in `.env.local`; the UI loads without it but generation fails.
- The client retries 503s with backoff, `MAX_ATTEMPTS = 3`; `creative.py` holds the alternate prompt logic.
- A stale frontend is fixed by `rm -rf .web && reflex run`; ports move with `--frontend-port` / `--backend-port`.
