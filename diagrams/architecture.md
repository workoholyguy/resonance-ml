# System Architecture — Resonance

```mermaid
---
id: 228f6a8b-b4fb-4b89-9196-18ce500be3ed
---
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

## Components

| Component | File | Responsibility |
|---|---|---|
| Streamlit UI | `app.py` | Renders tiles, presets, text input, result cards; manages session state |
| Recommender engine | `src/recommender.py` | Pure-Python scoring + ranking (no AI) |
| AI layer | `src/ai.py` | Three Gemini-backed functions, each with deterministic fallback |
| Retrieval | `src/lastfm.py`, `src/catalog.py` | Pulls live top tracks per genre, hands them to Gemini for feature inference |
| Styles | `src/styles.py` | Color palette + per-tile CSS injection |
| Eval harness | `scripts/eval.py` | Runs fixed profiles end-to-end, prints pass/fail summary |
| Tests | `tests/` | 29 default + 5 integration (live API, opt-in via `-m integration`) |

## Data Flow

1. **Input** — user picks tiles, clicks a preset, or types free-text. Free-text path calls Gemini to extract a structured `UserProfile`.
2. **Catalog load** — at app start, if `LASTFM_API_KEY` is set, fetch top tracks per genre and call Gemini in batch to infer audio features. Otherwise fall back to the 18-song CSV.
3. **Score** — deterministic 0.0–5.0 scoring per song using the user's profile.
4. **Rank** — sort descending, take top 5.
5. **Explain** — call Gemini per song to produce a 1–2 sentence rationale; on failure, fall back to the raw `explain_recommendation()` string.
6. **Render** — result cards with score bars, badges, AI rationale, and Spotify/Apple/YouTube deep links.

## Where Humans Are in the Loop

- **Profile selection** — humans pick tiles or write the vibe; the AI doesn't decide what the user wants, only structures their description.
- **Test review** — `tests/test_integration.py` asserts plausible-but-not-exact ranges (e.g. "chill input → energy ≤ 0.55") so a human reviewer can spot drift in Gemini's behavior.
- **Eval harness** — `scripts/eval.py` prints a per-profile summary so a human can sanity-check that the top picks still feel right after any change to the scoring weights or AI prompts.
