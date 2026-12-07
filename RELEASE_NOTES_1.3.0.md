# FFT Channel Vocoder 1.3.0

This release is all about making the vocoder sound more like a real human talking, and less like a robot that keeps cutting out. It also opens the vocoder up to developers with a brand new Python API, so you can use it inside your own scripts, effects chains, and apps.

## What's New

### No more gaps between close MIDI notes

Before, if two notes in your MIDI melody had even a tiny bit of space between them, the carrier went completely silent, and your vocoded voice dropped out right in the middle of a word. Now, when the gap is short, the previous note just keeps holding until the next note kicks in. Chords work too, every note in the chord holds through the gap. Longer gaps are left alone, so the intentional rests in your melody still sound like rests.

You control how short counts as "short" with the new `note_gap_fill_seconds` setting. The default is half a second. Set it to 0 to turn this off.

### The Finalizer: white noise for s, t, and sh sounds

Real voices make sounds like s, t, sh, ch, f, and z with air noise, not with pitch. A classic vocoder feeds those through a pitched synth, which is why they come out mushy or buzzy. The new finalizer listens to your voice, finds those hissy consonants, and smoothly crossfades the carrier to white noise right while they happen. The result is crisper, more understandable speech.

It works by checking how much of the sound's energy sits above 3000 Hz. Hissy sounds are mostly high energy, vowels are mostly low. Quiet background hiss is ignored by a built-in loudness gate. The switch to noise uses a short crossfade, so there are no clicks.

The finalizer runs on MIDI melodies and scale file carriers. Synth wave files you supply yourself are not changed.

It is optional, and on by default. Two new settings control it:

`finalizer_enabled` turns it on or off. Set it to false if you want the classic robot sound.

`sibilance_threshold` sets how hissy a sound has to be to count, from 0 to 1. Lower catches more consonants, higher catches only the strongest hisses. The default is 0.4.

`sibilance_hold_seconds` keeps the noise on for a moment after each hiss ends, like the hold knob on a noise gate, so it doesn't flicker on and off during a long s. The default is 0.02, which is 20 milliseconds.

`finalizer_highpass_frequency` cuts the low end out of the noise, because real s, t, and sh sounds live up high. Without it, the noise had a rumbly low whoosh. The default is 2000 Hz.

### A Python API for developers

You can now use the vocoder as a library from your own Python code, through the new `fft_channel_vocoder.api` module. No `input/` or `output/` folders required.

It comes in two flavors. Data functions take numpy arrays and give back numpy arrays without touching the disk, which is perfect if you are building your own processor or mixing results in memory. File functions take file paths, do the loading and saving for you, and create the output folder if it is missing.

The data functions are `vocode`, `vocode_with_midi`, `vocode_with_scale`, `whisper`, and `build_sfz_instrument`. The file functions are `vocode_files`, `vocode_midi_file`, `vocode_scale_file`, `whisper_file`, and `build_sfz_instrument_from_file`.

Input audio can be mono or stereo, at any sample rate. Just tell the API the sample rate and it resamples for you. Results come back as mono float32 at `api.OUTPUT_SAMPLE_RATE`, except whisper, which is stereo. `vocode_with_midi` even accepts a `mido.MidiFile` object, so you can generate melodies in code without saving a MIDI file first.

```python
import soundfile as sf
from fft_channel_vocoder import api

voice, voice_rate = sf.read("voice.wav")
result = api.vocode_with_midi(voice, "melody.mid", voice_sample_rate=voice_rate)
sf.write("vocoded.wav", result, api.OUTPUT_SAMPLE_RATE)
```

The full guide, with every function and a bunch of examples, is in the Python API section of `docs/06-advanced-usage.md`.

### Progress messages now use logging

The vocoder now reports progress through Python's standard `logging` module instead of `print`. When you use it as a library it stays totally quiet unless you turn logging on, so it won't clutter your app's output. The `vocode` command still shows you what it is working on, exactly like before. The noisy MIDI debug numbers (total duration, sample count, bytes needed) moved to the debug level, so the command line output is cleaner.

### Configuration menu updates

`vocode -c` now has options 6 through 10 for the five new settings. Option 7 toggles the finalizer on and off each time you pick it. Exit and save has moved to option 11.

## Fixes and Housekeeping

Older `config.json` files that are missing the new settings now load fine. Any missing setting falls back to its default instead of crashing.

The package's internal version number was stuck at 0.1.0. It now correctly reports 1.3.0.

The help text and the configuration guide in the docs now describe the new settings.

The Python API section of the docs was rewritten from scratch. The old examples used functions that did not actually exist, so they now use the real API, and every example was run to make sure it works.

The docs and README now list the correct defaults (48000 Hz sample rate, FFT size 11, pitch correction hop 8) and explain how to find your `config.json` file.

Fixed a "carier" typo in a progress message.

## For Developers

New module `sibilance_detector.py` handles the s, t, sh detection and returns a per-sample mask.

`Carrier_Buffer` has a new `finalize(voice)` method that applies the white noise swap, and a `hiss_noise(length)` method that makes the high pass filtered noise. `sibilance_detector.hold_frames` adds the hold.

`midi_synth.fill_short_gaps(schedule)` holds notes through short gaps. `synthesize_carrier_wave` now takes an optional `voice` argument, which it uses to finalize the carrier.

New module `api.py` is the public library entry point described above, with its own tests in `tests/test_api.py`.

The package now attaches a `NullHandler` to its logger, following the standard library convention, and each module logs through `logging.getLogger(__name__)`.

New tests cover the API, gap filling, sibilance detection, and the finalizer. The full suite has 101 passing tests.

## Upgrading

```bash
pip install --upgrade fft_channel_vocoder
```

No changes to your input files are needed. Heads up that MIDI outputs will sound different from 1.2.0 because gap filling and the finalizer are both on by default. Turn them off with `vocode -c` if you want the old sound back.
