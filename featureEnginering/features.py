from dataclasses import dataclass
from typing import Callable
from music21 import stream

NAN = float("nan")


@dataclass(frozen=True, slots=True)
class Feature:
    name: str
    value: float  # NaN when it can't be computed


FeatureFn = Callable[[stream.Stream], list[Feature]]
FEATURES: list[FeatureFn] = []


def feature(fn: FeatureFn) -> FeatureFn:
    """Decorator: registers a feature function so compute() runs it."""
    FEATURES.append(fn)
    return fn


def _midis(s: stream.Stream) -> list[int]:
    return [n.pitch.midi for n in s.recurse().notes if n.isNote]


@feature
def pitch_range(s):
    midis = _midis(s)
    return [Feature("pitch_range", max(midis) - min(midis) if midis else NAN)]


@feature
def pitch_class_hist(s):
    counts = [0] * 12
    for n in s.recurse().notes:
        if n.isNote:
            counts[n.pitch.pitchClass] += 1
    total = sum(counts) or 1
    return [Feature(f"pc_hist_{i}", c / total) for i, c in enumerate(counts)]


METERS = ["4/4", "2/4", "3/4", "6/8", "9/8", "12/8", "3/2"]
TYPES = ["jig", "reel", "slip jig", "hornpipe", "polka", "slide", "waltz",
         "barndance", "strathspey", "three-two", "mazurka", "march"]


def _time_signature(s: stream.Stream):
    # getStream appends the db meter last, so take the last one
    return list(s.recurse().getElementsByClass("TimeSignature"))[-1]


@feature
def meter_onehot(s):
    m = _time_signature(s).ratioString
    return [Feature(f"meter_{x}", 1.0 if m == x else 0.0) for x in METERS]


@feature
def meter_numeric(s):
    ts = _time_signature(s)
    return [
        Feature("beats_per_bar", ts.numerator),
        Feature("bar_length_quarters", ts.barDuration.quarterLength),
        Feature("is_compound", 1.0 if ts.numerator > 3 and ts.numerator % 3 == 0 and ts.denominator >= 8 else 0.0),
    ]


@feature
def type_onehot(s):
    vals = s.metadata.getCustom("type")  # tuple of values, take the first
    t = str(vals[0]).lower() if vals else ""
    return [Feature(f"type_{x.replace(' ', '_')}", 1.0 if t == x else 0.0) for x in TYPES]


def compute(tune_id: int, s: stream.Stream) -> list[dict]:
    """Run every registered feature on one tune, return long-format rows."""
    rows = []
    for fn in FEATURES:
        try:
            feats = fn(s)
        except Exception as e:  # one bad feature shouldn't drop the tune
            print(f"tune {tune_id}: {fn.__name__} failed: {e}")
            continue
        rows += [{"tune_id": tune_id, "name": f.name, "value": float(f.value)} for f in feats]
    return rows
