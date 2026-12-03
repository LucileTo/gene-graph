# Extracts the relations of each abstract with an LLM and merges them into data/association.json.

import argparse
import json
import logging
import os
import re
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from enum import Enum
from pathlib import Path

import openai
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator
from rapidfuzz import fuzz
from tqdm import tqdm

from src.graph_model import (ALS_IDS, EVIDENCE_LEVELS, MECHANISM, MECHANISMS, RELATIONS, best_evidence_level,
                             summarize_outcome)

ROOT = Path(__file__).resolve().parent.parent
ABSTRACT_FILE = ROOT / "data" / "abstract.json"
KEYWORDS_FILE = ROOT / "data" / "keywords.json"
ASSOCIATION_FILE = ROOT / "data" / "association.json"
load_dotenv(ROOT / ".env")

TEMPERATURE = 0
REQUESTS_PER_MINUTE = 20  # stay below the free-tier limit (ignored with --router)
MAX_RETRIES = 6           # on rate-limit errors (HTTP 429)
EVIDENCE_MIN_SCORE = 90   # minimum similarity (0-100) between the evidence sentence and the abstract
PARALLEL_REQUESTS = 10    # articles sent at the same time with --router

# Chosen with --grok or --router: (base URL, .env variable holding the API key, model)
PROVIDERS = {
    "groq": ("https://api.groq.com/openai/v1", "LLM_API_KEY", "openai/gpt-oss-120b"),
    "router": ("https://openrouter.ai/api/v1", "open_router_api_key", "openai/gpt-oss-120b"),
}

logger = logging.getLogger("associations_llm")


# ------------------------------------------------------------------ prompt

# Change the version every time you edit the prompt: it is saved with each relation.
PROMPT_VERSION = "v4-mechanism-direction"
PROMPT = """\
You are a biomedical curator building a knowledge graph of mechanisms of action in neurodegenerative diseases, from PubMed abstracts.

You receive the title and abstract of one article, and a list of entities you may use:
- Disease and Molecule entities already recognized in the text, each with an identifier;
- the Mechanism entities of a CLOSED list, each with a description of what it covers.

Your task: extract the relations between these entities that are explicitly stated in the text.

MECHANISMS: map any mechanism described in the text to one of the Mechanism entities, using their description (e.g. "mitophagy" -> autophagy, "ROS production" -> oxidative stress, "microglial activation" -> neuroinflammation). If a mechanism fits none of them, ignore it.

ALLOWED RELATIONS (closed list, respect the direction subject -> object):
- involved_in: Mechanism -> Disease. The mechanism takes part in the disease (its cause, progression or pathology).
- inhibits: Molecule -> Mechanism. The molecule reduces, blocks or attenuates the mechanism (e.g. an antioxidant inhibits oxidative stress).
- activates: Molecule -> Mechanism. The molecule enhances, restores or increases the mechanism (e.g. a drug that restores axonal transport, rapamycin induces autophagy).
- tested: Molecule -> Disease. The molecule was tested in the disease, in a pre-clinical study (cell or animal model) or a clinical trial. Give "outcome":
    "positive" = beneficial effect shown; "negative" = no benefit or harmful;
    "inconclusive" = mixed or unclear results; "ongoing" = trial planned or in progress, no result yet.
- treatment: Molecule -> Disease. The molecule is an established, approved or standard treatment of the disease.

STRICT RULES:
1. Use ONLY entities from the provided list. Copy their "id" exactly. Never invent an entity or an identifier.
2. Diseases must be neurodegenerative diseases (e.g. Alzheimer disease, Parkinson disease, Huntington disease, multiple sclerosis, frontotemporal dementia). Ignore other diseases.
3. "evidence" must be ONE sentence copied word for word from the title or the abstract, the one that best supports the relation. Do not paraphrase, do not shorten, do not merge sentences.
4. "certainty": "established" if the text states the relation as a finding or a known fact; "suggested" if it is a hypothesis, a hint, a trend or uses words like "may", "might", "could", "suggest", "potential".
5. "negated": true if the text explicitly states that the relation does NOT exist (e.g. "did not reduce oxidative stress"). Still report these relations. A failed trial is "tested" with outcome "negative" and negated false.
6. Do not report relations that are only background knowledge not stated in this text, side effects, or adverse events.
7. If there is no relation, return {"relations": []}.
8. "activates" and "inhibits" describe the effect on the process named by the mechanism, as described in its "covers" field. Oxidative stress, excitotoxicity, neuroinflammation and TDP-43 proteinopathy are harmful processes: a molecule that boosts antioxidant defenses (e.g. activates Nrf2) INHIBITS oxidative stress, an anti-inflammatory effect INHIBITS neuroinflammation, clearing TDP-43 aggregates or restoring nuclear TDP-43 INHIBITS TDP-43 proteinopathy. Autophagy and axonal transport are protective processes: a molecule that enhances or restores them ACTIVATES them (e.g. rapamycin activates autophagy), a molecule that impairs or blocks them INHIBITS them.
9. Never use as a molecule a toxin or inducer used to create a disease model (e.g. rotenone, MPTP, 6-OHDA, LPS, kainate, H2O2, scopolamine), nor an endogenous molecule that is part of the mechanism itself (e.g. ROS, nitric oxide, ATP). Example: "X attenuated rotenone-induced oxidative stress" gives only "X inhibits oxidative stress".
10. "evidence_level": the model in which THIS article shows the relation: "in_silico" (docking, network pharmacology), "in_vitro" (cell lines, primary cultures, organoids), "in_vivo" (any animal), "human" (clinical trial or observational study), "not_stated" (the text does not say). If the same relation is shown at several levels, return one relation per level, each with its own evidence sentence. Do not extract results only cited from other studies.
11. "tested" is never "in_silico". "treatment" is always "human".

OUTPUT: return only a JSON object, with no text before or after, in this exact format:
{
  "relations": [
    {
      "subject": {"text": "<entity name>", "id": "<entity id>"},
      "relation": "involved_in | inhibits | activates | tested | treatment",
      "object": {"text": "<entity name>", "id": "<entity id>"},
      "evidence": "<exact sentence>",
      "certainty": "established | suggested",
      "negated": false,
      "outcome": "positive | negative | inconclusive | ongoing | null",
      "evidence_level": "in_silico | in_vitro | in_vivo | human | not_stated"
    }
  ]
}
"outcome" is null for every relation except "tested"."""


