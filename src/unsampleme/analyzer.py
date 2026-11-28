"""Find likely placements of a source recording inside a finished track."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import librosa
import numpy as np
from scipy.signal import correlate


def _features(path: str | Path, sr: int, hop_length: int) -> np.ndarray:
    """Return frame-normalized chroma features for an audio file."""
    y, _ = librosa.load(path, sr=sr, mono=True)
    if y.size == 0:
        raise ValueError(f"Audio file is empty: {path}")

    chroma = librosa.feature.chroma_stft(
        y=y,
        sr=sr,
        hop_length=hop_length,
        n_fft=4096,
        tuning=None,
    )
    # Remove overall loudness from each frame; compare pitch-class content.
    norms = np.linalg.norm(chroma, axis=0, keepdims=True)
    return chroma / np.maximum(norms, 1e-8)


def find_matches(
    source_path: str | Path,
    track_path: str | Path,
    *,
    top: int = 10,
    tempo_min: float = 0.80,
    tempo_max: float = 1.25,
    tempo_steps: int = 19,
    min_score: float = 0.55,
    sr: int = 22050,
    hop_length: int = 512,
) -> dict[str, Any]:
    """Search the track for tempo-scaled feature matches of the source.

    tempo_ratio > 1 means faster playback. This is a coarse chroma search;
    it is intended to rank hypotheses, not recover exact audio boundaries.
    """
    if top < 1:
        raise ValueError("top must be at least 1")
    if tempo_steps < 1:
        raise ValueError("tempo_steps must be at least 1")
    if not (0 < tempo_min <= tempo_max):
        raise ValueError("tempo range must satisfy 0 < tempo_min <= tempo_max")

    source = _features(source_path, sr, hop_length)
    track = _features(track_path, sr, hop_length)
    source_frames = source.shape[1]
    track_frames = track.shape[1]

    if source_frames < 2:
        raise ValueError("Source audio is too short for analysis")
    if track_frames < 2:
        raise ValueError("Track audio is too short for analysis")

    ratios = np.linspace(tempo_min, tempo_max, tempo_steps)
    candidates: list[dict[str, float]] = []

    for ratio in ratios:
        # Faster playback shortens the source in track-time.
        query_len = max(2, int(round(source_frames / float(ratio))))
        if query_len > track_frames:
            continue

        positions = np.linspace(0, source_frames - 1, query_len)
        query = np.vstack([
            np.interp(positions, np.arange(source_frames), source[channel])
            for channel in range(source.shape[0])
        ])
        query_norm = np.linalg.norm(query, axis=0, keepdims=True)
        query = query / np.maximum(query_norm, 1e-8)

        # FFT-based valid correlation avoids the quadratic cost of a naive
        # sliding dot product for long samples and full songs.
        scores = np.zeros(track_frames - query_len + 1, dtype=np.float64)
        for channel in range(query.shape[0]):
            valid = correlate(track[channel], query[channel], mode="valid", method="fft")
            scores += valid

        # Each frame's chroma vector has unit length. The summed channel
        # products are therefore already one dot product per frame; divide
        # by the number of frames only, not by the 12 feature channels again.
        scores /= query_len
        scores = np.clip(scores, -1.0, 1.0)

        # Keep local peaks for this tempo ratio.
        if scores.size == 1:
            peak_indices = np.array([0])
        else:
            peak_mask = np.ones(scores.size, dtype=bool)
            peak_mask[1:] &= scores[1:] >= scores[:-1]
            peak_mask[:-1] &= scores[:-1] > scores[1:]
            peak_indices = np.flatnonzero(peak_mask)
            if peak_indices.size == 0:
                peak_indices = np.array([int(np.argmax(scores))])

        # A modest per-tempo shortlist keeps the final candidate set bounded.
        best = peak_indices[np.argsort(scores[peak_indices])[-max(top * 3, 10):]]
        for start_frame in best:
            score = float(scores[start_frame])
            if score < min_score:
                continue
            start_sec = float(start_frame * hop_length / sr)
            duration_sec = float(query_len * hop_length / sr)
            candidates.append({
                "track_start_seconds": start_sec,
                "track_end_seconds": start_sec + duration_sec,
                "source_duration_seconds": float(source_frames * hop_length / sr),
                "tempo_ratio": float(ratio),
                "similarity": score,
            })

    candidates.sort(key=lambda item: item["similarity"], reverse=True)

    # Suppress overlapping near-duplicates across neighboring tempo ratios.
    selected: list[dict[str, float]] = []
    for candidate in candidates:
        start = candidate["track_start_seconds"]
        end = candidate["track_end_seconds"]
        if any(
            max(start, item["track_start_seconds"])
            < min(end, item["track_end_seconds"])
            for item in selected
        ):
            continue
        selected.append(candidate)
        if len(selected) >= top:
            break

    return {
        "format": "unsampleme-match-report",
        "version": 1,
        "source": str(source_path),
        "track": str(track_path),
        "analysis": {
            "feature": "normalized chroma STFT",
            "sample_rate": sr,
            "hop_length": hop_length,
            "tempo_min": tempo_min,
            "tempo_max": tempo_max,
            "tempo_steps": tempo_steps,
            "minimum_similarity": min_score,
        },
        "matches": selected,
        "note": "Matches are approximate hypotheses. Similarity does not prove sample usage.",
    }
