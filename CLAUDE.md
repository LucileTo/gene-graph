# Conventions de code

## Langue
- Code (noms de variables, fonctions, classes) et commentaires : toujours en anglais.
- Seuls les textes affichés à l'utilisateur (`print`, messages de l'UI) suivent la langue de l'application : en français si l'appli est en français, en anglais sinon.

## Commentaires
- Uniquement des commentaires `#`. Jamais de docstrings.
- Chaque script commence par un commentaire `#` d'une phrase qui décrit ce qu'il fait.
- Commenter une fonction ou une variable seulement si c'est nécessaire, avec un `#` juste au-dessus.
- Le code doit parler de lui-même : pas de commentaire qui répète ce que le code dit déjà.
- Les commentaires sont courts, simples et clairs (de petites phrases).

## Nommage
- Des noms de fonctions, de classes et de variables les plus explicites possible.
- Un bon nom vaut mieux qu'un commentaire.

## Code style
- Always choose the simplest solution. Write short, readable functions.
- Don't add debugging code (extra prints, logs, checks) unless asked.
- Only do what was explicitly asked: no extra features, options or edge cases.
- Exception: if something was not in the request but the requested code needs it to work, add it anyway (e.g. a `try` that prevents a likely crash, a check for a missing value). Mention it briefly in the answer.
- Keep the code as short as possible, but make sure what was asked actually works.

## Exemple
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
    print(f"{len(documents)} documents chargés")
```