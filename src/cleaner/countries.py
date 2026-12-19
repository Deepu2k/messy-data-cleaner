"""Country normalization: 294 free-text spellings down to one name per country.

Order of rules (first match wins), applied to a "compact key" (accents stripped, lowercase,
letters only, so "U. S." and "u.s" both become "us"):

  1. exact     the key is a known country name               "united kingdom", "UNITED STATES"
  2. alias     the key is a known other name                 "USA", "England", "Brasil", "California"
  3. flag      a flag emoji                                  "🇺🇸"
  4. split     the answer has parts ("UK, remote", "Wales (UK)") and they point to one country
  5. fuzzy     a close typo of a name (6+ letters only)       "Uniyed states", "United Kindom"
  6. unmapped  anything else, including sentences and short ambiguous codes ("IS", "UA")

Unmapped answers become None, and the raw answer is kept in country_raw for review.
"""

import difflib
import re
import unicodedata

COUNTRIES = [
    "Afghanistan", "Argentina", "Australia", "Austria", "Bahamas", "Bangladesh", "Belgium", "Bermuda",
    "Brazil", "Bulgaria", "Cambodia", "Canada", "Cayman Islands", "Chile", "China", "Colombia", "Congo",
    "Costa Rica", "Cote d'Ivoire", "Croatia", "Cuba", "Czech Republic", "Denmark", "Ecuador", "Egypt",
    "Eritrea", "Estonia", "Finland", "France", "Germany", "Ghana", "Greece", "Hong Kong", "Hungary",
    "Iceland", "India", "Indonesia", "Ireland", "Isle of Man", "Israel", "Italy", "Jamaica", "Japan",
    "Jersey", "Jordan", "Kenya", "Kuwait", "Latvia", "Lithuania", "Luxembourg", "Malaysia", "Malta",
    "Mexico", "Morocco", "Netherlands", "New Zealand", "Nigeria", "Norway", "Pakistan", "Panama", "Peru",
    "Philippines", "Poland", "Portugal", "Puerto Rico", "Qatar", "Romania", "Russia", "Rwanda",
    "Saudi Arabia", "Serbia", "Sierra Leone", "Singapore", "Slovakia", "Slovenia", "Somalia",
    "South Africa", "South Korea", "Spain", "Sri Lanka", "Sweden", "Switzerland", "Taiwan", "Thailand",
    "Trinidad and Tobago", "Turkey", "Uganda", "Ukraine", "United Arab Emirates", "United Kingdom",
    "United States", "Uruguay", "Vietnam", "Zimbabwe",
]  # fmt: skip

US_STATES = [
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware",
    "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky",
    "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri",
    "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York",
    "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island",
    "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington",
    "West Virginia", "Wisconsin", "Wyoming", "District of Columbia",
]  # fmt: skip
# Georgia is also a country; in this US-heavy survey a bare "Georgia" is far more likely the state.

ALIASES = {
    "United States": [
        "US", "USA", "America", "US of A", "The US", "The USA", "The United States",
        "United States of America", "The United States of America", "Washington DC", "DC",
        *US_STATES,
    ],
    "United Kingdom": [
        "UK", "GB", "Great Britain", "Britain", "England", "Scotland", "Wales", "Northern Ireland",
        "The UK", "The United Kingdom",
    ],
    "Canada": ["Canda", "Canad"],  # real typos too short for fuzzy matching
    "New Zealand": ["NZ", "Aotearoa", "New Zealand Aotearoa"],
    "Netherlands": ["NL", "Nederland", "The Netherlands", "Holland"],
    "Brazil": ["Brasil"],
    "Denmark": ["Danmark"],
    "Germany": ["Deutschland"],
    "Czech Republic": ["Czechia"],
    "China": ["Mainland China", "PRC"],
    "United Arab Emirates": ["UAE"],
    "Bahamas": ["The Bahamas"],
    "South Korea": ["Korea", "Republic of Korea"],
}  # fmt: skip

# ISO codes, only for decoding flag emoji (two regional-indicator characters).
FLAG_CODES = {
    "US": "United States", "GB": "United Kingdom", "CA": "Canada", "AU": "Australia",
    "NZ": "New Zealand", "IE": "Ireland", "DE": "Germany", "FR": "France", "NL": "Netherlands",
}  # fmt: skip

FUZZY_CUTOFF = 0.8
FUZZY_MIN_LENGTH = 6  # "us" -> "uk" is one letter apart; never fuzzy-match short codes


# Letters that are not "a letter plus an accent" in Unicode, so NFKD leaves them alone.
_PLAIN = str.maketrans({"ł": "l", "Ł": "L", "ø": "o", "Ø": "O", "æ": "ae", "Æ": "AE", "ß": "ss", "đ": "d"})


def compact(text: str) -> str:
    """Accents stripped, lowercase, letters only: 'U. S.' -> 'us', 'México' -> 'mexico'."""
    decomposed = unicodedata.normalize("NFKD", text.translate(_PLAIN))
    return re.sub(r"[^a-z]", "", "".join(c for c in decomposed if not unicodedata.combining(c)).lower())


_EXACT = {compact(c): c for c in COUNTRIES}
_ALIAS = {compact(a): country for country, names in ALIASES.items() for a in names}
_FUZZY_TARGETS = {k: v for k, v in {**_EXACT, **_ALIAS}.items() if len(k) >= FUZZY_MIN_LENGTH}


def _flag(text: str) -> str | None:
    letters = [c for c in text if 0x1F1E6 <= ord(c) <= 0x1F1FF]
    if len(letters) != 2:
        return None
    code = "".join(chr(ord(c) - 0x1F1E6 + ord("A")) for c in letters)
    return FLAG_CODES.get(code)


def _single(text: str, *, fuzzy: bool = True) -> tuple[str | None, str]:
    key = compact(text)
    if not key:
        return (_flag(text), "flag") if _flag(text) else (None, "unmapped")
    if key in _EXACT:
        return _EXACT[key], "exact"
    if key in _ALIAS:
        return _ALIAS[key], "alias"
    if fuzzy and len(key) >= FUZZY_MIN_LENGTH:
        match = difflib.get_close_matches(key, _FUZZY_TARGETS, n=1, cutoff=FUZZY_CUTOFF)
        if match:
            return _FUZZY_TARGETS[match[0]], "fuzzy"
    return None, "unmapped"


def normalize_country(raw: str | None) -> tuple[str | None, str]:
    """Return (country name or None, how it was matched)."""
    if raw is None or not raw.strip():
        return None, "unmapped"
    country, method = _single(raw, fuzzy=False)
    if country:
        return country, method
    # "England, UK" / "Wales (United Kingdom)" / "UK, remote": use the parts if they agree.
    parts = [p for p in re.split(r"[,/()]|\s-+\s*|-{2,}", raw) if p.strip()]
    if len(parts) > 1:
        found = {c for c, _ in (_single(p) for p in parts) if c}
        if len(found) == 1:
            return found.pop(), "split"
        return None, "unmapped"  # parts disagree, or none is a country
    return _single(raw)
