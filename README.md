# Crosspress

[Play the news crossword](https://radheyashetty.github.io/dubdub/) · [Python engine](engine) · [Tests](tests)

A news crossword experiment for three readers. The goal is for each reader to solve five or six of eight clues. The public website runs entirely in your browser. Its puzzles and replays come from recorded agent runs.

## Start here · submission version

Play the [three news editions](https://radheyashetty.github.io/dubdub/) and review the [files for submission](submission). The page includes recorded attempts with a crossing-letter replay, source links, a timer and a score table. To view it offline, open `docs/index.html` in a browser. No account is needed.

To run the agents from scratch use Python 3.11+ in a virtual environment. Set `GEMINI_API_KEY` in an ignored local `.env` file. Install dependencies and run the training loop from the project root.

```sh
python -m pip install -r requirements.txt
python -m pytest -q
python -m engine.calibrate train
```

That last command collects five news days, creates the candidate banks and plays all five rounds without manual edits. Run `python -m engine.calibrate final` to evaluate the frozen policy on three more dates. Alternatively, `python -m engine.calibrate all` runs both stages and a matched fixed-policy baseline in one command.

The collector uses The Indian Express daily archive and reads publicly accessible article bodies and original timestamps. It skips short, visibly truncated, inaccessible and mismatched articles. It needs six usable stories per specialty per day. Source availability and model outputs can change. Use only content you have permission to process. The raw text, model cache and keys stay outside Git. Identical calls reuse saved results. A clean run may yield different grids. Repeating the command after an interruption reconstructs the policy from cached responses.

### What the revised creator learns

Gemini Hydrogen proposes two clues per article. The engine checks answer evidence and adds a short source excerpt with the answer blanked out. All readers can read the headline. Only specialists see the full source for an article detail.

The initial policy requests one detail clue. After each round the creator updates two Beta(1,1) success estimates from attempts, one with the passage available and one without. Empty guesses count as misses. Unattempted clues have no effect. If b clues lack context for a reader, the expected score is (8 − b) × p + b × q, using the two estimated solve rates. The policy minimises summed squared deviations from 5.5 across readers. It approximates independent solves and does not simulate early stopping.

The grid search tries 900 starts per mix and enforces the count during placement. It balances details across specialties and avoids ambiguous same-length alternatives in headlines. If no valid layout appears it tries the nearest feasible count. The control repeats this search with a fixed one-detail request. Neither system uses a play to choose a grid for that day.

The submitted run uses a single fixed local player for all three personas. It ranks permitted headlines and 85-word article windows by inverse-frequency term overlap. A pinned [DistilBERT question-answering model](https://huggingface.co/distilbert/distilbert-base-cased-distilled-squad) scores single-word answers of the right length in the top five passages. Each request starts with a blank grid and a fresh search index. The model gets no answer key, target, training history, or source mapping. It cannot invent a candidate outside the permitted news. The referee filters guesses against crossings and stops at 3/4/6 consecutive misses. This reader sometimes selects a related word with the wrong meaning.

A clean run requests two Hydrogen calls for the training banks and two for the evaluation banks. DistilBERT downloads on first use and runs locally on CPU. The banks can be prepared ahead in separate stateless requests. The selection policy sees each training day in sequence and accesses the final banks only after it freezes. Keep the same private cache to reproduce the same results. Run `python -m engine.calibrate control` after evaluation to replay the same dates with the initial one-detail request throughout.

The first all-Gemini experiment below and a later interrupted Gemini-player trial are separate development runs. Free-tier delays led to a complete restart with the pinned local reader. Their scores never enter this run. Only the recorded files are required to review the submission.

The evaluation dates were outside the five training rounds. Earlier versions had used the same article banks, including a December 30 editorial correction. This is a repeat evaluation on a fixed split. The original detail-count experiment remains in engine/edition.py. The revised run uses the same frozen local reader, with no manual adjustments between rounds or retries selected by final scores.

### Export and validate

Pass the path to the assignment's original checker. It is not redistributed here.

```sh
python -m engine.calibrate control
python -m engine.publish /path/to/check_puzzle.py
python -m pip install reportlab
python -m engine.brief
```

The exporter verifies all eight playsheets, writes the three final puzzle files and improvement logs under `submission/`, and updates the website data. Training, private inputs and raw model replies should never be used as player inputs for the final evaluation.

---

## Earlier experiment

The following commands reproduce the initial Bayesian approach. All 15 plays scored eight. The creator estimated success more accurately but never reached the target, which motivated the detail-count approach above. This experiment used Helium for all readers. The change in models prevents attributing the entire difference between experiments to a change in clues.

## How it works

1. A creator extracts candidate answers and clues from a dated article bundle. Local checks reject missing evidence and clues containing the answer.
2. A backtracking solver searches for 320 connected 9×9 layouts. Each added word must cross an existing word without creating accidental runs. The creator first minimises a diversity penalty. It prefers eight sources, three or more styles, at least two clues per specialty, three or more common words, at most two personal names and at most one blank. Style and answer categories are model estimates.
3. Among layouts tied on diversity, the creator ranks by expected squared distance from the target. A dynamic program tracks solved count and consecutive misses, assuming independent guesses in easiest-first order.
4. Each player sees a blank grid, clues, headlines and only the full stories in their specialty. The referee filters guesses against solved crossings. Three, four and six consecutive misses end play for the sports, entertainment and current affairs readers respectively.
5. After all three plays, the creator updates four Beta(2, 2) success estimates grouped by article access and whether the headline names the answer. Unattempted clues contribute no evidence. These estimates affect the next layout selection.

The model ranks candidate guesses once per puzzle. The player cannot invent a new guess after seeing a crossing. This makes the request budget predictable but limits how well it represents human play.

## Try it locally

Open [docs/practice.html](docs/practice.html) in a browser for the fictional practice grid. To rebuild it and run the offline tests, use Python 3.11+ from the repository root.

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

For an optional same-day comparison, keep the cache and news bundles, run `python -m engine.compare`, then rerun `python -m engine.scorecard`. The comparison reranks each original candidate set with the initial probabilities. Identical inputs reuse the original attempt log. Changed grids cost three more player requests per date.
