"""Music theory data models."""

import re
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator


class ChordQuality(StrEnum):
    """Common chord qualities."""

    MAJOR = "major"
    MINOR = "minor"
    DIMINISHED = "diminished"
    AUGMENTED = "augmented"
    DOMINANT_7 = "dominant_7"
    MAJOR_7 = "major_7"
    MINOR_7 = "minor_7"
    HALF_DIMINISHED = "half_diminished"
    DIMINISHED_7 = "diminished_7"
    SUS2 = "sus2"
    SUS4 = "sus4"
    ADD9 = "add9"
    POWER = "power"


class ScaleType(StrEnum):
    """Common scale types."""

    MAJOR = "major"
    NATURAL_MINOR = "natural_minor"
    HARMONIC_MINOR = "harmonic_minor"
    MELODIC_MINOR = "melodic_minor"
    DORIAN = "dorian"
    PHRYGIAN = "phrygian"
    LYDIAN = "lydian"
    MIXOLYDIAN = "mixolydian"
    LOCRIAN = "locrian"
    PENTATONIC_MAJOR = "pentatonic_major"
    PENTATONIC_MINOR = "pentatonic_minor"
    BLUES = "blues"


class NotationError(ValueError):
    """Something written in note or chord notation that cannot be read."""


class InvalidNoteName(NotationError):
    """Not a note name."""

    def __init__(self, note: str) -> None:
        super().__init__(
            f"Unreadable note name {note!r}: write a letter A-G with optional sharps or flats, "
            "e.g. 'C', 'F#', 'Bb'."
        )


class InvalidChordSymbol(NotationError):
    """A chord symbol the parser cannot read."""

    def __init__(self, symbol: str) -> None:
        super().__init__(
            f"Unreadable chord symbol {symbol!r}: write a root A-G with an optional # or b, "
            "then a quality and extensions, e.g. 'Am7', 'F#m7b5', 'Cmaj9', 'G/B'."
        )


# The same grammar apps/web/src/lib/chords.ts accepts; keep the two in step.
_CHORD_SYMBOL = re.compile(
    r"(?P<root>[A-G][#b]?)"
    r"(?P<quality>m7b5|maj13|maj11|maj9|maj7|maj|dim7|dim|aug|min|m|sus2|sus4|sus"
    r"|add9|add11|add13|5)?"
    r"(?P<tail>(?:[b#]?(?:5|6|7|9|11|13)|\([b#]?(?:5|6|7|9|11|13)\)|add(?:9|11|13)|sus[24]?)*)"
    r"(?:/(?P<bass>[A-G][#b]?))?"
)
_EXTENSION = re.compile(r"[b#]?(?:5|6|7|9|11|13)|add(?:9|11|13)|sus[24]?")
_UPPER_EXTENSIONS = (["9"], ["11"], ["13"])

_LETTERS = "CDEFGAB"
_NATURAL_OFFSETS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_NOTE_NAME = re.compile(r"[A-G](?:#*|b*)")


def note_offset(note: str) -> int:
    """Semitones above C, not wrapped to the octave: 'Cb' is -1 and 'B#' is 12."""
    if not _NOTE_NAME.fullmatch(note):
        raise InvalidNoteName(note)
    return _NATURAL_OFFSETS[note[0]] + note.count("#") - note.count("b")


def _spell(root: str, letter_steps: int, semitones: int) -> str:
    """The note `semitones` above `root`, written on the letter `letter_steps` above its letter."""
    target = note_offset(root) + semitones
    letter = _LETTERS[(_LETTERS.index(root[0]) + letter_steps) % 7]
    alter = (target - _NATURAL_OFFSETS[letter] + 6) % 12 - 6
    return letter + ("#" * alter if alter > 0 else "b" * -alter)


