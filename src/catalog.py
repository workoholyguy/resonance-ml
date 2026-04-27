from src.lastfm import fetch_top_tracks
from src.ai import infer_song_features_batch

CATALOG_GENRES = [
    "lofi", "pop", "rock", "jazz", "hip-hop",
    "ambient", "classical", "electronic", "synthwave", "reggae",
]


def build_catalog(limit_per_genre: int = 5) -> list[dict]:
    """Fetch real tracks from Last.fm and infer their features via Gemini."""
    catalog = []
    song_id = 1

    for genre in CATALOG_GENRES:
        tracks = fetch_top_tracks(tag=genre, limit=limit_per_genre)
        if not tracks:
            continue

        features_list = infer_song_features_batch(tracks, genre)

        for track, features in zip(tracks, features_list):
            catalog.append({
                "id":           song_id,
                "title":        track["name"],
                "artist":       track["artist"],
                "genre":        genre,
                "mood":         features["mood"],
                "energy":       features["energy"],
                "tempo_bpm":    features["tempo_bpm"],
                "valence":      features["valence"],
                "danceability": features["danceability"],
                "acousticness": features["acousticness"],
            })
            song_id += 1

    return catalog
