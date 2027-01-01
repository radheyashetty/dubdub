"""Local, offline scorecard. Run after training and optional comparison."""
from pathlib import Path
from html import escape

from .agents import LIMIT, distance
from .report import report, LABELS, rate
from .run import read
from .trial import export


def scorecard(root=Path("outputs")):
    history = read(root / "learning.json")
    (root / "improvement.md").write_text(report(root), encoding="utf8")
    total = sum(r["metrics"]["hits"] for r in history)
    columns = len(history)
    rows = []
    for r in history:
        export(root, f'train-{r["round"]}')
    dates = "".join(f'<th><a href="train-{r["round"]}.html">{escape(r["day"][5:])} ↗</a></th>'
                    for r in history)
    for who in LIMIT:
        row = f'<tr><th>{who.removesuffix("_fan").replace("_", " ").capitalize()}</th>'
        for r in history:
            value = r["scores"][who]
            quality = "hit" if not distance(value) else "easy" if value > 6 else "hard"
            row += f'<td class="{quality}">{value}</td>'
        rows.append(row+"</tr>")
    gap = "".join(f'<td>{r["metrics"]["total_distance"]/3:.2f}</td>' for r in history)
    rows.append(f'<tr class="gap"><th>Mean gap</th>{gap}</tr>')
    controls = ""
    if (root / "comparison.json").exists():
        pairs = read(root / "comparison.json")
        controls = "<h2>Same-day check</h2><p>Initial → learned score · Sports, entertainment, current affairs</p>"
        for r in history:
            day = [p for p in pairs if p["day"] == r["day"]]
            values = " &nbsp; / &nbsp; ".join(f'{p["initial"]} → {p["learned"]}' for p in day)
            label = "Same puzzle" if all(p["identical"] for p in day) else "Different puzzles"
            controls += f'<p>{escape(r["day"])} &nbsp; <b>{values}</b> &nbsp; {label}</p>'
        controls += "<small>These are training days. A separate test on unseen dates is needed.</small>"
    more = []
    for r in history:
        d = r["diversity"]
        changes = "".join(f'<li>{label} · {rate(r["before"], k):.0%} → {rate(r["after"], k):.0%}</li>'
                          for k, label in LABELS.items())
        more.append(f"""<details><summary>Round {r["round"]} &nbsp; · &nbsp; {escape(r["day"])}</summary>
        <p>{d["sources"]} stories · {len(d["styles"])} clue styles · {d["kinds"].get("person", 0)} personal names</p>
        <ul>{changes}</ul><a href="train-{r["round"]}.html">Play this grid ↗</a></details>""")
    html = f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1"><title>Crosspress · Training</title>
    <style>body{{background:#faf8f1;color:#172d31;max-width:860px;margin:4% auto;padding:0 4%;font:16px/1.6 system-ui}}
    h1,h2,header{{font-family:Georgia,serif;letter-spacing:-.04em;line-height:1.1}}
    header{{border-bottom:3px double;padding-bottom:16px;font-size:28px;font-weight:bold}}
    h1{{font-size:clamp(32px,6vw,58px);margin:30px 0 0}}h2{{font-size:30px;margin:36px 0 10px}}
    table{{width:100%;border-spacing:4px;white-space:nowrap}}th{{text-align:left}}
    td{{padding:12px;text-align:center;font-weight:bold;font-size:21px}}thead th:not(:first-child){{text-align:center}}
    .hit{{background:#bce3d6}}.easy{{background:#ffdaa8}}.hard{{background:#d9defa}}
    .gap td{{font-size:15px}}a{{color:#914227}}span{{padding:3px 8px;font-size:14px}}div{{overflow:auto}}
    summary{{cursor:pointer;font-weight:bold}}details{{border-top:1px solid #bcc8c2;padding:14px 0}}
    </style><header>Crosspress / Training notebook</header>
    <h1>{total} of {3*columns} plays on target</h1>
    <p>Scores out of eight. Select a news date to play the puzzle.</p>
    <span class="hard">0–4 · Too hard</span> <span class="hit">5–6 · Target</span> <span class="easy">7–8 · Too easy</span>
    <div><table><thead><tr><th>Reader</th>{dates}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>
    <small>Mean gap is the average number of words outside the target range. Lower is better.</small>
    {controls}<h2>Changes after each round</h2><p>Open a round to see how the estimated chance of solving a clue changed.</p>
    {''.join(more)}<p><a href="improvement.md">Read the improvement log</a></p></html>"""
    (root / "scorecard.html").write_text(html, encoding="utf8")


if __name__ == "__main__":
    scorecard()
