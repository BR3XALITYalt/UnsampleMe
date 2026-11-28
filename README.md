# UnsampleMe

UnsampleMe is an open-source audio analysis tool for investigating how a musical sample may have been used inside a finished track.

The first prototype compares a known source recording against a song and ranks likely placements, including tempo-scaled versions. It produces a JSON match report that can later feed a chop-map editor.

## Current status

Early prototype. It does **not** automatically recover an exact sampler project or prove that a detected match was used in the song. Processing, layering, and similar musical material can affect results.

## Requirements

- Python 3.10 or newer
- FFmpeg (recommended for reading more audio formats)

## Installation

On Windows Command Prompt:

```bat
git clone https://github.com/BR3XALITYalt/UnsampleMe.git & cd UnsampleMe & python -m pip install -e .
```

Or install from an already-cloned repository:

```bash
python -m pip install -e .
```

## Usage

```bash
unsampleme source.wav finished_track.wav --output matches.json
```

Or run as a Python module:

```bash
python -m unsampleme source.wav finished_track.wav --output matches.json
```

Options:

```text
--top 10                 Number of match candidates to report
--tempo-min 0.80          Lowest playback-speed ratio to test
--tempo-max 1.25          Highest playback-speed ratio to test
--tempo-steps 19          Number of tempo ratios to test
--min-score 0.55          Minimum normalized feature similarity
--output matches.json     Output JSON path
```

A ratio above `1.0` means the source is played faster; below `1.0` means slower. The reported track times are approximate feature-alignment positions, not sample-accurate boundaries.

## Output

The JSON report contains the source and track paths, analysis settings, and ranked candidate placements with track start/end times, playback-speed ratio, and similarity score.

## Roadmap

- [x] Source-to-track placement search
- [x] JSON report
- [ ] Detect likely slice boundaries
- [ ] Group repeated chops and estimate chop order
- [ ] Export a visual chop map and MIDI
- [ ] Export candidate slices for a DAW

## License

GPL-3.0. See [LICENSE](LICENSE).
