# Ollama Request Manager

A desktop application for managing, executing, and saving [Ollama](https://ollama.com) LLM requests. 
Built with PyQt6, SQLAlchemy, and Pydantic.

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![PyQt6](https://img.shields.io/badge/PyQt6-6.x-green)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

---

## Features

- **Request management** — save, load, search, and reuse LLM requests with full parameter sets
- **Full-text search** — SQLite FTS5 search across title, model, system prompt and user prompt
- **Streaming output** — live token-by-token streaming of thinking and response
- **Structured JSON output** — select a Pydantic schema and the model will respond in that format
- **Tool calling** — configure Ollama tool calls with per-argument UI controls
- **Image input** — attach an image for multimodal models
- **Autodiscovery** — schemas and tools are loaded from plain `.py` files dropped into directories, no code changes needed

---

## Requirements

- Python 3.10+
- [Ollama](https://ollama.com) running locally (`ollama serve`)

---

## Installation

```bash
git clone https://github.com/yourname/ollama-request-manager
cd ollama-request-manager
pip install pyqt6 sqlalchemy pydantic ollama psutil
python main.py
```

Using `uv`:

```bash
uv run main.py
```

---

## Project Structure

```
ollama-request-manager/
├── main.py          # PyQt6 application — UI, dialogs, worker thread
├── lib/         # custom classes
│   ├── database.py      # SQLAlchemy ORM, SQLite + FTS5
│   ├── schemas.py       # Schema autodiscovery engine
│   ├── tools.py         # Tool autodiscovery engine
├── schemas/         # One Pydantic model per file (or multiple with __all__)
│   ├── summary.py
│   ├── classification.py
│   ├── code_analysis.py
│   ├── data_extraction.py
│   ├── entity_extraction.py
│   ├── qa.py
│   ├── sentiment.py
│   └── translation.py
└── tools/           # One or more tool functions per file
    ├── datetime_tools.py
    ├── file_tools.py
    ├── math_tools.py
    ├── text_tools.py
    └── web_tools.py
```

---

## UI Overview

### Left panel
- **Search** — full-text search filters the saved requests list in real time by title/system/user prompt
- **Saved requests** — double-click any entry to load it into the form
### Right panel

| Section | Description |
|---|---|
| Title | Name used when saving to the database |
| Prompts | System prompt (optional) and user prompt |
| Model | Dropdown from `ollama.list()`, with ⟳ refresh |
| Options | Think / Stream / f16_kv / Keep Alive checkboxes |
| Inference params | num_ctx, num_predict, top_k, top_p, temperature |
| Sampling params | num_thread, num_keep, repeat_last_n, repeat/presence/frequency penalty |
| Image | Optional image file for multimodal models |
| Output | Format selector (text / json), schema picker with JSON preview |
| Tools | Add tool calls with per-argument inputs, ⟳ refresh from disk |
| Response | Thinking textarea + response textarea, both stream live |
| Buttons | **Execute Query** (with stop), **Save Query** |

---

## Database

Requests are stored in `requests.db` (SQLite) in the working directory. The schema covers all form fields. A FTS5 virtual table mirrors the `title`, `model`, `system_prompt`, and `user_prompt` columns and is kept in sync via triggers.

---

## Extending Schemas

Drop a `.py` file into `./schemas/`. Any class subclassing `pydantic.BaseModel` is registered automatically. Hit the ⟳ button in the UI to pick up changes without restarting.

**Single schema per file** — no extra configuration needed:

```python
# schemas/my_schema.py
from pydantic import BaseModel, Field

class MyOutput(BaseModel):
    result: str = Field(description="The result")
    confidence: float = Field(ge=0.0, le=1.0)
```

**Multiple classes in one file** — declare `__all__` to control which classes appear in the UI (helper/nested classes are excluded):

```python
# schemas/pets.py
from pydantic import BaseModel, Field
from typing import List

__all__ = ["PetList"]   # only PetList appears in the dropdown

class Pet(BaseModel):
    name: str
    animal: str
    age: int
    color: str | None
    favorite_toy: str | None

class PetList(BaseModel):
    pets: List[Pet]
```

Alternatively, prefix helper classes with an underscore (`class _Pet`) and omit `__all__` entirely.

---

## Extending Tools

Drop a `.py` file into `./tools/`. Every top-level function that does not start with an underscore is registered automatically. Hit the ⟳ button next to "Add Tool" to reload from disk.

**Basic tool file:**

```python
# tools/my_tools.py
import requests

def fetch_url(url: str, timeout: int = 10) -> str:
    """
    Fetch the content of a URL.

    Args:
        url: The URL to fetch.
        timeout: Request timeout in seconds. Default 10.

    Returns:
        Response body as string.
    """
    resp = requests.get(url, timeout=timeout)
    return resp.text
```

**Selective export with `__all__`:**

```python
# tools/my_tools.py
__all__ = ["public_tool"]   # helper() is excluded from the UI

def _build_headers(token: str) -> dict:   # underscore prefix — also excluded
    return {"Authorization": f"Bearer {token}"}

def helper(x: str) -> str:               # excluded by __all__
    ...

def public_tool(endpoint: str, token: str) -> str:
    """Call an API endpoint."""
    headers = _build_headers(token)
    ...
```

> **Duplicate names across files raise an error.** If two `.py` files in `./tools/` or `./schemas/` define a function with the same name, the application will show an error dialog on startup and exit. Rename one of the functions to resolve it.

---

## Parameters Reference

| Parameter | Default | Description |
|---|---|---|
| `num_ctx` | 4096 | Context window size in tokens |
| `num_predict` | 200 | Max tokens to generate |
| `top_k` | 40 | Top-k sampling |
| `top_p` | 0.9 | Nucleus sampling threshold |
| `temperature` | 0.6 | Sampling temperature |
| `num_thread` | physical CPU cores | Threads used for inference |
| `num_keep` | auto from system prompt | Tokens to keep from system prompt |
| `repeat_last_n` | 64 | Lookback window for repeat penalty |
| `repeat_penalty` | 1.1 | Penalty for repeated tokens |
| `presence_penalty` | 0.1 | Penalty for token presence |
| `frequency_penalty` | 0.1 | Penalty for token frequency |

---

## Customizing the Appearance

All colors are defined in the `APP_STYLE` string at the top of `main.py`.

| What | Lines | Current value |
|---|---|---|
| App background | 30, 33 | `#1a1a2e` |
| Input fields | 49, 85, 97, 116, 123, 141 | `#0f3460` |
| Left sidebar | 44, 61 | `#16213e` |
| Accent / selection | 54, 90, 153, 191 | `#e94560` |
| Global font size | 36 | `13px` |

Textarea heights (in `MainWindow._build_ui`):

| Textarea | Line | Current |
|---|---|---|
| System prompt | 652 | `setMaximumHeight(100)` |
| User prompt | 658 | `setMaximumHeight(100)` |
| Thinking | 811 | `setMaximumHeight(120)` |
| Response | 817 | `setMinimumHeight(150)` |

---

## License

MIT
