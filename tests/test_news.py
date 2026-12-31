import json
import pytest
from engine.news import BASE, collect, extract, links
from engine.run import read, save
from engine.demo import build
from engine.trial import export

DAY = "2026-12-21"
URL = BASE + "/article/sports/story-101/"


def page(url=URL, **changes):
    article = {"@type":"NewsArticle", "isAccessibleForFree":True,
               "datePublished":DAY+"T00:01:00+05:30", "url":url, "headline":url,
               "articleBody":"Full text of story. " * 50}
    return '<script type="application/ld+json">' + json.dumps(article | changes) + '</script>'


@pytest.mark.parametrize("changes", [
    {"isAccessibleForFree":False}, {"articleBody":"Short preview"},
    {"datePublished":"2026-12-20T22:00:00+05:30"}, {"headline":""},
    {"articleBody":"words " * 170 + "..."}])
def test_invalid(changes):
    assert extract(page(**changes), DAY, URL, "sports") is None


def test_collection(tmp_path):
    urls = [URL.replace("sports", topic) for topic in ("sports","business","entertainment")]
    archive = "".join(f'<a href="{url}">story</a>' for url in urls+[URL, "https://example.com/"])
    assert len(list(links(archive))) == 4
    def fetch(url):
        return archive if "/archive/" in url else page(url)
    bundle = collect(DAY, 1, tmp_path, fetch)
    assert len(bundle) == 3
    assert bundle == read(tmp_path / (DAY+".json"))
    assert collect(DAY, 1, tmp_path, lambda _: pytest.fail("cache missed")) == bundle


def test_partial_resume(tmp_path):
    def fetch(url):
        return f'<a href="{URL}">sport</a>' if "/archive/" in url else page()
    with pytest.raises(ValueError):
        collect(DAY, 1, tmp_path, fetch)
    assert not (tmp_path / (DAY+".json")).exists()
    assert len(read(tmp_path / (DAY+".partial.json"))) == 1


def test_trial_export(tmp_path):
    p = build()
    p["news_date"] = DAY
    p["plays"] = [{"private": "HIDDEN_ATTEMPT"}]
    for w in p["words"]:
        w["source"] = {"title": "Story <example>", "url": URL}
    p["words"][0]["clue"] = "A </script> string"
    save(tmp_path / "practice.json", p)
    export(tmp_path)
    page_text = (tmp_path / "play.html").read_text(encoding="utf8")
    assert "HIDDEN_ATTEMPT" not in page_text and "A </script>" not in page_text
    assert page_text.count("Story &lt;example&gt;") == 8
    assert "puzzle.js" not in page_text and DAY in page_text
