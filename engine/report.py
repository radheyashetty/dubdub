"""Generate a readable improvement log from recorded attempts, without API calls."""
from pathlib import Path

from .agents import learn, evaluate, distance, LIMIT
from .run import read

LABELS = {"headline_named":"Headline only, answer in headline",
          "headline_unnamed":"Headline only, answer absent",
          "full_named":"Full article, answer in headline",
          "full_unnamed":"Full article, answer absent"}


def rate(state, key):
    a, b = state.get(key, [2, 2])
    return a / (a + b)


def report(root=Path("outputs")):
    history = read(root / "learning.json")
    rows, details = [], []
    state = {}
    attempts = hits = gap = giveups = 0
    squared = 0
    for h in history:
        i = h["round"]
        p = read(root / f"train-{i}.json")
        m = evaluate(p, state)
        if (state != h["before"] or learn(state, p) != h["after"]
                or m != h["metrics"] or p["news_date"] != h["day"]
                or {x["persona"]:x["words_solved"] for x in p["plays"]} != h["scores"]):
            raise ValueError(f"Mismatch between puzzle and log in round {i}")
        d = h["diversity"]
        hits += m["hits"]
        attempts += m["attempts"]
        gap += m["total_distance"]
        giveups += sum(x["gave_up"] for x in p["plays"])
        squared += m["attempts"] * m["brier"]
        scores = " | ".join(str(h["scores"][x]) for x in LIMIT)
        rows.append(f'| {i} | {h["day"]} | {scores} | {m["hits"]}/3 | {m["total_distance"]/3:.2f} | {m["brier"]:.3f} |')
        changed = len(set(h["selected"]) - set(h["baseline"]))
        details.append(f'### Round {i} · {h["day"]}')
        details.append(f'The creator chose {changed} answers outside the initial selection for the same news. '
                       f'The grid uses {d["sources"]} sources and {len(d["styles"])} clue styles. '
                       f'{d["kinds"].get("person",0)} answers name people and {d["in_headlines"]} appear in headlines.')
        details.append(f'{m["attempts"]} attempts counted. {24-m["attempts"]} unattempted clues excluded.')
        details.append("\n".join(f'- {label} · {rate(state,k):.0%} → {rate(h["after"],k):.0%}'
                                 for k, label in LABELS.items()))
        state = h["after"]
    total = 3*len(history)
    lines = ["# Crosspress training results",
             f'{hits} of {total} plays reached the target of five or six. '
             f'Mean distance from target was {gap/total:.2f} words. Readers reached their miss limit {giveups} times.',
             "## Recorded scores",
             "\n".join(["| Round | News date | Sports | Entertainment | Current affairs | On target | Mean gap | Brier |",
                        "|---|---|---:|---:|---:|---:|---:|---:|"]+rows),
             f'Across {attempts} attempts, mean squared probability error (Brier score) was {squared/attempts:.3f}. '
             'The initial 50% forecast scores 0.250 on those same attempts. Lower is better. '
             'Each forecast uses only earlier rounds. Better forecasts alone do not establish better puzzles.']
    paired = root / "comparison.json"
    if paired.exists():
        pairs = read(paired)
        lines += ["## Same-day comparison",
                  "Both policies use the same articles, candidate clues and layout search. The initial policy has no gameplay history. "
                  "Identical inputs reuse the recorded play. Other controls are independent model calls. "
                  "The planned current affairs comparison on days four and five was extended to all readers and dates when quota became available."]
        if len(pairs) != total:
            raise ValueError("Incomplete comparison")
        for x in pairs:
            record = history[x["round"]-1]
            if x["day"] != record["day"] or x["learned"] != record["scores"][x["persona"]]:
                raise ValueError("Stale control data")
        lines.append("\n".join(["| Reader | Initial hits | Learned hits | Initial gap | Learned gap |",
                                "|---|---:|---:|---:|---:|"] + comparison_rows(pairs)))
        lines.append("These are training days. A separate test on unseen dates is needed to assess generalisation.")
    lines += ["## How the creator changed",
              "The reader stays fixed. After each round the creator updates four solve probabilities. "
              "It ranks diverse grids by predicted distance from the target, including the risk of giving up. "
              "The counts start with two successes and two misses per group. Percentages below are rounded.", *details]
    return "\n\n".join(lines) + "\n"


def comparison_rows(pairs):
    rows = []
    for who in [*LIMIT, "All"]:
        subset = [p for p in pairs if who == "All" or p["persona"] == who]
        gaps = [[distance(p[key]) for p in subset] for key in ("initial", "learned")]
        a, b = gaps
        n = len(a)
        rows.append(f'| {who.replace("_"," ")} | {a.count(0)}/{n} | {b.count(0)}/{n} | '
                    f'{sum(a)/n:.2f} | {sum(b)/n:.2f} |')
    return rows


if __name__ == "__main__":
    Path("outputs/improvement.md").write_text(report(), encoding="utf8")
