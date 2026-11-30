"""Music theory utilities endpoints."""

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from album_conceptualizer.models.music_theory import (
    Chord,
    ChordQuality,
    Key,
    NotationError,
    Scale,
    ScaleType,
    note_offset,
)


router = APIRouter()

# Names for Chord.semitones(); 9 is "6" except in a diminished seventh, where it is "bb7".
_INTERVAL_NAMES = {
    0: "1",
    2: "2",
    3: "b3",
    4: "3",
    5: "4",
    6: "b5",
    7: "5",
    8: "#5",
    9: "6",
    10: "b7",
    11: "7",
    13: "b9",
    14: "9",
    15: "#9",
    16: "b11",
    17: "11",
    18: "#11",
    20: "b13",
    21: "13",
    22: "#13",
}


class ChordAnalysisRequest(BaseModel):
    """Request for chord analysis."""

    symbol: str = Field(..., description="Chord symbol like 'Am7', 'Cmaj7', 'F/C'")


class ChordAnalysisResponse(BaseModel):
    """Response for chord analysis."""

    input: str
    root: str
    quality: str
    bass_note: str | None
    normalized_symbol: str
    intervals: list[str]


class ScaleRequest(BaseModel):
    """Request for scale generation."""

    root: str = Field(..., description="Root note like 'C', 'F#', 'Bb'")
    scale_type: str = Field(default="major", description="Scale type")


class ScaleResponse(BaseModel):
    """Response for scale data."""

    root: str
    scale_type: str
    notes: list[str]


class KeyAnalysisResponse(BaseModel):
    """Response for key analysis."""

    tonic: str
    mode: str
    diatonic_chords: list[str]
    common_progressions: list[list[str]]
    relative_key: dict[str, str]


class ProgressionAnalysisRequest(BaseModel):
    """Request for progression analysis."""

    chords: list[str] = Field(..., description="List of chord symbols")
    key: str | None = Field(default=None, description="Key context like 'C major'")


class ProgressionAnalysisResponse(BaseModel):
    """Response for progression analysis."""

    chords: list[str]
    key: str | None
    roman_numerals: list[str]
    analysis: str


class ChordSuggestionResponse(BaseModel):
    """Response for chord suggestions."""

    current_chord: str
    suggestions: list[dict[str, str]]
    context: str


# Roman numerals by semitones above the tonic. A minor key counts from its own scale, so the
# chord on its third degree is III, not bIII.
_MAJOR_KEY_DEGREES = ["I", "bII", "II", "bIII", "III", "IV", "#IV", "V", "bVI", "VI", "bVII", "VII"]
_MINOR_KEY_DEGREES = ["I", "bII", "II", "III", "#III", "IV", "#IV", "V", "VI", "#VI", "VII", "#VII"]
_NUMERAL_MARKS = {
    ChordQuality.DIMINISHED: "°",
    ChordQuality.DIMINISHED_7: "°",
    ChordQuality.HALF_DIMINISHED: "ø",
    ChordQuality.AUGMENTED: "+",
}


@router.post("/chord/analyze", response_model=ChordAnalysisResponse)
async def analyze_chord(data: ChordAnalysisRequest) -> ChordAnalysisResponse:
    """
    Analyze a chord symbol.

    Parses the chord and returns its components.
    """
    chord = Chord.from_symbol(data.symbol)

    return ChordAnalysisResponse(
        input=data.symbol,
        root=chord.root,
        quality=chord.quality.value,
        bass_note=chord.bass_note,
        normalized_symbol=chord.to_symbol(),
        intervals=[
            "bb7"
            if chord.quality == ChordQuality.DIMINISHED_7 and tone == 9
            else _INTERVAL_NAMES[tone]
            for tone in chord.semitones()
        ],
    )


@router.get("/scale", response_model=ScaleResponse)
async def get_scale(
    root: str = Query(..., description="Root note"),
    scale_type: str = Query("major", description="Scale type"),
) -> ScaleResponse:
    """
    Generate a scale.

    Returns the notes in the specified scale.
    """
    # Map string to enum
    try:
        st = ScaleType(scale_type)
    except ValueError:
        st = ScaleType.MAJOR

    scale = Scale(root=root, scale_type=st)

    return ScaleResponse(
        root=root,
        scale_type=scale_type,
        notes=scale.get_notes(),
    )


@router.get("/scale/types", response_model=list[str])
async def list_scale_types() -> list[str]:
    """List all available scale types."""
    return [st.value for st in ScaleType]


