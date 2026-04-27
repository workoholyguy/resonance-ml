"""
Evaluation harness for the Resonance recommender.

Runs a fixed set of user profiles end-to-end through the deterministic
scoring engine and prints a pass/fail + summary report.

A profile "passes" when the #1 recommendation matches the user's favorite
genre AND its score is above a configured threshold. This is a coarse
sanity check, not a model-quality benchmark — its job is to fail loudly
if a refactor breaks the scoring contract.

Run:
    python -m scripts.eval
"""
from __future__ import annotations

import sys
import time
from dataclasses import dataclass

from src.recommender import Recommender, Song, UserProfile, load_songs


@dataclass
class Case:
    name: str
    profile: UserProfile
    expected_genre: str
    min_top_score: float = 3.0


CASES: list[Case] = [
    Case(
        "Late Night Study",
        UserProfile("lofi", "chill", 0.35, True),
        expected_genre="lofi",
        min_top_score=3.5,
    ),
    Case(
        "Gym Mode",
        UserProfile("rock", "intense", 0.90, False),
        expected_genre="rock",
        min_top_score=3.5,
    ),
    Case(
        "Good Morning",
        UserProfile("pop", "happy", 0.80, False),
        expected_genre="pop",
        min_top_score=3.5,
    ),
    Case(
        "Coffee Shop",
        UserProfile("jazz", "relaxed", 0.37, True),
        expected_genre="jazz",
        min_top_score=2.5,
    ),
    Case(
        "Edge Case (sad + high energy)",
        UserProfile("jazz", "sad", 0.95, True),
        expected_genre="jazz",
        min_top_score=1.5,
    ),
]


def main() -> int:
    songs = [Song(**row) for row in load_songs("data/songs.csv")]
    rec = Recommender(songs)

    passed = 0
    failed = 0
    print(f"\n=== Resonance Eval Harness — {len(CASES)} profiles ===\n")

    for case in CASES:
        t0 = time.perf_counter()
        top = rec.recommend(case.profile, k=5)
        top_score, _ = rec.score_song(case.profile, top[0])
        elapsed_ms = (time.perf_counter() - t0) * 1000

        genre_ok = top[0].genre == case.expected_genre
        score_ok = top_score >= case.min_top_score
        ok = genre_ok and score_ok

        status = "PASS" if ok else "FAIL"
        print(
            f"[{status}] {case.name:<32} "
            f"top={top[0].title!r:<28} "
            f"genre={top[0].genre:<10} "
            f"score={top_score:.2f}  "
            f"({elapsed_ms:.1f} ms)"
        )
        if not ok:
            if not genre_ok:
                print(f"        expected genre={case.expected_genre}, got {top[0].genre}")
            if not score_ok:
                print(f"        score {top_score:.2f} < threshold {case.min_top_score}")

        passed += int(ok)
        failed += int(not ok)

    print(f"\n=== {passed}/{len(CASES)} passed, {failed} failed ===\n")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
