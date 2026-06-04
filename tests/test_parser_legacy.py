"""Regression tests for legacy layout eras (2017-2023)."""
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from competition_suite_parser.parser import parse_recap_table

SAMPLES = Path(__file__).parent.parent / "data" / "samples"

COMP = {"name": "Test Comp", "slug": "test_comp", "location": "Test City, CA"}


def load(filename: str):
    soup = BeautifulSoup((SAMPLES / filename).read_text(encoding="utf-8"), "lxml")
    return soup.find("table", style=lambda s: s and "border-bottom" in s)


# ---------------------------------------------------------------------------
# 2017 PSA — 1 identity col, no comments, no header-division-name
# ---------------------------------------------------------------------------

class TestLegacy2017PSA:
    @pytest.fixture(autouse=True)
    def setup(self):
        self.perfs = parse_recap_table(
            load("legacy_2017_psa_block.html"), COMP, "2017-04-01", "2017_psa", 0
        )

    def test_count(self):
        assert len(self.perfs) == 12

    def test_class_code(self):
        assert self.perfs[0]["class_code"] == "psa"

    def test_no_location(self):
        for p in self.perfs:
            assert p["ensemble_location"] is None

    def test_first_ensemble(self):
        assert self.perfs[0]["ensemble_name"] == "Chino HS"

    def test_last_ensemble(self):
        assert self.perfs[-1]["ensemble_name"] == "Arcadia HS"

    def test_first_total(self):
        assert self.perfs[0]["total"]["score"] == pytest.approx(91.6)
        assert self.perfs[0]["placement"] == 1

    def test_last_placement(self):
        assert self.perfs[-1]["placement"] == 12

    def test_score_count(self):
        assert len(self.perfs[0]["scores"]) == 28

    def test_captions(self):
        caps = {s["caption"] for s in self.perfs[0]["scores"]}
        assert caps == {"effect_music", "effect_visual", "music", "visual"}

    def test_first_raw_score(self):
        raw = next(s for s in self.perfs[0]["scores"] if s["role"] == "raw_score")
        assert raw["caption"] == "effect_music"
        assert raw["subcaption"] == "overall"
        assert raw["score"] == pytest.approx(91.0)

    def test_no_summary_in_scores(self):
        for p in self.perfs:
            captions = {s["caption"] for s in p["scores"]}
            assert "subtotal" not in captions
            assert "total" not in captions
            assert "penalty" not in captions


# ---------------------------------------------------------------------------
# 2017 PSC — 1 identity col, Artistry caption
# ---------------------------------------------------------------------------

class TestLegacy2017PSCArtistry:
    @pytest.fixture(autouse=True)
    def setup(self):
        self.perfs = parse_recap_table(
            load("legacy_2017_psc_artistry_block.html"), COMP, "2017-04-01", "2017_psc", 0
        )

    def test_count(self):
        assert len(self.perfs) == 5

    def test_class_code(self):
        assert self.perfs[0]["class_code"] == "psca"

    def test_no_location(self):
        for p in self.perfs:
            assert p["ensemble_location"] is None

    def test_first_ensemble(self):
        assert self.perfs[0]["ensemble_name"] == "Etiwanda HS"

    def test_first_total(self):
        assert self.perfs[0]["total"]["score"] == pytest.approx(90.4)
        assert self.perfs[0]["placement"] == 1

    def test_artistry_caption_normalized(self):
        caps = {s["caption"] for s in self.perfs[0]["scores"]}
        assert "artistry" in caps
        assert "music" in caps

    def test_score_count(self):
        assert len(self.perfs[0]["scores"]) == 14


# ---------------------------------------------------------------------------
# 2018 PSC — 1 identity col, M/A captions → musicianship/artistry
# ---------------------------------------------------------------------------

