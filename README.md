# Crosspress

[Play the practice crossword](https://radheyashetty.github.io/dubdub/) · [Python engine](engine) · [Tests](tests)

A news crossword experiment for three readers. The goal is for each reader to solve five or six of eight clues. The public practice edition uses fictional clues and runs entirely in the browser. It never calls Gemini.

## How it works

1. A creator extracts candidate answers and clues from a dated article bundle. Local checks reject missing evidence and clues containing the answer.
2. A backtracking solver searches for 320 connected 9×9 layouts. Each added word must cross an existing word without creating accidental runs. The creator first minimises a diversity penalty. It prefers eight sources, three or more styles, at least two clues per specialty, three or more common words, at most two personal names and at most one blank. Style and answer categories are model estimates.
3. Among layouts tied on diversity, the creator ranks by expected squared distance from the target. A dynamic program tracks solved count and consecutive misses, assuming independent guesses in easiest-first order.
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

## Play a real news day locally

Set `GEMINI_API_KEY` in your environment or in a local ignored `.env` file. Use a free-tier project with enough quota. From the repo root run

```sh
python -m engine.trial 2026-12-21
```

Open `outputs/trial-2026-12-21/play.html` to play. The same folder contains `practice.json` with solutions, article links and all three plays, and a separate `learning.json` for the trial. The trial starts with fresh priors and never updates the training logs.

The collector reads The Indian Express daily archive directly, without NewsAPI. To test collection without any model calls, run `python -m engine.news 2026-12-21`. It looks for six distinct articles per specialty, requires a matching publication date and free-access flag, and skips short or visibly truncated bodies. It saves partial results on interruption. Publisher metadata can change and these checks cannot guarantee completeness. The current implementation supports this publisher only.

Keep all news and responses under the ignored `private/` directory. The creator receives the full bundle through Gemini. Each player gets its own filtered view. Only use articles you have permission to send to the model. The local game includes answers for checking, so keep it separate from agent inputs.

## Five-round training

For each date supply a JSON array in `private/news/YYYY-MM-DD.json`. Each article needs a title, full body, HTTPS URL, original publication date and topic. Allowed topics are `sports`, `entertainment`, `current_affairs` and `other`. Example shape with fictional content:

```json
[{"title":"Rovers lift cup","body":"The Rovers won the cup on Sunday.","topic":"sports","published_date":"2026-11-01","url":"https://example.org/sport/rovers"}]
```

Supply enough distinct stories to support at least eight connected answers. Run five chronological dates together.

```sh
python -m engine.run 2026-11-01 2026-11-02 2026-11-03 2026-11-04 2026-11-05
```

The command requests one Hydrogen candidate bank and three Helium plays per date on a clean run. It reuses identical model requests from `private/cache/` and writes `outputs/train-1.json` through `train-5.json` plus `outputs/learning.json`. Keep outputs from separate experiments in separate folders before rerunning.

## Evaluate the training run

After five rounds, generate a local report and playable grids with `python -m engine.scorecard`. Open `outputs/scorecard.html`. The accompanying `outputs/improvement.md` shows scores, forecasts made before each update and changes in estimated solve probabilities.

For an optional same-day comparison, keep the cache and news bundles, run `python -m engine.compare`, then rerun `python -m engine.scorecard`. The comparison reranks each original candidate set with the initial probabilities. Identical inputs reuse the original attempt log. Changed grids cost three more player requests per date. A comparison across training days measures the online policy at each round, not a frozen final policy on unseen dates.

## Status

The practice edition, solver, scoring, Bayesian selector, dated article collection and single-day trial are available. Frozen evaluation on three unseen dates and the final report remain in progress.
