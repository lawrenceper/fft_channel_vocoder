import numpy as np

from fft_channel_vocoder.buffers import Carrier_Buffer
from fft_channel_vocoder.clean_audio import highpass
from fft_channel_vocoder.config import sample_rate
from fft_channel_vocoder.noise_generators import sine_wave, white_noise
from fft_channel_vocoder.sibilance_detector import sibilance_mask


def vowel_then_hiss():
    """Half a second of low hum (like a vowel) then half a second of hiss (like s)."""
    half = sample_rate // 2
    vowel = sine_wave(200, half)
    hiss = highpass(white_noise(half), 5000)
    hiss = hiss / np.max(np.abs(hiss))
    return np.concatenate([vowel, hiss]).astype(np.float32)


def test_mask_is_on_for_hiss_and_off_for_vowel():
    voice = vowel_then_hiss()
    mask = sibilance_mask(voice, threshold=0.4)
    half = sample_rate // 2
    assert np.mean(mask[: half - 2048]) < 0.05
    assert np.mean(mask[half + 2048 :]) > 0.95


def test_silence_is_never_flagged():
    voice = np.zeros(sample_rate // 2, dtype=np.float32)
    assert np.all(sibilance_mask(voice, threshold=0.4) == 0)


def test_finalize_swaps_carrier_to_noise_only_during_hiss():
    voice = vowel_then_hiss()
    buffer = Carrier_Buffer(len(voice) / sample_rate)
    buffer.add_fill(220.0)
    before = buffer.carrier.copy()
    buffer.finalize(voice, enabled=True, threshold=0.4)
    half = sample_rate // 2
    assert np.allclose(buffer.carrier[: half - 2048], before[: half - 2048])
    assert not np.allclose(buffer.carrier[half + 2048 :], before[half + 2048 :])


def test_finalize_does_nothing_when_disabled():
    voice = vowel_then_hiss()
    buffer = Carrier_Buffer(len(voice) / sample_rate)
    buffer.add_fill(220.0)
    before = buffer.carrier.copy()
    buffer.finalize(voice, enabled=False)
    assert np.array_equal(buffer.carrier, before)


def test_finalize_handles_voice_longer_than_buffer():
    voice = vowel_then_hiss()
    buffer = Carrier_Buffer(0.25)
    buffer.finalize(voice, enabled=True, threshold=0.4)
    assert len(buffer.carrier) == buffer.total_samples


def test_hold_keeps_detection_on_after_hiss_ends():
    from fft_channel_vocoder.sibilance_detector import hold_frames

    flags = np.array([False, True, False, False, False, False, False, False])
    held = hold_frames(flags, hold_seconds=3 * 256 / sample_rate)
    assert list(held) == [False, True, True, True, True, False, False, False]


def test_hold_bridges_short_dips_between_hisses():
    from fft_channel_vocoder.sibilance_detector import hold_frames

    flags = np.array([True, False, True])
    assert np.all(hold_frames(flags, hold_seconds=0.02))


def test_zero_hold_changes_nothing():
    from fft_channel_vocoder.sibilance_detector import hold_frames

    flags = np.array([False, True, False])
    assert np.array_equal(hold_frames(flags, hold_seconds=0), flags)


def test_hiss_noise_has_little_low_frequency_energy():
    buffer = Carrier_Buffer(1.0)
    buffer.add_fill(220.0)
    noise = buffer.hiss_noise(sample_rate)
    spectrum = np.abs(np.fft.rfft(noise)) ** 2
    frequencies = np.fft.rfftfreq(sample_rate, 1 / sample_rate)
    low_share = spectrum[frequencies < 500].sum() / spectrum.sum()
    assert low_share < 0.001
