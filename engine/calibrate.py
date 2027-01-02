"""A clue accessibility model trained only on completed attempts."""
from collections import Counter, defaultdict
from pathlib import Path
from random import Random
import re

from .agents import LIMIT, distance, play, visible
from .edition import TRAIN, FINAL, editorial_ok
from .grid import render
from .reader import Reader, terms
from .run import read, save

ROOT = Path("outputs/anchored")
TOPICS = tuple(who[:-4] for who in LIMIT)


def fragment(text, answer):
    """Pick a short, distinctive source fragment and hide the entry."""
    parts = text.split()
    best = None
    for pos, part in enumerate(parts):
        if not re.search(r"\b"+answer+r"\b", part, re.I):
            continue
        for start in range(max(0, pos-8), min(pos, max(0,len(parts)-9))+1):
            excerpt = " ".join(parts[start:start+9]).strip(".,:;!?“”\" ")
            masked = re.sub(r"\b"+answer+r"\b", "___", excerpt, flags=re.I)
            if masked.count("___") != 1 or answer in re.sub("[^A-Z]", "", masked.upper()):
                continue
            score = (len(terms(masked)) - 3*len(re.findall(r"[.!?]\s",masked))
                     - abs(pos-start-4)*.18
                     - int(masked.split()[-1].lower() in {"the","a","an","in","to","of","for","as","and","at"})
                     + sum(len(t)==len(answer) for t in terms(masked)))
            if best is None or score > best[0]:
                best = score, masked
    return best[1] if best else ""


def enrich(items, news):
    stories = {a["url"]:a for a in news}
    result = {}
    for answer, item in items.items():
        story = stories[item["source"]["url"]]
        title = story["title"]
        if "sexual assault" in title.lower():
            continue
        headline = bool(re.search(r"\b"+answer+r"\b",title,re.I))
        cue = fragment(title if headline else story["body"], answer)
        if not cue:
            continue
        clue = item["clue"] + " · “" + cue + "”"
        result[answer] = dict(item, clue=clue, level="easy" if headline else "detail")
    return result


def update(state, puzzle, detail_ids):
    """Pool visibility evidence across readers. Never count unplayed clues."""
    updated = {k:list(v) for k,v in state.items()}
    words = {w["id"]: w for w in puzzle["words"]}
    for playlog in puzzle["plays"]:
        for a in playlog["attempts"]:
            entry = words[a["word"]]
            has_context = a["word"] not in detail_ids or entry["topic"]+"_fan" == playlog["persona"]
            counts = updated["context" if has_context else "headline_only"]
            counts[int(a["guess"] != entry["answer"])] += 1
    return updated


