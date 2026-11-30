"""Chord.from_symbol over the whole symbol grammar the web app accepts (apps/web/src/lib/chords.ts)."""

from itertools import product

import pytest

from album_conceptualizer.models.music_theory import Chord, ChordQuality, InvalidChordSymbol


Q = ChordQuality

# quality token -> the quality it must parse to when nothing follows it
QUALITY_TOKENS = {
    "": Q.MAJOR,
    "maj": Q.MAJOR,
    "m": Q.MINOR,
    "min": Q.MINOR,
    "dim": Q.DIMINISHED,
    "dim7": Q.DIMINISHED_7,
    "aug": Q.AUGMENTED,
    "maj7": Q.MAJOR_7,
    "maj9": Q.MAJOR_7,
    "maj11": Q.MAJOR_7,
    "maj13": Q.MAJOR_7,
    "m7b5": Q.HALF_DIMINISHED,
    "sus": Q.SUS4,
    "sus2": Q.SUS2,
    "sus4": Q.SUS4,
    "add9": Q.ADD9,
    "add11": Q.MAJOR,
    "add13": Q.MAJOR,
    "5": Q.POWER,
}
ROOTS = [f"{letter}{accidental}" for letter in "ABCDEFG" for accidental in ("", "#", "b")]
TAILS = ["", "6", "7", "9", "11", "13", "b5", "#9", "69", "7b9", "7#11", "9sus4", "add9", "7sus"]
BASSES = ["", "/E", "/Bb", "/F#"]

MINOR_TOKENS = {"m", "min", "dim", "dim7", "m7b5"}
MINOR_THIRD = {Q.MINOR, Q.MINOR_7, Q.DIMINISHED, Q.DIMINISHED_7, Q.HALF_DIMINISHED}


@pytest.mark.parametrize(
    ("symbol", "quality", "extensions"),
    [
        ("Cmaj", Q.MAJOR, []),
        ("Cmaj9", Q.MAJOR_7, ["9"]),
        ("Cmaj13", Q.MAJOR_7, ["13"]),
        ("Cmin", Q.MINOR, []),
        ("C6", Q.MAJOR, ["6"]),
        ("Cm6", Q.MINOR, ["6"]),
        ("C9", Q.DOMINANT_7, ["9"]),
        ("C13", Q.DOMINANT_7, ["13"]),
        ("Cm9", Q.MINOR_7, ["9"]),
        ("Cm7", Q.MINOR_7, []),
        ("C7b9", Q.DOMINANT_7, ["b9"]),
        ("C69", Q.MAJOR, ["6", "9"]),
        ("Csus", Q.SUS4, []),
        ("C7sus4", Q.DOMINANT_7, ["sus4"]),
        ("Cmadd9", Q.MINOR, ["add9"]),
        ("Cb", Q.MAJOR, []),
    ],
)
def test_known_symbols(symbol: str, quality: ChordQuality, extensions: list[str]) -> None:
    chord = Chord.from_symbol(symbol)
    assert (chord.quality, chord.extensions) == (quality, extensions)


@pytest.mark.parametrize("root", ROOTS)
def test_grammar_invariants(root: str) -> None:
    for token, tail, bass in product(QUALITY_TOKENS, TAILS, BASSES):
        if not token and tail[:1] in ("b", "#") and len(root) == 1:
            continue  # "Cb5" is a Cb power chord, not C with a flat five
        symbol = f"{root}{token}{tail}{bass}"
        chord = Chord.from_symbol(symbol)

        assert chord.root == root, symbol
        assert chord.bass_note == (bass[1:] or None), symbol
        # "maj…" never turns minor: only m, min, dim and m7b5 give a minor third
        assert (chord.quality in MINOR_THIRD) == (token in MINOR_TOKENS), symbol
        if not tail:
            assert chord.quality == QUALITY_TOKENS[token], symbol
        # nothing typed is dropped: the normalised symbol parses back to the same chord
        assert Chord.from_symbol(chord.to_symbol()) == chord, (symbol, chord.to_symbol())


@pytest.mark.parametrize("symbol", ["", "H", "Cxyz", "C/", "Cmaj7/H", "7", "C maj7"])
def test_unreadable_symbol_is_rejected(symbol: str) -> None:
    with pytest.raises(InvalidChordSymbol):
        Chord.from_symbol(symbol)


def test_unreadable_symbol_is_a_422_at_the_api(client) -> None:
    resp = client.post("/api/v1/theory/chord/analyze", json={"symbol": "Cxyz"})
    assert resp.status_code == 422
    assert "Cxyz" in resp.json()["detail"]
