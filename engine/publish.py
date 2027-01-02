"""Validate and export the recorded second experiment without network requests."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

from .edition import TRAIN, FINAL, ROOT, LIMIT, MODELS, adapt, distance, editorial_ok, read, save


def verify(log, results, root):
    if [r["day"] for r in log] != TRAIN or [r["day"] for r in results] != FINAL:
        raise ValueError("Dates do not match the experiment")
    budget = 1
    for i, r in enumerate(log+results):
        stage = "train" if i < len(log) else "final"
        number = i+1 if stage == "train" else i+1-len(log)
        name = f"{stage}-{number}"
        puzzle = read(root / (name+".json"))
        if not editorial_ok(puzzle):
            raise ValueError("Invalid story mix or clue spoiler in "+name)
        if (puzzle["news_date"] != r["day"] or r["puzzle_id"] != name
                or puzzle["puzzle_id"] != name or r["requested"] != budget):
            raise ValueError("Puzzle or policy mismatch in "+name)
        scores = {p["persona"]:p["words_solved"] for p in puzzle["plays"]}
        if (list(scores) != list(LIMIT) or scores != r["scores"]
                or sum(distance(s)==0 for s in scores.values()) != r["hits"]):
            raise ValueError("Scores do not match in "+name)
        if stage == "train":
            budget = adapt(len(r["details"]), scores.values())
            if budget != r["next_details"]:
                raise ValueError("Invalid update in "+name)
        if any(not w["source"]["url"].startswith("https://indianexpress.com/article/")
               for w in puzzle["words"]):
            raise ValueError("Unexpected source")
    return budget


def export(checker, root=ROOT):
    log, results = read(root / "learning.json"), read(root / "evaluation.json")
    budget = verify(log, results, root)
    paths = [root / (r["puzzle_id"]+".json") for r in log+results]
    subprocess.run([sys.executable, "-B", str(checker), *map(str, paths)], check=True)
    baseline = read(root / "baseline.json")
    if [b["paired_with"] for b in baseline] != [r["puzzle_id"] for r in log+results]:
        raise ValueError("Incomplete baseline")
    for row, path in zip(baseline, paths):
        control = read(root / (row["puzzle_id"]+".json"))
        actual = read(path)
        match = control["words"] == actual["words"]
        if (not editorial_ok(control) or row["requested"] != 1 or match != row["same_grid"]
                or actual["news_date"] != control["news_date"]
                or row["scores"] != {p["persona"]:p["words_solved"] for p in control["plays"]}
                or (match and control["plays"] != actual["plays"])):
            raise ValueError("Control mismatch for "+path.name)
    target = Path("submission")
    target.mkdir(exist_ok=True)
    for path in paths[-3:]:
        shutil.copyfile(path, target / path.name)
    save(target / "improvement_log.json", log)
    lines = ["# Crosspress improvement log",
             "Five training days · Gemini Hydrogen clue generation · fixed DistilBERT player",
             "Each clue marked as a detail asks about information from inside an article. "
             "The creator starts with one such clue. It adds the signed differences outside "
             "the 5–6 band, divides by two, rounds away from zero and adds that change to "
             "the actual detail count. The next request stays between zero and seven."]
    for i, r in enumerate(log, 1):
        scores = " · ".join(f'{who.replace("_"," ")} {n}/8' for who,n in r["scores"].items())
        lines += [f'## Round {i} · {r["day"]}', scores,
                  f'Detail clues requested {r["requested"]}/8 · placed {len(r["details"])}/8 '
                  f'({", ".join(r["details"]) or "none"}) · next request {r["next_details"]}/8.']
    lines += [f"## Frozen evaluation · {budget} detail clues requested per puzzle",
              "The creator received no further updates."]
    for r in results:
        lines.append(r["day"]+" · "+" · ".join(f'{who.replace("_"," ")} {n}/8'
                                                 for who,n in r["scores"].items()))
    (target / "improvement_log.md").write_text("\n\n".join(lines)+"\n",encoding="utf8")
    save(target / "comparison.json", dict(initial=baseline, learned=log+results))
    data = dict(rows=log+results, finals=[read(p) for p in paths[-3:]], models=MODELS,
                baseline=baseline)
    text = json.dumps(data, ensure_ascii=True, indent=2).replace("<",r"\u003c")
    Path("docs/editions.js").write_text("const archive = "+text+";\n",encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checker", type=Path)
    export(parser.parse_args().checker)
