"""The setups we compare. Each one changes a single thing, so we know what helped."""

from dataclasses import replace

from app.search import SearchConfig

LABEL = SearchConfig(style="para_label", twins=False)
TWINS = replace(LABEL, twins=True)

SETUPS = {
    "baseline": SearchConfig(style="fixed", twins=False),
    "para": SearchConfig(style="para", twins=False),
    "label": LABEL,
    "label+twins": TWINS,
    "para+twins": SearchConfig(style="para", twins=True),
    "label+twins+postgres words": replace(TWINS, words="postgres"),
    "label+twins+bm25": replace(TWINS, words="bm25"),
    "label+twins+bm25 at 0.3": replace(TWINS, words="bm25", words_weight=0.3),
}
