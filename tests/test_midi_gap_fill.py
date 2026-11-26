from fft_channel_vocoder.midi_synth import fill_short_gaps


def note(number, start, end):
    return {"note": number, "start": start, "end": end}


def test_short_gap_is_filled_by_previous_note():
    schedule = [note(60, 0.0, 1.0), note(62, 1.2, 2.0)]
    filled = fill_short_gaps(schedule, maximum_gap_seconds=0.5)
    assert filled[0]["end"] == 1.2


def test_long_gap_is_left_alone():
    schedule = [note(60, 0.0, 1.0), note(62, 3.0, 4.0)]
    filled = fill_short_gaps(schedule, maximum_gap_seconds=0.5)
    assert filled[0]["end"] == 1.0


def test_every_note_of_a_chord_is_held_through_the_gap():
    schedule = [note(60, 0.0, 1.0), note(64, 0.0, 1.0), note(67, 1.1, 2.0)]
    filled = fill_short_gaps(schedule, maximum_gap_seconds=0.5)
    assert filled[0]["end"] == 1.1 and filled[1]["end"] == 1.1


def test_leading_silence_is_not_filled():
    schedule = [note(60, 0.2, 1.0)]
    filled = fill_short_gaps(schedule, maximum_gap_seconds=0.5)
    assert filled[0]["start"] == 0.2


def test_zero_disables_gap_filling_and_original_is_untouched():
    schedule = [note(60, 0.0, 1.0), note(62, 1.2, 2.0)]
    assert fill_short_gaps(schedule, maximum_gap_seconds=0)[0]["end"] == 1.0
    fill_short_gaps(schedule, maximum_gap_seconds=0.5)
    assert schedule[0]["end"] == 1.0
