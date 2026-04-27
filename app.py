import os
import re
from urllib.parse import quote_plus

import streamlit as st
from dotenv import load_dotenv

from src.recommender import load_songs, Recommender, UserProfile, Song
from src.ai import QuotaExceededError, parse_profile_from_text, generate_explanation
from src.lastfm import lastfm_available
from src.styles import (
    inject_css,
    PRESET_COLORS,
    MOOD_COLORS,
    GENRE_COLORS,
    ENERGY_COLORS,
    SCORE_COLOR,
    SURFACE,
    MUTED,
)

load_dotenv()


@st.cache_data(ttl=3600, show_spinner="Loading music catalog...")
def load_catalog() -> list[dict]:
    if lastfm_available():
        from src.catalog import build_catalog
        catalog = build_catalog(limit_per_genre=5)
        if catalog:
            return catalog
    return load_songs("data/songs.csv")


st.set_page_config(page_title="Resonance", page_icon="🎶", layout="wide")
inject_css()

# ──────────────────────────────────────────────
# SESSION STATE
# ──────────────────────────────────────────────
for key, default in [
    ("genre", None),
    ("mood", None),
    ("energy", None),
    ("acoustic", None),
    ("results", None),
    ("show_warning", False),
    ("parse_message", None),
    ("parse_message_type", None),
]:
    if key not in st.session_state:
        st.session_state[key] = default

# ──────────────────────────────────────────────
# DATA
# ──────────────────────────────────────────────
PRESETS = {
    "Late Night Study": dict(genre="lofi",      mood="chill",     energy=0.35, acoustic=True),
    "Gym Mode":         dict(genre="rock",      mood="intense",   energy=0.90, acoustic=False),
    "Good Morning":     dict(genre="pop",       mood="happy",     energy=0.80, acoustic=False),
    "Night Drive":      dict(genre="synthwave", mood="moody",     energy=0.75, acoustic=False),
    "Coffee Shop":      dict(genre="jazz",      mood="relaxed",   energy=0.37, acoustic=True),
    "Party Time":       dict(genre="hip-hop",   mood="energetic", energy=0.88, acoustic=False),
    "Rainy Day":        dict(genre="classical", mood="sad",       energy=0.22, acoustic=True),
    "Weekend Chill":    dict(genre="reggae",    mood="uplifting", energy=0.60, acoustic=True),
}

PRESET_EMOJIS = {
    "Late Night Study": "📚",
    "Gym Mode":         "🏋️",
    "Good Morning":     "☀️",
    "Night Drive":      "🌙",
    "Coffee Shop":      "☕",
    "Party Time":       "🎉",
    "Rainy Day":        "🌧️",
    "Weekend Chill":    "🏝️",
}

MOODS = ["chill", "happy", "intense", "focused", "sad", "energetic", "romantic", "moody"]
MOOD_EMOJIS = {
    "chill": "😌", "happy": "😊", "intense": "🔥", "focused": "🎯",
    "sad": "😢", "energetic": "⚡", "romantic": "💕", "moody": "🌙",
}

GENRES = ["lofi", "pop", "rock", "jazz", "hip-hop", "ambient", "classical", "electronic"]
GENRE_EMOJIS = {
    "lofi": "🎧", "pop": "🎤", "rock": "🎸", "jazz": "🎷",
    "hip-hop": "🎙️", "ambient": "🌌", "classical": "🎻", "electronic": "🎛️",
}

ENERGY_LEVELS = [
    ("🌙 Low",        0.20, "Low"),
    ("🌊 Medium-Low", 0.35, "Medium-Low"),
    ("🔥 Medium",     0.65, "Medium"),
    ("⚡ High",       0.90, "High"),
]

SOUND_OPTIONS = [("🎸 Acoustic", True), ("🎛️ Electronic", False)]


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


# ──────────────────────────────────────────────
# PER-PRESET BUTTON STYLES
# ──────────────────────────────────────────────
preset_css_blocks = []
for name, colors in PRESET_COLORS.items():
    grad_a, grad_b, accent, _ = colors
    slug = slugify(name)
    preset_css_blocks.append(f"""
    .st-key-preset_{slug} .stButton > button {{
        background: linear-gradient(135deg, {grad_a} 0%, {grad_b} 100%) !important;
        color: {accent} !important;
        border: 1px solid {accent}55 !important;
        white-space: pre-line !important;
        height: 78px !important;
        font-size: 13px !important;
    }}
    .st-key-preset_{slug} .stButton > button:hover {{
        border-color: {accent} !important;
        color: {accent} !important;
    }}
    """)
st.markdown("<style>" + "\n".join(preset_css_blocks) + "</style>", unsafe_allow_html=True)

# ──────────────────────────────────────────────
# HEADER
# ──────────────────────────────────────────────
st.markdown("<h1 style='color:#e2e8f0;margin-bottom:0'>🎶 Resonance</h1>", unsafe_allow_html=True)
st.markdown(
    "<p style='color:#e2e8f0;margin-top:4px'>Tell us your vibe. We'll find your music.</p>",
    unsafe_allow_html=True,
)

