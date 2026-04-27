# 🎶 Resonance — AI-Augmented Music Recommender

> **Base project:** Music Recommender Simulation (AI 110, Modules 1–3). The original project was a CLI that loaded 18 hand-curated songs from a CSV, scored each against a hard-coded user profile using a 4-factor weighted rule (genre, mood, energy proximity, acousticness), and printed the top-5 ranked results to the terminal. Resonance keeps that deterministic scoring engine untouched and wraps it in a Streamlit web app with three Gemini-backed AI features and a live-track retrieval layer.

---

## Title and Summary

**Resonance** is a music recommender web app that turns natural-language vibe descriptions ("something chill for late night studying") into a ranked top-5 of real songs, each with an AI-written one-sentence rationale and a Spotify/Apple/YouTube deep-link.

It matters because it makes the trade-offs of a recommender legible. Every score is a deterministic 0.0–5.0 number you can read, every AI call has a deterministic fallback, and the same scoring weights that decide your results are visible in `src/recommender.py`. The system is small enough to fully understand and big enough to hit every real-world failure mode of an AI feature: rate limits, malformed JSON, network failures, contradictory user input.

> 🎬 **A Walkthrough:**

[https://drive.google.com/file/d/1kdAB4KTlTHe8W6_YcYH0bmiV88ZFyQ3t/view?usp=sharing]

---

## Architecture Overview

Resonance is three layers stacked on a deterministic core:

1. **Deterministic scoring engine** (`src/recommender.py`) — pure-Python, no AI. Takes a `UserProfile` and a list of `Song`, returns a sorted top-k. This is the unchanged Module-3 engine.
2. **AI layer** (`src/ai.py`) — three Gemini-backed functions, each with a deterministic fallback so the app never breaks when the API does:
   - `parse_profile_from_text(text)` → turns free-text into a structured `UserProfile`
   - `infer_song_features_batch(tracks, genre)` → estimates audio features for live Last.fm tracks
   - `generate_explanation(song, user, score)` → 1–2 sentence rationale per result
3. **Retrieval layer** (`src/lastfm.py`, `src/catalog.py`) — when `LASTFM_API_KEY` is set, the catalog is built live from Last.fm's top tracks per genre, then enriched with Gemini-inferred features. Without the key, the app falls back to the 18-song CSV.
4. **UI layer** (`app.py`) — Streamlit. Renders presets, attribute tiles, free-text input, and result cards.

### System Diagram

```mermaid
flowchart LR
    USER([User])
    UI[Streamlit UI<br/>tiles · presets · text]
    AI{{Gemini}}
    CATALOG[(Catalog<br/>Last.fm or CSV)]
    ENGINE[Scoring Engine<br/>deterministic]
    RESULTS[Top 5 cards<br/>+ AI rationale]

    USER --> UI
    UI -- free text --> AI
    AI -- UserProfile --> ENGINE
    UI -- tiles/preset --> ENGINE
    CATALOG --> ENGINE
    ENGINE --> AI
    AI -- explanations --> RESULTS
    RESULTS --> USER
```

Three boxes do the work: the **UI** collects intent, the **engine** scores deterministically, and **Gemini** sits on the seams (parsing input in, writing rationale out). The catalog is live tracks when Last.fm is configured, otherwise the 18-song CSV.

Full diagram + components table + data flow notes: [`diagrams/architecture.md`](diagrams/architecture.md).

### Required AI Feature: Reliability / Testing System

Per the project rubric, Resonance's primary AI feature is a **reliability and testing system**. The AI components are wrapped in a layered guardrail design:

- **Per-call try/except with deterministic fallback** — every Gemini call has a non-AI path that produces a usable result (CSV catalog, default features, raw explanation string).
- **Typed `QuotaExceededError`** so the UI can distinguish "you hit the free tier" from "the input was unparseable" and give users a real error message.
- **34 tests total** — 29 unit/e2e + 5 live-API integration. Default `pytest` runs the fast 29 in ~1.3s; `pytest -m integration` runs the live tier separately.
- **Eval harness** at `scripts/eval.py` runs five fixed profiles end-to-end and prints a per-profile pass/fail with score + timing. Currently 5/5 pass.
- **Structured logging** (`resonance.ai` logger) records every AI call site's success/fallback path so failures don't go silent.

### Stretch Features Attempted

| Stretch (rubric) | What this project does |
|---|---|
| **Test Harness** (+2) | `scripts/eval.py` — 5 fixed profiles, scored end-to-end, pass/fail summary with timing |
| **Agentic-style multi-step workflow** (+2) | Free-text → Gemini parse → live Last.fm retrieval → Gemini feature inference → deterministic score → Gemini explain. Each step is observable in logs. |
| **RAG-flavored retrieval** | Last.fm tag-based track retrieval feeds the catalog Gemini sees, instead of hardcoded data |

---

## Setup Instructions

```bash
# 1. Clone and enter the project
cd ai110-module3show-musicrecommendersimulation-starter

# 2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate         # macOS / Linux
# .venv\Scripts\activate          # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure API keys (both optional — app degrades gracefully)
cp .env.example .env  # if present, otherwise create .env
#   GEMINI_API_KEY=your_key      → enables free-text parsing + AI explanations
#   LASTFM_API_KEY=your_key      → enables live track catalog (otherwise uses CSV)

# 5. Run the web app
streamlit run app.py

# 6. (Optional) Run the test suite
pytest                            # 29 fast tests
pytest -m integration             # 5 live-API tests (requires GEMINI_API_KEY)

# 7. (Optional) Run the eval harness
python -m scripts.eval
```

The app opens at `http://localhost:8501`. Without any API keys it still works — it falls back to the 18-song CSV and a deterministic scoring explanation per result.

---

## Sample Interactions

### Example 1 — Free-text vibe parsing → ranked picks

**Input** (free-text box):
> "something chill for late night studying, acoustic preferred"

**Gemini parses to:**
```json
{ "genre": "lofi", "mood": "chill", "energy": 0.30, "acoustic": true }
```

**Top result card:**
> **#1 Library Rain — Paper Lanterns**  · score 4.93/5.00
> badges: `lofi · chill · energy 0.35`
> *"Library Rain is a near-perfect match — it's a chill lofi track with acoustic textures (acousticness 0.86) and a gentle 0.35 energy that lines up with your low-key studying vibe."*

### Example 2 — Preset + AI explanation

**Input:** clicks the **Gym Mode** preset (`rock · intense · 0.90 · electronic`)

**Top result card:**
> **#1 Storm Runner — Voltline** · score 4.94/5.00
> badges: `rock · intense · energy 0.91`
> *"Storm Runner hits all your marks — intense rock at 0.91 energy with the electronic grit (acousticness 0.10) you're looking for. Should keep your tempo up at 152 BPM."*

### Example 3 — Edge case: contradictory profile

**Input:** manually selects `mood=sad`, `genre=jazz`, `energy=0.95`, `sound=acoustic`

**Top result card:**
> **#1 Coffee Shop Stories — Marquee Trio** · score 2.86/5.00
> badges: `jazz · relaxed · energy 0.40`
> *"Closest match in the catalog — it nails the jazz/acoustic side of your taste, but its mellow 0.40 energy doesn't match the high-energy intensity you asked for. The catalog doesn't have a high-energy sad jazz track."*

The score (2.86 vs 4.93 in Example 1) is itself a signal: **the system tells the user when its best guess isn't very good.**

---

## Design Decisions and Trade-offs

| Decision | Why | Trade-off |
|---|---|---|
| Keep the Module-3 scoring engine **untouched** | Reproducibility — the same input always yields the same ranking. Anything probabilistic sits outside this core. | Cannot use AI to learn weights; weights stay hand-tuned. |
| Every AI call has a **deterministic fallback** | An AI feature that crashes the page is worse than no AI feature. | More code paths to test. |
| **Typed exception** for quota errors (`QuotaExceededError`) | Quota exhaustion needs a different UI message than parse failure. Silent failure is a footgun. | One extra exception class to maintain. |
| Live retrieval (Last.fm) is **optional**, falls back to CSV | Lets the project run without external API keys for graders/peers. | Two catalog code paths to keep in sync. |
| Skip mocking in `tests/test_integration.py`, mark them `integration`, default-deselect | I want one set of tests that actually exercises Gemini against plausible-but-not-strict ranges, separate from the fast deterministic suite. | Live tests cost API tokens and can flake on Gemini drift. |
| Use Gemini Flash, not Pro | Latency + cost. Explanations are short and don't need Pro-level reasoning. | Slightly weaker JSON adherence; mitigated by markdown stripping in parsers. |

---

## Testing Summary

- **29 / 29 default tests pass** in 1.3 s (recommender unit + AI unit + Streamlit e2e via `AppTest`).
- **5 / 5 integration tests pass** when `GEMINI_API_KEY` is set; tests assert plausible ranges (e.g. "chill input → energy ≤ 0.55") rather than exact matches, so they survive Gemini Flash variance.
- **5 / 5 eval-harness profiles pass** — the #1 pick matches the user's favorite genre AND clears its score threshold for every profile, including the deliberately contradictory edge case.
- **One flaky test was diagnosed and fixed** — `test_find_music_warning_clears_after_selection` was timing out at 15 s because `app.py`'s `load_catalog()` was hitting Last.fm + Gemini live during AppTest. Fix: `tests/conftest.py` autouse fixture clears `LASTFM_API_KEY` and stubs `GEMINI_API_KEY` for the unit/e2e suite, and `pytest.ini` now defaults to `-m "not integration"`. Test now runs in 0.28 s.

What I learned from testing:
- **The hardest bugs were on the seam** between the deterministic core and the probabilistic AI — every test that flaked was about API behavior, not scoring logic.
- **Streamlit's `AppTest` is great** for catching session-state regressions but slow enough that any uncached external call inside the app will eat the timeout. Force fallback paths in tests.
- **Gemini Flash returns markdown-fenced JSON about 1 in 4 times** despite the prompt saying "no markdown" — that's why `src/ai.py` strips backticks before `json.loads`. Without that strip, the parser would fail silently 25% of the time.

---

## Reflection — What This Project Taught Me

The single most useful thing I learned: **AI is not the system; AI is a layer on top of a system that should still work without it.** I started by treating Gemini calls as core logic. By the end I treated them like network I/O — wrap them in try/except, give them a deterministic fallback, log every success and failure, and never let the user see a crash because the model was rate-limited.

I also learned that "graceful degradation" is the wrong default for user-facing AI. When the AI fails silently, the user thinks *they* did something wrong. The `QuotaExceededError` path exists because I shipped silent-fail first and watched myself click "Parse with AI" five times before realizing the free tier had been exhausted. A real error message, even an ugly one, is almost always better than a silent no-op.

The non-AI engineering lesson: a small, hand-tuned scoring rule with five inputs can produce results that *feel* like a real recommender, and that's both the appeal and the danger of these systems. Once the scores look smooth, it's easy to forget that one number — the genre weight at 2.0 — is silently overruling everything else. Real recommenders are bigger and learned, not hand-tuned, but the same dynamic applies: the people setting the weights have invisible authority over what users discover.

Where I think human judgment still matters: deciding what *not* to recommend. The system has no concept of "this user said they like sad music, but they've been queueing it for six hours straight, maybe surface something else." That judgment — about user welfare vs user preference — isn't something a scoring rule or a Gemini call should be making alone.

For the deeper analysis of biases, intended use, evaluation, and AI-collaboration reflection, see [**`model_card.md`**](model_card.md).

---

## Project Layout

```
.
├── app.py                       # Streamlit entry point
├── src/
│   ├── recommender.py           # Deterministic scoring engine (unchanged from Module 3)
│   ├── ai.py                    # Gemini calls + fallbacks + logging
│   ├── lastfm.py                # Last.fm retrieval
│   ├── catalog.py               # Live catalog builder (Last.fm + Gemini features)
│   ├── styles.py                # CSS / color palette
│   └── main.py                  # Original CLI runner (still works)
├── data/songs.csv               # 18-song fallback catalog
├── tests/
│   ├── conftest.py              # Disables external APIs by default
│   ├── test_recommender.py      # Scoring engine unit tests
│   ├── test_ai.py               # AI module mocked tests
│   ├── test_e2e.py              # Streamlit AppTest e2e
│   └── test_integration.py      # Live Gemini calls (opt-in: pytest -m integration)
├── scripts/eval.py              # Fixed-profile evaluation harness
├── diagrams/architecture.md     # Full system diagram (Mermaid)
├── assets/                      # Screenshots
├── model_card.md                # Reflection + bias + AI-collab notes
├── reflections.md               # Per-profile observations
├── pytest.ini
└── requirements.txt
```

---

## Screenshots — Stress Test: Diverse Profiles

| Happy Pop Fan | Chill Lofi Listener | Intense Rock Fan | Edge Case (sad + high energy) |
|---|---|---|---|
| ![](assets/Screenshot%201.png) | ![](assets/Screenshot%202.png) | ![](assets/Screenshot%203.png) | ![](assets/Screenshot%204.png) |

---

## Portfolio Note

**What this project says about me as an AI engineer:** I treat AI as a layer, not a magic solution. I wrap every model call in a deterministic fallback, type my exceptions so the UI can react meaningfully, log success and failure paths, and write an evaluation harness so I notice when the system regresses. The AI features are real — free-text parsing, live track retrieval with feature inference, generated explanations — but the system is engineered so that none of them are required for the app to be useful. That's the bar I aim for in any AI product: the fallback path is the product; the AI is the upgrade.
