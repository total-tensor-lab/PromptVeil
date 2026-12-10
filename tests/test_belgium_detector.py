"""Tests for BelgiumDetector - detection, masking, and Shield integration."""

import pytest

import promptveil.detector as detector_package
from promptveil import Shield
from promptveil.actions.masker import mask_value
from promptveil.detector import BelgiumDetector
from promptveil.detector.belgium_detector import _valid_belgian_number
from promptveil.exceptions import SensitiveDataError
from promptveil.policy.models import Action, PolicyConfig, Rule


@pytest.fixture
def detector() -> BelgiumDetector:
    return BelgiumDetector()


# ---------------------------------------------------------------------------
# Modulo-97 checksum validator
# ---------------------------------------------------------------------------

class TestBelgianChecksum:
    def test_valid_number_pre_2000(self):
        # 1985-07-30, sequence 033, check 28
        assert _valid_belgian_number("85073003328") is True

    def test_valid_number_post_2000(self):
        # 2017-07-30, sequence 033, check 84 (passes only with the 2 prefix)
        assert _valid_belgian_number("17073003384") is True

    def test_valid_number_with_separators(self):
        assert _valid_belgian_number("85.07.30-033.28") is True

    def test_accepts_either_checksum_form(self):
        # Satisfies the pre-2000 form of the checksum.
        assert _valid_belgian_number("17073003355") is True

    def test_invalid_checksum(self):
        assert _valid_belgian_number("85073003329") is False

    def test_too_short(self):
        assert _valid_belgian_number("8507300332") is False

    def test_too_long(self):
        assert _valid_belgian_number("850730033288") is False

    def test_non_digits(self):
        assert _valid_belgian_number("ABCDEFGHIJK") is False


# ---------------------------------------------------------------------------
# National register number detection
# ---------------------------------------------------------------------------

class TestBelgianDetection:
    def test_detected_with_canonical_separators(self, detector):
        entities = detector.detect("Rijksregisternummer: 85.07.30-033.28")
        matches = [e for e in entities if e.entity_type == "be_national_number"]
        assert len(matches) == 1
        assert matches[0].value == "85.07.30-033.28"

    def test_detected_plain_digits(self, detector):
        entities = detector.detect("85073003328")
        matches = [e for e in entities if e.entity_type == "be_national_number"]
        assert len(matches) == 1
        assert matches[0].value == "85073003328"

    def test_detected_with_spaces(self, detector):
        entities = detector.detect("Nummer: 85 07 30 033 28")
        matches = [e for e in entities if e.entity_type == "be_national_number"]
        assert len(matches) == 1

    def test_detected_post_2000_number(self, detector):
        entities = detector.detect("17.07.30-033.84")
        matches = [e for e in entities if e.entity_type == "be_national_number"]
        assert len(matches) == 1

    def test_detected_inside_sentence_with_offsets(self, detector):
        text = "Mijn nummer is 85.07.30-033.28, graag opslaan."
        entities = detector.detect(text)
        matches = [e for e in entities if e.entity_type == "be_national_number"]
        assert len(matches) == 1
        start = text.index("85.07.30-033.28")
        assert matches[0].start == start
        assert matches[0].end == start + len("85.07.30-033.28")

    def test_invalid_checksum_not_detected(self, detector):
        entities = detector.detect("Nummer: 85.07.30-033.29")
        assert not any(e.entity_type == "be_national_number" for e in entities)

    def test_date_like_number_not_detected(self, detector):
        # 11 digits in the national-number shape, but the checksum fails.
        entities = detector.detect("Datum: 26.12.10-033.28")
        assert not any(e.entity_type == "be_national_number" for e in entities)

    def test_longer_iso_date_not_detected(self, detector):
        # 13 digits (a full ISO date plus suffix), so the length check rejects it.
        entities = detector.detect("Datum: 2026.12.10-033.28")
        assert not any(e.entity_type == "be_national_number" for e in entities)

    def test_twelve_digit_run_not_detected(self, detector):
        entities = detector.detect("850730033288")
        assert not any(e.entity_type == "be_national_number" for e in entities)

    def test_clean_text_not_detected(self, detector):
        entities = detector.detect("Hello, no sensitive data here.")
        assert not any(e.entity_type == "be_national_number" for e in entities)

    def test_supported_types(self, detector):
        assert detector.supported_types == ["be_national_number"]

    def test_exported_from_detector_package(self):
        assert detector_package.BelgiumDetector is BelgiumDetector
        assert "BelgiumDetector" in detector_package.__all__


# ---------------------------------------------------------------------------
# Masking
# ---------------------------------------------------------------------------

class TestBelgianMasking:
    def test_mask_with_separators(self):
        result = mask_value("85.07.30-033.28", "be_national_number")
        assert result == "XX.XX.XX-XXX.28"

    def test_mask_plain_digits(self):
        result = mask_value("85073003328", "be_national_number")
        assert result == "XX.XX.XX-XXX.28"

    def test_mask_hides_birth_date(self):
        result = mask_value("85.07.30-033.28", "be_national_number")
        assert "85" not in result
        assert "07" not in result
        assert "033" not in result


# ---------------------------------------------------------------------------
# Shield integration
# ---------------------------------------------------------------------------

class TestShieldIntegration:
    def test_shield_masks_national_number(self):
        shield = Shield(
            config=PolicyConfig(
                rules=[Rule(type="be_national_number", action=Action.MASK)],
                default_action=Action.ALLOW,
            ),
            detectors=[BelgiumDetector()],
        )
        result = shield.scan("My national number is 85.07.30-033.28.")
        assert "85.07.30-033.28" not in result
        assert "XX.XX.XX-XXX.28" in result

    def test_shield_blocks_national_number(self):
        shield = Shield(
            config=PolicyConfig(
                rules=[Rule(type="be_national_number", action=Action.BLOCK)],
                default_action=Action.ALLOW,
            ),
            detectors=[BelgiumDetector()],
        )
        with pytest.raises(SensitiveDataError) as exc_info:
            shield.scan("Nummer: 85073003328")
        assert exc_info.value.entity_type == "be_national_number"