from bs4 import BeautifulSoup

from competition_suite_parser.parser import parse_score_cell


def make_score_td(score_attr: str, rank_text: str) -> object:
    html = f"""
    <td class="topBorder rightBorder verified" style="width: 30px;">
      <table class="scoreTable" cellpadding="0" cellspacing="0">
        <tbody>
          <tr><td class="content score" data-translate-number="{score_attr}">{score_attr}</td></tr>
          <tr><td class="content rank">{rank_text}</td></tr>
        </tbody>
      </table>
    </td>
    """
    return BeautifulSoup(html, "lxml").find("td", class_="verified")


def test_integer_score():
    td = make_score_td("81", "1")
    result = parse_score_cell(td)
    assert result["score"] == 81.0
    assert result["rank"] == 1


def test_decimal_score():
    td = make_score_td("89.950", "1")
    result = parse_score_cell(td)
    assert result["score"] == 89.95
    assert result["rank"] == 1


def test_penalty_blank_rank():
    td = make_score_td("0.2", "")
    result = parse_score_cell(td)
    assert result["score"] == 0.2
    assert result["rank"] is None


def test_zero_penalty():
    td = make_score_td("0", "")
    result = parse_score_cell(td)
    assert result["score"] == 0.0
    assert result["rank"] is None


def test_no_score_table_returns_none():
    html = '<td class="content">some text</td>'
    td = BeautifulSoup(html, "lxml").find("td")
    assert parse_score_cell(td) is None


def test_debug_flag_attaches_raw():
    td = make_score_td("89.950", "3")
    result = parse_score_cell(td, debug=True)
    assert "debug" in result
    assert result["debug"]["score_raw"] == "89.950"
