"""Note spelling, chord tones and what the exporters actually sound."""

from itertools import product

import pytest

from album_conceptualizer.models.music_theory import (
    Chord,
    InvalidNoteName,
    Key,
    Scale,
    ScaleType,
    note_offset,
)


LETTERS = "CDEFGAB"
ROOTS = [f"{letter}{accidental}" for letter in LETTERS for accidental in ("", "#", "b")]
HEPTATONIC = [
    ScaleType.MAJOR,
    ScaleType.NATURAL_MINOR,
    ScaleType.HARMONIC_MINOR,
    ScaleType.MELODIC_MINOR,
    ScaleType.DORIAN,
    ScaleType.PHRYGIAN,
    ScaleType.LYDIAN,
    ScaleType.MIXOLYDIAN,
    ScaleType.LOCRIAN,
]


@pytest.mark.parametrize(
    ("note", "offset"),
    [("C", 0), ("Cb", -1), ("B#", 12), ("E#", 5), ("Fb", 4), ("Bb", 10), ("Cbb", -2), ("F##", 7)],
)
def test_note_offset(note: str, offset: int) -> None:
    assert note_offset(note) == offset


@pytest.mark.parametrize("note", ["", "H", "c", "C#b", "Bb4", "Z invalid"])
def test_note_offset_rejects_non_notes(note: str) -> None:
    with pytest.raises(InvalidNoteName):
        note_offset(note)


@pytest.mark.parametrize(
    ("root", "scale_type", "notes"),
    [
        ("F", ScaleType.MAJOR, ["F", "G", "A", "Bb", "C", "D", "E"]),
        ("Db", ScaleType.MAJOR, ["Db", "Eb", "F", "Gb", "Ab", "Bb", "C"]),
        ("Gb", ScaleType.MAJOR, ["Gb", "Ab", "Bb", "Cb", "Db", "Eb", "F"]),
        ("Ab", ScaleType.MAJOR, ["Ab", "Bb", "C", "Db", "Eb", "F", "G"]),
        ("Cb", ScaleType.MAJOR, ["Cb", "Db", "Eb", "Fb", "Gb", "Ab", "Bb"]),
        ("C#", ScaleType.MAJOR, ["C#", "D#", "E#", "F#", "G#", "A#", "B#"]),
        ("C", ScaleType.NATURAL_MINOR, ["C", "D", "Eb", "F", "G", "Ab", "Bb"]),
        ("A", ScaleType.HARMONIC_MINOR, ["A", "B", "C", "D", "E", "F", "G#"]),
        ("C", ScaleType.PENTATONIC_MINOR, ["C", "Eb", "F", "G", "Bb"]),
        ("F", ScaleType.PENTATONIC_MAJOR, ["F", "G", "A", "C", "D"]),
        ("C", ScaleType.BLUES, ["C", "Eb", "F", "Gb", "G", "Bb"]),
    ],
)
def test_scale_spelling(root: str, scale_type: ScaleType, notes: list[str]) -> None:
    assert Scale(root=root, scale_type=scale_type).get_notes() == notes


@pytest.mark.parametrize(("root", "scale_type"), list(product(ROOTS, HEPTATONIC)))
def test_seven_note_scales_use_each_letter_once(root: str, scale_type: ScaleType) -> None:
    notes = Scale(root=root, scale_type=scale_type).get_notes()
    start = LETTERS.index(root[0])

    assert notes[0] == root
    assert [note[0] for note in notes] == [LETTERS[(start + i) % 7] for i in range(7)]
    offsets = [(note_offset(note) - note_offset(root)) % 12 for note in notes]
    assert offsets == sorted(offsets)
    assert len(set(offsets)) == 7


@pytest.mark.parametrize("tonic", ROOTS)
def test_relative_key_round_trips(tonic: str) -> None:
    major = Key(tonic=tonic, mode="major")
    minor = major.relative_key()

    assert minor.mode == "minor"
    assert (note_offset(tonic) - note_offset(minor.tonic)) % 12 == 3
    assert minor.relative_key() == major


def test_relative_major_of_c_minor_is_e_flat() -> None:
    assert Key(tonic="C", mode="minor").relative_key().tonic == "Eb"


