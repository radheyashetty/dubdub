# Crosspress

[Play the practice crossword](https://radheyashetty.github.io/dubdub/) · [Python engine](engine) · [Tests](tests)

A news crossword experiment for three readers. The goal is for each reader to solve five or six of eight clues. The public practice edition uses fictional clues and runs entirely in the browser. It never calls Gemini.

## How it works

1. A creator extracts candidate answers and clues from a dated article bundle. Local checks reject missing evidence and clues containing the answer.
2. A backtracking solver builds connected 9×9 layouts. Each added word must cross an existing word without creating accidental runs.
3. The creator ranks layouts by expected squared distance from the target. A dynamic program tracks solved count and consecutive misses, assuming independent guesses in easiest-first order.
4. Each player sees a blank grid, clues, headlines and only the full stories in their specialty. The referee filters guesses against solved crossings. Three, four and six consecutive misses end play for the sports, entertainment and current affairs readers respectively.
5. After all three plays, the creator updates four Beta(2, 2) success estimates grouped by article access and whether the headline names the answer. Unattempted clues contribute no evidence. These estimates affect the next layout selection.

The model ranks candidate guesses once per puzzle. The player cannot invent a new guess after seeing a crossing. This makes the request budget predictable but limits how well it represents human play.

## Try it locally

Open [docs/index.html](docs/index.html) in a browser. To rebuild the practice grid and run the offline tests, use Python 3.11+ from the repository root.

```sh
python -m pip install -r requirements.txt
python -m engine.demo
python -m pytest -q
```

The offline suite includes five rounds with fictional data and mock responses. It needs no credentials. Mock scores are not evidence of improvement.

## Experimental Gemini training

The live adapter is unverified. Use a free-tier project with sufficient quota. Set the environment variable `GEMINI_API_KEY` privately. Keep all news and responses under the ignored `private/` directory. Only use articles you have permission to send to the model.

For each date supply a JSON array in `private/news/YYYY-MM-DD.json`. Each article needs a title, full body, HTTPS URL, original publication date and topic. Allowed topics are `sports`, `entertainment`, `current_affairs` and `other`. Example shape with fictional content:

```json
[{"title":"Rovers lift cup","body":"The Rovers won the cup on Sunday.","topic":"sports","published_date":"2026-11-01","url":"https://example.org/sport/rovers"}]
```

Supply enough distinct stories to support at least eight connected answers. Run five chronological dates together.

```sh
python -m engine.run 2026-11-01 2026-11-02 2026-11-03 2026-11-04 2026-11-05
```

The command requests one Hydrogen candidate bank and three Helium plays per date on a clean run. It reuses identical model requests from `private/cache/` and writes `outputs/train-1.json` through `train-5.json` plus `outputs/learning.json`. Keep outputs from separate experiments in separate folders before rerunning.

## Status

The practice edition, solver, scoring, Bayesian selector and offline training tests are available. Automated news collection, live model verification, frozen evaluation on three unseen dates and the final report remain in progress.
