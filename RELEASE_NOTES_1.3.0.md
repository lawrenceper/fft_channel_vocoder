# FFT Channel Vocoder 1.3.0

This release is all about making the vocoder sound more like a real human talking, and less like a robot that keeps cutting out.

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

### Configuration menu updates

`vocode -c` now has options 6 through 10 for the five new settings. Option 7 toggles the finalizer on and off each time you pick it. Exit and save has moved to option 11.

## Fixes and Housekeeping

Older `config.json` files that are missing the new settings now load fine. Any missing setting falls back to its default instead of crashing.

The package's internal version number was stuck at 0.1.0. It now correctly reports 1.3.0.

The help text and the configuration guide in the docs now describe the new settings.

## For Developers

New module `sibilance_detector.py` handles the s, t, sh detection and returns a per-sample mask.

`Carrier_Buffer` has a new `finalize(voice)` method that applies the white noise swap, and a `hiss_noise(length)` method that makes the high pass filtered noise. `sibilance_detector.hold_frames` adds the hold.

`midi_synth.fill_short_gaps(schedule)` holds notes through short gaps. `synthesize_carrier_wave` now takes an optional `voice` argument, which it uses to finalize the carrier.

New tests cover gap filling, sibilance detection, and the finalizer. The full suite has 90 passing tests.

## Upgrading

```bash
pip install --upgrade fft_channel_vocoder
```

No changes to your input files are needed. Heads up that MIDI outputs will sound different from 1.2.0 because gap filling and the finalizer are both on by default. Turn them off with `vocode -c` if you want the old sound back.
