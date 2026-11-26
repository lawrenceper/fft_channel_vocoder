import json
from pathlib import Path

config_file = Path(__file__).parent / "config.json"

DEFAULT_CONFIG = {
    "sample_rate": 48000,
    "vocoder_fft_size": 11,
    "vocoder_hop": 4,
    "pitch_correct_fft_size": 11,
    "pitch_correcter_hop": 8,
    "note_gap_fill_seconds": 0.5,
    "finalizer_enabled": True,
    "sibilance_threshold": 0.4,
    "sibilance_hold_seconds": 0.02,
    "finalizer_highpass_frequency": 2000,
}


def _load_or_create_config():
    if not config_file.exists():
        with open(config_file, "w") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)
        return dict(DEFAULT_CONFIG)

    with open(config_file, "r") as f:
        # Defaults first, so older config.json files missing new keys still work
        return {**DEFAULT_CONFIG, **json.load(f)}


_config = _load_or_create_config()

sample_rate = _config["sample_rate"]
vocoder_fft_size = _config["vocoder_fft_size"]
vocoder_hop = _config["vocoder_hop"]
pitch_correct_fft_size = _config["pitch_correct_fft_size"]
pitch_correcter_hop = _config["pitch_correcter_hop"]
note_gap_fill_seconds = _config["note_gap_fill_seconds"]
finalizer_enabled = _config["finalizer_enabled"]
sibilance_threshold = _config["sibilance_threshold"]
sibilance_hold_seconds = _config["sibilance_hold_seconds"]
finalizer_highpass_frequency = _config["finalizer_highpass_frequency"]

fft_size = vocoder_fft_size