# ------------------------------------------------------------------ expected LLM answer (pydantic)

RelationType = Enum("RelationType", {name.upper(): name for name in RELATIONS}, type=str)


class Certainty(str, Enum):
    ESTABLISHED = "established"
    SUGGESTED = "suggested"


class Outcome(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    INCONCLUSIVE = "inconclusive"
    ONGOING = "ongoing"


EvidenceLevel = Enum("EvidenceLevel", {level.upper(): level for level in EVIDENCE_LEVELS}, type=str)


class EntityRef(BaseModel):
    text: str = Field(min_length=1)
    id: str = Field(min_length=1)


# One relation, as returned by the LLM
class ExtractedRelation(BaseModel):
    model_config = ConfigDict(extra="ignore")

    subject: EntityRef
    relation: RelationType
    object: EntityRef
    evidence: str = Field(min_length=10)
    certainty: Certainty
    negated: bool
    outcome: Outcome | None = None
    evidence_level: EvidenceLevel

    @field_validator("relation", mode="before")
    @classmethod
    def lowercase_relation(cls, value):
        # Some models write "INHIBITS" or "agonist of"
        return value.strip().lower().replace(" ", "_") if isinstance(value, str) else value

    @field_validator("outcome", mode="before")
    @classmethod
    def null_string_to_none(cls, value):
        # Some models write "null" as a string
        return None if isinstance(value, str) and value.strip().lower() in ("", "null", "none") else value

    @model_validator(mode="after")
    def check_outcome(self):
        if self.relation.value == "tested" and self.outcome is None:
            raise ValueError("'outcome' is required for 'tested' relations")
        if self.relation.value != "tested":
            self.outcome = None  # only meaningful for "tested"
        return self


class ExtractionResult(BaseModel):
    relations: list[ExtractedRelation]


# A relation with its provenance
class Triplet(ExtractedRelation):
    pmid: str
    subject_type: str
    object_type: str
    evidence_score: float
    model: str
    prompt_version: str


# ------------------------------------------------------------------ LLM client

# Daily quota probably reached: stop and rerun later
class QuotaExhaustedError(RuntimeError):
    pass


# Returns (base URL, API key, model); without provider, the LLM_* settings of .env
def llm_settings(provider: str | None) -> tuple[str, str, str]:
    if provider:
        base_url, api_key_env, model = PROVIDERS[provider]
        return base_url, os.getenv(api_key_env, "").strip(), model
    return (os.getenv("LLM_BASE_URL", "").strip(), os.getenv("LLM_API_KEY", "").strip(),
            os.getenv("LLM_MODEL", "").strip())


class LLMClient:
    def __init__(self, provider: str | None = None):
        base_url, api_key, self.model = llm_settings(provider)
        # max_retries=0: we handle retries ourselves to log them clearly
        self.client = openai.OpenAI(base_url=base_url, api_key=api_key, max_retries=0, timeout=120)
        # No rate limit on the paid OpenRouter plan
        self.pause = 0 if provider == "router" else 60 / REQUESTS_PER_MINUTE
        logger.info("LLM model: %s", self.model)

    # Returns (answer, tokens used)
    def chat(self, messages: list[dict]) -> tuple[str, int]:
        for attempt in range(MAX_RETRIES + 1):
            time.sleep(self.pause)
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=TEMPERATURE,
                    response_format={"type": "json_object"},
                )
                tokens = response.usage.total_tokens if response.usage else 0
                return response.choices[0].message.content or "", tokens
            except (openai.RateLimitError, openai.APIConnectionError, openai.InternalServerError) as error:
                wait = 10 * 2 ** attempt
                logger.warning("%s, waiting %d s (attempt %d/%d)",
                               type(error).__name__, wait, attempt + 1, MAX_RETRIES)
                time.sleep(wait)
        raise QuotaExhaustedError(f"Still failing after {MAX_RETRIES} retries.")


