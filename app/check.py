"""Checks an answer with plain code. The model wrote it, so the model is not asked whether it is right."""

import re

WORDS = {w: str(n) for n, w in enumerate(
    ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen"])}
WORDS |= {"twenty": "20", "twenty-one": "21", "thirty": "30", "forty": "40", "fifty": "50", "sixty": "60", "ninety": "90"}
WORD = re.compile(r"\b(" + "|".join(sorted(WORDS, key=len, reverse=True)) + r")\b")
CITATION = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


def citations(answer: str) -> list[int]:
    return sorted({int(n) for group in CITATION.findall(answer) for n in group.split(",")})


def numbers(text: str) -> set[str]:
    """All numbers in a text, written one way: "₹1,00,000/-" and "100000" become the same."""
    text = CITATION.sub(" ", text.lower())
    text = WORD.sub(lambda m: WORDS[m[0]], text)
    found = set()
    for n, unit in re.findall(r"(\d[\d,]*(?:\.\d+)?)\s*(lakh|crore)?", text):
        value = float(n.replace(",", "")) * {"lakh": 1e5, "crore": 1e7}.get(unit, 1)
        found.add(f"{value:g}" if value < 1e5 else str(int(value)))
    return found


def problems(answer: str, sources: list[str], question: str = "") -> list[str]:
    """Returns what is wrong with the answer. An empty list means it passed."""
    cited = citations(answer)
    if not cited:
        return ["no citation"]
    unknown = [n for n in cited if not 1 <= n <= len(sources)]
    if unknown:
        return [f"cites source {n}, which does not exist" for n in unknown]
    # "one" and "1" are too common to prove anything ("one of", "option 1")
    allowed = numbers(" ".join(sources[n - 1] for n in cited)) | numbers(question) | {"1", "0"}
    return [f"the number {n} is not in the cited text" for n in sorted(numbers(answer) - allowed)]