class Chord(BaseModel):
    """A musical chord."""

    root: str = Field(description="Root note (e.g., 'C', 'F#', 'Bb')")
    quality: ChordQuality = Field(default=ChordQuality.MAJOR)
    bass_note: str | None = Field(default=None, description="Bass note for slash chords")
    extensions: list[str] = Field(default_factory=list, description="Extensions like '9', '#11'")

    # Roman numeral analysis
    roman_numeral: str | None = Field(
        default=None, description="Roman numeral in context (e.g., 'IV', 'vi', 'V/V')"
    )
    function: str | None = Field(
        default=None, description="Harmonic function (tonic, subdominant, dominant)"
    )

    @field_validator("extensions")
    @classmethod
    def _extensions_in_grammar(cls, extensions: list[str]) -> list[str]:
        for extension in extensions:
            if not _EXTENSION.fullmatch(extension):
                raise ValueError(
                    f"Unknown chord extension {extension!r}: "
                    "use e.g. '6', '9', 'b5', '#11', 'add9', 'sus4'."
                )
        return extensions

    def semitones(self) -> list[int]:
        """Semitones above the root of every chord tone, extensions included."""
        tones = set(_QUALITY_SEMITONES[self.quality])
        for extension in self.extensions:
            if extension.startswith("sus"):
                tones -= {3, 4}
                tones.add(2 if extension == "sus2" else 5)
                continue
            degree = extension.removeprefix("add").lstrip("b#")
            if degree == "7":
                # in a chord symbol a plain 7 is already the minor seventh
                tone = 11 if extension.startswith("#") else 10
            else:
                tone = _DEGREE_SEMITONES[degree] + extension.count("#") - extension.count("b")
            if degree == "5":
                tones -= {6, 7, 8}
            tones.add(tone)

        # "C13" and "Cm11" are stacked thirds: the 9th comes with them unless one is written.
        degrees = {extension.lstrip("b#") for extension in self.extensions}
        if self.quality in _SEVENTHS and {"11", "13"} & set(self.extensions) and "9" not in degrees:
            tones.add(14)
        return sorted(tones)

    def suffix(self) -> str:
        """The symbol without its root and bass: 'maj9' for Cmaj9, '' for C."""
        quality_symbols = {
            ChordQuality.MAJOR: "",
            ChordQuality.MINOR: "m",
            ChordQuality.DIMINISHED: "dim",
            ChordQuality.AUGMENTED: "aug",
            ChordQuality.DOMINANT_7: "7",
            ChordQuality.MAJOR_7: "maj7",
            ChordQuality.MINOR_7: "m7",
            ChordQuality.HALF_DIMINISHED: "m7b5",
            ChordQuality.DIMINISHED_7: "dim7",
            ChordQuality.SUS2: "sus2",
            ChordQuality.SUS4: "sus4",
            ChordQuality.ADD9: "add9",
            ChordQuality.POWER: "5",
        }

        quality = quality_symbols[self.quality]
        extensions = list(self.extensions)
        # A seventh chord with a 9/11/13 on top is written "maj9", "9", "m11", not "maj79".
        if self.quality in _SEVENTHS and extensions[:1] in _UPPER_EXTENSIONS:
            quality = quality[:-1] + extensions.pop(0)

        # "Cb5" would read back as a Cb power chord, so a major triad spells its quality here.
        if not quality and extensions and extensions[0][0] in "b#":
            quality = "maj"

        return quality + "".join(extensions)

    def to_symbol(self) -> str:
        """Convert to chord symbol (e.g., 'Cmaj7', 'Am', 'G/B')."""
        symbol = f"{self.root}{self.suffix()}"
        if self.bass_note:
            symbol += f"/{self.bass_note}"
        return symbol

    @classmethod
    def from_symbol(cls, symbol: str) -> "Chord":
        """Parse a chord symbol into a Chord object.

        Raises:
            InvalidChordSymbol: the symbol is not a chord this grammar can read.
        """
        text = symbol.strip()
        match = _CHORD_SYMBOL.fullmatch(text[:1].upper() + text[1:])
        if match is None:
            raise InvalidChordSymbol(symbol)

        quality, extensions = _QUALITY_TOKENS[match["quality"] or ""]
        extensions = [*extensions, *_EXTENSION.findall(match["tail"])]

        # "Cmajadd9" and "Cmajsus4" are the plain "Cadd9" and "Csus4".
        if quality is ChordQuality.MAJOR and extensions[:1] and extensions[0] in _QUALITY_TOKENS:
            quality, carried = _QUALITY_TOKENS[extensions[0]]
            extensions = [*carried, *extensions[1:]]

        # "C7", "C9", "Am11": a bare 7/9/11/13 on a triad implies the minor seventh.
        if quality in _IMPLIED_SEVENTH and extensions[:1] in (["7"], *_UPPER_EXTENSIONS):
            quality = _IMPLIED_SEVENTH[quality]
            if extensions[0] == "7":
                extensions = extensions[1:]

        return cls(
            root=match["root"], quality=quality, bass_note=match["bass"], extensions=extensions
        )


