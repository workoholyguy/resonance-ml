BG = "#0d1117"
SURFACE = "#111827"
TEXT = "#e2e8f0"
MUTED = "#94a3b8"
SCORE_COLOR = "#4cc9f0"

PRESET_COLORS = {
    "Late Night Study": ("#0d2b1a", "#0a1f14", "#52b788", "#52b788"),
    "Gym Mode":         ("#2b0d0d", "#1f0a0a", "#ef4444", "#ef4444"),
    "Good Morning":     ("#2b2000", "#1f1800", "#fbbf24", "#fbbf24"),
    "Night Drive":      ("#1a0d2b", "#12091f", "#a78bfa", "#a78bfa"),
    "Coffee Shop":      ("#2b1a00", "#1f1200", "#f59e0b", "#f59e0b"),
    "Party Time":       ("#2b1400", "#1f0e00", "#f97316", "#f97316"),
    "Rainy Day":        ("#0d1a2b", "#0a1220", "#60a5fa", "#60a5fa"),
    "Weekend Chill":    ("#0d2b2b", "#0a1f1f", "#2dd4bf", "#2dd4bf"),
}

MOOD_COLORS = {
    "chill":    "#52b788",
    "happy":    "#fbbf24",
    "intense":  "#ef4444",
    "focused":  "#4cc9f0",
    "sad":      "#60a5fa",
    "energetic":"#f97316",
    "romantic": "#f472b6",
    "moody":    "#a78bfa",
}

GENRE_COLORS = {
    "lofi":       "#52b788",
    "pop":        "#fbbf24",
    "rock":       "#ef4444",
    "jazz":       "#f59e0b",
    "hip-hop":    "#a78bfa",
    "ambient":    "#2dd4bf",
    "classical":  "#60a5fa",
    "electronic": "#f97316",
}

ENERGY_COLORS = {
    "Low":        "#60a5fa",
    "Medium-Low": "#52b788",
    "Medium":     "#fbbf24",
    "High":       "#ef4444",
}

CSS = """
#MainMenu, footer, header { visibility: hidden; }

.stApp { background-color: #0d1117; }

.stButton > button {
    background-color: #111827;
    color: #ffffff;
    border: 1px solid #1e2d3d;
    border-radius: 10px;
    padding: 10px 16px;
    font-size: 13px;
    font-weight: 600;
    width: 100%;
    transition: all 0.15s ease;
}
.stButton > button:hover {
    border-color: #e2e8f0;
    color: #e2e8f0;
}

.section-label {
    color: #e2e8f0;
    font-size: 11px;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-bottom: 8px;
}

.result-card {
    background: #111827;
    border-radius: 10px;
    padding: 16px;
    margin-bottom: 10px;
    border-left: 3px solid #4cc9f0;
}

.score-bar-bg {
    background: #1e2d3d;
    border-radius: 4px;
    height: 6px;
    margin: 6px 0;
}
"""


def inject_css() -> None:
    import streamlit as st
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)
