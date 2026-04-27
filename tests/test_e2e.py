"""
End-to-end tests for the Resonance Streamlit app.
Tests session state, button interactions, and result generation
using Streamlit's AppTest framework (no browser required).
"""
from unittest.mock import MagicMock, patch

import pytest
from streamlit.testing.v1 import AppTest


def _fresh_app() -> AppTest:
    at = AppTest.from_file("app.py", default_timeout=15)
    at.run()
    return at


def _make_fake_client(response_text=None, side_effect=None):
    """Build a mock google.genai client."""
    fake_response = MagicMock()
    fake_response.text = response_text or ""

    fake_client = MagicMock()
    if side_effect:
        fake_client.models.generate_content.side_effect = side_effect
    else:
        fake_client.models.generate_content.return_value = fake_response
    return fake_client


# ─────────────────────────────────────────────
# App load
# ─────────────────────────────────────────────

def test_app_loads_without_error():
    at = _fresh_app()
    assert not at.exception, f"App raised: {at.exception}"


def test_app_title_is_resonance():
    at = _fresh_app()
    found = any("Resonance" in e.value for e in at.markdown)
    assert found, "Expected 'Resonance' in page markup"


# ─────────────────────────────────────────────
# Session state initializes correctly
# ─────────────────────────────────────────────

def test_initial_session_state_is_none():
    at = _fresh_app()
    assert at.session_state.genre is None
    assert at.session_state.mood is None
    assert at.session_state.energy is None
    assert at.session_state.acoustic is None
    assert at.session_state.results is None
    assert at.session_state.show_warning is False


# ─────────────────────────────────────────────
# Vibe preset cards
# ─────────────────────────────────────────────

def test_preset_late_night_study_fills_all_fields():
    at = _fresh_app()
    at.button(key="btn_preset_late_night_study").click().run()
    assert at.session_state.genre == "lofi"
    assert at.session_state.mood == "chill"
    assert at.session_state.energy == 0.35
    assert at.session_state.acoustic is True


def test_preset_gym_mode_fills_all_fields():
    at = _fresh_app()
    at.button(key="btn_preset_gym_mode").click().run()
    assert at.session_state.genre == "rock"
    assert at.session_state.mood == "intense"
    assert at.session_state.energy == 0.90
    assert at.session_state.acoustic is False


def test_preset_resets_previous_results():
    at = _fresh_app()
    at.session_state.results = [("fake", 5.0, "explanation")]
    at.button(key="btn_preset_late_night_study").click().run()
    assert at.session_state.results is None


# ─────────────────────────────────────────────
# Attribute tiles
# ─────────────────────────────────────────────

def test_mood_tile_sets_mood():
    at = _fresh_app()
    at.button(key="mood_chill").click().run()
    assert at.session_state.mood == "chill"


def test_genre_tile_sets_genre():
    at = _fresh_app()
    at.button(key="genre_lofi").click().run()
    assert at.session_state.genre == "lofi"


def test_energy_tile_sets_energy():
    at = _fresh_app()
    at.button(key="energy_Low").click().run()
    assert at.session_state.energy == 0.20


def test_sound_tile_sets_acoustic_true():
    at = _fresh_app()
    at.button(key="sound_True").click().run()
    assert at.session_state.acoustic is True


def test_sound_tile_sets_acoustic_false():
    at = _fresh_app()
    at.button(key="sound_False").click().run()
    assert at.session_state.acoustic is False


def test_tile_deselects_on_second_click():
    at = _fresh_app()
    at.button(key="mood_chill").click().run()
    assert at.session_state.mood == "chill"
    at.button(key="mood_chill").click().run()
    assert at.session_state.mood is None


def test_preset_overrides_manual_tile_selection():
    at = _fresh_app()
    at.button(key="mood_happy").click().run()
    assert at.session_state.mood == "happy"
    at.button(key="btn_preset_late_night_study").click().run()
    assert at.session_state.mood == "chill"


# ─────────────────────────────────────────────
# Find My Music — validation
# ─────────────────────────────────────────────

def test_find_music_with_nothing_selected_shows_warning():
    at = _fresh_app()
    at.button(key="find_btn").click().run()
    assert at.session_state.show_warning is True
    assert len(at.warning) > 0


def test_find_music_warning_clears_after_selection():
    at = _fresh_app()
    at.button(key="find_btn").click().run()
    assert at.session_state.show_warning is True
    at.button(key="mood_chill").click().run()
    with patch("src.ai.generate_explanation", return_value="Good match."):
        at.button(key="find_btn").click().run()
    assert at.session_state.show_warning is False


# ─────────────────────────────────────────────
# Find My Music — results
# ─────────────────────────────────────────────

def test_find_music_with_preset_returns_5_results():
    at = _fresh_app()
    at.button(key="btn_preset_late_night_study").click().run()
    with patch("src.ai.generate_explanation", return_value="Great acoustic lofi match."):
        at.button(key="find_btn").click().run()
    assert at.session_state.results is not None
    assert len(at.session_state.results) == 5


def test_find_music_results_contain_song_score_explanation():
    at = _fresh_app()
    at.button(key="btn_preset_good_morning").click().run()
    with patch("src.ai.generate_explanation", return_value="Upbeat morning energy."):
        at.button(key="find_btn").click().run()
    song, score, explanation = at.session_state.results[0]
    assert hasattr(song, "title")
    assert 0.0 <= score <= 5.0
    assert isinstance(explanation, str)


def test_find_music_results_are_sorted_descending():
    at = _fresh_app()
    at.button(key="btn_preset_gym_mode").click().run()
    with patch("src.ai.generate_explanation", return_value="High energy match."):
        at.button(key="find_btn").click().run()
    scores = [score for _, score, _ in at.session_state.results]
    assert scores == sorted(scores, reverse=True)


def test_find_music_with_only_mood_selected():
    at = _fresh_app()
    at.button(key="mood_sad").click().run()
    with patch("src.ai.generate_explanation", return_value="Melancholic match."):
        at.button(key="find_btn").click().run()
    assert at.session_state.results is not None
    assert len(at.session_state.results) == 5


# ─────────────────────────────────────────────
# AI text parsing
# ─────────────────────────────────────────────

def test_parse_button_fills_tiles_on_success():
    at = _fresh_app()
    parsed_profile = MagicMock()
    parsed_profile.favorite_genre = "lofi"
    parsed_profile.favorite_mood = "chill"
    parsed_profile.target_energy = 0.35
    parsed_profile.likes_acoustic = True

    at.text_area(key="vibe_text").set_value("chill studying vibes")
    with patch("src.ai.parse_profile_from_text", return_value=parsed_profile):
        at.button(key="parse_btn").click().run()

    assert at.session_state.genre == "lofi"
    assert at.session_state.mood == "chill"
    assert at.session_state.energy == 0.35
    assert at.session_state.acoustic is True


def test_parse_button_shows_warning_on_failure():
    at = _fresh_app()
    at.text_area(key="vibe_text").set_value("some text")
    with patch("src.ai.parse_profile_from_text", return_value=None):
        at.button(key="parse_btn").click().run()
    assert len(at.warning) > 0