# ------------------------------------------------------------------ extraction of one article

# The mechanisms of the closed list, given to the LLM with every abstract
def mechanism_entities() -> list[dict]:
    return [{"id": mid, "type": MECHANISM, "name": name, "covers": covers}
            for mid, (name, covers) in MECHANISMS.items()]


def build_user_message(record: dict) -> str:
    entities = [json.dumps({"id": e["id"], "type": e["type"], "name": e["name"],
                            "mentions": sorted({m["text"] for m in e["mentions"]})})
                for e in record["entities"]]
    entities += [json.dumps(m) for m in mechanism_entities()]
    return (f"TITLE: {record['title']}\n\nABSTRACT: {record['abstract']}\n\n"
            "ENTITIES (use only these ids):\n" + "\n".join(entities))


# 0-100: does the evidence sentence appear in the text?
def evidence_score(evidence: str, text: str) -> float:
    def clean(s: str) -> str:
        s = re.sub(r"[‘’“”]", "'", s.lower())
        s = re.sub(r"[‐-―−]", "-", s)
        return re.sub(r"\s+", " ", s).strip(" .")
    return fuzz.partial_ratio(clean(evidence), clean(text))


# Returns (relation, rejection reason or None, evidence score)
def check_relation(relation, entities: dict, text: str, min_score: float):
    score = evidence_score(relation.evidence, text)
    if relation.subject.id not in entities or relation.object.id not in entities:
        return relation, "unknown_entity", score
    if {relation.subject.id, relation.object.id} & ALS_IDS:
        return relation, "als_excluded", score
    if relation.subject.id == relation.object.id:
        return relation, "self_relation", score
    types = (entities[relation.subject.id]["type"], entities[relation.object.id]["type"])
    expected = RELATIONS[relation.relation.value]
    if types[::-1] == expected and types != expected:
        relation = relation.model_copy(update={"subject": relation.object, "object": relation.subject})
    elif types != expected:
        return relation, "wrong_entity_types", score
    if score < min_score:
        return relation, "evidence_not_found", score
    return relation, None, score


# If the answer is invalid, the error is sent back to the LLM once
def ask_llm(client: LLMClient, user_message: str) -> ExtractionResult:
    messages = [{"role": "system", "content": PROMPT}, {"role": "user", "content": user_message}]
    for attempt in (1, 2):
        answer, _ = client.chat(messages)
        try:
            return ExtractionResult.model_validate_json(answer)
        except ValidationError as error:
            if attempt == 2:
                raise
            messages += [{"role": "assistant", "content": answer},
                         {"role": "user", "content": f"Invalid answer:\n{error}\nReturn the corrected JSON only."}]


