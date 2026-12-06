# sibilance_detector.py

# Finds the hissy, noisy parts of speech (s, t, sh, ch, f, z and friends).
# These sounds have most of their energy up high and very little down low,
# so we compare high-frequency energy against total energy in each frame.

import numpy as np
from scipy.signal import stft

from .config import sample_rate

SIBILANCE_CUTOFF_FREQUENCY = 3000
FRAME_SIZE = 1024
FRAME_HOP = 256
LOUDNESS_GATE_DECIBELS = -45


def power_spectrogram(voice):
    """Return (frequencies, power) where power has shape (frequency_bins, frames)."""
    frequencies, _, voice_stft = stft(
        voice, fs=sample_rate, nperseg=FRAME_SIZE, noverlap=FRAME_SIZE - FRAME_HOP
    )
    return frequencies, np.abs(voice_stft) ** 2


def high_frequency_ratio(frequencies, power):
    """Fraction of each frame's energy that sits above the sibilance cutoff."""
    high_band = frequencies >= SIBILANCE_CUTOFF_FREQUENCY
    high_energy = power[high_band, :].sum(axis=0)
    total_energy = power.sum(axis=0) + 1e-12
    return high_energy / total_energy


def loud_enough(power):
    """True for frames louder than the gate, so background hiss is ignored."""
    frame_energy = power.sum(axis=0)
    loudest = np.max(frame_energy) + 1e-12
    decibels = 10 * np.log10(frame_energy / loudest + 1e-12)
    return decibels > LOUDNESS_GATE_DECIBELS


def detect_sibilant_frames(voice, threshold):
    """Return one True/False per frame: True where an s, t, sh type sound is."""
    frequencies, power = power_spectrogram(voice)
    is_hissy = high_frequency_ratio(frequencies, power) > threshold
    return is_hissy & loud_enough(power)


def hold_frames(frame_flags, hold_seconds):
    """Keep each detection switched on for hold_seconds after it ends.

    Works like the hold knob on a noise gate: short dips between hissy
    frames are bridged, so the noise does not flicker on and off.
    """
    hold_count = int(np.ceil(hold_seconds * sample_rate / FRAME_HOP))
    if hold_count <= 0:
        return frame_flags
    window = np.ones(hold_count + 1)
    return np.convolve(frame_flags.astype(float), window)[: len(frame_flags)] > 0


def frames_to_sample_mask(frame_flags, num_samples):
    """Stretch per-frame flags into a 0 to 1 mask, one value per sample.

    Values ramp linearly between frame centres, which gives a short
    crossfade instead of a click when the noise switches on or off.
    """
    frame_centres = np.arange(len(frame_flags)) * FRAME_HOP
    sample_positions = np.arange(num_samples)
    mask = np.interp(sample_positions, frame_centres, frame_flags.astype(np.float32))
    return mask.astype(np.float32)


def sibilance_mask(voice, threshold, hold_seconds=0.0):
    """Per-sample mask: 1.0 during sibilant sounds, 0.0 elsewhere.

    Args:
        voice: 1D float32 numpy array of the voice.
        threshold: High-frequency energy ratio (0 to 1) needed to count as sibilant.
        hold_seconds: How long each detection stays on after it ends.

    Returns:
        1D float32 numpy array the same length as voice.
    """
    frame_flags = hold_frames(detect_sibilant_frames(voice, threshold), hold_seconds)
    return frames_to_sample_mask(frame_flags, len(voice))
