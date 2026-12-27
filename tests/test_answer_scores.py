"""Checks the scoring itself."""

from evals.answers import seconds


def test_the_first_word_is_not_counted_twice():
    assert seconds({"rewrite": 0, "search": 500, "first_word": 4000, "write": 6000, "check": 0}) == 6.5
