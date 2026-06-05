import re
from typing import Optional, Tuple

from dateutil import parser as dateutil_parser

from .errors import ParserError

_CLASS_MAP = {
    "percussion scholastic junior": "psj",
    "percussion scholastic a": "psa",
    "percussion scholastic open": "pso",
    "percussion scholastic world": "psw",
    "percussion scholastic concert a": "psca",
    "percussion scholastic concert open": "psco",
    "percussion scholastic concert world": "pscw",
    "percussion independent a": "pia",
    "percussion independent open": "pio",
    "percussion independent world": "piw",
}

_CAPTION_MAP = {
    "effect - music": "effect_music",
    "effect - visual": "effect_visual",
    "effect": "effect",
    "music": "music",
    "visual": "visual",
    "artistry": "artistry",
    "musicianship": "musicianship",
    "m": "musicianship",
    "a": "artistry",
    "sub total": "subtotal",
    "subtotal": "subtotal",
    "timing & penalties": "penalty",
    "timing and penalties": "penalty",
    "total": "total",
}

_SUBCAPTION_MAP = {
    "ovr": "overall",
    "mus": "music",
    "vis": "visual",
    "comp": "composition",
    "perf": "performance",
    "prog": "progression",
    "ful": "fulfillment",
    "*tot": "total",
    "tot": "total",
    "total": "total",
    "pen": "penalty",
}


def normalize_class(raw: str, context: Optional[dict] = None) -> str:
    # strip round suffix like " - Round 1"
    cleaned = re.sub(r"\s*-\s*round\s*\d+\s*$", "", raw, flags=re.IGNORECASE).strip().lower()
    if cleaned not in _CLASS_MAP:
        raise ParserError(
            "UNKNOWN_CLASS",
            f'Unknown class label: "{raw}"',
            context,
        )
    return _CLASS_MAP[cleaned]


def normalize_caption(raw: str, context: Optional[dict] = None) -> str:
    key = raw.strip().lower().rstrip("†").strip()
    if key not in _CAPTION_MAP:
        raise ParserError(
            "UNKNOWN_CAPTION",
            f'Unknown caption label: "{raw}"',
            context,
        )
    return _CAPTION_MAP[key]


def normalize_subcaption(raw: str, context: Optional[dict] = None) -> str:
    key = raw.strip().lower().rstrip("†").strip()
    if key not in _SUBCAPTION_MAP:
        raise ParserError(
            "UNKNOWN_SUBCAPTION",
            f'Unknown subcaption label: "{raw}"',
            context,
        )
    return _SUBCAPTION_MAP[key]


def normalize_round(raw: Optional[str]) -> Tuple[Optional[str], Optional[int]]:
    if not raw or not raw.strip() or raw.strip() == "\xa0":
        return None, None
    text = raw.strip()
    m = re.search(r"\d+", text)
    if m:
        return text, int(m.group())
    return text, None


def slugify(raw: str) -> str:
    s = raw.strip().lower()
    s = s.replace(".", "").replace("'", "")
    s = s.replace("&", "and")
    s = re.sub(r"[^a-z0-9]+", "_", s)
    s = re.sub(r"_+", "_", s)
    return s.strip("_")


def parse_date(raw: str) -> str:
    dt = dateutil_parser.parse(raw)
    return dt.date().isoformat()
