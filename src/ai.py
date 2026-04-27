import json
import logging
import os
from typing import Optional

from dotenv import load_dotenv

from src.recommender import Song, UserProfile

load_dotenv()

log = logging.getLogger("resonance.ai")
if not log.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("%(asctime)s [%(name)s] %(levelname)s %(message)s"))
    log.addHandler(_h)
log.setLevel(os.getenv("RESONANCE_LOG_LEVEL", "INFO").upper())


class QuotaExceededError(Exception):
    """Raised when the Gemini API returns a 429 RESOURCE_EXHAUSTED error."""


def _is_quota_error(exc: Exception) -> bool:
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    if code == 429:
        return True
    msg = str(exc)
    return "429" in msg or "RESOURCE_EXHAUSTED" in msg

_INFER_FEATURES_PROMPT = (
    "You are a music feature estimator. Given a list of songs and their genre context, "
    "estimate realistic audio features for a music recommender system.\n"
    "Return ONLY a JSON array (no markdown, no explanation) in the same order as the input.\n"
    "Each element must have exactly these keys:\n"
    '{"mood": <one of: happy/chill/intense/focused/sad/energetic/romantic/moody/relaxed/nostalgic/uplifting/angry>,\n'
    ' "energy": <float 0.0-1.0>,\n'
    ' "tempo_bpm": <float 60-200>,\n'
    ' "valence": <float 0.0-1.0>,\n'
    ' "danceability": <float 0.0-1.0>,\n'
    ' "acousticness": <float 0.0-1.0>}\n'
    "Be realistic: lofi → high acousticness/low energy; metal → high energy/low acousticness."
)

_PARSE_SYSTEM_PROMPT = (
    "You are a music preference parser. Given a user's text description of what "
    "they want to listen to, extract their music preferences as JSON.\n"
    "Valid genres (pick the closest one): lofi, pop, rock, jazz, hip-hop, ambient, classical, electronic\n"
    "Valid moods (pick the closest one): chill, happy, intense, focused, sad, energetic, romantic, moody\n"
    "Return ONLY valid JSON with exactly these four keys:\n"
    '{\n  "genre": <one of the valid genres, lowercase>,\n'
    '  "mood": <one of the valid moods, lowercase>,\n'
    '  "energy": <float between 0.0 and 1.0>,\n'
    '  "acoustic": <true or false>\n}\n'
    "If you cannot determine a value, pick the closest reasonable default."
)

_EXPLAIN_SYSTEM_PROMPT = (
    "You are a music recommendation assistant. Given a song's features and a "
    "user's taste profile, write 1-2 sentences explaining why this song is a "
    "good match. Be specific — mention actual feature values (e.g. energy level, "
    "acousticness). Be warm and conversational, not robotic. Be concise."
)


def _make_client():
    from google import genai
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None
    return genai.Client(api_key=api_key)


def _default_features(genre: str) -> dict:
    _DEFAULTS = {
        "lofi":       {"mood": "chill",     "energy": 0.30, "tempo_bpm": 75,  "valence": 0.55, "danceability": 0.45, "acousticness": 0.85},
        "pop":        {"mood": "happy",     "energy": 0.75, "tempo_bpm": 120, "valence": 0.70, "danceability": 0.75, "acousticness": 0.20},
        "rock":       {"mood": "intense",   "energy": 0.80, "tempo_bpm": 135, "valence": 0.50, "danceability": 0.60, "acousticness": 0.15},
        "jazz":       {"mood": "relaxed",   "energy": 0.40, "tempo_bpm": 95,  "valence": 0.60, "danceability": 0.55, "acousticness": 0.65},
        "hip-hop":    {"mood": "energetic", "energy": 0.78, "tempo_bpm": 95,  "valence": 0.55, "danceability": 0.82, "acousticness": 0.10},
        "ambient":    {"mood": "chill",     "energy": 0.20, "tempo_bpm": 70,  "valence": 0.50, "danceability": 0.30, "acousticness": 0.70},
        "classical":  {"mood": "focused",   "energy": 0.35, "tempo_bpm": 90,  "valence": 0.60, "danceability": 0.30, "acousticness": 0.90},
        "electronic": {"mood": "energetic", "energy": 0.82, "tempo_bpm": 128, "valence": 0.60, "danceability": 0.80, "acousticness": 0.05},
        "synthwave":  {"mood": "moody",     "energy": 0.72, "tempo_bpm": 110, "valence": 0.55, "danceability": 0.70, "acousticness": 0.10},
        "r&b":        {"mood": "romantic",  "energy": 0.65, "tempo_bpm": 95,  "valence": 0.65, "danceability": 0.75, "acousticness": 0.25},
        "reggae":     {"mood": "uplifting", "energy": 0.62, "tempo_bpm": 85,  "valence": 0.72, "danceability": 0.72, "acousticness": 0.40},
        "metal":      {"mood": "intense",   "energy": 0.95, "tempo_bpm": 155, "valence": 0.35, "danceability": 0.45, "acousticness": 0.05},
        "country":    {"mood": "happy",     "energy": 0.55, "tempo_bpm": 100, "valence": 0.65, "danceability": 0.60, "acousticness": 0.60},
        "indie pop":  {"mood": "nostalgic", "energy": 0.55, "tempo_bpm": 110, "valence": 0.60, "danceability": 0.60, "acousticness": 0.45},
    }
    return dict(_DEFAULTS.get(genre, {"mood": "chill", "energy": 0.50, "tempo_bpm": 100, "valence": 0.55, "danceability": 0.55, "acousticness": 0.40}))


