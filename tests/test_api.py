import mido
import numpy as np
import pytest
import soundfile as sf

from fft_channel_vocoder import api


def _sine(frequency, seconds, rate=api.OUTPUT_SAMPLE_RATE):
    times = np.arange(int(seconds * rate)) / rate
    return (0.5 * np.sin(2 * np.pi * frequency * times)).astype(np.float32)


def _noise(seconds, seed=0):
    rng = np.random.default_rng(seed)
    return rng.standard_normal(int(seconds * api.OUTPUT_SAMPLE_RATE)).astype(np.float32)


def _one_note_midi(note=60, ticks=480):
    midi = mido.MidiFile()
    track = mido.MidiTrack()
    track.append(mido.Message("note_on", note=note, velocity=100, time=0))
    track.append(mido.Message("note_off", note=note, velocity=0, time=ticks))
    midi.tracks.append(track)
    return midi


def test_vocode_returns_mono_float32_trimmed_to_shorter_input():
    result = api.vocode(_sine(220, 1.0), _noise(0.5))
    assert result.ndim == 1
    assert result.dtype == np.float32
    # The inverse STFT can pad up to one FFT frame past the trimmed length.
    assert len(result) <= int(0.5 * api.OUTPUT_SAMPLE_RATE) + 2048


def test_vocode_resamples_voice_given_its_sample_rate():
    voice = _sine(220, 1.0, rate=22050)
    result = api.vocode(voice, _noise(2.0), voice_sample_rate=22050)
    assert abs(len(result) - api.OUTPUT_SAMPLE_RATE) < 2048


def test_vocode_accepts_stereo_voice():
    stereo_voice = np.column_stack((_sine(220, 0.5), _sine(220, 0.5)))
    assert api.vocode(stereo_voice, _noise(0.5)).ndim == 1


def test_vocode_with_midi_accepts_a_midi_file_object():
    result = api.vocode_with_midi(_sine(220, 1.0), _one_note_midi())
    assert result.ndim == 1 and len(result) > 0


def test_vocode_with_midi_rejects_midi_without_notes():
    empty_midi = mido.MidiFile()
    empty_midi.tracks.append(mido.MidiTrack())
    with pytest.raises(ValueError):
        api.vocode_with_midi(_sine(220, 1.0), empty_midi)


def test_vocode_with_scale_returns_audio():
    result = api.vocode_with_scale(_sine(220, 1.0), ["C", "E", "G"])
    assert result.ndim == 1 and len(result) > 0


def test_whisper_returns_stereo():
    result = api.whisper(_sine(220, 0.5))
    assert result.ndim == 2 and result.shape[1] == 2


def test_build_sfz_instrument_writes_sfz_and_samples(tmp_path):
    sfz_path = api.build_sfz_instrument(
        _sine(220, 0.2), tmp_path / "instrument", note_duration_seconds=0.2
    )
    assert sfz_path.exists()
    assert len(list(sfz_path.parent.glob("note_*.wav"))) == 128


def test_vocode_files_writes_output_and_creates_folder(tmp_path):
    sf.write(tmp_path / "voice.wav", _sine(220, 0.5), api.OUTPUT_SAMPLE_RATE)
    sf.write(tmp_path / "synth.wav", _noise(0.5), api.OUTPUT_SAMPLE_RATE)
    output = api.vocode_files(
        tmp_path / "voice.wav", tmp_path / "synth.wav", tmp_path / "out" / "r.wav"
    )
    assert output.exists()


def test_vocode_midi_file_reads_midi_from_disk(tmp_path):
    sf.write(tmp_path / "voice.wav", _sine(220, 1.0), api.OUTPUT_SAMPLE_RATE)
    _one_note_midi().save(tmp_path / "melody.mid")
    output = api.vocode_midi_file(
        tmp_path / "voice.wav", tmp_path / "melody.mid", tmp_path / "r.wav"
    )
    assert output.exists()


def test_vocode_scale_file_reads_scale_from_disk(tmp_path):
    sf.write(tmp_path / "voice.wav", _sine(220, 1.0), api.OUTPUT_SAMPLE_RATE)
    (tmp_path / "scale.txt").write_text("min_freq=80\nc\ne\ng\n")
    output = api.vocode_scale_file(
        tmp_path / "voice.wav", tmp_path / "scale.txt", tmp_path / "r.wav"
    )
    assert output.exists()
