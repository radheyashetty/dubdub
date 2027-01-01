from engine.agents import LIMIT, learn, loss, play, visible
from engine.demo import CLUES, build
from engine.run import CREATE, read, run, save

import pytest


def test_grid():
    puzzle = build()
    assert len(puzzle["words"]) == 8
    assert all(len(r) == 9 for r in puzzle["grid"])
    assert len(puzzle["grid"]) == 9


def test_loss():
    assert loss([1]*5 + [0]*3, 3) == 0
    assert loss([1]*8, 6) == 4
    assert loss([0]*8, 3) == 25


def test_crossing():
    puzzle = {"words": [
        dict(id="1A", answer="SAND", row=1, col=1, direction="across"),
        dict(id="1D", answer="SUN", row=1, col=1, direction="down")]}
    moves = {"1A": [dict(guess="SAND", confidence=1)],
             "1D": [dict(guess="RUN", confidence=.8), dict(guess="SUN", confidence=.7)]}
    assert play(puzzle, "sports_fan", moves)["words_solved"] == 2


@pytest.mark.parametrize("who", LIMIT)
def test_give_up(who):
    puzzle = build()
    result = play(puzzle, who, {})
    assert len(result["attempts"]) == LIMIT[who] and result["gave_up"]
    assert all(a["guess"] == "" for a in result["attempts"])


def test_isolation():
    puzzle = build()
    articles = [dict(title="Sport", topic="sports", body="private sports details"),
                dict(title="Tech", topic="current_affairs", body="private tech details")]
    view = visible(puzzle, articles, "sports_fan")
    assert view["news"] == [{"title":"Sport","body":"private sports details"},{"title":"Tech"}]
    assert set("".join(view["grid"])) == {"#", "."}
    assert all("answer" not in c for c in view["clues"])


def test_training(tmp_path):
    days = [f"2026-11-{n:02d}" for n in range(1, 6)]
    topics = ["sports", "entertainment", "current_affairs"]
    for day in days:
        save(tmp_path / (day + ".json"), [
            dict(title=word if i%2 else "Short story", body="Story about "+word,
                 topic=topics[i%3], url=f"https://example.org/{i}", published_date=day)
            for i, word in enumerate(CLUES)])
    calls = []
    def mock(model, prompt, payload):
        calls.append(model)
        if prompt == CREATE:
            return [dict(article=i, answer=w, evidence="Story about "+w, clue=c)
                    for i, (w, c) in enumerate(CLUES.items())]
        return {c["id"]: [dict(guess=a["body"].split()[-1], confidence=.8)
                          for a in payload["news"] if "body" in a
                          and len(a["body"].split()[-1]) == c["length"]][:3]
                for c in payload["clues"]}
    log = run(days, mock, tmp_path, tmp_path)
    assert len(calls) == 20
    assert len(log) == 5
    for n, entry in enumerate(log, 1):
        p = read(tmp_path / f"train-{n}.json")
        assert entry["before"] == (log[n-2]["after"] if n > 1 else {})
        assert learn(entry["before"], p) == entry["after"]
        count = sum(len(x["attempts"]) for x in p["plays"])
        def observations(state):
            return sum(sum(v)-4 for v in state.values())
        assert observations(entry["after"]) - observations(entry["before"]) == count
    from engine.scorecard import scorecard
    from engine.compare import compare
    paired = [pair for entry in log for pair in compare(entry, mock, tmp_path, tmp_path)]
    assert len(paired) == 15
    assert all(pair["identical"] for pair in paired[:3])
    save(tmp_path / "comparison.json", paired)
    scorecard(tmp_path)
    assert "Same-day comparison" in (tmp_path / "improvement.md").read_text(encoding="utf8")
    assert (tmp_path / "train-5.html").exists()
