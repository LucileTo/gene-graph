# Annotates the PubMed abstracts with PubTator3 (diseases and molecules) into data/keywords.json.

import argparse
import json
import logging
import re
import time
from pathlib import Path

import requests
from tqdm import tqdm

ROOT = Path(__file__).resolve().parent.parent
ABSTRACT_FILE = ROOT / "data" / "abstract.json"
KEYWORDS_FILE = ROOT / "data" / "keywords.json"

API_URL = "https://www.ncbi.nlm.nih.gov/research/pubtator3-api/publications/export/biocjson"
BATCH_SIZE = 100
# PubTator3 type -> label in our graph (Gene, Species, CellLine... are ignored).
# Mechanisms are not tagged by PubTator: the LLM maps them to the closed list (graph_model.py).
ENTITY_TYPES = {"Disease": "Disease", "Chemical": "Molecule"}

logger = logging.getLogger("keyword_builder")


# MESH:D010300, or TEXT:<name> when PubTator3 gives no id
def make_id(raw_id: str, text: str) -> str:
    if raw_id in ("", "-", "None"):
        return "TEXT:" + re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return raw_id


def parse_document(doc: dict) -> dict:
    texts = {"title": "", "abstract": ""}
    entities: dict[str, dict] = {}

    for passage in doc["passages"]:
        if passage["infons"].get("type") in texts:
            texts[passage["infons"]["type"]] = passage["text"]

        for annotation in passage["annotations"]:
            infons = annotation["infons"]
            if infons.get("type") not in ENTITY_TYPES:
                continue
            # Some diseases are named with a bare OMIM number (e.g. "616155"): the mention text is used instead
            name = str(infons.get("name") or "")
            # A mention can be normalized to several ids ("MESH:D1;MESH:D2")
            for raw_id in str(infons.get("identifier") or "-").split(";"):
                entity_id = make_id(raw_id.strip(), annotation["text"])
                entity = entities.setdefault(entity_id, {
                    "id": entity_id,
                    "type": ENTITY_TYPES[infons["type"]],
                    "name": name if name and not name.isdigit() else annotation["text"],
                    "normalized": not entity_id.startswith("TEXT:"),
                    "mentions": [],
                })
                entity["mentions"].append({"text": annotation["text"]})

    merge_unnormalized(entities)
    return {"pmid": str(doc["id"]), **texts, "entities": list(entities.values())}


# E.g. TEXT:the_antioxidant_edaravone -> edaravone (MESH:C...) found in the same abstract
def merge_unnormalized(entities: dict[str, dict]) -> None:
    for text_id in [i for i in entities if i.startswith("TEXT:")]:
        texts = {m["text"].lower() for m in entities[text_id]["mentions"]}
        candidates = []
        for other in entities.values():
            if other["normalized"] and other["type"] == entities[text_id]["type"]:
                names = {m["text"].lower() for m in other["mentions"]} | {other["name"].lower()}
                if any(re.search(rf"\b{re.escape(n)}$", t) for n in names for t in texts):
                    candidates.append(other)
        if len(candidates) == 1:  # merge only if there is no ambiguity
            candidates[0]["mentions"] += entities.pop(text_id)["mentions"]


# Returns only the PMIDs annotated by PubTator3
def fetch_batch(pmids: list[str]) -> list[dict]:
    for attempt in range(5):
        try:
            response = requests.get(API_URL, params={"pmids": ",".join(pmids)}, timeout=60)
            if response.status_code == 429 or response.status_code >= 500:
                raise requests.HTTPError(f"HTTP {response.status_code}")
            data = response.json()
            # If none of the PMIDs is annotated: {"detail": "Could not retrieve publications"}
            return data.get("PubTator3", [])
        except (requests.RequestException, ValueError) as error:
            logger.warning("PubTator3 error (%s), retrying in %d s", error, 5 * 2 ** attempt)
            time.sleep(5 * 2 ** attempt)
    raise RuntimeError("PubTator3 still failing after 5 attempts")


def run(limit: int | None = None, force: bool = False) -> None:
    if not ABSTRACT_FILE.exists():
        raise SystemExit("No articles found: run python -m src.pubmed_extraction first.")
    pmids = [a["pmid"] for a in json.loads(ABSTRACT_FILE.read_text("utf-8"))][:limit]
    keywords = {} if force or not KEYWORDS_FILE.exists() else json.loads(KEYWORDS_FILE.read_text("utf-8"))

    to_fetch = [p for p in pmids if p not in keywords]
    logger.info("%d articles, %d already annotated, %d to fetch.",
                len(pmids), len(pmids) - len(to_fetch), len(to_fetch))

    received = set()
    for start in tqdm(range(0, len(to_fetch), BATCH_SIZE), desc="PubTator3", unit="batch"):
        for doc in fetch_batch(to_fetch[start:start + BATCH_SIZE]):
            record = parse_document(doc)
            keywords[record["pmid"]] = record
            received.add(record["pmid"])
        KEYWORDS_FILE.write_text(json.dumps(keywords, ensure_ascii=False, indent=1), encoding="utf-8")
        time.sleep(0.4)  # max 3 requests per second

    # Recent articles may not be in PubTator3 yet: retried at the next run
    missing = [p for p in to_fetch if p not in received]
    logger.info("Annotated %d articles, saved in %s", len(received), KEYWORDS_FILE)
    if missing:
        logger.warning("%d PMIDs not (yet) in PubTator3, will be retried next run: %s",
                       len(missing), ", ".join(missing[:10]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="Max number of articles")
    parser.add_argument("--force", action="store_true", help="Annotate all articles again")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-7s | %(message)s",
                        datefmt="%H:%M:%S")
    run(limit=args.limit, force=args.force)
