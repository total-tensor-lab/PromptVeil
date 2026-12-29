from promptveil.detector import USDetector


def test_public_us_detector_finds_ssn():
    entities = USDetector().detect("The sample SSN is 123-45-6789.")

    assert len(entities) == 1
    assert entities[0].entity_type == "ssn"
    assert entities[0].value == "123-45-6789"
