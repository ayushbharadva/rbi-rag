"""Checks the reader on the real RBI pages. No database and no model needed."""

import re

import pytest
from bs4 import BeautifulSoup

from app.chunk import PARA_MAX, STYLES, cut
from app.config import ROOT
from app.ingest import load, manifest
from app.parse import list_marker, table_rows

DOCS = {d["rbi_id"]: d for d in manifest()}
PARSED = {i: load(i)[0] for i in DOCS}


def para(rbi_id, number):
    return next(p for p in PARSED[rbi_id].paragraphs if p.number == number)


@pytest.mark.parametrize("rbi_id", DOCS)
def test_no_paragraph_is_missing_or_double(rbi_id):
    numbers = [p.number for p in PARSED[rbi_id].paragraphs]
    assert len(numbers) == len(set(numbers))
    main = [int(n) for n in numbers if n.isdigit()]
    assert main == list(range(1, len(main) + 1)) or not main


def squash(s: str) -> str:
    return re.sub(r"[\W\d]+", "", s)  # ignore spaces, signs and footnote numbers


@pytest.mark.parametrize("rbi_id", DOCS)
def test_no_text_is_lost(rbi_id):
    """Every long paragraph or heading on the page, after the covering letter, must be in our result."""
    html = (ROOT / "data" / "raw" / f"{rbi_id}.html").read_text(encoding="utf-8", errors="ignore")
    content = BeautifulSoup(html, "lxml").select_one("#annual table.td")
    title = squash(PARSED[rbi_id].title.split(" (Updated")[0])
    ours = squash("".join(p.chapter + p.heading + p.text for p in PARSED[rbi_id].paragraphs))
    on_page = [squash(t.get_text()) for t in content.find_all(["p", "li"])]
    letter = max([i for i, t in enumerate(on_page) if t.startswith("Yoursfaithfully")], default=-1)
    long = [t for t in on_page[letter + 1 :] if len(t) > 80 and not t.startswith(title)]
    lost = [t for t in long if t[-70:] not in ours]
    assert not lost, f"{len(lost)} of {len(long)} lost: {[t[:90] for t in lost]}"


def test_a_paragraph_is_read_correctly():
    p = para(13141, "42")
    assert p.heading == "Updation / Periodic Updation of KYC"
    assert p.chapter.startswith("Chapter VI")
    assert "at least once in every two years for high-risk customers" in p.text


def test_a_heading_inside_a_paragraph_does_not_leak_into_the_next_one():
    assert "Digital KYC Process" not in para(13141, "28").heading
    assert para(13141, "43").heading != para(13141, "42").heading


def test_letters_are_used_when_a_rule_has_no_numbers():
    assert "₹5,000/-" in para(13760, "F").text


def test_merged_table_cells_are_repeated():
    t = BeautifulSoup("<table><tr><td rowspan=2>ATM</td><td>x</td></tr><tr><td>y</td></tr></table>", "lxml").table
    assert table_rows(t) == [["ATM", "x"], ["ATM", "y"]]


def test_a_table_row_can_be_understood_alone():
    """Search can return a single row, so it must say which payment system it is about."""
    rows = [x for x in para(13807, "4").lines if "Account debited but the beneficiary account is not credited" in x]
    assert any(x.startswith("Immediate Payment System (IMPS)") for x in rows)
    assert any(x.startswith("Unified Payments Interface") for x in rows)
    assert all("Compensation payable: ₹100" in x for x in rows)


def test_list_letters_are_added():
    items = BeautifulSoup("<ol type=a start=2><li>x</li><li>y</li></ol>", "lxml").find_all("li")
    assert [list_marker(i) for i in items] == ["(b)", "(c)"]


@pytest.mark.parametrize("style", STYLES)
def test_chunks_keep_all_text_and_stay_small(style):
    for rbi_id, info in DOCS.items():
        chunks = cut(PARSED[rbi_id], style, info["short"], info["applies_to"])
        together = "".join(c.text for c in chunks)
        assert len(together) > 0.97 * sum(len(p.text) for p in PARSED[rbi_id].paragraphs)
        assert max(len(c.text) for c in chunks) < 2 * PARA_MAX
        assert all(c.paras for c in chunks)
