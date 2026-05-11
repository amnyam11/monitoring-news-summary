import os
import json
import time
import requests
from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

FREENEWS_API_KEY = os.getenv("FREENEWS_API_KEY")

NEWS_URL    = "https://api.freenewsapi.io/v1/news"
DETAILS_URL = "https://api.freenewsapi.io/v1/details"
HEADERS     = {"x-api-key": FREENEWS_API_KEY}

OUTPUT_DIR  = Path(__file__).parent.parent / "data"
OUTPUT_FILE = OUTPUT_DIR / "sample_input.json"

TOPIC = "technology"
MAX_ARTICLES = 3


def fetch_article_list(topic: str, count: int) -> list[dict]:
    """ Получение списка статей. Данные статьи представленны в сокращенном виде без нужного тега body с полной новостью,
        но при этом содержат уникальный идентификатор uuid, который позволяет получить полную версию статьи """
    params = {
        "topic": topic,
        "language": "en",
        "page_size": count,
    }
    print(f"GET {NEWS_URL}?topic={topic}&page_size={count}")
    resp = requests.get(NEWS_URL, headers=HEADERS, params=params, timeout=60)
    resp.raise_for_status() # сразу выбросит исключение, если статус ошибки
    articles = resp.json().get("data", [])
    print(f"Status: {resp.status_code}  Articles received: {len(articles)}")
    return articles


def fetch_article_body(uuid: str) -> str:
    """ Получение полного текста статьи по ее уникальному идентификатору (uuid)."""
    print(f"GET {DETAILS_URL}?uuid={uuid}")
    resp = requests.get(DETAILS_URL, headers=HEADERS, params={"uuid": uuid}, timeout=60)
    resp.raise_for_status()
    detail = resp.json().get("data") or resp.json()
    body = (detail.get("body") or "").strip()
    print(f"Status: {resp.status_code}  Body length: {len(body)} chars")
    return body


def normalize_article(stub: dict, body: str, topic: str) -> dict:
    """Объединение сокращенного списка статей с их полной версией и сохранение в едином формате."""
    return {
        "id": stub.get("uuid", ""),
        "category": topic,
        "orig_title": (stub.get("title") or "").strip(),
        "orig_body": body or (stub.get("title") or "").strip(),
        "source": stub.get("publisher") or stub.get("source") or "unknown",
        "published_at": stub.get("published_at") or datetime.now(timezone.utc).isoformat(),
        "url": stub.get("url") or stub.get("link") or "",
    }


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    stubs = fetch_article_list(TOPIC, MAX_ARTICLES)
    if not stubs:
        raise RuntimeError("No articles returned from /v1/news")

    articles = []
    for stub in stubs[:MAX_ARTICLES]:
        body = fetch_article_body(stub["uuid"])
        article = normalize_article(stub, body, TOPIC)
        articles.append(article)

    output = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "total": len(articles),
        "articles": articles,
    }

    OUTPUT_FILE.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(articles)} article(s) -> {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
