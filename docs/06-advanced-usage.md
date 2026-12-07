# Advanced Usage Guide

Explore advanced workflows, batch processing, and custom Python usage.

## Table of Contents

1. [Batch Processing](#batch-processing)
2. [Python API](#python-api)
3. [Custom Workflows](#custom-workflows)
4. [Integration with DAWs](#integration-with-daws)
5. [Advanced Audio Techniques](#advanced-audio-techniques)

---

## Batch Processing

Process hundreds of files automatically without manual intervention.

### Large File Sets

The vocoder automatically processes all files in the `input/` folder:

```
input/
    voice_male_1.wav
    voice_male_2.wav
    voice_male_3.wav
    melody_1.mid
    melody_2.mid
    melody_3.mid
    synth_lead.wav
    synth_bass.wav
    synth_pad.wav
```

Running `vocode` processes:
- `voice_male_1` × all carriers (3 MIDI + 3 synth = 6 outputs)
- `voice_male_2` × all carriers (6 outputs)
- `voice_male_3` × all carriers (6 outputs)
- **Total**: 18 output files generated

**Processing order**: Deterministic (alphabetical by voice, then carrier)

### Organizing Batch Projects

For large batches, organize hierarchically:

```
batch-project/
    input/
        vocals/
            singer_1.wav
            singer_2.wav
        midi/
            melody.mid
            bass.mid
        synth/
            pad.wav
    output/
    log.txt (your notes)
```

**Note**: The vocoder expects files directly in `input/`, not subdirectories. For organizing batches:

**Option A: Symlink approach** (macOS/Linux)
```bash
cd input
ln -s ../vocals/*.wav .
ln -s ../midi/*.mid .
ln -s ../synth/*.wav .
vocode
```

**Option B: Copy files**
```bash
cp vocals/* input/
cp midi/* input/
cp synth/* input/
vocode
```

**Option C: Run multiple projects separately**
```bash
# Project 1: Singer A with all melodies
cd project-singer-a
vocode
cd ../project-singer-b
vocode
```

### Monitoring Large Batches

For multi-hour processing:

```bash
# Start in background, log output
vocode > batch_log.txt 2>&1 &

# Check progress periodically
tail -f batch_log.txt

# Check if finished
ls -lh output/ | wc -l
```

### Estimated Processing Times

| Input Size | Example | Processing Time |
|-----------|---------|-----------------|
| 3 voices × 5 carriers | 15 total | ~10 minutes |
| 10 voices × 10 carriers | 100 total | ~60 minutes |
| 20 voices × 20 carriers | 400 total | ~5 hours |

(On modern CPU, estimate: 1-2 minutes per output file at 96 kHz)

---

## Python API

New in 1.3.0, the vocoder has a real public API in `fft_channel_vocoder.api`, so you can drop it into your own scripts, effects chains, or apps without going through the `input/` and `output/` folders.

The API comes in two flavors that do the same work:

Data functions take numpy arrays and give back numpy arrays. Nothing touches the disk, so these are the ones to use if you are building your own processor, mixing results in memory, or feeding audio from somewhere other than a WAV file.

File functions take file paths, load the audio, call the matching data function, and save the result. These are handy for quick scripts. They create the output folder for you if it does not exist yet.

### What comes back

Every data function returns mono float32 audio at `api.OUTPUT_SAMPLE_RATE`, normalized to a peak of 1.0. The one exception is `whisper`, which returns stereo with the shape (samples, 2).

`OUTPUT_SAMPLE_RATE` is the `sample_rate` setting from your config, which is 48000 by default. Use it whenever you save or play the result, so the pitch and speed come out right.

### What you can pass in

Your input audio can be mono or stereo (shape (samples, channels)). Stereo is folded down to mono for you. If your audio is not already at `OUTPUT_SAMPLE_RATE`, pass its sample rate with the matching `sample_rate` argument and it gets resampled automatically. If you leave the sample rate out, the vocoder assumes the audio is already at `OUTPUT_SAMPLE_RATE`.

### Quick start

```python
import soundfile as sf
from fft_channel_vocoder import api

voice, voice_rate = sf.read("voice.wav")
carrier, carrier_rate = sf.read("synth.wav")

result = api.vocode(
    voice,
    carrier,
    voice_sample_rate=voice_rate,
    carrier_sample_rate=carrier_rate,
)

sf.write("vocoded.wav", result, api.OUTPUT_SAMPLE_RATE)
```

Or, with the file version, in one line:

```python
from fft_channel_vocoder import api

api.vocode_files("voice.wav", "synth.wav", "output/vocoded.wav")
```

### Data functions

#### api.vocode(voice, carrier, voice_sample_rate=None, carrier_sample_rate=None)

Vocodes a voice against a carrier you supply, like a recorded synth pad. The output is as long as the shorter of the two inputs.

#### api.vocode_with_midi(voice, midi, voice_sample_rate=None)

Builds a carrier from MIDI and vocodes the voice against it. `midi` can be a path to a `.mid` file or a `mido.MidiFile` object, so you can generate MIDI in code without saving it first. The 1.3.0 gap filling and sibilance finalizer both apply here, following your config settings. Raises `ValueError` if the MIDI has no notes in it.

```python
import mido
from fft_channel_vocoder import api

midi = mido.MidiFile()
track = mido.MidiTrack()
track.append(mido.Message("note_on", note=60, velocity=100, time=0))
track.append(mido.Message("note_off", note=60, velocity=0, time=960))
midi.tracks.append(track)

result = api.vocode_with_midi(voice, midi, voice_sample_rate=voice_rate)
```

#### api.vocode_with_scale(voice, scale_notes, min_frequency=50, max_frequency=500, voice_sample_rate=None)

Detects the pitch of the voice, snaps it to a scale, synthesizes a carrier that follows that corrected melody, and vocodes the voice against it. This is the same thing a `scaleN.txt` file does in the command line tool. `scale_notes` is a list of note classes like `["c", "d", "e", "g", "a"]`, and case does not matter. `min_frequency` and `max_frequency` limit the pitch detection range in Hz.

#### api.whisper(voice, voice_sample_rate=None)

Makes a stereo whisper by vocoding the voice against two independent white noise sources, one per channel. Returns shape (samples, 2).

#### api.build_sfz_instrument(voice, output_folder, voice_sample_rate=None, note_duration_seconds=10.0)

Vocodes the voice across all 128 MIDI notes and writes a playable SFZ instrument into `output_folder`. This is the one data function that always writes files, because an SFZ instrument is a folder of samples plus a text file. It returns the path to `instrument.sfz`. Heads up that this runs the vocoder 128 times, so keep the voice short, ten seconds or less.

### File functions

Each of these loads WAV files with the same cleaning the command line tool uses, calls the matching data function, saves a 32-bit float WAV, and returns the output path.

`api.vocode_files(voice_path, carrier_path, output_path)` vocodes a voice WAV against a carrier WAV.

`api.vocode_midi_file(voice_path, midi_path, output_path)` vocodes a voice WAV against a MIDI file.

`api.vocode_scale_file(voice_path, scale_path, output_path)` vocodes a voice WAV against a scale text file, reading the optional `min_freq=` and `max_freq=` lines just like the command line tool.

`api.whisper_file(voice_path, output_path)` saves a stereo whisper.

`api.build_sfz_instrument_from_file(voice_path, output_folder)` builds an SFZ instrument from a voice WAV and returns the path to `instrument.sfz`.

### Settings and the API

The API uses the same `config.json` as the `vocode` command, so FFT size, sample rate, gap filling, and the finalizer all follow whatever you set with `vocode -c`. Settings are read once when the package is first imported, so if you change them, restart your Python program to pick up the new values.

### Progress messages and logging

Starting in 1.3.0, the vocoder reports its progress through Python's standard `logging` module instead of printing. When you use it as a library it stays completely quiet by default, so it will not clutter your app's output. If you want to hear what it is doing, turn on logging in your own program:

```python
import logging

logging.basicConfig(level=logging.INFO)
```

Use `logging.DEBUG` for extra detail, like how long the MIDI carrier is and roughly how much memory it needs. The logger name is `fft_channel_vocoder`, so you can also configure just this package with `logging.getLogger("fft_channel_vocoder")`.

The `vocode` command turns on info level messages for you, so the command line tool still tells you what it is working on, the same as before.

### A note on real-time use

The vocoder works on whole blocks of audio at once, not sample by sample, so it is not a low-latency live effect out of the box. You can still use it in a block-based processor by handing it chunks of audio. Bigger chunks sound smoother. Very small chunks, much shorter than the FFT window (2048 samples by default), will not have enough audio to analyze well, and you may hear seams where the chunks meet.

### Advanced: Custom Processing Loop

```python
from pathlib import Path
from fft_channel_vocoder import api

voices = ["voice_a.wav", "voice_b.wav"]
carriers = ["pad.wav", "lead.wav"]

for voice_file in voices:
    for carrier_file in carriers:
        output_name = f"{Path(voice_file).stem}_{Path(carrier_file).stem}.wav"
        api.vocode_files(
            f"input/{voice_file}",
            f"input/{carrier_file}",
            f"output/{output_name}",
        )
        print(f"Saved: {output_name}")
```

---

## Custom Workflows

### Workflow 1: AB Testing

Compare the vocoder with the original signals:

```python
import soundfile as sf
from fft_channel_vocoder import api

voice, voice_rate = sf.read("voice.wav")
carrier, carrier_rate = sf.read("carrier.wav")

vocoded = api.vocode(voice, carrier, voice_rate, carrier_rate)

sf.write("output/vocoded.wav", vocoded, api.OUTPUT_SAMPLE_RATE)
sf.write("output/original_carrier.wav", carrier, carrier_rate)
sf.write("output/voice_alone.wav", voice, voice_rate)
```

Open all three in your DAW side by side for comparison.

### Workflow 2: Finalizer On Versus Off

Because settings are read when the package is imported, the easiest way to compare is two separate runs. Run your script once, then turn the finalizer off with `vocode -c` (option 7), and run it again with a different output name. Listen for how crisp the s and t sounds are in each.

### Workflow 3: Batch with Quality Levels

Process the same files at different quality settings. This script finds your `config.json`, changes it, and runs the vocoder for each quality level:

```bash
#!/bin/bash

update_config() {
    python3 -c "
import json
from fft_channel_vocoder.config import config_file
config = json.loads(config_file.read_text())
config['sample_rate'] = $1
config['vocoder_fft_size'] = $2
config_file.write_text(json.dumps(config, indent=2))
"
}

# Fast version
update_config 44100 10
vocode
mv output output_fast

# Standard version
update_config 48000 11
vocode
mv output output_standard

# High quality version
update_config 96000 13
vocode
mv output output_hq
```

**Or manually between runs**: run `vocode -c`, pick option 1 to set the sample rate, pick option 2 to set the FFT size, then pick option 11 to save and exit. Run `vocode`, then rename the `output` folder before the next round.

---

## Integration with DAWs

### Ableton Live Workflow

1. **Export stems** from your project
   - Export voice to `input/voice.wav`
   - Export synth/MIDI to `input/synth.wav` (synthesize MIDI first)

2. **Run vocoder**
   ```bash
   vocode
   ```

3. **Import output** back into your project
   - Drag `output/voice_synth.wav` into Ableton
   - Layer with original tracks

### Logic Pro Workflow

1. **Export audio files** from your arrangement:
   - Export voice to `input/voice.wav`
   - Export synth to `input/synth.wav`

2. **Run vocoder**
   ```bash
   vocode
   ```

3. **Import in Logic**:
   - Go to File, then Import, then Audio File
   - Select `output/voice_synth.wav`

### Reaper Workflow

Create a Reaper action to automate:

1. **Export stems to input/**
2. **Run vocoder** via action:
   ```
   Run shell command: vocode
   ```
3. **Watch output/** folder and import changes

---

## Advanced Audio Techniques

All of these examples start with the same setup:

```python
import numpy as np
import soundfile as sf
from fft_channel_vocoder import api

def load(path):
    audio, rate = sf.read(path)
    return audio, rate

def save(path, audio):
    sf.write(path, audio, api.OUTPUT_SAMPLE_RATE)
```

### Technique 1: Spectral Morphing

Create transitions between different vocal characters by blending two voices before vocoding. The two voices need to be the same length and sample rate for the blend to line up.

```python
voice_bright, rate = load("voice_bright.wav")
voice_dark, _ = load("voice_dark.wav")
carrier, carrier_rate = load("synth.wav")

for amount in [0.0, 0.25, 0.5, 0.75, 1.0]:
    mixed_voice = amount * voice_bright + (1 - amount) * voice_dark
    vocoded = api.vocode(mixed_voice, carrier, rate, carrier_rate)
    save(f"output/morph_{int(amount * 100):03d}.wav", vocoded)
```

Sequence these files in your DAW for a smooth morph.

### Technique 2: Parallel Vocoding

Blend the vocoded signal with the dry carrier. The dry carrier first goes through `api.prepare_audio`, the same cleanup the vocoder uses internally, so it ends up mono and at the same sample rate as the vocoded result. Then both get trimmed to the same length:

```python
voice, voice_rate = load("voice.wav")
carrier, carrier_rate = load("carrier.wav")

vocoded = api.vocode(voice, carrier, voice_rate, carrier_rate)
dry_carrier = api.prepare_audio(carrier, carrier_rate)[: len(vocoded)]
vocoded = vocoded[: len(dry_carrier)]

mix_ratio = 0.7  # 70 percent vocoded, 30 percent dry carrier
save("output/parallel_vocoded.wav", mix_ratio * vocoded + (1 - mix_ratio) * dry_carrier)
```

### Technique 3: Time-Varying Carrier

Use a different carrier for each half of the voice:

```python
voice, voice_rate = load("voice.wav")
synth_one, rate_one = load("synth1.wav")
synth_two, rate_two = load("synth2.wav")

half = len(voice) // 2
first = api.vocode(voice[:half], synth_one, voice_rate, rate_one)
second = api.vocode(voice[half:], synth_two, voice_rate, rate_two)

save("output/time_varying.wav", np.concatenate([first, second]))
```

### Technique 4: Spectral Layering

Vocode the same voice against a recorded synth and a MIDI melody, then blend:

```python
voice, voice_rate = load("voice.wav")
synth, synth_rate = load("synth.wav")

from_synth = api.vocode(voice, synth, voice_rate, synth_rate)
from_midi = api.vocode_with_midi(voice, "melody.mid", voice_rate)

length = min(len(from_synth), len(from_midi))
save("output/layered.wav", (from_synth[:length] + from_midi[:length]) / 2)
```

---

## Tips for Advanced Workflows

1. **Always backup originals** before processing
2. **Use version control** (git) for tracking audio experiments
3. **Document settings** used for each batch
4. **Monitor memory** for very large files (>100 MB)
5. **Use sample-accurate timing** when synchronizing with DAWs

---

**Need help with specific use cases?** Check [Troubleshooting](07-troubleshooting.md) or see [Understanding the Vocoder](03-understanding.md) for concepts.
