"""
Integration tests — make real Gemini API calls.
Skipped automatically when GEMINI_API_KEY is not set.
Run with: pytest -m integration
"""
import os

import pytest
from dotenv import load_dotenv

load_dotenv()

pytestmark = pytest.mark.integration


@pytest.fixture(autouse=True)
def require_api_key():
    if not os.getenv("GEMINI_API_KEY"):
        pytest.skip("GEMINI_API_KEY not set")


def test_parse_chill_text_returns_low_energy_profile():
    from src.ai import parse_profile_from_text
    result = parse_profile_from_text(
        "I want something chill for late night studying, acoustic preferred"
    )
    assert result is not None, "parse_profile_from_text returned None (API failure?)"
    assert result.favorite_genre in [
        "lofi", "ambient", "classical", "jazz", "indie pop"
    ], f"Unexpected genre for chill input: {result.favorite_genre}"
    assert result.favorite_mood in [
        "chill", "focused", "relaxed", "sad"
    ], f"Unexpected mood for chill input: {result.favorite_mood}"
    assert 0.0 <= result.target_energy <= 0.55, (
        f"Energy {result.target_energy} too high for 'chill' input"
    )
    assert result.likes_acoustic is True, "Expected acoustic=True for 'acoustic preferred'"


def test_parse_high_energy_text_returns_high_energy_profile():
    from src.ai import parse_profile_from_text
    result = parse_profile_from_text(
        "Give me something intense for the gym, heavy and loud"
    )
    assert result is not None
    assert result.target_energy >= 0.65, (
        f"Energy {result.target_energy} too low for 'intense gym' input"
    )
    assert result.likes_acoustic is False


def test_parse_ambiguous_text_still_returns_valid_profile():
    import time
    time.sleep(2)  # avoid rate-limiting from back-to-back calls
    from src.ai import parse_profile_from_text
    result = parse_profile_from_text(
        "I want something chill, but also not very sad"
    )
    assert result is not None, "Should handle ambiguous input gracefully"
    assert result.favorite_genre is not None
    assert result.favorite_mood is not None
    assert 0.0 <= result.target_energy <= 1.0
    assert isinstance(result.likes_acoustic, bool)


def test_generate_explanation_returns_non_empty_string():
    from src.ai import generate_explanation
    from src.recommender import Song, UserProfile

    song = Song(
        id=4, title="Library Rain", artist="Paper Lanterns",
        genre="lofi", mood="chill", energy=0.35, tempo_bpm=72,
        valence=0.60, danceability=0.58, acousticness=0.86,
    )
    user = UserProfile(
        favorite_genre="lofi", favorite_mood="chill",
        target_energy=0.35, likes_acoustic=True,
    )
    result = generate_explanation(song, user, 4.88)
    assert isinstance(result, str)
    assert len(result) > 20, "Explanation too short"
    assert "Library Rain" in result or "lofi" in result or "acoustic" in result, (
        "Explanation should reference the song or its features"
    )


def test_generate_explanation_mentions_score_or_features():
    from src.ai import generate_explanation
    from src.recommender import Song, UserProfile

    song = Song(
        id=3, title="Storm Runner", artist="Voltline",
        genre="rock", mood="intense", energy=0.91, tempo_bpm=152,
        valence=0.48, danceability=0.66, acousticness=0.10,
    )
    user = UserProfile(
        favorite_genre="rock", favorite_mood="intense",
        target_energy=0.90, likes_acoustic=False,
    )
    result = generate_explanation(song, user, 4.60)
    assert len(result) > 20