@pytest.mark.parametrize(
    ("symbol", "semitones"),
    [
        ("C", [0, 4, 7]),
        ("C6", [0, 4, 7, 9]),
        ("Cm6", [0, 3, 7, 9]),
        ("C69", [0, 4, 7, 9, 14]),
        ("C9", [0, 4, 7, 10, 14]),
        ("Cmaj9", [0, 4, 7, 11, 14]),
        # a bare 11 or 13 on a seventh chord carries the 9th with it
        ("Cm11", [0, 3, 7, 10, 14, 17]),
        ("C13", [0, 4, 7, 10, 14, 21]),
        ("Cmaj13", [0, 4, 7, 11, 14, 21]),
        ("C13b9", [0, 4, 7, 10, 13, 21]),
        ("C7#11", [0, 4, 7, 10, 18]),
        ("C7sus4", [0, 5, 7, 10]),
        ("C9sus", [0, 5, 7, 10, 14]),
        ("C7b5", [0, 4, 6, 10]),
        ("C7#5", [0, 4, 8, 10]),
        ("C7b9", [0, 4, 7, 10, 13]),
        ("Cmaj7#11", [0, 4, 7, 11, 18]),
        ("Cadd11", [0, 4, 7, 17]),
        ("Cmadd9", [0, 3, 7, 14]),
        ("Cdim7", [0, 3, 6, 9]),
        ("C5", [0, 7]),
    ],
)
def test_chord_semitones(symbol: str, semitones: list[int]) -> None:
    assert Chord.from_symbol(symbol).semitones() == semitones


def test_parenthesised_alteration_keeps_a_natural_root() -> None:
    flat_five = Chord.from_symbol("C(b5)")
    assert (flat_five.root, flat_five.semitones()) == ("C", [0, 4, 6])
    assert Chord.from_symbol(flat_five.to_symbol()) == flat_five

    power = Chord.from_symbol("Cb5")
    assert (power.root, power.semitones()) == ("Cb", [0, 7])

    assert Chord.from_symbol("G7(b9)") == Chord.from_symbol("G7b9")


def test_extensions_outside_the_grammar_cannot_be_constructed() -> None:
    with pytest.raises(ValueError, match="extension"):
        Chord(root="C", extensions=["maj7"])


def test_theory_api_spells_flats_and_names_extensions(client) -> None:
    scale = client.get("/api/v1/theory/scale", params={"root": "Db", "scale_type": "major"})
    assert scale.json()["notes"] == ["Db", "Eb", "F", "Gb", "Ab", "Bb", "C"]

    key = client.get("/api/v1/theory/key/C/minor")
    assert key.json()["relative_key"] == {"tonic": "Eb", "mode": "major"}

    chord = client.post("/api/v1/theory/chord/analyze", json={"symbol": "Cmaj9"})
    assert chord.json()["intervals"] == ["1", "3", "5", "7", "9"]
    dim7 = client.post("/api/v1/theory/chord/analyze", json={"symbol": "Cdim7"})
    assert dim7.json()["intervals"] == ["1", "b3", "b5", "bb7"]

    numerals = client.post(
        "/api/v1/theory/progression/analyze",
        json={"chords": ["Bb", "Eb", "F", "Gm"], "key": "Bb major"},
    )
    assert numerals.json()["roman_numerals"] == ["I", "IV", "V", "vi"]

    assert client.get("/api/v1/theory/scale", params={"root": "H"}).status_code == 422


@pytest.mark.parametrize(
    ("key", "chords", "numerals"),
    [
        (
            "C major",
            ["Am7", "Dm9", "G7", "Cmaj7", "Bm7b5", "Bdim", "Bb", "E", "Caug", "Gsus4"],
            ["vi", "ii", "V", "I", "viiø", "vii°", "bVII", "III", "I+", "V"],
        ),
        (
            "A minor",
            ["Am", "F", "C", "G", "Dm7", "E7", "Bdim", "Bb"],
            ["i", "VI", "III", "VII", "iv", "V", "ii°", "bII"],
        ),
        ("Eb major", ["Eb", "Cm", "Ab", "Bb7"], ["I", "vi", "IV", "V"]),
    ],
)
def test_roman_numerals(client, key: str, chords: list[str], numerals: list[str]) -> None:
    resp = client.post("/api/v1/theory/progression/analyze", json={"chords": chords, "key": key})
    assert resp.json()["roman_numerals"] == numerals
