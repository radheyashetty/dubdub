from copy import deepcopy

from engine.agents import diversity_penalty, evaluate, mix, select
from engine.demo import build


def example():
    layout = build()
    for n, w in enumerate(layout["words"]):
        w.update(topic=["sports","entertainment","current_affairs"][n % 3],
                 kind="person" if n < 2 else "common",
                 style=["event","definition","association"][n % 3],
                 source={"url":str(n), "title":"Unrelated"})
    return layout


def test_mix_beats_names():
    diverse = example()
    repeated = deepcopy(diverse)
    for w in repeated["words"]:
        w["kind"] = "person"
        w["style"] = "blank"
    assert diversity_penalty(diverse) == 0
    assert select([repeated, diverse], {}) == diverse


def test_learning_can_change_rank():
    hard = example()
    easy = deepcopy(hard)
    for w in easy["words"]:
        w["source"]["title"] = w["answer"]
    assert mix(hard)["in_headlines"] == 0
    assert mix(easy)["in_headlines"] == 8
    assert select([hard, easy], {}) == hard
    assert select([hard, easy], {"headline_unnamed":[2,18], "headline_named":[18,2]}) == easy


def test_forecasts_use_attempted_clues_only():
    puzzle = example()
    w = puzzle["words"][0]
    puzzle["plays"] = [dict(persona="sports_fan", words_solved=1,
                            attempts=[dict(word=w["id"], guess=w["answer"])])]
    assert evaluate(puzzle, {})["brier"] == .25
    assert evaluate(puzzle, {"full_unnamed":[6,2]})["brier"] == .0625
