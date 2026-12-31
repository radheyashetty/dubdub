"""Generate connected layouts by attaching words to matching letters."""
from random import Random
import re

SIZE = 9


def layouts(bank, seed=0, limit=24, budget=30000):
    rng = Random(seed)
    answers = list(bank)
    rng.shuffle(answers)
    if any(not re.fullmatch("[A-Z]{3,9}", a) for a in answers):
        raise ValueError("Expected uppercase answers of 3–9 letters")
    nodes = 0
    results = []
    seen = set()

    def visit(grid, placed):
        nonlocal nodes
        if len(placed) == 8:
            key = tuple(sorted(grid.items()))
            if key not in seen:
                seen.add(key)
                results.append(render(grid, placed, bank))
            return
        choices = []
        for word in answers:
            if word in placed:
                continue
            if not grid:
                choices.extend((word, r, c, 0, 1) for r in range(9)
                               for c in range(10 - len(word)))
                continue
            for (r, c), ch in grid.items():
                for i, letter in enumerate(word):
                    if letter == ch:
                        choices.extend([(word, r-i, c, 1, 0), (word, r, c-i, 0, 1)])
        rng.shuffle(choices)
        for word, r, c, dr, dc in choices:
            if nodes >= budget or len(results) >= limit:
                return
            nodes += 1
            n = len(word)
            if min(r, c) < 0 or max(r+dr*(n-1), c+dc*(n-1)) >= SIZE:
                continue
            if (r-dr, c-dc) in grid or (r+dr*n, c+dc*n) in grid:
                continue
            new = {}
            for i, ch in enumerate(word):
                y, x = r+i*dr, c+i*dc
                if (y, x) in grid:
                    if grid[y, x] != ch or (y+dr, x+dc) in grid or (y-dr, x-dc) in grid:
                        break
                elif (y+dc, x+dr) in grid or (y-dc, x-dr) in grid:
                    break
                else:
                    new[y, x] = ch
            else:
                visit(grid | new, placed | {word: (r, c, dr)})

    # Restart from different first words to diversify candidate layouts.
    for trial in range(limit):
        nodes = 0
        cap = len(results) + 1
        previous = limit
        limit = cap
        visit({}, {})
        limit = previous
    if not results:
        raise ValueError("No legal layout found within the search budget")
    return results


def render(grid, placed, bank):
    rows = ["".join(grid.get((r, c), "#") for c in range(9)) for r in range(9)]
    starts = sorted({pos[:2] for pos in placed.values()})
    words = []
    for answer, (r, c, down) in sorted(placed.items(), key=lambda pair: pair[1]):
        number = starts.index((r, c)) + 1
        words.append(dict(id=str(number) + "AD"[down], row=r+1, col=c+1,
                          direction=("across", "down")[down], answer=answer,
                          **bank[answer]))
    return dict(grid=rows, words=words)
