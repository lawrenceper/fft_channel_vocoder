# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## About the Project

FFT Channel Vocoder is a Python vocoder created by a visually impaired coder, audio tinkerer, and musician, released under the MIT license and published on PyPI as `fft_channel_vocoder`. It is CLI first with no GUI, by design, so it stays fully accessible to screen readers. User documentation lives in `docs/`, design rationale in `design/design.md`, and the signal processing deep dive in `design/algorithm.md`.

## Commands

The project uses uv (build backend `uv_build`, lockfile `uv.lock`, a `dev` dependency group containing pytest). Source lives under `src/fft_channel_vocoder/`.

```bash
uv sync                                   # install runtime and dev dependencies into .venv
uv run pytest                             # run the full test suite
uv run pytest tests/test_fft.py           # run one test file
uv run pytest tests/test_fft.py::test_trim_truncates_to_shortest_length   # run one test
uv run vocode                             # run the vocoder (console script -> cli.cli)
uv run vocode -c                          # interactive configuration menu
uv run vocode -h                          # help text
uv run python -m fft_channel_vocoder      # same as vocode
uv build                                  # build sdist and wheel
```

There is no linter or formatter configured. Publishing to PyPI happens through `.github/workflows/python-publish.yml` when a GitHub release is published.

`vocode` must be run from a directory that contains an `input/` folder; it writes results into `output/` in that same directory.

## Architecture

### Pipeline (main.py)

`main.main()` discovers numbered input files with the `files_exist` generator, which yields `name1.ext`, `name2.ext`, and so on, and stops at the first missing number (so `voice4.wav` is never reached if `voice3.wav` is absent). For every `voiceN.wav` it runs, in order: every `melodyN.mid` carrier (synthesized by `midi_synth`), every `synthN.wav` carrier (loaded directly), every `scaleN.txt` carrier (pitch-corrected synthesis via `pitch_corrector` and `scale_synth`), an SFZ instrument build (only when the voice is 10 seconds or shorter, vocoding all 128 MIDI notes via `sfz_instrument` and `sfz`), and finally a stereo whisper track made by vocoding the voice twice against independent white noise. Output names follow `{voice_name}_{carrier_name}.wav`.

Scale files contain one note class per line, plus optional `min_freq=` and `max_freq=` lines (defaults 50 and 500 Hz), parsed by `main.load_scale`.

### Vocoder core (fft.py)

`fft.vocode(voice, carrier)` validates both arrays with `clean_audio.audio_check` (must be mono, non-empty numpy arrays), trims both to the shorter length, takes STFTs with scipy, extracts a smoothed spectral envelope from each (frequency-dependent Gaussian blur, heavier at low frequencies), applies asymmetric attack and release smoothing over time to the voice envelope, spectrally whitens the carrier by dividing by its own envelope, multiplies by the voice envelope, and resynthesizes with the carrier's phase.

### Carrier generation (buffers.py, midi_synth.py, scale_synth.py)

`buffers.Carrier_Buffer` is the shared carrier builder used by MIDI, scale, and SFZ synthesis (bandlimited sawtooth plus pink noise). Its `finalize(voice)` method is the sibilance finalizer: it uses `sibilance_detector.sibilance_mask` on the voice to mix highpassed white noise into the carrier wherever the voice has sibilant consonants, so "s" and "t" sounds survive vocoding. `midi_synth.fill_short_gaps` stretches notes across gaps shorter than `note_gap_fill_seconds` so the carrier does not drop out between legato notes.

### Audio I/O and cleaning (clean_io.py, clean_audio.py)

All file loading and saving goes through `clean_io`. `load` reads with soundfile and runs `clean_audio.clean`, which resamples to the configured sample rate, converts to mono float32, and normalizes. `save` cleans again (keeping stereo) and writes 32-bit float WAV, or 16-bit PCM when `convert_16bit=True` (used for SFZ samples).

### Configuration (config.py, configure_program.py)

`config.py` loads `config.json` from inside the package directory, creating it from `DEFAULT_CONFIG` on first import, and merges defaults under the saved values so older files missing new keys still work. `config.json` is gitignored. Values are exposed as module-level constants and are read at import time by the other modules (for example `fft.py` computes `fft_size = 2**vocoder_fft_size` when imported), so a config change only takes effect in a fresh process. `vocoder_fft_size` and `pitch_correct_fft_size` are powers of two (an exponent, not a sample count). Note that `fft.py` currently hardcodes its hop as `fft_size // 4` rather than reading `vocoder_hop`. When adding a config key, add it to `DEFAULT_CONFIG`, export it in `config.py`, and add it to the menu in `configure_program.py`.

`README.md` and `docs/05-configuration.md` may lag behind `DEFAULT_CONFIG`; treat `config.py` as the source of truth.

### Tests

Tests in `tests/` mirror the modules one file per module and build synthetic audio with numpy and `tmp_path` rather than relying on files in `input/`.

## Coding Style

Prefer short, tiny functions of no more than 10 lines each; the exception is complex conditionals that need more code. Keep code modular, with each file focused on one specific task. If a module consists of a class, that module should contain only that class and nothing else. Use variable names without abbreviations unless the term is widely understood by beginner to intermediate Python coders. A name like `ai_model` is fine, but `dsp_pipeline` should be `digital_signal_processing_pipeline`.

## Working With the Author

The author reads code only by listening to a screen reader. Sometimes they write code on their own and need help correcting typos, since finding bugs from ambiguous tracebacks by ear is tedious. Other times you will build a part of the tool together. Always explain every code change in prose rather than relying on a visual diff.