_IMPLIED_SEVENTH = {
    ChordQuality.MAJOR: ChordQuality.DOMINANT_7,
    ChordQuality.MINOR: ChordQuality.MINOR_7,
}
_SEVENTHS = (ChordQuality.DOMINANT_7, ChordQuality.MAJOR_7, ChordQuality.MINOR_7)

_QUALITY_SEMITONES = {
    ChordQuality.MAJOR: [0, 4, 7],
    ChordQuality.MINOR: [0, 3, 7],
    ChordQuality.DIMINISHED: [0, 3, 6],
    ChordQuality.AUGMENTED: [0, 4, 8],
    ChordQuality.DOMINANT_7: [0, 4, 7, 10],
    ChordQuality.MAJOR_7: [0, 4, 7, 11],
    ChordQuality.MINOR_7: [0, 3, 7, 10],
    ChordQuality.HALF_DIMINISHED: [0, 3, 6, 10],
    ChordQuality.DIMINISHED_7: [0, 3, 6, 9],
    ChordQuality.SUS2: [0, 2, 7],
    ChordQuality.SUS4: [0, 5, 7],
    ChordQuality.ADD9: [0, 4, 7, 14],
    ChordQuality.POWER: [0, 7],
}
_DEGREE_SEMITONES = {"5": 7, "6": 9, "9": 14, "11": 17, "13": 21}

# quality token -> (quality, extensions the token carries)
_QUALITY_TOKENS: dict[str, tuple[ChordQuality, list[str]]] = {
    "": (ChordQuality.MAJOR, []),
    "maj": (ChordQuality.MAJOR, []),
    "m": (ChordQuality.MINOR, []),
    "min": (ChordQuality.MINOR, []),
    "dim": (ChordQuality.DIMINISHED, []),
    "dim7": (ChordQuality.DIMINISHED_7, []),
    "aug": (ChordQuality.AUGMENTED, []),
    "maj7": (ChordQuality.MAJOR_7, []),
    "maj9": (ChordQuality.MAJOR_7, ["9"]),
    "maj11": (ChordQuality.MAJOR_7, ["11"]),
    "maj13": (ChordQuality.MAJOR_7, ["13"]),
    "m7b5": (ChordQuality.HALF_DIMINISHED, []),
    "sus": (ChordQuality.SUS4, []),
    "sus2": (ChordQuality.SUS2, []),
    "sus4": (ChordQuality.SUS4, []),
    "add9": (ChordQuality.ADD9, []),
    "add11": (ChordQuality.MAJOR, ["add11"]),
    "add13": (ChordQuality.MAJOR, ["add13"]),
    "5": (ChordQuality.POWER, []),
}


class Scale(BaseModel):
    """A musical scale."""

    root: str = Field(description="Root note")
    scale_type: ScaleType = Field(default=ScaleType.MAJOR)

    def get_notes(self) -> list[str]:
        """Get the notes in the scale."""
        intervals = {
            ScaleType.MAJOR: [0, 2, 4, 5, 7, 9, 11],
            ScaleType.NATURAL_MINOR: [0, 2, 3, 5, 7, 8, 10],
            ScaleType.HARMONIC_MINOR: [0, 2, 3, 5, 7, 8, 11],
            ScaleType.MELODIC_MINOR: [0, 2, 3, 5, 7, 9, 11],
            ScaleType.DORIAN: [0, 2, 3, 5, 7, 9, 10],
            ScaleType.PHRYGIAN: [0, 1, 3, 5, 7, 8, 10],
            ScaleType.LYDIAN: [0, 2, 4, 6, 7, 9, 11],
            ScaleType.MIXOLYDIAN: [0, 2, 4, 5, 7, 9, 10],
            ScaleType.LOCRIAN: [0, 1, 3, 5, 6, 8, 10],
            ScaleType.PENTATONIC_MAJOR: [0, 2, 4, 7, 9],
            ScaleType.PENTATONIC_MINOR: [0, 3, 5, 7, 10],
            ScaleType.BLUES: [0, 3, 5, 6, 7, 10],
        }

        # Which letter each degree sits on; seven-note scales use every letter once.
        letter_steps = {
            ScaleType.PENTATONIC_MAJOR: [0, 1, 2, 4, 5],
            ScaleType.PENTATONIC_MINOR: [0, 2, 3, 4, 6],
            ScaleType.BLUES: [0, 2, 3, 4, 4, 6],
        }.get(self.scale_type, list(range(7)))

        return [
            _spell(self.root, step, semitones)
            for step, semitones in zip(letter_steps, intervals[self.scale_type], strict=True)
        ]