def process_article(client: LLMClient, record: dict) -> dict:
    result = ask_llm(client, build_user_message(record))
    entities = {e["id"]: e for e in record["entities"] + mechanism_entities()}
    text = record["title"] + "\n" + record["abstract"]

    accepted, rejected = [], []
    for relation in result.relations:
        relation, reason, score = check_relation(relation, entities, text, EVIDENCE_MIN_SCORE)
        if reason:
            rejected.append({**relation.model_dump(mode="json"), "reason": reason})
        else:
            accepted.append(Triplet(
                **relation.model_dump(), pmid=record["pmid"],
                subject_type=entities[relation.subject.id]["type"],
                object_type=entities[relation.object.id]["type"],
                evidence_score=score, model=client.model,
                prompt_version=PROMPT_VERSION,
            ).model_dump(mode="json"))
    return {"status": "extracted", "accepted": accepted, "rejected": rejected}


def process_record(client: LLMClient, record: dict) -> dict:
    # Mechanisms are always available: a relation needs at least one disease or molecule
    if not record["entities"]:
        return {"status": "skipped", "accepted": [], "rejected": []}
    try:
        return process_article(client, record)
    # A refused request (HTTP 400) only fails this article, which is retried at the next run
    except (ValidationError, openai.BadRequestError) as error:
        return {"status": "error", "error": str(error), "accepted": [], "rejected": []}


# ------------------------------------------------------------------ normalization of names

# One node per molecule or disease, synonyms merged. Returns (names, types, aliases):
# - names: id -> most frequent name in the corpus (PubTator gives the same id to synonyms)
# - aliases: TEXT:<name> id -> id of a normalized entity with the same name, if any
def normalize_entities(records: list[dict]) -> tuple[dict, dict, dict]:
    name_counts, types = defaultdict(Counter), {}
    for record in records:
        for e in record["entities"]:
            name_counts[e["id"]][e["name"]] += 1
            types.setdefault(e["id"], e["type"])
    names = {i: counts.most_common(1)[0][0] for i, counts in name_counts.items()}

    by_name = {}
    for i, counts in name_counts.items():
        if not i.startswith("TEXT:"):
            for name in counts:
                by_name.setdefault((types[i], name.lower()), i)
    aliases = {i: by_name[(types[i], names[i].lower())] for i in names
               if i.startswith("TEXT:") and (types[i], names[i].lower()) in by_name}

    for mid, (name, _) in MECHANISMS.items():
        names[mid], types[mid] = name, MECHANISM
    return names, types, aliases


# ------------------------------------------------------------------ merge into graph edges

# One graph edge per (subject, relation, object, negated), with all its PMIDs
def merge_triplets(triplets: list[dict], names: dict, aliases: dict, years: dict) -> list[dict]:
    groups = {}
    for t in triplets:
        subject = aliases.get(t["subject"]["id"], t["subject"]["id"])
        obj = aliases.get(t["object"]["id"], t["object"]["id"])
        group = groups.setdefault((subject, t["relation"], obj, t["negated"]), {
            "subject_id": subject, "subject_type": t["subject_type"],
            "relation": t["relation"],
            "object_id": obj, "object_type": t["object_type"],
            "negated": t["negated"], "pmids": [], "evidences": [], "outcomes": [],
            "certainties": [], "models": set(), "prompt_versions": set(),
            "evidence_levels": [],
        })
        if (t["pmid"], t["evidence_level"]) in zip(group["pmids"], group["evidence_levels"]):
            continue  # same relation at the same level in the same abstract
        group["pmids"].append(t["pmid"])
        group["evidences"].append(t["evidence"])
        group["outcomes"].append(t["outcome"])
        group["evidence_levels"].append(t["evidence_level"])
        group["certainties"].append(t["certainty"])
        group["models"].add(t["model"])
        group["prompt_versions"].add(t["prompt_version"])

    return [{
        "subject_id": g["subject_id"], "subject": names.get(g["subject_id"], g["subject_id"]),
        "subject_type": g["subject_type"],
        "relation": g["relation"],
        "object_id": g["object_id"], "object": names.get(g["object_id"], g["object_id"]),
        "object_type": g["object_type"],
        "negated": g["negated"],
        "n_articles": len(set(g["pmids"])),
        "certainty": "established" if "established" in g["certainties"] else "suggested",
        "outcome": summarize_outcome(g["outcomes"]),
        "evidence_level": best_evidence_level(g["evidence_levels"]),
        "model": ";".join(sorted(g["models"])),
        "prompt_version": ";".join(sorted(g["prompt_versions"])),
        "pmids": g["pmids"],
        "evidences": g["evidences"],
        "outcomes": g["outcomes"],
        "evidence_levels": g["evidence_levels"],
        "years": [years.get(p) for p in g["pmids"]],
    } for g in groups.values()]


