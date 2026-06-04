"""Tests against extracted sample blocks in data/samples/."""
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from competition_suite_parser.parser import parse_recap_table

SAMPLES = Path(__file__).parent.parent / "data" / "samples"


def load_sample(filename: str):
    return (SAMPLES / filename).read_text(encoding="utf-8")


def get_outer_table(html: str):
    soup = BeautifulSoup(html, "lxml")
    return soup.find("table", style=lambda s: s and "border-bottom" in s)


def test_parse_block_without_explicit_tbody():
    html = load_sample("psj_regular_block.html").replace("<tbody>", "").replace("</tbody>", "")
    outer = get_outer_table(html)
    competition = {
        "name": "Arcadia HS",
        "slug": "arcadia_hs",
        "location": "Arcadia, CA",
    }

    performances = parse_recap_table(
        outer,
        competition=competition,
        performance_date="2026-01-31",
        source_file="psj_regular_block.html",
        table_index=0,
    )

    assert len(performances) == 1
    assert performances[0]["ensemble_name"] == "Dorothy McElhinney MS"


# ---------------------------------------------------------------------------
# PSJ regular-season (week1, single performance, no round)
# ---------------------------------------------------------------------------

class TestPSJRegular:
    HTML = load_sample("psj_regular_block.html")

    def setup_method(self):
        outer = get_outer_table(self.HTML)
        competition = {
            "name": "Arcadia HS",
            "slug": "arcadia_hs",
            "location": "Arcadia, CA",
        }
        self.perfs = parse_recap_table(
            outer,
            competition=competition,
            performance_date="2026-01-31",
            source_file="psj_regular_block.html",
            table_index=0,
            debug=True,
        )

    def test_one_performance(self):
        assert len(self.perfs) == 1

    def test_class_code(self):
        assert self.perfs[0]["class_code"] == "psj"

    def test_no_round(self):
        p = self.perfs[0]
        assert p["round"] is None
        assert p["round_raw"] is None

    def test_ensemble_name_and_slug(self):
        p = self.perfs[0]
        assert p["ensemble_name"] == "Dorothy McElhinney MS"
        assert p["ensemble_slug"] == "dorothy_mcelhinney_ms"

    def test_total_and_placement(self):
        p = self.perfs[0]
        assert p["total"]["score"] == pytest.approx(78.4)
        assert p["total"]["rank"] == 1
        assert p["placement"] == 1

    def test_penalty_blank_rank(self):
        p = self.perfs[0]
        assert p["penalty"]["score"] == pytest.approx(0.2)
        assert p["penalty"]["rank"] is None

    def test_scores_have_12_entries(self):
        # 4 captions × 3 subcols (Ovr/Mus|Vis|Comp/Perf + *Tot/Tot) = 12
        # Pen goes to top-level penalty field, not scores[]
        assert len(self.perfs[0]["scores"]) == 12

    def test_no_second_judge_slot(self):
        slots = {s["judge_slot"] for s in self.perfs[0]["scores"] if s["judge_slot"] is not None}
        assert 2 not in slots

    def test_judge_preserved(self):
        first_score = self.perfs[0]["scores"][0]
        assert first_score["judge"] == "B. Kuhn"
        assert first_score["judge_slot"] == 1

    def test_performance_key_format(self):
        key = self.perfs[0]["performance_key"]
        assert key == "2026-01-31|arcadia_hs|psj|null|dorothy_mcelhinney_ms"

    def test_performance_hash_prefix(self):
        assert self.perfs[0]["performance_hash"].startswith("sha256:")


# ---------------------------------------------------------------------------
# PSA Round 1 (with_rounds)
# ---------------------------------------------------------------------------

class TestPSARound1:
    HTML = load_sample("psa_round1_block.html")

    def setup_method(self):
        outer = get_outer_table(self.HTML)
        competition = {
            "name": "Championship Prelims, Semifinals, & PSJ Finals",
            "slug": "championship_prelims_semifinals_and_psj_finals",
            "location": "Temecula, CA",
        }
        self.perfs = parse_recap_table(
            outer,
            competition=competition,
            performance_date="2026-04-04",
            source_file="psa_round1_block.html",
            table_index=2,
            debug=True,
        )

    def test_one_performance(self):
        assert len(self.perfs) == 1

    def test_class_code(self):
        assert self.perfs[0]["class_code"] == "psa"

    def test_round_parsed(self):
        p = self.perfs[0]
        assert p["round"] == 1
        assert p["round_raw"] == "Round 1"

    def test_ensemble_cypress(self):
        assert self.perfs[0]["ensemble_name"] == "Cypress HS"
        assert self.perfs[0]["ensemble_slug"] == "cypress_hs"

    def test_total(self):
        p = self.perfs[0]
        assert p["total"]["score"] == pytest.approx(89.95)
        assert p["placement"] == 1

    def test_subtotal(self):
        p = self.perfs[0]
        assert p["subtotal"]["score"] == pytest.approx(89.95)

    def test_zero_penalty(self):
        p = self.perfs[0]
        assert p["penalty"]["score"] == 0.0

    def test_performance_key(self):
        key = self.perfs[0]["performance_key"]
        assert key == "2026-04-04|championship_prelims_semifinals_and_psj_finals|psa|1|cypress_hs"

    def test_effect_music_ovr_score(self):
        scores = self.perfs[0]["scores"]
        em_ovr = next(
            s
            for s in scores
            if s["caption"] == "effect_music" and s["subcaption"] == "overall"
        )
        assert em_ovr["score"] == 88.0
        assert em_ovr["rank"] == 4
        assert em_ovr["judge"] == "C. Walker"


# ---------------------------------------------------------------------------
# PSW finals (2 judges per caption + captionTotal)
# ---------------------------------------------------------------------------

class TestPSWFinals:
    HTML = load_sample("psw_finals_block.html")

    def setup_method(self):
        outer = get_outer_table(self.HTML)
        competition = {
            "name": "World Class Championship Finals",
            "slug": "world_class_championship_finals",
            "location": "San Bernardino, CA",
        }
        self.perfs = parse_recap_table(
            outer,
            competition=competition,
            performance_date="2026-04-11",
            source_file="psw_finals_block.html",
            table_index=0,
            debug=True,
        )

    def test_one_performance(self):
        assert len(self.perfs) == 1

    def test_class_code(self):
        assert self.perfs[0]["class_code"] == "psw"

    def test_no_round(self):
        assert self.perfs[0]["round"] is None

    def test_ensemble_arcadia(self):
        assert self.perfs[0]["ensemble_name"] == "Arcadia HS"

    def test_total(self):
        p = self.perfs[0]
        assert p["total"]["score"] == pytest.approx(95.375)
        assert p["placement"] == 1

    def test_two_judge_slots_present(self):
        scores = self.perfs[0]["scores"]
        slots = {s["judge_slot"] for s in scores if s["judge_slot"] is not None}
        assert 1 in slots
        assert 2 in slots

    def test_caption_total_role_present(self):
        scores = self.perfs[0]["scores"]
        ct = [s for s in scores if s["role"] == "caption_total"]
        assert len(ct) > 0

    def test_caption_total_has_no_judge(self):
        scores = self.perfs[0]["scores"]
        for s in scores:
            if s["role"] == "caption_total":
                assert s["judge"] is None
                assert s["judge_slot"] is None
