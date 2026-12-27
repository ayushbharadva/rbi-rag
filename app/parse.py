"""Turns a saved RBI web page into a list of numbered paragraphs.

RBI pages are flat: headings, paragraphs and tables follow each other without nesting.
So we walk through them in order and remember which chapter and paragraph we are in.
"""

import re
from dataclasses import dataclass, field

from bs4 import BeautifulSoup, Tag

CHAPTER = re.compile(r"^(chapter|section)\s+[IVXLC]+\b", re.IGNORECASE)
APPENDIX = re.compile(r"^(annex(ure)?|appendix|schedule|form)\b[\s\-–:]*([\dA-Z]{0,3})\b", re.IGNORECASE)
NUMBERED = re.compile(r"^(\d{1,3})([A-Z]?)\.(?!\d)\s*")  # "42. Updation", but not "4.2 Limits"
LETTERED = re.compile(r"^([A-Z])\.\s+")  # "F. Relaxation in requirement"


@dataclass
class Paragraph:
    number: str  # "42", "F", "Annex-1 / 3", or "Introduction"
    chapter: str = ""
    heading: str = ""
    lines: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(self.lines)


@dataclass
class Document:
    title: str
    issued_on: str
    paragraphs: list[Paragraph]


def clean(text: str) -> str:
    text = re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()
    return re.sub(r"\s+([,.;:)])", r"\1", text)


def text_of(tag: Tag) -> str:
    return clean(tag.get_text(" "))


def is_all_bold(tag: Tag, text: str) -> bool:
    """Some pages mark a heading on the text inside the paragraph, not on the paragraph."""
    return len(text) < 200 and text == clean(" ".join(text_of(s) for s in tag.select("span.head")))