def save(articles: list[dict], keywords: dict, results: dict) -> dict:
    pmids = [a["pmid"] for a in articles]
    records = [keywords[p] for p in pmids if p in keywords]
    done = [results[p] for p in pmids if p in results]

    names, _, aliases = normalize_entities(records)
    triplets = [t for r in done for t in r["accepted"]]
    associations = merge_triplets(triplets, names, aliases, {a["pmid"]: a["year"] for a in articles})

    kept = [a for a in associations if not a["negated"]]
    nodes = {}
    for a in kept:
        nodes[a["subject_id"]], nodes[a["object_id"]] = a["subject_type"], a["object_type"]
    stats = {
        "articles": len(articles),
        "articles_annotated_by_pubtator": len(records),
        "articles_sent_to_llm": sum(r["status"] == "extracted" for r in done),
        "nodes_by_type": dict(Counter(nodes.values())),
        "synonyms_merged": len(aliases),
        "relations_by_type": dict(Counter(a["relation"] for a in kept)),
        "negated_relations": len(associations) - len(kept),
        "rejected_by_reason": dict(Counter(x["reason"] for r in done for x in r["rejected"])),
        "llm_errors": sum(r["status"] == "error" for r in done),
    }
    output = {"stats": stats, "associations": associations, "articles": results}
    ASSOCIATION_FILE.write_text(json.dumps(output, ensure_ascii=False, indent=1), encoding="utf-8")
    return stats


def run(limit: int | None = None, force: bool = False, provider: str | None = None) -> None:
    if not KEYWORDS_FILE.exists():
        raise SystemExit("No entities found: run python -m src.keyword_builder first.")
    articles = json.loads(ABSTRACT_FILE.read_text("utf-8"))[:limit]
    keywords = json.loads(KEYWORDS_FILE.read_text("utf-8"))
    results = {}
    if ASSOCIATION_FILE.exists() and not force:
        results = json.loads(ASSOCIATION_FILE.read_text("utf-8"))["articles"]

    # Articles that failed last time (status "error") are retried
    todo = [a["pmid"] for a in articles if a["pmid"] in keywords
            and results.get(a["pmid"], {}).get("status") not in ("extracted", "skipped")]
    logger.info("%d articles to process (prompt version %s).", len(todo), PROMPT_VERSION)
    if todo and not llm_settings(provider)[1]:
        logger.warning("The API key is empty in .env: extraction skipped.")
        todo = []
    client = LLMClient(provider) if todo else None
    workers = PARALLEL_REQUESTS if provider == "router" else 1

    with ThreadPoolExecutor(workers) as executor:
        futures = {executor.submit(process_record, client, keywords[pmid]): pmid for pmid in todo}
        try:
            for future in tqdm(as_completed(futures), total=len(futures), desc="LLM", unit="article"):
                results[futures[future]] = future.result()
                save(articles, keywords, results)  # a stopped run loses nothing
        except QuotaExhaustedError as error:
            logger.error("Stopping: %s Processed articles are saved, rerun later.", error)
        finally:
            # Otherwise, after an error or Ctrl+C, the queued articles would still be sent to the API
            executor.shutdown(cancel_futures=True)

    stats = save(articles, keywords, results)
    logger.info("Associations written to %s\n%s", ASSOCIATION_FILE, json.dumps(stats, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="Max number of articles")
    parser.add_argument("--force", action="store_true", help="Redo the LLM extraction of all articles")
    provider_flags = parser.add_mutually_exclusive_group()
    provider_flags.add_argument("--grok", dest="provider", action="store_const", const="groq",
                                help="Use Groq (LLM_API_KEY)")
    provider_flags.add_argument("--router", dest="provider", action="store_const", const="router",
                                help="Use OpenRouter (open_router_api_key)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-7s | %(message)s",
                        datefmt="%H:%M:%S")
    for noisy in ("httpx", "httpx2", "urllib3"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    run(limit=args.limit, force=args.force, provider=args.provider)
