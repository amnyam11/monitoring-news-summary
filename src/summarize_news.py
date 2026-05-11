import os
import json
import time
from pathlib import Path
from dotenv import load_dotenv
from tqdm import tqdm
import google.generativeai as genai

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

MODEL_NAME    = "gemini-2.5-flash-lite" 
INPUT_FILE    = Path(__file__).parent.parent / "data" / "sample_input.json"
OUTPUT_FILE   = Path(__file__).parent.parent / "data" / "output.json"
REQUEST_DELAY = 1.5
MAX_RETRIES   = 3

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel(MODEL_NAME)

SYSTEM_PROMPT = """Ты — профессиональный аналитик новостей. На основе приведенной ниже статьи верни JSON-объект, содержащий ровно два ключа:
- "summary": краткое резюме из 2-3 предложений на русском языке.

- "keywords": список из 5-7 релевантных ключевых слов (строчные буквы, русский язык).

Ответь ТОЛЬКО корректным JSON — без разметки Markdown и лишнего текста.

Article title: {title}
Article body: {body}
"""


def build_prompt(title: str, body: str) -> str:
    """Строим промпт, уменьшая тело запроса, для меньшего потребления токенов."""
    truncated_body = body[:3000] if len(body) > 3000 else body
    return SYSTEM_PROMPT.format(title=title, body=truncated_body)


def call_gemini(title: str, body: str) -> dict:
    """Вызываем Gemini API, отправляя ему промпт и получая ответ в формате JSON."""
    prompt = build_prompt(title, body)

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.3,
                    max_output_tokens=512,
                ),
            )
            raw_text = response.text.strip()

            # дополнительная проверка, в случае если модель игнорирует инструкции
            if raw_text.startswith("```"):
                raw_text = raw_text.split("```")[1]
                if raw_text.startswith("json"):
                    raw_text = raw_text[4:]
                raw_text = raw_text.strip()

            parsed = json.loads(raw_text)
            return {
                "summary": parsed.get("summary", ""),
                "keywords": parsed.get("keywords", []),
            }

        except json.JSONDecodeError as exc:
            print(f"\n JSON parse error on attempt {attempt}: {exc}")
            if attempt == MAX_RETRIES:
                return {"summary": "Could not parse model response.", "keywords": []}
            time.sleep(REQUEST_DELAY)

        except Exception as exc:
            print(f"\n API error on attempt {attempt}: {exc}")
            if attempt == MAX_RETRIES:
                return {"summary": "API error - summary unavailable.", "keywords": []}
            time.sleep(REQUEST_DELAY * attempt) # выствляем паузы, чтобы избежать блокировки со стороны апи ( на всякий случай )

def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}\n"
            "Run `python src/fetch_news.py` first."
        )

    raw = json.loads(INPUT_FILE.read_text(encoding="utf-8"))
    articles: list[dict] = raw.get("articles", [])

    if not articles:
        print("No articles found in sample_input.json. Nothing to summarize.")
        return

    print(f"Summarizing {len(articles)} articles with {MODEL_NAME} ...\n")

    results: list[dict] = []

    for article in tqdm(articles, desc="Summarizing", unit="art"):
        title = article.get("orig_title", "")
        body  = article.get("orig_body", "")

        if not body and not title:
            continue

        enrichment = call_gemini(title, body or title)

        result = {
            "id": article.get("id", ""),
            "orig_title": title,
            "orig_body": body,
            "summary": enrichment["summary"],
            "keywords": enrichment["keywords"],
            "source": article.get("source", ""),
            "published_at": article.get("published_at", ""),
            "url": article.get("url", ""),
            "category": article.get("category", ""),
        }
        results.append(result)

        time.sleep(REQUEST_DELAY)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    output_payload = {
        "model": MODEL_NAME,
        "total": len(results),
        "articles": results,
    }
    OUTPUT_FILE.write_text(
        json.dumps(output_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"\nSaved {len(results)} summarized articles -> {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
