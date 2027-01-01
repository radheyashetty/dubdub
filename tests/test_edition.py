from copy import deepcopy

from engine import edition as e
from engine.run import read, save


def test_feedback():
    assert e.adapt(1,[8,8,8]) == 4
    assert e.adapt(4,[5,6,5]) == 4
    assert e.adapt(4,[3,4,5]) == 2
    assert e.adapt(7,[8]*3) == 7
    assert e.adapt(0,[0]*3) == 0


def test_grounded_bank():
    stories = [dict(url="https://example.org", title="Cup final",
                    body="A medal and a cup for the winner.",
                    topic="sports", published_date="2026-12-01")]
    rows = [[0,"cup","Trophy for the winner","detail","common"],
            [0,"MEDAL","A prize around the neck","detail","common"],
            [0,"GOLD","Winning metal","easy","common"],
            [0,"WINNER","Win-ner","easy","common"]]
    items = e.bank(stories, rows)
    assert set(items) == {"MEDAL","CUP"}
    assert items["CUP"]["level"] == "easy"
    assert items["MEDAL"]["level"] == "detail"


def test_freeze(tmp_path, monkeypatch):
    calls = []
    def fake(day, name, target, ask, root):
        calls.append((day,target))
        return dict(day=day, scores=dict(zip(e.LIMIT, [8,8,8])),
                    details=list(range(target)))
    monkeypatch.setattr(e, "round_play", fake)
    assert e.train(None, tmp_path) == 7
    before = deepcopy(read(tmp_path / "learning.json"))
    e.evaluate(None, tmp_path)
    assert before == read(tmp_path / "learning.json")
    assert calls[:5] == list(zip(e.TRAIN,[1,4,7,7,7]))
    assert sorted(calls[5:]) == [(day,7) for day in e.FINAL]


def test_cross_clue_spoilers_and_duplicate_stories():
    a = dict(source=dict(url="story-1", title="Archive"), answer="BAT", clue="Cricket equipment")
    b = dict(source=dict(url="story-2", title="Fair"), answer="SWING", clue="Playground seat")
    grid = {"words": [a,b]}
    assert e.editorial_ok(grid)
    b["clue"] = "What a batter does"
    assert not e.editorial_ok(grid)
    b["clue"] = "Playground seat"
    b["source"] = a["source"]
    assert not e.editorial_ok(grid)
