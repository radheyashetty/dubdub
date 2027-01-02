from engine.calibrate import budget, fragment, initial, update, choose
from engine.edition import editorial_ok
from engine.demo import CLUES


def test_feedback_excludes_unattempted_clues():
    p = dict(words=[dict(id="1A",topic="sports",answer="RUN"),
                    dict(id="2D",topic="sports",answer="GOAL")],
             plays=[dict(persona="sports_fan",attempts=[dict(word="1A",guess="RUN")]),
                    dict(persona="entertainment_fan",attempts=[dict(word="1A",guess="")])])
    state = initial()
    after = update(state,p,["1A","2D"])
    assert state == initial()
    assert after == {"context":[2,1],"headline_only":[1,2]}
    assert budget(state) == 1
    assert budget({"context":[84,2],"headline_only":[1,36]}) == 3
    assert budget({"context":[3,7],"headline_only":[1,8]}) == 0


def test_masking():
    clue = fragment("Behind the scenes at an international winter sports event", "SCENES")
    assert "scenes" not in clue.lower() and clue.count("___") == 1
    assert fragment("Overrun", "RUN") == ""


def test_constrained_search():
    bank = {w:dict(clue=c, level="detail" if i%2 else "easy",kind="common",
                   topic=["sports","entertainment","current_affairs"][i%3],
                   source=dict(title="Local story",url=str(i)))
            for i,(w,c) in enumerate(CLUES.items())}
    grid = choose(bank,3,42,trials=100)
    assert editorial_ok(grid)
    assert len(grid["words"]) == 8
    assert sum(w["level"]=="detail" for w in grid["words"]) == 3
