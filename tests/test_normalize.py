import pytest

from competition_suite_parser.errors import ParserError
from competition_suite_parser.normalize import (
    normalize_caption,
    normalize_class,
    normalize_round,
    normalize_subcaption,
    parse_date,
    slugify,
)


def test_normalize_class_basic():
    assert normalize_class("Percussion Scholastic A") == "psa"
    assert normalize_class("Percussion Independent World") == "piw"
    assert normalize_class("Percussion Scholastic Concert World") == "pscw"


def test_normalize_class_strips_round_suffix():
    assert normalize_class("Percussion Scholastic A - Round 1") == "psa"
    assert normalize_class("Percussion Scholastic A - Round 2") == "psa"


def test_normalize_class_unknown_raises():
    with pytest.raises(ParserError) as exc:
        normalize_class("General Effect")
    assert "UNKNOWN_CLASS" in str(exc.value)


def test_normalize_caption_basic():
    assert normalize_caption("Effect - Music") == "effect_music"
    assert normalize_caption("Effect - Visual") == "effect_visual"
    assert normalize_caption("Music") == "music"
    assert normalize_caption("Visual") == "visual"
    assert normalize_caption("Sub Total") == "subtotal"
    assert normalize_caption("Timing & Penalties") == "penalty"
    assert normalize_caption("Total") == "total"


def test_normalize_caption_unknown_raises():
    with pytest.raises(ParserError) as exc:
        normalize_caption("General Effect")
    assert "UNKNOWN_CAPTION" in str(exc.value)


def test_normalize_subcaption_basic():
    assert normalize_subcaption("Ovr") == "overall"
    assert normalize_subcaption("Mus") == "music"
    assert normalize_subcaption("Vis") == "visual"
    assert normalize_subcaption("Comp") == "composition"
    assert normalize_subcaption("Perf") == "performance"
    assert normalize_subcaption("Prog") == "progression"
    assert normalize_subcaption("Ful") == "fulfillment"
    assert normalize_subcaption("*Tot") == "total"
    assert normalize_subcaption("Tot") == "total"
    assert normalize_subcaption("Pen") == "penalty"


def test_normalize_subcaption_unknown_raises():
    with pytest.raises(ParserError) as exc:
        normalize_subcaption("Xyz")
    assert "UNKNOWN_SUBCAPTION" in str(exc.value)


def test_normalize_round_with_value():
    assert normalize_round("Round 1") == ("Round 1", 1)
    assert normalize_round("Round 2") == ("Round 2", 2)


def test_normalize_round_blank():
    assert normalize_round(None) == (None, None)
    assert normalize_round("") == (None, None)
    assert normalize_round("\xa0") == (None, None)


def test_slugify():
    assert slugify("Cypress HS") == "cypress_hs"
    assert slugify("Cypress High School") == "cypress_high_school"
    assert slugify("E.C.R.") == "ecr"
    assert slugify("ECR") == "ecr"
    assert slugify("St. Genevieve HS") == "st_genevieve_hs"
    assert slugify("Championship Prelims, Semifinals, & PSJ Finals") == (
        "championship_prelims_semifinals_and_psj_finals"
    )


def test_parse_date():
    assert parse_date("Saturday, January 31, 2026") == "2026-01-31"
    assert parse_date("Saturday, April 4, 2026") == "2026-04-04"
    assert parse_date("Saturday, April 11, 2026") == "2026-04-11"
