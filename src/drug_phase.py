# Finds in ChEMBL the highest clinical phase of each molecule of the graph into data/drug_phase.json.

import argparse
import json
import logging
import time
from pathlib import Path

import requests
from tqdm import tqdm

from src.graph_model import MOLECULE

ROOT = Path(__file__).resolve().parent.parent
ASSOCIATION_FILE = ROOT / "data" / "association.json"
DRUG_PHASE_FILE = ROOT / "data" / "drug_phase.json"

SEARCH_URL = "https://www.ebi.ac.uk/chembl/api/data/molecule/search.json"

logger = logging.getLogger("drug_phase")


# Molecule id -> name, for every Molecule node of the graph
def molecule_names(associations: list[dict]) -> dict[str, str]:
    names = {}
    for association in associations:
        for side in ("subject", "object"):
            if association[f"{side}_type"] == MOLECULE:
                names[association[f"{side}_id"]] = association[side]
    return names


def search_chembl(name: str) -> list[dict]:
    for attempt in range(5):
        try:
            response = requests.get(SEARCH_URL, params={"q": name}, timeout=60)
            if response.status_code == 429 or response.status_code >= 500:
                raise requests.HTTPError(f"HTTP {response.status_code}")
            return response.json()["molecules"]
        except (requests.RequestException, ValueError) as error:
            logger.warning("ChEMBL error (%s), retrying in %d s", error, 5 * 2 ** attempt)
            time.sleep(5 * 2 ** attempt)
    raise RuntimeError("ChEMBL still failing after 5 attempts")


# Only hits whose preferred name or a synonym is exactly the molecule name; the highest phase wins
def best_phase(name: str, hits: list[dict]) -> dict:
    name = name.lower()
    matches = [hit for hit in hits
               if (hit.get("pref_name") or "").lower() == name
               or name in {synonym["molecule_synonym"].lower() for synonym in hit.get("molecule_synonyms") or []}]
    if not matches:
        return {"chembl_id": None, "max_phase": None, "pref_name": None}
    # max_phase is a string ("4.0") or null in the API
    best = max(matches, key=lambda hit: float(hit["max_phase"]) if hit["max_phase"] is not None else float("-inf"))
    phase = float(best["max_phase"]) if best["max_phase"] is not None else None
    return {"chembl_id": best["molecule_chembl_id"], "max_phase": phase, "pref_name": best["pref_name"]}


def run(force: bool = False) -> None:
    if not ASSOCIATION_FILE.exists():
        raise SystemExit("No relations found: run python -m src.associations_llm first.")
    names = molecule_names(json.loads(ASSOCIATION_FILE.read_text("utf-8"))["associations"])
    phases = {} if force or not DRUG_PHASE_FILE.exists() else json.loads(DRUG_PHASE_FILE.read_text("utf-8"))

    todo = [molecule_id for molecule_id in names if molecule_id not in phases]
    logger.info("%d molecules, %d already searched, %d to search.", len(names), len(names) - len(todo), len(todo))
    for molecule_id in tqdm(todo, desc="ChEMBL", unit="molecule"):
        phases[molecule_id] = best_phase(names[molecule_id], search_chembl(names[molecule_id]))
        DRUG_PHASE_FILE.write_text(json.dumps(phases, ensure_ascii=False, indent=1), encoding="utf-8")
    logger.info("%d molecules found in ChEMBL, saved in %s",
                sum(phase["chembl_id"] is not None for phase in phases.values()), DRUG_PHASE_FILE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="Search all molecules again")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-7s | %(message)s",
                        datefmt="%H:%M:%S")
    run(force=args.force)
