"""Regex-based detector for Belgium-specific PII patterns.

Supported entity types
----------------------
be_national_number  Belgian national register number
                    (Rijksregisternummer / numero de registre national).
                    11 digits, usually formatted as YY.MM.DD-XXX.CC, with a
                    modulo-97 check on the first 9 digits. Numbers for people
                    born in 2000 or later are validated with a leading 2.
"""

import re
from typing import Dict, List

from .base import BaseDetector, DetectedEntity
from .regex_detector import _resolve_overlaps  # reuse existing overlap logic


def _valid_belgian_number(value: str) -> bool:
    """
    Validate a Belgian national register number with its modulo-97 checksum.

    The last two digits must equal ``97 - (first 9 digits mod 97)``. For people
    born in 2000 or later the first 9 digits are prefixed with ``2`` before the
    modulo is taken; a value is accepted when either form passes.

    Args:
        value: Raw matched string (may contain spaces, dots or hyphens).

    Returns:
        ``True`` if the digit sequence passes either checksum form.
    """
    digits = re.sub(r"[\s.\-]", "", value)
    if len(digits) != 11 or not digits.isdigit():
        return False

    first_nine = digits[:9]
    check = int(digits[9:])

    if 97 - (int(first_nine) % 97) == check:
        return True

    # People born in 2000 or later: prefix a 2 before taking the modulo.
    return 97 - (int("2" + first_nine) % 97) == check


# ---------------------------------------------------------------------------
# Raw regex patterns for Belgium-specific PII
# ---------------------------------------------------------------------------

_RAW_PATTERNS: Dict[str, List[str]] = {
    "be_national_number": [
        # 11 digits, optionally grouped as YY.MM.DD-XXX.CC (dots, spaces or
        # hyphens as separators). The checksum is validated separately.
        r"\b[0-9]{2}[ .-]?[0-9]{2}[ .-]?[0-9]{2}[ .-]?[0-9]{3}[ .-]?[0-9]{2}\b",
    ],
}

# Compile once at import time for performance.
_COMPILED: Dict[str, List[re.Pattern]] = {
    entity_type: [re.compile(p) for p in patterns]
    for entity_type, patterns in _RAW_PATTERNS.items()
}


class BelgiumDetector(BaseDetector):
    """
    Regex-based detector for Belgian national register numbers.

    Detects the following entity type:

    * ``be_national_number`` - 11-digit national register number
      (modulo-97 checksum validated, including the 2000+ variant)

    Use alongside :class:`~promptveil.detector.regex_detector.RegexDetector`
    to cover both global and Belgium-specific PII::

        from promptveil import Shield
        from promptveil.detector import BelgiumDetector, RegexDetector
        from promptveil.policy.models import Action, PolicyConfig, Rule

        shield = Shield(
            config=PolicyConfig(
                rules=[
                    Rule(type="be_national_number", action=Action.MASK),
                ],
                default_action=Action.ALLOW,
            ),
            detectors=[RegexDetector(), BelgiumDetector()],
        )
    """

    @property
    def supported_types(self) -> List[str]:
        """Entity types this detector can emit."""
        return list(_COMPILED.keys())

    def detect(self, text: str) -> List[DetectedEntity]:
        """
        Scan *text* for Belgian national register numbers.

        Matches that fail the modulo-97 checksum (in either the pre-2000 or
        the 2000+ form) are discarded to reduce false positives. Overlapping
        matches are deduplicated (longest span wins).

        Args:
            text: The input string to scan.

        Returns:
            List of non-overlapping :class:`~promptveil.detector.base.DetectedEntity`
            instances sorted by start position.
        """
        entities: List[DetectedEntity] = []

        for entity_type, patterns in _COMPILED.items():
            for pattern in patterns:
                for match in pattern.finditer(text):
                    value = match.group()

                    if entity_type == "be_national_number" and not _valid_belgian_number(value):
                        continue

                    entities.append(
                        DetectedEntity(
                            entity_type=entity_type,
                            value=value,
                            start=match.start(),
                            end=match.end(),
                        )
                    )

        return _resolve_overlaps(entities)