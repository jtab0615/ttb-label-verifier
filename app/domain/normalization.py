from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

_SPACE_RE = re.compile(r"\s+")
_ABV_RE = re.compile(r"(?P<value>\d+(?:\.\d+)?)\s*%")
_PROOF_RE = re.compile(r"(?P<value>\d+(?:\.\d+)?)\s*(?:°\s*)?proof\b", re.IGNORECASE)
_BARE_NUMBER_RE = re.compile(r"^\s*(?P<value>\d+(?:\.\d+)?)\s*$")
_ABV_CONSISTENCY_TOLERANCE = 0.05
_VOLUME_RE = re.compile(
    r"(?P<value>\d+(?:\.\d+)?)\s*(?P<unit>ml|millilit(?:er|re)s?|l|lit(?:er|re)s?|"
    r"fl\.?\s*oz\.?|fluid\s+ounces?)\b",
    re.IGNORECASE,
)
_COUNTRY_ORIGIN_PREFIX_RE = re.compile(r"^(?:product\s+of|made\s+in)\s+")

_PUNCTUATION_TRANSLATION = str.maketrans(
    {
        "’": "'",
        "‘": "'",
        "`": "'",
        "“": '"',
        "”": '"',
        "–": "-",
        "—": "-",
    }
)

_APPROVED_TOKEN_ALIASES = {
    "co": "company",
    "corp": "corporation",
    "inc": "incorporated",
}

_US_POSTAL_ALIASES = {
    "al": "alabama",
    "ak": "alaska",
    "az": "arizona",
    "ar": "arkansas",
    "ca": "california",
    "co": "colorado",
    "ct": "connecticut",
    "de": "delaware",
    "fl": "florida",
    "ga": "georgia",
    "hi": "hawaii",
    "id": "idaho",
    "il": "illinois",
    "in": "indiana",
    "ia": "iowa",
    "ks": "kansas",
    "ky": "kentucky",
    "la": "louisiana",
    "me": "maine",
    "md": "maryland",
    "ma": "massachusetts",
    "mi": "michigan",
    "mn": "minnesota",
    "ms": "mississippi",
    "mo": "missouri",
    "mt": "montana",
    "ne": "nebraska",
    "nv": "nevada",
    "nh": "new hampshire",
    "nj": "new jersey",
    "nm": "new mexico",
    "ny": "new york",
    "nc": "north carolina",
    "nd": "north dakota",
    "oh": "ohio",
    "ok": "oklahoma",
    "or": "oregon",
    "pa": "pennsylvania",
    "ri": "rhode island",
    "sc": "south carolina",
    "sd": "south dakota",
    "tn": "tennessee",
    "tx": "texas",
    "ut": "utah",
    "vt": "vermont",
    "va": "virginia",
    "wa": "washington",
    "wv": "west virginia",
    "wi": "wisconsin",
    "wy": "wyoming",
    "dc": "district of columbia",
}


def collapse_whitespace(value: str) -> str:
    return _SPACE_RE.sub(" ", value).strip()


def normalize_human_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).translate(_PUNCTUATION_TRANSLATION)
    comparable = "".join(
        character if character.isalnum() or character.isspace() else " "
        for character in normalized.casefold()
    )
    tokens = collapse_whitespace(comparable).split()
    return " ".join(_APPROVED_TOKEN_ALIASES.get(token, token) for token in tokens)


def normalize_address(value: str) -> str:
    tokens = normalize_human_text(value).split()
    if tokens:
        tokens[-1] = _US_POSTAL_ALIASES.get(tokens[-1], tokens[-1])
    return " ".join(tokens)


def normalize_country_of_origin(value: str) -> str:
    normalized = normalize_human_text(value)
    return _COUNTRY_ORIGIN_PREFIX_RE.sub("", normalized)


def similarity(left: str, right: str) -> float:
    return SequenceMatcher(None, normalize_human_text(left), normalize_human_text(right)).ratio()


def parse_abv(value: str | None) -> float | None:
    if not value:
        return None
    represented_values = [
        *(float(match.group("value")) for match in _ABV_RE.finditer(value)),
        *(float(match.group("value")) / 2 for match in _PROOF_RE.finditer(value)),
    ]
    if represented_values:
        if max(represented_values) - min(represented_values) > _ABV_CONSISTENCY_TOLERANCE:
            return None
        return represented_values[0]
    if match := _BARE_NUMBER_RE.match(value):
        return float(match.group("value"))
    return None


def parse_volume_ml(value: str | None) -> float | None:
    if not value or not (match := _VOLUME_RE.search(value)):
        return None
    amount = float(match.group("value"))
    unit = re.sub(r"[.\s]", "", match.group("unit").casefold())
    if unit.startswith("ml") or unit.startswith("millilit"):
        return amount
    if unit == "l" or unit.startswith("lit"):
        return amount * 1000
    if unit.startswith("floz") or unit.startswith("fluidounce"):
        return amount * 29.5735295625
    return None
