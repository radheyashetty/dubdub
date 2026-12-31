"""Collect dated, publicly accessible Indian Express articles into a private bundle."""
import argparse
from collections import Counter
from datetime import date, datetime
from html import unescape
import json
from pathlib import Path
import re
import time
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup
import requests

from .run import read, save

BASE = "https://indianexpress.com"
SECTIONS = {"sports": "sports", "entertainment": "entertainment",
            "business": "current_affairs", "technology": "current_affairs",
            "political-pulse": "current_affairs", "politics": "current_affairs"}
TOPICS = tuple(dict.fromkeys(SECTIONS.values()))
AGENT = "Crosspress/1.0 (+https://github.com/radheyashetty/dubdub)"


def links(html):
    for a in BeautifulSoup(html, "html.parser").select("a[href]"):
        url = a["href"].split("?")[0]
        match = re.fullmatch(re.escape(BASE) + r"/article/([a-z-]+)/[a-z0-9/-]+-\d+/", url)
        if match and match[1] in SECTIONS:
            yield url, SECTIONS[match[1]]


def extract(html, day, url, topic):
    soup = BeautifulSoup(html, "html.parser")
    meta = soup.find("meta", property="article:published_time")
    for tag in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(tag.string or "")
            if not isinstance(data, dict) or data.get("@type") != "NewsArticle":
                continue
            if data.get("isAccessibleForFree") is not True or data["url"] != url:
                continue
            stamp = datetime.fromisoformat(data["datePublished"])
            if stamp.date().isoformat() != day or not stamp.tzinfo:
                continue
            if meta and datetime.fromisoformat(meta["content"]) != stamp:
                continue
            if not all(isinstance(data.get(k), str) for k in ("headline", "articleBody")):
                continue
            title = unescape(data["headline"]).strip()
            body = " ".join(unescape(data["articleBody"]).split())
            if not title or len(body.split()) < 140 or body.endswith(("...", "…")):
                continue
            return dict(title=title, body=body, url=url, topic=topic,
                        published_date=day, published_at=stamp.isoformat())
        except (KeyError, ValueError, TypeError):
            continue


def collect(day, count=6, root=Path("private/news"), fetch=None):
    if date.fromisoformat(day).isoformat() != day or not 1 <= count <= 12:
        raise ValueError("Expected YYYY-MM-DD and 1–12 stories per topic")
    path = root / (day + ".json")
    partial = root / (day + ".partial.json")
    articles = read(path) if path.exists() else []
    if partial.exists():
        saved = read(partial)
        if len(saved) > len(articles):
            articles = saved
    totals = Counter(a["topic"] for a in articles)
    seen = {a["url"] for a in articles}
    titles = {a["title"].casefold() for a in articles}
    if all(totals[t] >= count for t in TOPICS):
        save(path, articles)
        partial.unlink(missing_ok=True)
        return articles

    if fetch is None:
        session = requests.Session()
        session.headers["User-Agent"] = AGENT
        rules = RobotFileParser()
        robots = session.get(BASE + "/robots.txt", timeout=15)
        robots.raise_for_status()
        rules.parse(robots.text.splitlines())

        def fetch(url):
            if not url.startswith(BASE+"/") or not rules.can_fetch(AGENT, url):
                return ""
            time.sleep(1)
            response = session.get(url, timeout=20, allow_redirects=False)
            if response.status_code in (403, 429):
                raise RuntimeError(f"Publisher requested stop ({response.status_code})")
            return response.content.decode("utf8", "replace") if response.status_code == 200 else ""

    archive = BASE + "/archive/" + day.replace("-", "/") + "/"
    for page in range(1, 15):
        html = fetch(archive if page == 1 else archive + f"page/{page}/")
        if not html:
            break
        for url, topic in links(html):
            if url in seen or totals[topic] >= count:
                continue
            seen.add(url)
            try:
                article = extract(fetch(url), day, url, topic)
            except (requests.Timeout, requests.ConnectionError):
                continue
            if not article or article["title"].casefold() in titles:
                continue
            titles.add(article["title"].casefold())
            totals[topic] += 1
            articles.append(article)
            save(partial, articles)
            print(topic, totals[topic], len(article["body"].split()), "words", flush=True)
            if all(totals[t] >= count for t in TOPICS):
                save(path, articles)
                partial.unlink()
                return articles
    raise ValueError(f"Incomplete collection for {day}: {totals}. Rerun to resume.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("day")
    parser.add_argument("--count", type=int, default=6)
    args = parser.parse_args()
    print(len(collect(args.day, args.count)), "articles available")
