# News Summarizer

Инструмент для автоматического сбора новостей и их суммаризации с помощью ИИ.

Пайплайн состоит из двух последовательных шагов:
1. **`fetch_news.py`** — получает статьи из [FreeNewsAPI.io](https://freenewsapi.io) и сохраняет их в `data/sample_input.json`
2. **`summarize_news.py`** — читает сохранённые статьи, отправляет каждую в **Gemini 2.5 Flash Lite** и сохраняет результат с краткими резюме и ключевыми словами в `data/output.json`

---

## Как это работает

### Шаг 1 — Сбор новостей (`fetch_news.py`)

Скрипт делает **два последовательных запроса** к API для каждой статьи:

1. `GET /v1/news?topic=<топик>` — получает список статей. Ответ содержит только краткую информацию: `uuid`, `title`, `publisher`, `published_at`. Полного текста статьи здесь нет.
2. `GET /v1/details?uuid=<uuid>` — по уникальному идентификатору получает **полный текст статьи** (тег `body`). Именно этот текст потом передаётся в модель.

Такой двухшаговый подход необходим потому, что API не возвращает полный текст в списке новостей — только заголовки. Для качественной суммаризации нужен именно `body`.

### Шаг 2 — Суммаризация (`summarize_news.py`)

Скрипт читает `data/sample_input.json`, для каждой статьи:
- Формирует промпт с заголовком и полным текстом
- Отправляет запрос в **Google Gemini 2.5 Flash Lite**
- Получает `summary` (краткое резюме на русском) и `keywords` (ключевые слова)
- Сохраняет обогащённые статьи в `data/output.json`

---

## Структура проекта

```
telegram-news-monitoring/
├── README.md
├── requirements.txt         # Зависимости Python
├── .env.example             # Шаблон переменных окружения
├── src/
│   ├── fetch_news.py        # Шаг 1 — сбор статей из FreeNewsAPI.io
│   └── summarize_news.py    # Шаг 2 — суммаризация через Gemini
└── data/
    ├── sample_input.json    # Результат fetch_news.py (входные данные)
    └── output.json          # Результат summarize_news.py (финальный вывод)
```

---

## Установка

### 1. Клонировать репозиторий

```bash
git clone <repo-url>
cd monitoring-news-summary
```

### 2. Создать виртуальное окружение и активировать его

**Windows:**
```powershell
python -m venv .venv
.venv\Scripts\activate
```

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Установить зависимости

**Windows:**
```powershell
pip install -r requirements.txt
```

**Linux / macOS:**
```bash
pip3 install -r requirements.txt
```

### 4. Создать файл `.env` с API-ключами

Скопируй шаблон и заполни своими ключами:

**Windows:**
```powershell
copy .env.example .env
```

**Linux / macOS:**
```bash
cp .env.example .env
```

Открой `.env` и вставь свои ключи:

```env
GEMINI_API_KEY=твой_ключ_от_google_ai_studio
FREENEWS_API_KEY=твой_ключ_от_freenewsapi
```

Где получить ключи:
- **GEMINI_API_KEY** → [Google AI Studio](https://aistudio.google.com/app/apikey) — бесплатно
- **FREENEWS_API_KEY** → [freenewsapi.io](https://freenewsapi.io) — регистрация на сайте

> ⚠️ Файл `.env` добавлен в `.gitignore` — он никогда не попадёт в репозиторий. Не передавай ключи никому.

---

## Запуск

Скрипты запускаются **последовательно** из корня проекта.

### Шаг 1 — Собрать статьи

```bash
python src/fetch_news.py
```

Пример вывода:
```
GET https://api.freenewsapi.io/v1/news?topic=technology&page_size=3
Status: 200  Articles received: 10
GET https://api.freenewsapi.io/v1/details?uuid=...
Status: 200  Body length: 2481 chars
...
Saved 3 article(s) -> data/sample_input.json
```

### Шаг 2 — Суммаризировать

```bash
python src/summarize_news.py
```

Пример вывода:
```
Summarizing 3 articles with gemini-2.5-flash-lite ...

Summarizing: 100%|██████████| 3/3 [00:29<00:00]

Saved 3 summarized articles -> data/output.json
```

---

## Настройка

Основные параметры находятся в начале каждого файла и легко меняются.

### `fetch_news.py`

| Переменная      | Значение по умолчанию | Описание                                                   |
|-----------------|-----------------------|------------------------------------------------------------|
| `TOPIC`         | `"technology"`        | Топик новостей. Доступны: `technology`, `science`, `business`, `world` и др. |
| `MAX_ARTICLES`  | `3`                   | Количество статей для сбора. Меняй это число — всё остальное подстроится автоматически. |

### `summarize_news.py`

| Переменная      | Значение по умолчанию | Описание                                      |
|-----------------|-----------------------|-----------------------------------------------|
| `MODEL_NAME`    | `"gemini-2.5-flash-lite"` | Модель Gemini для суммаризации           |
| `REQUEST_DELAY` | `1.5`                 | Пауза в секундах между запросами к Gemini     |
| `MAX_RETRIES`   | `3`                   | Количество повторных попыток при ошибке       |

---

## Формат выходных данных

Файл `data/output.json` содержит массив обогащённых статей:

```json
{
  "model": "gemini-2.5-flash-lite",
  "total": 3,
  "articles": [
    {
      "id": "7fb52fa6-e66d-4721-8b12-acdd66123ef3",
      "orig_title": "Google research warns Limerick firms may fall behind on AI adoption",
      "orig_body": "SMALL to medium sized company owners across Limerick are struggling...",
      "summary": "Исследование Google выявило, что малый и средний бизнес в Лимерике...",
      "keywords": ["искусственный интеллект", "малый бизнес", "Google", "ирландия", "адаптация ИИ"],
      "source": "Ireland Live",
      "published_at": "2026-05-11T06:37:01.000Z",
      "url": "",
      "category": "technology"
    }
  ]
}
```

| Поле           | Описание                                              |
|----------------|-------------------------------------------------------|
| `id`           | UUID статьи из FreeNewsAPI                            |
| `orig_title`   | Оригинальный заголовок                                |
| `orig_body`    | Полный текст статьи (из `/v1/details`)                |
| `summary`      | Краткое резюме на русском (2–3 предложения), Gemini   |
| `keywords`     | 5–7 ключевых слов на русском, Gemini                  |
| `source`       | Источник (издание)                                    |
| `published_at` | Дата публикации в формате ISO 8601                    |
| `url`          | Ссылка на оригинальную статью (если есть)             |
| `category`     | Топик новости                                         |
