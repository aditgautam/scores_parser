from pathlib import Path

from bs4 import BeautifulSoup

from competition_suite_parser.parser import parse_document, parse_recap_table

RAW = Path(__file__).parent.parent / "data" / "raw"


def load_week1_soup() -> BeautifulSoup:
    html = (RAW / "CompetitionSuite_week1.html").read_text(encoding="utf-8")
    return BeautifulSoup(html, "lxml")


def recap_sections(soup: BeautifulSoup) -> list:
    return soup.find_all("div", style=lambda value: value and "margin-top: 30px" in value)


def test_parse_regular_concert_block():
    section = recap_sections(load_week1_soup())[5]
    outer_table = section.find("table", style=lambda value: value and "border-bottom" in value)
    competition = {
        "name": "Arcadia HS",
        "slug": "arcadia_hs",
        "location": "Arcadia, CA",
    }

    performances = parse_recap_table(
        outer_table,
        competition=competition,
        performance_date="2026-01-31",
        source_file="CompetitionSuite_week1.html",
        table_index=5,
    )

    assert len(performances) == 2
    assert {performance["class_code"] for performance in performances} == {"psca"}

    los_altos = performances[0]
    assert los_altos["ensemble_name"] == "Los Altos HS"
    assert los_altos["total"] == {"score": 79.8, "rank": 1}
    assert len(los_altos["scores"]) == 6

    progression = next(
        score
        for score in los_altos["scores"]
        if score["caption"] == "effect" and score["subcaption"] == "progression"
    )
    fulfillment = next(
        score
        for score in los_altos["scores"]
        if score["caption"] == "effect" and score["subcaption"] == "fulfillment"
    )
    assert progression["score"] == 76.0
    assert fulfillment["score"] == 79.0
    assert progression["judge"] == fulfillment["judge"] == "B. Kuhn"


def test_parse_document_with_normal_and_concert_blocks():
    sections = recap_sections(load_week1_soup())
    mixed_document = f"<html><body>{sections[0]}{sections[5]}</body></html>"

    performances = parse_document(
        mixed_document,
        source_file="mixed_normal_and_concert.html",
    )

    assert len(performances) == 8
    assert {performance["class_code"] for performance in performances} == {"psj", "psca"}
    assert sum(performance["class_code"] == "psj" for performance in performances) == 6
    assert sum(performance["class_code"] == "psca" for performance in performances) == 2
    assert {performance["performance_date"] for performance in performances} == {"2026-01-31"}
    assert all(performance["competition"]["name"] == "Arcadia HS" for performance in performances)

    concert_scores = [
        score
        for performance in performances
        if performance["class_code"] == "psca"
        for score in performance["scores"]
    ]
    assert {score["subcaption"] for score in concert_scores} >= {
        "progression",
        "fulfillment",
    }
