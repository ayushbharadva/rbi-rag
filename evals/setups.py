"""The setups we compare. Each one changes a single thing, so we know what helped."""

from app.search import SearchConfig

SETUPS = {
    "baseline": SearchConfig(style="fixed"),
}