def list_marker(li: Tag) -> str:
    """RBI often leaves "(a)" to the browser. We need it in the text, for citations."""
    parent = li.parent
    if parent.name != "ol":
        return "-"
    start = int(parent.get("start") or 1)
    n = start + parent.find_all("li", recursive=False).index(li)
    kind = parent.get("type") or "1"
    if kind in "aA":
        letter = chr(ord("a") + (n - 1) % 26)
        return f"({letter if kind == 'a' else letter.upper()})"
    if kind in "iI":
        roman, left = "", n
        for value, sign in [(50, "l"), (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]:
            while left >= value:
                roman, left = roman + sign, left - value
        return f"({roman if kind == 'i' else roman.upper()})"
    return f"({n})"


def table_rows(table: Tag) -> list[list[str]]:
    """Reads a table and repeats merged cells, so every row makes sense alone."""
    grid: list[list[str]] = []
    carried: dict[int, tuple[int, str]] = {}  # column -> (rows left, text)
    for tr in table.find_all("tr"):
        row: list[str] = []
        cells = iter(tr.find_all(["td", "th"], recursive=False))
        while True:
            col = len(row)
            if col in carried:
                left, value = carried.pop(col)
                row.append(value)
                if left > 1:
                    carried[col] = (left - 1, value)
                continue
            cell = next(cells, None)
            if cell is None:
                break
            value = text_of(cell)
            for _ in range(int(cell.get("colspan") or 1)):
                if int(cell.get("rowspan") or 1) > 1:
                    carried[len(row)] = (int(cell["rowspan"]) - 1, value)
                row.append(value)
        if any(row):
            grid.append(row)
    return grid


def table_lines(table: Tag) -> list[str]:
    """One line per row that can be understood alone, because search may return only that row:
    "UPI: Description: Account debited but ...; Timeline: ...; Compensation: ..."
    """
    lines: list[str] = []
    header: list[str] = []
    group = ""
    for row in table_rows(table):
        if len(set(row)) == 1:  # one cell across the whole table: a caption or a note
            lines.append(row[0])
        elif not header:
            header = row
        elif row[0] and row[0] == header[0]:  # a second header row under a merged first one
            header = [h if h == r else f"{h} - {r}" for h, r in zip(header, row)]
        elif re.fullmatch(r"[IVX]+", "".join(row)):  # column numbers: I, II, III, IV
            continue
        elif len(row) > 2 and len(set(row[1:])) == 1 and len(row[1]) < 80:  # "3 | IMPS": a group title
            group = f"{row[1]}: "
        elif len(row) == len(header):
            cells = [f"{h}: {v}" for h, v in zip(header, row) if v and not re.match(r"s[lr]?\.? ?no", h, re.IGNORECASE)]
            lines.append(group + "; ".join(cells))
        else:
            lines.append(group + "; ".join(v for v in row if v))
    return lines or ["; ".join(header)]


def blocks(content: Tag):
    """Every heading, paragraph, list item and table, in reading order, each only once."""
    for tag in content.find_all(["p", "li", "table"]):
        holder = tag.find_parent(["table", "li", "p"])
        if holder is not content:
            continue
        yield tag


def parse(html: str) -> Document:
    soup = BeautifulSoup(html, "lxml")
    content = soup.select_one("#annual table.td")
    if content is None:
        raise ValueError("This does not look like an RBI Master Direction page")
    title = text_of(soup.select("#annual td.tableheader")[1])
    for sup in content.find_all("sup"):  # footnote numbers would read like part of a sentence
        if re.fullmatch(r"\W*\d+\W*", sup.get_text()):
            sup.decompose()

    items = list(blocks(content))
    texts = [text_of(t) for t in items]
    date = next((m.group(0) for t in texts[:4] if (m := re.search(r"[A-Z][a-z]+ \d{1,2}, \d{4}", t))), "")

    # Skip the covering letter and the table of contents. The letter has its own "2." and "3.".
    begin = 0
    for i, (tag, text) in enumerate(zip(items, texts)):
        if text.startswith("Yours faithfully"):
            begin = max(begin, i + 2)
        if tag.name == "table" and re.match(r"(table of contents|index)\b", text, re.IGNORECASE):
            begin = max(begin, i + 1)
    items, texts = items[begin:], texts[begin:]

    has_numbers = sum(bool(NUMBERED.match(t)) for t in texts) >= 5

    paragraphs: list[Paragraph] = []
    chapter = section = pending = prefix = ""  # pending: a heading whose owner we do not know yet
    last_number = 0
    current: Paragraph | None = None

    def start(number: str, own_heading: str = "") -> Paragraph:
        if number == "Introduction" and paragraphs and not prefix:
            number = f"{chapter.split(' – ')[0].split(' - ')[0]} / Introduction"  # keeps numbers unique
        p = Paragraph(f"{prefix} / {number}" if prefix else number, chapter, own_heading or section)
        paragraphs.append(p)
        return p

    def settle(new_paragraph: bool) -> None:
        """A heading before a new paragraph names a section. Before plain text, it is part of that paragraph."""
        nonlocal section, pending
        if pending and (new_paragraph or current is None):
            section = pending
        elif pending:
            current.lines.append(pending)
        pending = ""

    for tag, text in zip(items, texts):
        classes = tag.get("class") or []
        is_heading = tag.name == "p" and ("head" in classes or is_all_bold(tag, text))
        if not text or text.startswith("Encl.") or text == title:
            continue
        if "footnote" in classes:
            if not paragraphs or paragraphs[-1].number != "Footnotes":
                settle(new_paragraph=False)
                chapter, section, prefix, current = "", "", "", None
                current = start("Footnotes", "Footnotes")
            current.lines.append(text)
            continue
        if tag.name == "table":
            settle(new_paragraph=False)
            current = current or start("Introduction")
            current.lines += table_lines(tag)
            continue

        if is_heading and CHAPTER.match(text):
            chapter, section, pending, current = text, "", "", None
            continue
        if is_heading and (m := APPENDIX.match(text)) and len(text) < 120:
            prefix = clean(f"{m.group(1).title()} {m.group(3)}")
            chapter, section, pending, current, last_number = text, "", "", None, 0
            continue

        m = NUMBERED.match(text)
        # Only accept a number that continues the count. Others are lists inside a paragraph.
        if m and has_numbers and tag.name == "p" and last_number <= int(m[1]) <= last_number + 3 \
                and (int(m[1]) > last_number or m[2]):
            last_number = int(m[1])
            rest = text[m.end():]
            bold = tag.find(class_="head")
            settle(new_paragraph=True)
            current = start(m[1] + m[2], rest if is_heading or (bold and text_of(bold) == rest) else "")
            current.lines.append(rest)
            continue
        if is_heading and not has_numbers and (m := LETTERED.match(text)):
            settle(new_paragraph=True)
            current = start(m[1], text[m.end():])
            current.lines.append(current.heading)
            continue
        if is_heading:
            if chapter and not section and not pending and current is None and re.fullmatch(CHAPTER, chapter):
                chapter = f"{chapter} – {text}"  # "Chapter I" and its name on two lines
            else:
                pending = f"{pending} – {text}" if pending else text
            continue

        settle(new_paragraph=False)
        if current is None:
            current = start("Introduction")
        current.lines.append(f"{list_marker(tag)} {text}" if tag.name == "li" else text)

    settle(new_paragraph=False)
    return Document(title, date, [p for p in paragraphs if p.lines])
