"""Fixed local extractive QA reader. Only the filtered player view enters here."""
from collections import Counter
import math
import re
from threading import Lock

MODEL = "distilbert/distilbert-base-cased-distilled-squad"
REVISION = "564e9b582944a57a3e586bbb98fd6f0a4118db7f"
TOKEN = re.compile(r"\b[A-Za-z]+\b")
STOP = set("the at by as were what is in his who an and that to this from of it for with on or she her was had said his are not can has their also into its how after why under they now have but new all been than about between which where when while over before among through one two he them during against more".split())


def terms(text):
    return set(TOKEN.findall(text.lower())) - STOP


def passages(news):
    for article in news:
        yield article["title"], True
        if "body" in article:
            tokens = article["body"].split()
            for i in range(0, len(tokens), 60):
                yield " ".join(tokens[i:i+85]), False


class Reader:
    def __init__(self):
        import torch
        from transformers import AutoModelForQuestionAnswering, AutoTokenizer
        torch.set_num_threads(3)
        self.torch = torch
        self.lock = Lock()
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
        self.model = AutoModelForQuestionAnswering.from_pretrained(MODEL, revision=REVISION).eval()

    def __call__(self, model, prompt, view):
        # One model shared read-only. All retrieval state is local to this play.
        with self.lock, self.torch.inference_mode():
            return self.propose(view)

    def propose(self, view):
        chunks = [(s, is_title, terms(s)) for s, is_title in passages(view["news"])]
        freq = Counter(t for _, _, tokens in chunks for t in tokens)
        idf = {t: math.log((len(chunks)+1)/n) for t, n in freq.items()}
        output = {}
        for clue in view["clues"]:
            text, length = clue["clue"], clue["length"]
            query = terms(text)
            def relevance(row):
                _, title, tokens = row
                score = sum(idf[t] for t in tokens & query)
                return score * (1.32 if title else 1)
            rows = sorted(chunks, key=relevance, reverse=True)[:5]
            candidates = {}
            if relevance(rows[0]) > 0:
                question = "What is the answer to this clue: "+text+"?"
                batch = self.tokenizer([question]*len(rows), [r[0] for r in rows],
                                       return_offsets_mapping=True, padding=True,
                                       truncation="only_second", max_length=320, return_tensors="pt")
                offsets = batch.pop("offset_mapping").tolist()
                result = self.model(**batch)
                for i, (context, title, _) in enumerate(rows):
                    if relevance(rows[i]) == 0:
                        continue
                    indices = [j for j, seq in enumerate(batch.sequence_ids(i)) if seq == 1]
                    start = {offsets[i][j][0]: j for j in indices}
                    end = {offsets[i][j][1]: j for j in indices}
                    for match in TOKEN.finditer(context):
                        word = match.group().lower()
                        if (len(word) != length or word in STOP or word in query
                                or match.start() not in start or match.end() not in end):
                            continue
                        logit = float(result.start_logits[i,start[match.start()]]
                                      + result.end_logits[i,end[match.end()]])
                        score = logit + .85*relevance(rows[i]) + (4 if title else 0)
                        candidates[word] = max(score, candidates.get(word, -100))
            top = sorted(candidates, key=candidates.get, reverse=True)[:3]
            output[clue["id"]] = [dict(guess=w.upper(),confidence=1/(1+math.exp(-candidates[w]/6)))
                                  for w in top]
        return output