# ──────────────────────────────────────────────
# SECTION 1 — VIBE PRESETS
# ──────────────────────────────────────────────
st.markdown("<div class='section-label'>START WITH A VIBE</div>", unsafe_allow_html=True)

preset_names = list(PRESETS.keys())
for row_start in (0, 4):
    cols = st.columns(4)
    for i, name in enumerate(preset_names[row_start:row_start + 4]):
        slug = slugify(name)
        with cols[i]:
            with st.container(key=f"preset_{slug}"):
                emoji = PRESET_EMOJIS[name]
                if st.button(f"{emoji}\n{name}", key=f"btn_preset_{slug}"):
                    p = PRESETS[name]
                    st.session_state.genre = p["genre"]
                    st.session_state.mood = p["mood"]
                    st.session_state.energy = p["energy"]
                    st.session_state.acoustic = p["acoustic"]
                    st.session_state.results = None
                    st.rerun()

# ──────────────────────────────────────────────
# SECTION 2 — ATTRIBUTE TILES
# ──────────────────────────────────────────────
st.divider()
st.markdown("<div class='section-label'>FINE-TUNE YOUR VIBE</div>", unsafe_allow_html=True)

# MOOD row
st.markdown("<div style='color:#cbd5e1;font-size:11px;margin-top:8px'>MOOD</div>", unsafe_allow_html=True)
mood_cols = st.columns(8)
for i, m in enumerate(MOODS):
    with mood_cols[i]:
        selected = st.session_state.mood == m
        label = f"{MOOD_EMOJIS[m]}\n{'✓ ' if selected else ''}{m}"
        if st.button(label, key=f"mood_{m}"):
            st.session_state.mood = None if selected else m
            st.session_state.results = None
            st.rerun()

# GENRE row
st.markdown("<div style='color:#cbd5e1;font-size:11px;margin-top:14px'>GENRE</div>", unsafe_allow_html=True)
genre_cols = st.columns(8)
for i, g in enumerate(GENRES):
    with genre_cols[i]:
        selected = st.session_state.genre == g
        label = f"{GENRE_EMOJIS[g]}\n{'✓ ' if selected else ''}{g}"
        if st.button(label, key=f"genre_{g}"):
            st.session_state.genre = None if selected else g
            st.session_state.results = None
            st.rerun()

# ENERGY row
st.markdown("<div style='color:#cbd5e1;font-size:11px;margin-top:14px'>ENERGY</div>", unsafe_allow_html=True)
energy_cols = st.columns(4)
for i, (label_text, value, key_name) in enumerate(ENERGY_LEVELS):
    with energy_cols[i]:
        selected = st.session_state.energy == value
        label = f"{'✓ ' if selected else ''}{label_text}"
        if st.button(label, key=f"energy_{key_name}"):
            st.session_state.energy = None if selected else value
            st.session_state.results = None
            st.rerun()

# SOUND row
st.markdown("<div style='color:#cbd5e1;font-size:11px;margin-top:14px'>SOUND</div>", unsafe_allow_html=True)
sound_cols = st.columns(2)
for i, (label_text, value) in enumerate(SOUND_OPTIONS):
    with sound_cols[i]:
        selected = st.session_state.acoustic == value
        label = f"{'✓ ' if selected else ''}{label_text}"
        if st.button(label, key=f"sound_{value}"):
            st.session_state.acoustic = None if selected else value
            st.session_state.results = None
            st.rerun()

# ──────────────────────────────────────────────
# SECTION 3 — FREE TEXT INPUT
# ──────────────────────────────────────────────
api_key_set = bool(os.getenv("GEMINI_API_KEY"))

st.divider()
if api_key_set:
    st.markdown("<div class='section-label'>OR DESCRIBE IT</div>", unsafe_allow_html=True)
    if st.session_state.parse_message:
        if st.session_state.parse_message_type == "error":
            st.error(st.session_state.parse_message)
        else:
            st.warning(st.session_state.parse_message)
    text = st.text_area(
        "vibe description",
        placeholder="Describe your vibe — e.g. 'something chill for late night studying'",
        key="vibe_text",
        label_visibility="collapsed",
    )
    st.markdown("<p style='color:#e2e8f0;font-size:13px;margin-top:4px'>Gemini will read this and fill in the tiles above automatically.</p>", unsafe_allow_html=True)
    if st.button("✨ Parse with AI", key="parse_btn"):
        if not text.strip():
            st.session_state.parse_message = "Type a vibe description first."
            st.session_state.parse_message_type = "warning"
            st.rerun()
        else:
            quota_hit = False
            with st.spinner("Reading your vibe..."):
                try:
                    profile = parse_profile_from_text(text)
                except QuotaExceededError:
                    profile = None
                    quota_hit = True
            if profile:
                energy_tile_values = [v for _, v, _ in ENERGY_LEVELS]
                st.session_state.genre = profile.favorite_genre if profile.favorite_genre in GENRES else None
                st.session_state.mood = profile.favorite_mood if profile.favorite_mood in MOODS else None
                st.session_state.energy = min(
                    energy_tile_values,
                    key=lambda t: abs(t - profile.target_energy),
                )
                st.session_state.acoustic = profile.likes_acoustic
                st.session_state.results = None
                st.session_state.parse_message = None
                st.session_state.parse_message_type = None
                st.rerun()
            elif quota_hit:
                st.session_state.parse_message = "API quota exceeded — the free tier allows 20 requests/day. Try again tomorrow or use the tiles manually."
                st.session_state.parse_message_type = "error"
                st.rerun()
            else:
                st.session_state.parse_message = "Couldn't parse that — try rephrasing or use the tiles instead."
                st.session_state.parse_message_type = "warning"
                st.rerun()
