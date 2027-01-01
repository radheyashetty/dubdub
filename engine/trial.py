"""Collect one practice date, run Gemini, and export a standalone local game."""
import argparse
from html import escape
import json
from pathlib import Path
from .news import collect
from .run import Gemini, read, run


def export(folder, stem="practice"):
    puzzle = read(folder / (stem + ".json"))
    page = "play.html" if stem == "practice" else stem + ".html"
    docs = Path(__file__).resolve().parents[1] / "docs"
    def asset(name):
        return (docs / name).read_text(encoding="utf8")
    public = dict(grid=puzzle["grid"], words=[
        {k: w[k] for k in ("id", "row", "col", "direction", "answer", "clue")}
        for w in puzzle["words"]])
    data = json.dumps(public).replace("<", r"\u003c")
    sources = "".join(
        f'<li>{escape(w["id"])} · <a href="{escape(w["source"]["url"])}" '
        f'target="_blank" rel="noreferrer">{escape(w["source"]["title"])}</a></li>'
        for w in puzzle["words"])
    html = (asset("practice.html")
            .replace('href="./"', f'href="{page}"')
            .replace("PRACTICE EDITION &nbsp; / &nbsp; 01", "NEWS EDITION &nbsp; / &nbsp; " + puzzle["news_date"])
            .replace("Eight clues from a fictional day in the news.", "Eight clues from The Indian Express.")
            .replace("</main>", '<details><summary>Read the stories (spoilers)</summary><ul>'
                     + sources + '</ul></details></main>')
            .replace('<link rel="stylesheet" href="style.css">', "<style>"+asset("style.css")+"</style>")
            .replace('<script src="puzzle.js"></script>', "<script>const puzzle = "+data+";</script>")
            .replace('<script src="game.js"></script>', "<script>"+asset("game.js")+"</script>"))
    (folder / page).write_text(html, encoding="utf8")


def main(day):
    collect(day)
    result = run([day], Gemini(), trial=True)
    folder = Path("outputs") / ("trial-" + day)
    export(folder)
    print(result[0]["scores"], folder / "play.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("day")
    main(parser.parse_args().day)