def budget(state):
    if sum(map(sum,state.values())) == 4:
        return 1
    p, q = (state[k][0]/sum(state[k]) for k in ("context","headline_only"))
    # Each detail changes the information available to two of the three readers.
    def risk(n):
        means = [(8-blind)*p+blind*q for blind in
                 [n - (n//3 + int(i < n%3)) for i in range(3)]]
        return sum((mu-5.5)**2 for mu in means)
    return min(range(8), key=risk)


def choose(bank, target, seed, trials=900):
    """Grow only crossword-compatible words. Enforce the requested mix during search."""
    rng = Random(seed)
    by_letter = defaultdict(list)
    bad = {}
    ambiguous = {}
    for w, item in bank.items():
        alternatives = terms(item["source"]["title"]) - terms(item["clue"]) - {w.lower()}
        ambiguous[w] = item["level"] == "easy" and any(len(t)==len(w) for t in alternatives)
        for i, ch in enumerate(w):
            by_letter[ch].append((w,i))
        bad[w] = {v for v, other in bank.items() if
                  item["source"]["url"] == other["source"]["url"] or
                  v in re.sub("[^A-Z]", "", item["clue"].upper()) or
                  w in re.sub("[^A-Z]", "", other["clue"].upper())}
    candidates = []
    for _ in range(trials):
        filled, used, excluded = {}, {}, set()
        topics, details = Counter(), Counter()
        for turn in range(8):
            left = target - sum(details.values())
            if turn == 0:
                word = rng.choice(list(bank))
                options = [(word,rng.randrange(9),rng.randrange(10-len(word)),0,1)]
            else:
                options = [(w,y-i*dr,x-i*dc,dr,dc)
                           for (y,x), ch in filled.items() for w,i in by_letter[ch]
                           if w not in excluded for dr,dc in [(0,1),(1,0)]]
            rng.shuffle(options)
            for w,r,c,dr,dc in options:
                n = len(w)
                if min(r,c)<0 or max(r+dr*(n-1),c+dc*(n-1))>=9:
                    continue
                if (r-dr,c-dc) in filled or (r+dr*n,c+dc*n) in filled:
                    continue
                topic = bank[w]["topic"]
                hard = int(bank[w]["level"]=="detail")
                if not 0 <= left-hard <= 7-turn:
                    continue
                if topics[topic] >= 4 or (hard and details[topic] >= (target+2)//3):
                    continue
                new = {}
                for j,ch in enumerate(w):
                    y,x = r+j*dr,c+j*dc
                    if (y,x) in filled:
                        if filled[y,x]!=ch or (y-dr,x-dc) in filled or (y+dr,x+dc) in filled:
                            break
                    elif (y+dc,x+dr) in filled or (y-dc,x-dr) in filled:
                        break
                    else:
                        new[y,x] = ch
                else:
                    used[w] = (r,c,dr)
                    excluded.update(bad[w])
                    filled.update(new)
                    topics[topic] += 1
                    details[topic] += hard
                    break
            else:
                break
        if len(used) == 8:
            g = render(filled,used,bank)
            if editorial_ok(g):
                counts = [details[t] for t in TOPICS]
                kinds = Counter(bank[w]["kind"] for w in used)
                cost = (max(counts)-min(counts),sum(ambiguous[w] for w in used),
                        sum(max(0,2-topics[t]) for t in TOPICS),
                        max(0,kinds["person"]-3), -len(kinds), -sum(map(len,used)))
                candidates.append((cost,g))
    if not candidates:
        raise ValueError("No grid for requested mix")
    return min(candidates,key=lambda x:x[0])[1]


def generate(day, requested):
    news = read(Path("private/news")/(day+".json"))
    bank = enrich(read(Path("private/banks")/(day+".json")), news)
    for n in sorted(range(9),key=lambda k:abs(k-requested)):
        try:
            grid = choose(bank, n, int(day.replace("-","")))
            return grid, news
        except ValueError:
            continue
    raise RuntimeError("No valid grid on "+day)


def run_day(day, name, state, reader, root=ROOT):
    target = budget(state)
    grid, news = generate(day,target)
    details = [w["id"] for w in grid["words"] if w["level"]=="detail"]
    puzzle = dict(puzzle_id=name, news_date=day, grid=grid["grid"],
                  words=[{k:v for k,v in w.items() if k not in ("kind","level")}
                         for w in grid["words"]])
    plays = []
    for who in LIMIT:
        proposals = reader(None,None,visible(puzzle, news, who))
        plays.append(play(puzzle,who,proposals))
    puzzle["plays"] = plays
    save(root/(name+".json"),puzzle)
    scores = {p["persona"]:p["words_solved"] for p in plays}
    print(name, day, target, len(details),scores,flush=True)
    return puzzle, dict(day=day, puzzle_id=name, requested=target, details=details,
                        scores=scores,hits=sum(distance(s)==0 for s in scores.values()),
                        gap=sum(distance(s) for s in scores.values())/3)


def train(reader, root=ROOT):
    state = initial()
    log = []
    for i, day in enumerate(TRAIN,1):
        puzzle,row = run_day(day,f"train-{i}",state,reader,root)
        row["before"] = state
        state = update(state,puzzle,row["details"])
        row["after"] = state
        row["next_details"] = budget(state)
        log.append(row)
        save(root/"learning.json",log)
    return state


def initial():
    return dict(context=[1,1], headline_only=[1,1])


def evaluate(reader, root=ROOT):
    log = read(root/"learning.json")
    if [row["day"] for row in log] != TRAIN or set(TRAIN) & set(FINAL):
        raise ValueError("Expected five disjoint training dates")
    frozen = log[-1]["after"]
    rows = [run_day(day,f"final-{i}",frozen,reader,root)[1]
            for i, day in enumerate(FINAL,1)]
    save(root/"evaluation.json",rows)


def control(reader, root=ROOT):
    rows = []
    for i,day in enumerate(TRAIN+FINAL,1):
        ref = f"train-{i}" if i<=5 else f"final-{i-5}"
        puzzle,row = run_day(day,f"control-{i}",initial(),reader,root)
        actual = read(root/(ref+".json"))
        match = puzzle["words"] == actual["words"]
        if match and puzzle["plays"] != actual["plays"]:
            raise RuntimeError("Player changed on identical inputs")
        rows.append(dict(row, same_grid=match, paired_with=ref))
    save(root/"baseline.json",rows)


def main():
    import argparse
    from .edition import prepare, Gemini
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("train","final","control","all"))
    stage = parser.parse_args().stage
    reader = Reader()
    def ensure(days):
        if not all((Path("private/banks")/(day+".json")).exists() and
                   (Path("private/news")/(day+".json")).exists() for day in days):
            prepare(days,Gemini())
    if stage in ("train","all"):
        ensure(TRAIN[:2])
        ensure(TRAIN[2:])
        train(reader)
    if stage in ("final","all"):
        ensure(FINAL[:2])
        ensure(FINAL[2:])
        evaluate(reader)
    if stage in ("control","all"):
        control(reader)


if __name__=="__main__":
    main()
