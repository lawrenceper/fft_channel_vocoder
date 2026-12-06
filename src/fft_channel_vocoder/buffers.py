# buffers.py

# holds a carrier buffer and synthesizer generators for MIDI and other purposes

import numpy as np

from .clean_audio import highpass, normalise
from .config import (
    finalizer_enabled,
    finalizer_highpass_frequency,
    sample_rate,
    sibilance_hold_seconds,
    sibilance_threshold,
)
from .noise_generators import bandlimited_sawtooth_fft, pink_noise, white_noise
from .sibilance_detector import sibilance_mask


class Carrier_Buffer:
    """Pre-allocated audio buffer for building a carrier wave from note events."""

    def __init__(self, total_duration):
        """Allocate a silent buffer sized for the full duration.

        Args:
            total_duration: Length of the audio in seconds.
        """
        self.total_samples = int(np.ceil(total_duration * sample_rate))
        self.carrier = np.zeros(self.total_samples, dtype=np.float32)

    def add_wave(self, start_seconds, end_seconds, frequency):
        """Mix a wave into the buffer over a time range.

        Uses white noise for frequency <= 0 (silent/rest regions) and a
        sawtooth wave otherwise.

        Args:
            start_seconds: Start time of the note in seconds.
            end_seconds: End time of the note in seconds.
            frequency: Pitch in Hz. Pass 0 or negative to write white noise.
        """
        # Safety check:
        # Check if start is less than duration, and
        # end is capped to the length if end_seconds is longer than duration.
        start = int(round(start_seconds * sample_rate))
        if start > self.total_samples:
            raise ValueError("Start must be before duration")
        end = min(int(round(end_seconds * sample_rate)), self.total_samples)
        n = end - start
        if n <= 0:
            return
        if frequency <= 0:
            self.carrier[start:end] += white_noise(n)
        else:
            self.carrier[start:end] += bandlimited_sawtooth_fft(
                frequency, n
            ) + normalise(highpass(pink_noise(n), 6000))

    def add_fill(self, frequency):
        """Fill the entire buffer with one synthesized frequency.

        Args:
            frequency: Pitch in Hz. Pass 0 or negative to fill with white noise.
        """
        duration_seconds = self.total_samples / sample_rate
        self.add_wave(0, duration_seconds, frequency)

    def noise_level(self):
        """Root mean square level of the carrier, so the noise matches its loudness."""
        level = float(np.sqrt(np.mean(self.carrier**2)))
        return level if level > 0 else 1.0

    def hiss_noise(self, length):
        """White noise with the low end removed, matched to the carrier's loudness."""
        noise = highpass(white_noise(length), finalizer_highpass_frequency)
        noise_root_mean_square = float(np.sqrt(np.mean(noise**2))) + 1e-12
        return noise / noise_root_mean_square * self.noise_level()

    def finalize(
        self,
        voice,
        enabled=finalizer_enabled,
        threshold=sibilance_threshold,
        hold_seconds=sibilance_hold_seconds,
    ):
        """Swap in white noise wherever the voice makes s, t, sh type sounds.

        Real speech uses noise, not pitch, for these consonants. Crossfading
        the carrier to white noise there makes the vocoder sound more human.

        Args:
            voice: 1D float32 numpy array of the voice that will be vocoded.
            enabled: Skip all work when False. Defaults to the config setting.
            threshold: Sibilance sensitivity from 0 to 1. Lower catches more.
            hold_seconds: Keep the noise on this long after a hiss ends.
        """
        if not enabled:
            return
        length = min(len(voice), self.total_samples)
        mask = sibilance_mask(voice[:length], threshold, hold_seconds)
        noise = self.hiss_noise(length)
        self.carrier[:length] = self.carrier[:length] * (1 - mask) + noise * mask