@router.get("/key/{tonic}/{mode}", response_model=KeyAnalysisResponse)
async def analyze_key(tonic: str, mode: str = "major") -> KeyAnalysisResponse:
    """
    Analyze a musical key.

    Returns diatonic chords, common progressions, and relative key.
    """
    key = Key(tonic=tonic, mode=mode)
    relative = key.relative_key()

    return KeyAnalysisResponse(
        tonic=tonic,
        mode=mode,
        diatonic_chords=key.get_diatonic_chords(),
        common_progressions=key.get_common_progressions(),
        relative_key={"tonic": relative.tonic, "mode": relative.mode},
    )


@router.post("/progression/analyze", response_model=ProgressionAnalysisResponse)
async def analyze_progression(data: ProgressionAnalysisRequest) -> ProgressionAnalysisResponse:
    """
    Analyze a chord progression.

    Provides Roman numeral analysis if key is specified.
    """
    roman_numerals = []
    analysis_parts = []

    if data.key:
        # Parse key
        key_parts = data.key.split()
        tonic = key_parts[0] if key_parts else "C"
        mode = key_parts[1] if len(key_parts) > 1 else "major"
        key = Key(tonic=tonic, mode=mode)

        # Get diatonic chords for reference
        diatonic = key.get_diatonic_chords()
        analysis_parts.append(f"Key: {tonic} {mode}")
        analysis_parts.append(f"Diatonic chords: {', '.join(diatonic)}")

        for chord_symbol in data.chords:
            try:
                chord = Chord.from_symbol(chord_symbol)
                interval = (note_offset(chord.root) - note_offset(tonic)) % 12
            except NotationError:
                roman_numerals.append("?")
                continue

            numeral = (_MINOR_KEY_DEGREES if mode == "minor" else _MAJOR_KEY_DEGREES)[interval]
            if 3 in chord.semitones():
                numeral = numeral.lower()
            roman_numerals.append(numeral + _NUMERAL_MARKS.get(chord.quality, ""))
    else:
        roman_numerals = ["?" for _ in data.chords]
        analysis_parts.append("No key specified - cannot determine Roman numerals")

    return ProgressionAnalysisResponse(
        chords=data.chords,
        key=data.key,
        roman_numerals=roman_numerals,
        analysis="\n".join(analysis_parts),
    )


@router.get("/progression/suggest", response_model=ChordSuggestionResponse)
async def suggest_next_chord(
    current: str = Query(..., description="Current chord"),
    key: str | None = Query(None, description="Key context"),
    style: str = Query("pop", description="Style: pop, jazz, rock, classical"),
) -> ChordSuggestionResponse:
    """
    Suggest next chords based on current chord and style.

    Uses common chord progression patterns.
    """
    suggestions = []
    context_parts = []

    chord = Chord.from_symbol(current)
    context_parts.append(f"Current chord: {chord.to_symbol()}")

    # Style-based suggestions
    if style == "pop":
        # Common pop progressions
        suggestions = [
            {"chord": "G", "reason": "V chord - strong resolution"},
            {"chord": "Am", "reason": "vi chord - emotional turn"},
            {"chord": "F", "reason": "IV chord - classic movement"},
            {"chord": "Dm", "reason": "ii chord - pre-dominant"},
        ]
        context_parts.append("Style: Pop - using common I-V-vi-IV patterns")

    elif style == "jazz":
        suggestions = [
            {"chord": "Dm7", "reason": "ii7 - jazz ii-V setup"},
            {"chord": "G7", "reason": "V7 - dominant resolution"},
            {"chord": "Cmaj7", "reason": "Imaj7 - tonic arrival"},
            {"chord": "Am7", "reason": "vi7 - relative minor color"},
        ]
        context_parts.append("Style: Jazz - using ii-V-I and extensions")

    elif style == "rock":
        suggestions = [
            {"chord": "G", "reason": "Power chord movement"},
            {"chord": "F", "reason": "bVII - rock cadence"},
            {"chord": "Am", "reason": "Relative minor"},
            {"chord": "D", "reason": "V - classic rock resolution"},
        ]
        context_parts.append("Style: Rock - using power chords and modal mixture")

    else:
        suggestions = [
            {"chord": "G", "reason": "Dominant resolution"},
            {"chord": "F", "reason": "Subdominant"},
            {"chord": "Am", "reason": "Relative minor"},
        ]
        context_parts.append("Style: Classical - using functional harmony")

    return ChordSuggestionResponse(
        current_chord=current,
        suggestions=suggestions,
        context="\n".join(context_parts),
    )


@router.get("/chord/qualities", response_model=list[str])
async def list_chord_qualities() -> list[str]:
    """List all supported chord qualities."""
    return [q.value for q in ChordQuality]