else:
    st.info("Add GEMINI_API_KEY to .env to enable AI text parsing.")

# ──────────────────────────────────────────────
# SECTION 4 — FIND MY MUSIC
# ──────────────────────────────────────────────
st.divider()

anything_selected = any([
    st.session_state.genre,
    st.session_state.mood,
    st.session_state.energy is not None,
    st.session_state.acoustic is not None,
])

if st.session_state.show_warning and not anything_selected:
    st.warning("Pick a vibe or select at least one option above.")

col_btn = st.columns([2, 1, 2])[1]
with col_btn:
    find_clicked = st.button("🎵 Find My Music", key="find_btn", use_container_width=True)

if find_clicked:
    if not anything_selected:
        st.session_state.show_warning = True
        st.rerun()
    else:
        st.session_state.show_warning = False
        songs = [Song(**row) for row in load_catalog()]
        user = UserProfile(
            favorite_genre=st.session_state.genre or "pop",
            favorite_mood=st.session_state.mood or "happy",
            target_energy=st.session_state.energy if st.session_state.energy is not None else 0.5,
            likes_acoustic=st.session_state.acoustic if st.session_state.acoustic is not None else False,
        )
        rec = Recommender(songs)
        top_songs = rec.recommend(user, k=5)
        scored = [(s, rec.score_song(user, s)[0]) for s in top_songs]
        with st.spinner("Finding your music..."):
            results = []
            for song, score in scored:
                explanation = generate_explanation(song, user, score) if api_key_set else None
                results.append((song, score, explanation))
        st.session_state.results = results
        st.rerun()

# ──────────────────────────────────────────────
# SECTION 5 — RESULTS
# ──────────────────────────────────────────────
if st.session_state.results:
    st.markdown("<div class='section-label'>YOUR TOP PICKS</div>", unsafe_allow_html=True)
    for rank, (song, score, explanation) in enumerate(st.session_state.results, 1):
        bar_pct = max(0, min(100, int((score / 5.0) * 100)))
        query = quote_plus(f"{song.artist} {song.title}")
        spotify_url = f"https://open.spotify.com/search/{query}"
        apple_url = f"https://music.apple.com/search?term={query}"
        youtube_url = f"https://music.youtube.com/search?q={query}"
        link_style = (
            "display:inline-block;padding:4px 12px;border-radius:20px;font-size:12px;"
            "font-weight:600;text-decoration:none;margin-right:8px;margin-top:8px;"
        )
        st.markdown(
            f"""
        <div class='result-card'>
          <div style='display:flex;justify-content:space-between;align-items:center'>
            <div>
              <span style='color:{SCORE_COLOR};font-size:16px;font-weight:bold'>#{rank}</span>
              <span style='color:#e2e8f0;font-size:16px;font-weight:bold;margin-left:8px'>{song.title}</span>
              <span style='color:#e2e8f0;margin-left:6px'>— {song.artist}</span>
            </div>
            <div style='color:{SCORE_COLOR};font-size:18px;font-weight:bold'>{score:.2f}</div>
          </div>
          <div class='score-bar-bg'>
            <div style='width:{bar_pct}%;height:6px;background:{SCORE_COLOR};border-radius:4px'></div>
          </div>
          <div style='margin:6px 0'>
            <span style='background:#1e2d3d;color:#ffffff;padding:2px 8px;border-radius:10px;font-size:11px;margin-right:4px'>{song.genre}</span>
            <span style='background:#1e2d3d;color:#ffffff;padding:2px 8px;border-radius:10px;font-size:11px;margin-right:4px'>{song.mood}</span>
            <span style='background:#1e2d3d;color:#ffffff;padding:2px 8px;border-radius:10px;font-size:11px'>energy {song.energy:.2f}</span>
          </div>
          <div style='color:#e2e8f0;font-size:13px;font-style:italic;margin-top:8px'>{explanation or ""}</div>
          <div style='margin-top:10px'>
            <a href='{spotify_url}' target='_blank' style='{link_style}background:#1DB954;color:#000;'>🎵 Spotify</a>
            <a href='{apple_url}' target='_blank' style='{link_style}background:#FC3C44;color:#fff;'>🍎 Apple Music</a>
            <a href='{youtube_url}' target='_blank' style='{link_style}background:#FF0000;color:#fff;'>▶ YouTube Music</a>
          </div>
        </div>
        """,
            unsafe_allow_html=True,
        )
