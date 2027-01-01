"""Paired comparisons across all training days. Never update the learned policy."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from .agents import LIMIT, distance, visible, play, select
from .grid import layouts
from .run import read, save, Gemini, candidates, CREATE, GUESS

def compare(entry, ask, output=Path("outputs"), news=Path("private/news")):
    i = entry["round"]
    articles = read(news / (entry["day"]+".json"))
    learned = read(output / f"train-{i}.json")
    entries = ask("gemini-4-hydrogen", CREATE, articles)
    options = layouts(candidates(articles, entries), seed=i, limit=320)
    initial = select(options, {})
    if [w["answer"] for w in initial["words"]] != entry["baseline"]:
        raise ValueError("Cannot reproduce initial grid")
    for w in initial["words"]:
        w.pop("kind")
        w.pop("style")

    def control_play(who):
        view = visible(initial, articles, who)
        identical = view == visible(learned, articles, who)
        trained = next(p for p in learned["plays"] if p["persona"] == who)
        if identical:
            control = trained
        else:
            guesses = ask("gemini-helium", GUESS, view)
            if set(guesses) != {w["id"] for w in initial["words"]}:
                raise ValueError("Incomplete player output")
            control = play(initial, who, guesses)
        a, b = control["words_solved"], trained["words_solved"]
        return control, dict(round=i, day=entry["day"], persona=who, identical=identical,
                             initial=a, learned=b, distance_reduction=distance(a)-distance(b))

    with ThreadPoolExecutor(max_workers=3) as pool:
        controls, pairs = zip(*pool.map(control_play, LIMIT))
    save(output / f"control-{i}.json", dict(puzzle_id=f"control-{i}",
         news_date=entry["day"], **initial, plays=controls))
    return pairs


if __name__ == "__main__":
    history = read(Path("outputs/learning.json"))
    if len(history) != 5:
        raise SystemExit("Complete the five training rounds first.")
    ask = Gemini()
    pairs = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        for day_pairs in pool.map(lambda entry: compare(entry, ask), history):
            pairs.extend(day_pairs)
            print(day_pairs[0]["day"], [(p["initial"],p["learned"]) for p in day_pairs])
    save(Path("outputs/comparison.json"), pairs)
