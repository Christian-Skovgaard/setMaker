from dataclasses import dataclass, asdict
from music21 import *
import re
from datetime import datetime


@dataclass(frozen=True, slots=True) #obsolete
class Note:
    onset: float      # quarter notes from start of tune
    dur: float        # length in quarter notes
    midi: int         # 60 = middle C
    pitch: str        # e.g. "F#4"
    bar: int
    beat: float       # 1.0 = first beat of the bar

@dataclass
class Tune:
    tune_id: int
    stream: list[Note]
    name: str
    type: str
    meter: str
    mode: str
    composer: str

modes = {"major": "maj", "minor": "min", "dorian": "Dor", "mixolydian": "Mix", "lydian": "Lyd", "phrygian": "Phr", "locrian": "Loc"}

_DECOR = r"![^!\n]*!|\+[^+\n]*\+|[Tt][Rr]|[HJLMOPRSTO]"  # !slide!, +trill+, TR, J (slide), H (fermata), ...
_INLINE_FIELD = r"(\[[A-Za-z]:[^\]]*\])"                 # [M:3/4]: leave alone


def strip_decorations(body: str) -> str:
    """music21 turns unknown decoration letters into bogus C notes, so drop them."""
    out = []
    for line in body.split("\n"):
        if re.match(r"^[A-Za-z]:", line):  # field line (K:, w:, ...): leave alone
            out.append(line)
            continue
        out.append(re.sub(_INLINE_FIELD + "|" + _DECOR, lambda m: m.group(1) or "", line))
    return "\n".join(out)


def clean_abc(body: str) -> str:
    """Fix ABC quirks in the raw data that make music21 warn or crash."""
    body = body.replace("\r\n", "\n")
    body = re.sub(r"[uv](?=[A-Ga-g\[(,{^_=])", "", body)               # strip bow marks
    body = re.sub(r'[\^_<>@]?"[^"\n]*"', '', body)                      # chord symbols / annotations: "F^m", ^"Outro"
    body = re.sub(r"([A-Ga-g][,']*)\^(?![A-Ga-g^])", r"^\1", body)      # stray postfix sharp: f^ -> ^f
    body = re.sub(r"\^[ \t]+(?=[A-Ga-g])", "^", body)                   # "^ f" -> "^f"
    return strip_decorations(body)


def getStream (
    id: int,
    ABC: str,
    meterRaw:str,
    modeRaw:str,
    composer: str,
    name: str,
    type: str,
    date: str
    ) -> stream.Stream:
    # split key: "F#minor" -> ("F#", "minor"); "Gmajor" -> ("G", "major")
    m = re.match(r"^([A-G][#b]?)(\w+)$", modeRaw) #regex
    tonic, mode = m.group(1), m.group(2).lower()
    abc_key = tonic if mode == "major" else tonic + modes[mode].capitalize()

    body = clean_abc(ABC)

    fullABC = (
        f"X:{id}\n"
        f"T:{name}\n"
        f"M:{meterRaw}\n"
        f"L:1/8\n"
        f"K:{abc_key}\n"
        f"{body}\n"
    )
    s = converter.parse(fullABC, format="abc")

    s.metadata = metadata.Metadata()
    s.metadata.composer = composer
    s.metadata.title = name
    s.metadata.setCustom("type", type) #remember this is list! (tupple)
    s.metadata.setCustom("tune_id", id)
    s.metadata.dateCreated = str(date)[:10]  # "YYYY-MM-DD", works for str and date/datetime

    return s