class TestLegacy2018PSCMusicianship:
    @pytest.fixture(autouse=True)
    def setup(self):
        self.perfs = parse_recap_table(
            load("legacy_2018_psc_ma_block.html"), COMP, "2018-04-01", "2018_psc", 0
        )

    def test_count(self):
        assert len(self.perfs) == 5

    def test_class_code(self):
        assert self.perfs[0]["class_code"] == "psca"

    def test_no_location(self):
        for p in self.perfs:
            assert p["ensemble_location"] is None

    def test_first_ensemble(self):
        assert self.perfs[0]["ensemble_name"] == "Etiwanda HS"

    def test_first_total(self):
        assert self.perfs[0]["total"]["score"] == pytest.approx(91.325)
        assert self.perfs[0]["placement"] == 1

    def test_m_maps_to_musicianship(self):
        caps = {s["caption"] for s in self.perfs[0]["scores"]}
        assert "musicianship" in caps

    def test_a_maps_to_artistry(self):
        caps = {s["caption"] for s in self.perfs[0]["scores"]}
        assert "artistry" in caps

    def test_no_raw_m_or_a_in_output(self):
        for p in self.perfs:
            for s in p["scores"]:
                assert s["caption"] not in ("m", "a")


# ---------------------------------------------------------------------------
# 2022 PSA — 2 identity cols, no comments
# ---------------------------------------------------------------------------

class TestLegacy2022PSA:
    @pytest.fixture(autouse=True)
    def setup(self):
        self.perfs = parse_recap_table(
            load("legacy_2022_psa_block.html"), COMP, "2022-04-01", "2022_psa", 0
        )

    def test_count(self):
        assert len(self.perfs) == 12

    def test_class_code(self):
        assert self.perfs[0]["class_code"] == "psa"

    def test_location_present(self):
        assert self.perfs[0]["ensemble_location"] == "El Monte, CA"

    def test_all_have_location(self):
        for p in self.perfs:
            assert p["ensemble_location"] is not None

    def test_first_ensemble(self):
        assert self.perfs[0]["ensemble_name"] == "Arroyo HS"

    def test_last_ensemble(self):
        assert self.perfs[-1]["ensemble_name"] == "Bonita HS"

    def test_first_total(self):
        assert self.perfs[0]["total"]["score"] == pytest.approx(90.85)
        assert self.perfs[0]["placement"] == 1

    def test_score_count(self):
        assert len(self.perfs[0]["scores"]) == 28

    def test_captions(self):
        caps = {s["caption"] for s in self.perfs[0]["scores"]}
        assert caps == {"effect_music", "effect_visual", "music", "visual"}


# ---------------------------------------------------------------------------
# 2022 PSCA — 2 identity cols, M/A captions, no comments
# ---------------------------------------------------------------------------

class TestLegacy2022PSCAMusicianship:
    @pytest.fixture(autouse=True)
    def setup(self):
        self.perfs = parse_recap_table(
            load("legacy_2022_psca_block.html"), COMP, "2022-04-01", "2022_psca", 0
        )

    def test_count(self):
        assert len(self.perfs) == 3

    def test_class_code(self):
        assert self.perfs[0]["class_code"] == "psca"

    def test_location_present(self):
        assert self.perfs[0]["ensemble_location"] == "Panorama City, CA"

    def test_first_ensemble(self):
        assert self.perfs[0]["ensemble_name"] == "St. Genevieve Parish Schools"

    def test_first_total(self):
        assert self.perfs[0]["total"]["score"] == pytest.approx(92.05)
        assert self.perfs[0]["placement"] == 1

    def test_musicianship_caption(self):
        caps = {s["caption"] for s in self.perfs[0]["scores"]}
        assert "musicianship" in caps
        assert "artistry" in caps


# ---------------------------------------------------------------------------
# 2023 PSCA — 2 identity cols, Artistry caption, with boundary comments
# ---------------------------------------------------------------------------

class TestLegacy2023PSCAArtistry:
    @pytest.fixture(autouse=True)
    def setup(self):
        self.perfs = parse_recap_table(
            load("legacy_2023_psca_artistry_block.html"), COMP, "2023-04-01", "2023_psca", 0
        )

    def test_count(self):
        assert len(self.perfs) == 3

    def test_class_code(self):
        assert self.perfs[0]["class_code"] == "psca"

    def test_location_present(self):
        assert self.perfs[0]["ensemble_location"] == "Ontario, CA"

    def test_first_ensemble(self):
        assert self.perfs[0]["ensemble_name"] == "Chaffey HS"

    def test_first_total(self):
        assert self.perfs[0]["total"]["score"] == pytest.approx(94.15)
        assert self.perfs[0]["placement"] == 1

    def test_artistry_caption_normalized(self):
        caps = {s["caption"] for s in self.perfs[0]["scores"]}
        assert "artistry" in caps
        assert "music" in caps

    def test_score_count(self):
        assert len(self.perfs[0]["scores"]) == 14
