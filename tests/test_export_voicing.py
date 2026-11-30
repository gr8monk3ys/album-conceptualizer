"""The notes the MIDI and MusicXML exports sound. Needs the [music] extra (make verify-optional)."""

import pytest


pytest.importorskip("pretty_midi")
pytest.importorskip("music21")

import music21

from album_conceptualizer.export.midi import chord_to_midi_notes
from album_conceptualizer.export.musicxml import MusicXMLExporter
from album_conceptualizer.models.music_theory import Chord


@pytest.mark.parametrize(
    ("symbol", "notes"),
    [
        ("Cb", [59, 63, 66]),
        ("Fb", [64, 68, 71]),
        ("E#", [65, 69, 72]),
        ("B#", [72, 76, 79]),
        ("Bb", [70, 74, 77]),
        ("Cmaj9", [60, 64, 67, 71, 74]),
        ("C7sus4", [60, 65, 67, 70]),
        ("C/Fb", [52, 60, 64, 67]),
    ],
)
def test_midi_notes(symbol: str, notes: list[int]) -> None:
    assert chord_to_midi_notes(Chord.from_symbol(symbol)) == notes


@pytest.mark.parametrize("symbol", ["Bb", "Ab/Eb", "Cbmaj7", "Cmaj9", "C7sus4", "F#m7b5", "C(b5)"])
def test_musicxml_sounds_the_same_notes_as_midi(symbol: str, tmp_path) -> None:
    path = MusicXMLExporter().export_from_symbols([symbol], tmp_path / "chord.musicxml")

    sounded = music21.converter.parse(str(path)).recurse().getElementsByClass("Chord")
    realised = [c for c in sounded if not isinstance(c, music21.harmony.ChordSymbol)]
    assert [p.midi for p in realised[0].pitches] == chord_to_midi_notes(Chord.from_symbol(symbol))

    harmony = path.read_text()
    assert f"<root-step>{symbol[0]}</root-step>" in harmony
