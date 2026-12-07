# main.py

# This is where all the majic happens.
# This does the automation of opening a file, generating new sound, processing with the vocoder, and saving.

import logging
from pathlib import Path

from . import clean_audio, clean_io, fft, midi_synth, scale_synth
from .config import sample_rate
from .noise_generators import white_noise
from .sfz_instrument import build_vocoded_instrument

logger = logging.getLogger(__name__)


def files_exist(path, name, extension):
    """
    Generator that iterates through all possible files that exist
    Args:
        path: The path to search for the files
        name, the name of the file
        extension, the extension of the file
    Yields:
        path+name+int+extention
    """
    path = Path(path)
    i = 1

    while True:
        suffix = f"{name}{i if i else ''}.{extension}"
        filepath = path / suffix

        if not clean_io.does_exist(filepath):
            break

        yield (filepath, f"{name}{i if i else ''}")
        i += 1


def load_scale(scale_file):
    """Load scale notes and parameters from a text file.

    Args:
        scale_file: Path to scale file.

    Returns:
        Tuple of (notes_list, parameters_dict) where parameters_dict contains
        optional min_freq and max_freq (Hz). Returns defaults for missing params.
    """
    notes = []
    params = {"min_freq": 50, "max_freq": 500}

    with open(scale_file, "r") as file:
        for line in file:
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            if "=" in line:
                key, value = line.split("=", 1)
                key = key.strip().lower()
                try:
                    if key == "min_freq":
                        params["min_freq"] = float(value.strip())
                    elif key == "max_freq":
                        params["max_freq"] = float(value.strip())
                except ValueError:
                    pass
            else:
                notes.append(line.lower())

    return notes, params


def process_midi_files(voice_data, voice_name, input_path, output_path):
    """Vocode the voice against every MIDI carrier and save the results."""
    for midi_file, midi_name in files_exist(input_path, "melody", "mid"):
        logger.info(f"Getting carrier wave from {midi_file.name}")
        carrier_data = midi_synth.synthesize_carrier_wave(midi_file, voice_data)
        logger.info("Applying vocoder")
        output_data = fft.vocode(voice_data, carrier_data)
        clean_io.save(output_path / f"{voice_name}_{midi_name}.wav", output_data)


def process_synth_files(voice_data, voice_name, input_path, output_path):
    """Vocode the voice against every synth carrier wave and save the results."""
    for synth_file, synth_name in files_exist(input_path, "synth", "wav"):
        logger.info(f"Loading carrier wave from {synth_file.name}")
        carrier_data = clean_io.load(synth_file)
        logger.info("Applying vocoder")
        output_data = fft.vocode(voice_data, carrier_data)
        clean_io.save(output_path / f"{voice_name}_{synth_name}.wav", output_data)


def process_scale_files(voice_data, voice_name, input_path, output_path):
    """Vocode the voice against pitch-corrected carriers built from scale files."""
    for scale_file, scale_name in files_exist(input_path, "scale", "txt"):
        logger.info(f"Loading scale from {scale_file.name}")
        scale_notes, scale_params = load_scale(scale_file)
        carrier_data = scale_synth.synthesize_pitch_corrected_carrier(
            voice_data,
            scale_notes,
            noise_gate_threshold_db=-40,
            min_frequency=scale_params["min_freq"],
            max_frequency=scale_params["max_freq"],
        )
        logger.info("Applying vocoder")
        output_data = fft.vocode(voice_data, carrier_data)
        clean_io.save(output_path / f"{voice_name}_{scale_name}.wav", output_data)


def whisper(data):
    """
    Generates white noise data and vocodes
    """
    noise = white_noise(len(data))
    return fft.vocode(data, noise)


def main():
    """Run the full vocoder pipeline: load → generate → vocode → save."""

    input_path = Path("input")
    output_path = Path("output")

    # Loop through all voices
    for voice_file, voice_name in files_exist(input_path, "voice", "wav"):
        logger.info(f"Loading audio from {voice_file.name}")
        voice_data = clean_io.load(voice_file)

        # Get all MIDI files
        process_midi_files(voice_data, voice_name, input_path, output_path)

        # Get all synth wave files
        process_synth_files(voice_data, voice_name, input_path, output_path)

        # Get all scale files for pitch correction
        process_scale_files(voice_data, voice_name, input_path, output_path)

        # Build FFZ Instruments from your voice with the vocoder
        if len(voice_data) <= sample_rate * 10:
            build_vocoded_instrument(
                voice_data, output_path / f"{voice_name}_ffz_instrument"
            )

        # Generate whisper track and save
        logger.info("Generating stereo whisper track")
        stereo_whisper = clean_audio.make_stereo(
            whisper(voice_data), whisper(voice_data)
        )
        logger.info("Saving stereo pair")
        clean_io.save(output_path / f"{voice_name}_whisper.wav", stereo_whisper)


if __name__ == "__main__":
    main()
