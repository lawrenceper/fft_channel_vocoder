# api.py

# Public entry point for other programs that want to use the vocoder as a library.
#
# Two layers:
#   Data functions take numpy arrays (and a mido.MidiFile or a note list) and
#   return numpy arrays. Nothing touches the disk, so they slot into any app.
#   File functions take paths, load, call the matching data function, and save.
#
# Every returned array is at OUTPUT_SAMPLE_RATE, mono float32 normalised to
# a peak of 1.0, except whisper, which returns stereo of shape (samples, 2).

from pathlib import Path

import numpy as np

from . import clean_audio, clean_io, fft, midi_synth, scale_synth
from .config import sample_rate as OUTPUT_SAMPLE_RATE
from .main import load_scale
from .main import whisper as whisper_mono
from .sfz_instrument import build_vocoded_instrument

__all__ = [
    "OUTPUT_SAMPLE_RATE",
    "vocode",
    "vocode_with_midi",
    "vocode_with_scale",
    "whisper",
    "build_sfz_instrument",
    "vocode_files",
    "vocode_midi_file",
    "vocode_scale_file",
    "whisper_file",
    "build_sfz_instrument_from_file",
]


# Shared helpers


def prepare_audio(audio, audio_sample_rate=None):
    """Turn caller audio into clean mono float32 at the vocoder's sample rate.

    Args:
        audio: Array-like audio, mono or (samples, channels).
        audio_sample_rate: Sample rate of the audio in Hz. None means it is
            already at OUTPUT_SAMPLE_RATE.
    """
    return clean_audio.clean(np.asarray(audio), audio_sample_rate)


# Data functions: arrays in, arrays out


def vocode(voice, carrier, voice_sample_rate=None, carrier_sample_rate=None):
    """Vocode a voice against a carrier you supply (a recorded synth, say).

    Output length is the shorter of the two inputs.
    """
    voice = prepare_audio(voice, voice_sample_rate)
    carrier = prepare_audio(carrier, carrier_sample_rate)
    return fft.vocode(voice, carrier)


def vocode_with_midi(voice, midi, voice_sample_rate=None):
    """Vocode a voice against a carrier synthesized from MIDI.

    Args:
        midi: A mido.MidiFile, or a path to a .mid file.
    """
    voice = prepare_audio(voice, voice_sample_rate)
    carrier = midi_synth.synthesize_carrier_wave(midi, voice)
    if len(carrier) == 0:
        raise ValueError("The MIDI data contains no notes to synthesize")
    return fft.vocode(voice, carrier)


def vocode_with_scale(
    voice,
    scale_notes,
    min_frequency=50,
    max_frequency=500,
    voice_sample_rate=None,
):
    """Pitch-correct the voice to a scale and vocode it against that melody.

    Args:
        scale_notes: Note classes such as ["c", "d", "e", "f#"].
        min_frequency, max_frequency: Pitch detection range in Hz.
    """
    voice = prepare_audio(voice, voice_sample_rate)
    notes = [note.strip().lower() for note in scale_notes]
    carrier = scale_synth.synthesize_pitch_corrected_carrier(
        voice, notes, min_frequency=min_frequency, max_frequency=max_frequency
    )
    return fft.vocode(voice, carrier)


def whisper(voice, voice_sample_rate=None):
    """Make a stereo whisper by vocoding the voice against two noise sources."""
    voice = prepare_audio(voice, voice_sample_rate)
    return clean_audio.make_stereo(whisper_mono(voice), whisper_mono(voice))


def build_sfz_instrument(
    voice, output_folder, voice_sample_rate=None, note_duration_seconds=10.0
):
    """Build a 128-note SFZ instrument from a voice and write it to a folder.

    This one always writes files, because an SFZ instrument is a folder of
    samples plus an instrument.sfz text file.

    Returns:
        Path to the instrument.sfz file.
    """
    voice = prepare_audio(voice, voice_sample_rate)
    build_vocoded_instrument(voice, output_folder, note_duration_seconds)
    return Path(output_folder) / "instrument.sfz"


# File functions: paths in, files out


def save_result(output_path, audio):
    """Save audio, creating the destination folder first. Returns the path."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    clean_io.save(output_path, audio)
    return output_path


def vocode_files(voice_path, carrier_path, output_path):
    """Vocode a voice WAV against a carrier WAV and save the result."""
    result = vocode(clean_io.load(voice_path), clean_io.load(carrier_path))
    return save_result(output_path, result)


def vocode_midi_file(voice_path, midi_path, output_path):
    """Vocode a voice WAV against a MIDI file and save the result."""
    result = vocode_with_midi(clean_io.load(voice_path), midi_path)
    return save_result(output_path, result)


def vocode_scale_file(voice_path, scale_path, output_path):
    """Vocode a voice WAV against a scale .txt file and save the result."""
    notes, parameters = load_scale(scale_path)
    result = vocode_with_scale(
        clean_io.load(voice_path),
        notes,
        min_frequency=parameters["min_freq"],
        max_frequency=parameters["max_freq"],
    )
    return save_result(output_path, result)


def whisper_file(voice_path, output_path):
    """Make a stereo whisper from a voice WAV and save it."""
    return save_result(output_path, whisper(clean_io.load(voice_path)))


def build_sfz_instrument_from_file(voice_path, output_folder):
    """Build a 128-note SFZ instrument from a voice WAV."""
    return build_sfz_instrument(clean_io.load(voice_path), output_folder)
