from unittest.mock import MagicMock, patch

from src.ai import generate_explanation, parse_profile_from_text
from src.recommender import Song, UserProfile


def _mock_client(response_text=None, side_effect=None):
    fake_response = MagicMock()
    fake_response.text = response_text or ""
    fake_client = MagicMock()
    if side_effect:
        fake_client.models.generate_content.side_effect = side_effect
    else:
        fake_client.models.generate_content.return_value = fake_response
    return fake_client


def test_parse_profile_returns_valid_userprofile():
    json_response = '{"genre": "lofi", "mood": "chill", "energy": 0.35, "acoustic": true}'
    with patch("src.ai._make_client", return_value=_mock_client(response_text=json_response)):
        result = parse_profile_from_text("something chill for studying")

    assert isinstance(result, UserProfile)
    assert result.favorite_genre == "lofi"
    assert result.favorite_mood == "chill"
    assert result.target_energy == 0.35
    assert result.likes_acoustic is True


def test_parse_profile_returns_none_on_api_error():
    with patch("src.ai._make_client", return_value=_mock_client(side_effect=Exception("API error"))):
        result = parse_profile_from_text("anything")
    assert result is None


def test_parse_profile_returns_none_when_no_key():
    with patch("src.ai._make_client", return_value=None):
        result = parse_profile_from_text("something chill")
    assert result is None


def test_generate_explanation_returns_string():
    song = Song(
        id=2, title="Midnight Coding", artist="LoRoom",
        genre="lofi", mood="chill", energy=0.42, tempo_bpm=78,
        valence=0.56, danceability=0.62, acousticness=0.71,
    )
    user = UserProfile(
        favorite_genre="lofi", favorite_mood="chill",
        target_energy=0.4, likes_acoustic=True,
    )
    with patch("src.ai._make_client", return_value=_mock_client(response_text="Great lofi match.")):
        result = generate_explanation(song, user, score=4.5)
    assert result == "Great lofi match."


def test_generate_explanation_fallback_on_error():
    song = Song(
        id=2, title="Midnight Coding", artist="LoRoom",
        genre="lofi", mood="chill", energy=0.42, tempo_bpm=78,
        valence=0.56, danceability=0.62, acousticness=0.71,
    )
    user = UserProfile(
        favorite_genre="lofi", favorite_mood="chill",
        target_energy=0.4, likes_acoustic=True,
    )
    with patch("src.ai._make_client", return_value=_mock_client(side_effect=Exception("API error"))):
        result = generate_explanation(song, user, score=4.5)
    assert isinstance(result, str)
    assert len(result) > 0
    assert "Midnight Coding" in result


def test_generate_explanation_fallback_when_no_key():
    song = Song(
        id=2, title="Midnight Coding", artist="LoRoom",
        genre="lofi", mood="chill", energy=0.42, tempo_bpm=78,
        valence=0.56, danceability=0.62, acousticness=0.71,
    )
    user = UserProfile(
        favorite_genre="lofi", favorite_mood="chill",
        target_energy=0.4, likes_acoustic=True,
    )
    with patch("src.ai._make_client", return_value=None):
        result = generate_explanation(song, user, score=4.5)
    assert "Midnight Coding" in result