def infer_song_features_batch(tracks: list[dict], genre: str) -> list[dict]:
    """Return a list of feature dicts for each {name, artist} track, inferred via Gemini."""
    if not tracks:
        return []

    client = _make_client()
    if client is None:
        return [_default_features(genre) for _ in tracks]

    try:
        from google.genai import types
        track_list = "\n".join(f"{i + 1}. {t['name']} by {t['artist']}" for i, t in enumerate(tracks))
        response = client.models.generate_content(
            model="gemini-flash-latest",
            contents=f"Genre context: {genre}\n\nTracks:\n{track_list}",
            config=types.GenerateContentConfig(system_instruction=_INFER_FEATURES_PROMPT),
        )
        raw = response.text.strip()
        if raw.startswith("```"):
            raw = raw.strip("`")
            if raw.lower().startswith("json"):
                raw = raw[4:]
            raw = raw.strip()

        features_list = json.loads(raw)
        if len(features_list) != len(tracks):
            raise ValueError("response length mismatch")

        result = []
        for f in features_list:
            result.append({
                "mood":         str(f.get("mood", "chill")),
                "energy":       float(max(0.0, min(1.0, f.get("energy", 0.5)))),
                "tempo_bpm":    float(max(60.0, min(200.0, f.get("tempo_bpm", 100.0)))),
                "valence":      float(max(0.0, min(1.0, f.get("valence", 0.5)))),
                "danceability": float(max(0.0, min(1.0, f.get("danceability", 0.5)))),
                "acousticness": float(max(0.0, min(1.0, f.get("acousticness", 0.5)))),
            })
        log.info("infer_song_features_batch ok genre=%s n=%d", genre, len(tracks))
        return result
    except Exception as e:
        log.warning("infer_song_features_batch fallback genre=%s err=%s", genre, e)
        return [_default_features(genre) for _ in tracks]


def parse_profile_from_text(text: str) -> Optional[UserProfile]:
    client = _make_client()
    if client is None:
        return None

    try:
        from google.genai import types
        response = client.models.generate_content(
            model="gemini-flash-latest",
            contents=text,
            config=types.GenerateContentConfig(
                system_instruction=_PARSE_SYSTEM_PROMPT,
            ),
        )
        raw = response.text.strip()
        if raw.startswith("```"):
            raw = raw.strip("`")
            if raw.lower().startswith("json"):
                raw = raw[4:]
            raw = raw.strip()

        parsed = json.loads(raw)
        profile = UserProfile(
            favorite_genre=parsed["genre"],
            favorite_mood=parsed["mood"],
            target_energy=float(parsed["energy"]),
            likes_acoustic=bool(parsed["acoustic"]),
        )
        log.info(
            "parse_profile_from_text ok genre=%s mood=%s energy=%.2f acoustic=%s",
            profile.favorite_genre, profile.favorite_mood,
            profile.target_energy, profile.likes_acoustic,
        )
        return profile
    except Exception as e:
        if _is_quota_error(e):
            log.error("parse_profile_from_text quota exceeded: %s", e)
            raise QuotaExceededError(str(e)) from e
        log.warning("parse_profile_from_text failed err=%s", e)
        return None


def generate_explanation(song: Song, user: UserProfile, score: float) -> str:
    fallback = (
        f"{song.title} scored {score:.2f}/5.00 — "
        f"genre: {song.genre}, mood: {song.mood}, energy: {song.energy:.2f}"
    )

    client = _make_client()
    if client is None:
        return fallback

    try:
        from google.genai import types
        user_message = (
            f"Song: {song.title} by {song.artist}\n"
            f"Genre: {song.genre}, Mood: {song.mood}, Energy: {song.energy}, "
            f"Acousticness: {song.acousticness}, Tempo: {song.tempo_bpm} BPM\n"
            f"User profile: prefers {user.favorite_genre} / {user.favorite_mood}, "
            f"target energy {user.target_energy}, likes_acoustic={user.likes_acoustic}\n"
            f"Match score: {score:.2f}/5.00\n"
            "Write a 1-2 sentence explanation of why this song fits."
        )
        response = client.models.generate_content(
            model="gemini-flash-latest",
            contents=user_message,
            config=types.GenerateContentConfig(
                system_instruction=_EXPLAIN_SYSTEM_PROMPT,
            ),
        )
        log.info("generate_explanation ok song=%r score=%.2f", song.title, score)
        return response.text.strip()
    except Exception as e:
        log.warning("generate_explanation fallback song=%r err=%s", song.title, e)
        return fallback
