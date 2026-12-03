# Code conventions

## Language
- Everything in the repository is in English: code (variable, function and class names), comments, and user-facing text (`print`, UI messages).

## Comments
- Only `#` comments. Never docstrings.
- Each script starts with a one-sentence `#` comment that describes what it does.
- Comment a function or a variable only when needed, with a `#` just above it.
- The code must speak for itself: no comment that repeats what the code already says.
- Comments are short, simple and clear (short sentences).

## Naming
- Function, class and variable names as explicit as possible.
- A good name is better than a comment.

## Code style
- Always choose the simplest solution. Write short, readable functions.
- Don't add debugging code (extra prints, logs, checks) unless asked.
- Only do what was explicitly asked: no extra features, options or edge cases.
- Exception: if something was not in the request but the requested code needs it to work, add it anyway (e.g. a `try` that prevents a likely crash, a check for a missing value). Mention it briefly in the answer.
- Keep the code as short as possible, but make sure what was asked actually works.

## Example
```python
# Builds the FAISS index from the preprocessed dataset.

import json
from pathlib import Path

# Max characters per chunk, tuned for the embedding model
CHUNK_SIZE = 512


def load_documents(dataset_dir: Path) -> list[dict]:
    return [json.loads(path.read_text()) for path in dataset_dir.glob("*.json")]


def split_into_chunks(text: str, chunk_size: int = CHUNK_SIZE) -> list[str]:
    # Overlap avoids cutting a sentence between two chunks
    overlap = chunk_size // 10
    return [text[i:i + chunk_size] for i in range(0, len(text), chunk_size - overlap)]


if __name__ == "__main__":
    documents = load_documents(Path("dataset"))
    print(f"{len(documents)} documents loaded")
```
