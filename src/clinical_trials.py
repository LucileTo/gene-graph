# Finds the ALS clinical trials of a molecule on ClinicalTrials.gov (API v2), cached in data/clinical_trials.json.

import json
import logging
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
CLINICAL_TRIALS_FILE = ROOT / "data" / "clinical_trials.json"

API_URL = "https://clinicaltrials.gov/api/v2/studies"
ALS_CONDITION = "amyotrophic lateral sclerosis"

logger = logging.getLogger("clinical_trials")


# The ALS trials whose intervention matches the molecule name: [{"nct_id", "start_date"}]
def search_als_trials(molecule: str) -> list[dict]:
    params = {"query.cond": ALS_CONDITION, "query.intr": molecule, "fields": "NCTId,StartDate", "pageSize": 1000}
    for attempt in range(5):
        try:
            response = requests.get(API_URL, params=params, timeout=60)
            if response.status_code == 429 or response.status_code >= 500:
                raise requests.HTTPError(f"HTTP {response.status_code}")
            studies = response.json()["studies"]
            return [{"nct_id": study["protocolSection"]["identificationModule"]["nctId"],
                     "start_date": study["protocolSection"].get("statusModule", {}).get("startDateStruct", {}).get("date")}
                    for study in studies]
        except (requests.RequestException, ValueError) as error:
            logger.warning("ClinicalTrials.gov error (%s), retrying in %d s", error, 5 * 2 ** attempt)
            time.sleep(5 * 2 ** attempt)
    raise RuntimeError("ClinicalTrials.gov still failing after 5 attempts")


# Molecule name -> its ALS trials; names already in the cache are not queried again
def als_trials(molecules: list[str]) -> dict[str, list[dict]]:
    cache = json.loads(CLINICAL_TRIALS_FILE.read_text("utf-8")) if CLINICAL_TRIALS_FILE.exists() else {}
    for molecule in molecules:
        if molecule not in cache:
            cache[molecule] = search_als_trials(molecule)
            CLINICAL_TRIALS_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    return {molecule: cache[molecule] for molecule in molecules}


# NCT ids of the trials started before 2021 and from 2021 (dates are "2019", "2019-05" or "2019-05-15";
# trials without a start date are left out)
def split_trials_at_2021(trials: list[dict]) -> tuple[list[str], list[str]]:
    dated = [trial for trial in trials if trial["start_date"]]
    before = sorted(trial["nct_id"] for trial in dated if trial["start_date"][:4] < "2021")
    after = sorted(trial["nct_id"] for trial in dated if trial["start_date"][:4] >= "2021")
    return before, after
