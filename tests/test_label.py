"""Checks what the hand check shows, without a model."""

from evals import label


def test_the_hand_check_contains_wrong_answers_and_hides_which():
    rows = label.candidates()
    keys = [key for key, *_ in rows]
    planted = [k.startswith("planted") for k in keys]
    assert len(set(keys)) == 25 and sum(planted) == 7
    assert planted != sorted(planted) and planted != sorted(planted, reverse=True)  # mixed in, not all at one end
    assert all(q["id"] in label.paragraphs() for _, q, *_ in rows)
    assert all(q["split"] == "dev" for _, q, *_ in rows)  # the held-back questions stay unseen


def test_marks_are_compared_with_each_judge(monkeypatch, capsys):
    q = {"question": "How often?"}
    monkeypatch.setattr(label, "candidates", lambda: [("a", q, "x", {"J": True}), ("b", q, "y", {"J": False}), ("c", q, "z", {"J": True})])
    monkeypatch.setattr(label, "read", lambda path: {"a": False, "b": True})  # c is not marked yet
    label.agree()
    assert "J: same as you in 0 of 2. Too kind: 1. Too strict: 1." in capsys.readouterr().out
