"""Tests for bench/. Run from the repo root:  python3 -m pytest agents/Group018/tests"""

from agents.Group018.bench.logparse import parse_log
from agents.Group018.bench.run_series import game_plan, summarise

# A short made-up game in the documented log format.
SAMPLE = """\
1,Alice,RED(x=1, y=2),1000000000
2,Bob,BLUE(x=5, y=5),500000000
3,Alice,RED(x=2, y=2),3000000000
4,Bob,BLUE(x=6, y=5),1500000000
5,Alice,RED(x=3, y=2),3500000000
Alice,3500000000
Bob,1500000000
winner,Alice,WIN
"""


def test_parse_winner_and_state():
    r = parse_log(SAMPLE, "Alice", "Bob")
    assert r["winner"] == "Alice"
    assert r["end_state"] == "WIN"
    assert r["turns"] == 5
    assert r["swapped"] is False


def test_parse_times():
    r = parse_log(SAMPLE, "Alice", "Bob")
    assert r["p1_time_s"] == 3.5
    assert r["p2_time_s"] == 1.5
    # Alice's moves took 1.0, 2.0 and 0.5 s; Bob's took 0.5 and 1.0 s.
    assert r["p1_max_move_s"] == 2.0
    assert r["p2_max_move_s"] == 1.0
    assert abs(r["p1_mean_move_s"] - 3.5 / 3) < 1e-3


def test_parse_swap():
    # This is how the real engine logs a swap (checked against a real Hex.py log).
    text = SAMPLE.replace("2,Bob,BLUE(x=5, y=5)", "2,Bob,REDSWAP()")
    r = parse_log(text, "Alice", "Bob")
    assert r["swapped"] is True
    assert r["turns"] == 5


def test_parse_swap_as_minus_one_move():
    text = SAMPLE.replace("2,Bob,BLUE(x=5, y=5)", "2,Bob,BLUE(x=-1, y=-1)")
    assert parse_log(text, "Alice", "Bob")["swapped"] is True


def test_swap_only_counts_on_turn_2():
    text = SAMPLE.replace("4,Bob,BLUE(x=6, y=5)", "4,Bob,BLUE(x=-1, y=-1)")
    assert parse_log(text, "Alice", "Bob")["swapped"] is False


def test_parse_crash_and_warnings():
    text = (
        "1,Alice,RED(x=1, y=2),1000\n"
        "# Traceback (most recent call last):\n"
        "# WARNING: something odd\n"
        "Alice,1000\nBob,0\n"
        "winner,Alice,CRASH\n"
    )
    r = parse_log(text, "Alice", "Bob")
    assert r["end_state"] == "CRASH"
    assert r["warnings"] == 1


def test_empty_log_does_not_raise():
    r = parse_log("", "Alice", "Bob")
    assert r["end_state"] == "UNPARSED"
    assert r["winner"] == ""
    assert r["p1_mean_move_s"] == 0.0


def test_game_plan_pairs_seeds_and_swaps_colours():
    plan = list(game_plan(4, seed=10))
    assert plan == [(0, 10, True), (1, 10, False), (2, 11, True), (3, 11, False)]


def test_summary():
    def row(p1, p2, winner, state="WIN"):
        return {"p1_agent": p1, "p2_agent": p2, "winner": winner, "end_state": state,
                "swapped": False, "warnings": 0, "p1_mean_move_s": 1.0, "p2_mean_move_s": 2.0,
                "p1_max_move_s": 1.5, "p2_max_move_s": 2.5}
    rows = [row("A", "B", "A"), row("B", "A", "A"), row("A", "B", "B"), row("B", "A", "A", "TIMEOUT")]
    text = summarise(rows, "A", "B")
    assert "A win rate: 75.0%" in text
    assert "'TIMEOUT': 1" in text