class Key(BaseModel):
    """A musical key."""

    tonic: str = Field(description="Tonic note")
    mode: str = Field(default="major", description="Mode (major, minor)")

    def get_diatonic_chords(self) -> list[str]:
        """Get the diatonic chords in Roman numerals."""
        if self.mode == "major":
            return ["I", "ii", "iii", "IV", "V", "vi", "vii°"]
        else:  # minor
            return ["i", "ii°", "III", "iv", "v", "VI", "VII"]

    def get_common_progressions(self) -> list[list[str]]:
        """Get common chord progressions in this key."""
        if self.mode == "major":
            return [
                ["I", "V", "vi", "IV"],  # Pop progression
                ["I", "IV", "V", "I"],  # Classic
                ["I", "vi", "IV", "V"],  # 50s progression
                ["ii", "V", "I"],  # Jazz turnaround
                ["I", "IV", "vi", "V"],  # Axis progression
            ]
        else:
            return [
                ["i", "VI", "III", "VII"],  # Andalusian cadence variation
                ["i", "iv", "v", "i"],  # Minor classic
                ["i", "VII", "VI", "VII"],  # Aeolian vamp
                ["i", "iv", "VII", "III"],  # Minor pop
            ]

    def relative_key(self) -> "Key":
        """Get the relative major or minor key."""
        if self.mode == "major":
            return Key(tonic=_spell(self.tonic, 5, 9), mode="minor")
        return Key(tonic=_spell(self.tonic, 2, 3), mode="major")


class TimeSignature(BaseModel):
    """A time signature."""

    numerator: int = Field(ge=1, description="Beats per measure")
    denominator: int = Field(ge=1, description="Note value of one beat")

    def __str__(self) -> str:
        return f"{self.numerator}/{self.denominator}"

    @classmethod
    def from_string(cls, s: str) -> "TimeSignature":
        """Parse a time signature string."""
        parts = s.split("/")
        return cls(numerator=int(parts[0]), denominator=int(parts[1]))


class ChordProgression(BaseModel):
    """A chord progression with analysis."""

    id: UUID = Field(default_factory=uuid4)
    name: str | None = None
    chords: list[Chord] = Field(default_factory=list)
    key: Key | None = None

    # Metadata
    genre: str | None = None
    subgenre: str | None = None
    era: str | None = None
    section_type: str | None = None

    # Analysis
    roman_numerals: list[str] = Field(default_factory=list)
    function_analysis: str | None = None

    # Emotional mapping
    valence: float | None = Field(default=None, ge=-1.0, le=1.0)
    arousal: float | None = Field(default=None, ge=-1.0, le=1.0)
    emotional_descriptors: list[str] = Field(default_factory=list)

    def to_symbols(self) -> list[str]:
        """Get chord symbols."""
        return [c.to_symbol() for c in self.chords]

    def to_roman_numerals(self) -> list[str]:
        """Get Roman numeral analysis."""
        if self.roman_numerals:
            return self.roman_numerals
        return [c.roman_numeral for c in self.chords if c.roman_numeral]


class EmotionMapping(BaseModel):
    """Mapping between emotional states and musical characteristics."""

    id: UUID = Field(default_factory=uuid4)
    name: str = Field(description="Emotion name (e.g., 'melancholy', 'triumphant')")

    # Russell's circumplex model coordinates
    valence: float = Field(ge=-1.0, le=1.0, description="Negative to positive")
    arousal: float = Field(ge=-1.0, le=1.0, description="Calm to energetic")

    # Musical characteristics
    suggested_modes: list[str] = Field(default_factory=list)
    suggested_tempos: tuple[int, int] = Field(default=(60, 180))
    harmonic_character: str | None = None
    dynamic_tendency: str | None = None

    # Common progressions for this emotion
    typical_progressions: list[list[str]] = Field(default_factory=list)

    # Instrumentation suggestions
    instrument_suggestions: list[str] = Field(default_factory=list)

    # Example songs
    reference_songs: list[str] = Field(default_factory=list)
