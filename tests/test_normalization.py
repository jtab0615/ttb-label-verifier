from app.domain.normalization import (
    normalize_address,
    normalize_country_of_origin,
    normalize_human_text,
    parse_abv,
    parse_volume_ml,
)


def test_human_text_normalizes_case_punctuation_and_approved_aliases() -> None:
    assert normalize_human_text("STONE’S THROW") == normalize_human_text("Stone's Throw")
    assert normalize_human_text("Old Tom Distilling Co.") == normalize_human_text(
        "OLD TOM DISTILLING COMPANY"
    )


def test_address_normalizes_only_terminal_postal_abbreviation() -> None:
    assert normalize_address("Louisville, KY") == normalize_address("Louisville, Kentucky")
    assert normalize_address("Napa, CA") == normalize_address("Napa, California")
    assert normalize_address("Portland, OR") == normalize_address("Portland, Oregon")
    assert normalize_human_text("KY") == "ky"
    assert normalize_human_text("OR") == "or"
    assert normalize_human_text("IN") == "in"


def test_country_origin_normalizes_standard_marking_phrases_only_in_that_field() -> None:
    assert normalize_country_of_origin("PRODUCT OF CANADA") == "canada"
    assert normalize_country_of_origin("Made in Canada") == "canada"
    assert normalize_human_text("Product of Canada") == "product of canada"


def test_parse_abv_supports_percent_proof_and_form_number() -> None:
    assert parse_abv("45% Alc./Vol. (90 Proof)") == 45
    assert parse_abv("90 proof") == 45
    assert parse_abv("45") == 45
    assert parse_abv("unknown") is None


def test_parse_abv_rejects_conflicting_percent_and_proof_representations() -> None:
    assert parse_abv("45% Alc./Vol. (80 Proof)") is None


def test_parse_volume_normalizes_supported_units() -> None:
    assert parse_volume_ml("750 mL") == 750
    assert parse_volume_ml("0.75 L") == 750
    assert round(parse_volume_ml("25.36 fl. oz.") or 0) == 750
    assert parse_volume_ml("one bottle") is None
