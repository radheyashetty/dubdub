"""Fixed player, answer-key referee and adaptive layout selection."""
from collections import Counter, defaultdict
import re

LIMIT = {"sports_fan": 3, "entertainment_fan": 4, "current_affairs_fan": 6}


def visible(puzzle, articles, who):
    return dict(
        grid=[re.sub("[A-Z]", ".", row) for row in puzzle["grid"]],
        clues=[dict(id=w["id"], row=w["row"], col=w["col"], direction=w["direction"],
                    length=len(w["answer"]), clue=w["clue"]) for w in puzzle["words"]],
        news=[{k: a[k] for k in (["title", "body"] if who == a["topic"]+"_fan"
                                 else ["title"])} for a in articles])


def coordinates(w):
    return [(w["row"] + i*(w["direction"] == "down"),
             w["col"] + i*(w["direction"] == "across")) for i in range(len(w["answer"]))]


def play(puzzle, who, proposals):
    pending = {w["id"]: w for w in puzzle["words"]}
    attempts, known = [], {}
    solved = misses = 0
    while pending and misses < LIMIT[who]:
        options = []
        for key, w in pending.items():
            path = coordinates(w)
            options.append((1, key, ""))
            for item in proposals.get(key, [])[:3]:
                word = item["guess"].strip().upper()
                confidence = float(item["confidence"])
                if (0 <= confidence <= 1 and len(word) == len(path)
                        and re.fullmatch("[A-Z]+", word)
                        and all(known.get(cell, ch) == ch for cell, ch in zip(path, word))):
                    options.append((-confidence, key, word))
        _, key, guess = min(options)
        entry = pending.pop(key)
        attempts.append(dict(word=key, guess=guess))
        if entry["answer"] == guess:
            known.update(zip(coordinates(entry), guess))
            solved += 1
            misses = 0
        else:
            misses += 1
    return dict(persona=who, words_solved=solved, attempts=attempts,
                gave_up=misses >= LIMIT[who])


def group(w, who):
    access = "full" if w["topic"]+"_fan" == who else "headline"
    present = w["answer"] in re.findall("[A-Z]+", w["source"]["title"].upper())
    return access + ("_named" if present else "_unnamed")


def learn(state, puzzle):
    updated = {k: list(v) for k, v in state.items()}
    words = {w["id"]: w for w in puzzle["words"]}
    for result in puzzle["plays"]:
        for move in result["attempts"]:
            w = words[move["word"]]
            counts = updated.setdefault(group(w, result["persona"]), [2, 2])
            counts[int(move["guess"] != w["answer"])] += 1
    return updated


def distance(s):
    return max(5-s, 0, s-6)


def loss(probs, limit):
    """Exact expected squared distance under independent, easiest-first attempts."""
    states = {(0, 0): 1.0}
    for p in sorted(probs, reverse=True):
        after = defaultdict(float)
        for (score, streak), mass in states.items():
            if streak == limit:
                after[score, streak] += mass
            else:
                after[score+1, 0] += mass*p
                after[score, streak+1] += mass*(1-p)
        states = after
    return sum(mass * distance(s)**2 for (s, _), mass in states.items())


def evaluate(puzzle, state):
    """Score forecasts using the policy frozen before this round."""
    words = {w["id"]: w for w in puzzle["words"]}
    errors, gaps = [], []
    for result in puzzle["plays"]:
        gaps.append(distance(result["words_solved"]))
        for move in result["attempts"]:
            word = words[move["word"]]
            a, b = state.get(group(word, result["persona"]), (2, 2))
            errors.append((a/(a+b) - (move["guess"] == word["answer"]))**2)
    return dict(hits=gaps.count(0), total_distance=sum(gaps), attempts=len(errors),
                brier=sum(errors)/len(errors), initial_brier=0.25)


def mix(layout):
    words = layout["words"]
    return dict(topics=dict(Counter(w["topic"] for w in words)),
                styles=dict(Counter(w.get("style", "unknown") for w in words)),
                kinds=dict(Counter(w.get("kind", "unknown") for w in words)),
                sources=len({w["source"]["url"] for w in words}),
                in_headlines=sum(group(w, "").endswith("_named") for w in words))


def diversity_penalty(layout):
    stats = mix(layout)
    styles, kinds = stats["styles"], stats["kinds"]
    return (8-stats["sources"] + max(0, 3-len(styles))
            + max(0, styles.get("blank", 0)-1)
            + max(0, kinds.get("person", 0)-2)
            + max(0, 3-kinds.get("common", 0))
            + sum(max(0, 2-stats["topics"].get(t, 0))
                  for t in ("sports", "entertainment", "current_affairs")))


def select(layouts, state):
    def rank(layout):
        words = layout["words"]
        cost = 0
        for who, limit in LIMIT.items():
            counts = [state.get(group(w, who), [2, 2]) for w in words]
            cost += loss([a/(a+b) for a, b in counts], limit)
        return (diversity_penalty(layout), round(cost, 9), -len({w["topic"] for w in words}),
                -len({w["source"]["url"] for w in words}),
                -sum(len(w["answer"]) for w in words))
    return min(layouts, key=rank)
