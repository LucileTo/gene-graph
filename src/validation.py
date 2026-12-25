# Writes data/validation.md: pipeline summary, LLM statistics, known ALS molecules, a sample to check by hand
# and the later ALS clinical trials of the pre-2021 candidates (objective 3).

import argparse
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
from scipy.stats import fisher_exact

from src.candidates import candidate_relations, recompute_relation, summarize_candidates
from src.clinical_trials import als_trials, split_trials_at_2021
from src.drug_phase import DRUG_PHASE_FILE
from src.graph_model import ALS_BENEFICIAL_EFFECT, ALS_IDS, KNOWN_ALS_MOLECULES, MECHANISM, MECHANISMS, MOLECULE

ROOT = Path(__file__).resolve().parent.parent
PUBMED_RUN_FILE = ROOT / "data" / "pubmed_run.json"
ABSTRACT_FILE = ROOT / "data" / "abstract.json"
KEYWORDS_FILE = ROOT / "data" / "keywords.json"
ASSOCIATION_FILE = ROOT / "data" / "association.json"
VALIDATION_FILE = ROOT / "data" / "validation.md"

SAMPLE_SIZE = 30
# Fixed seed: the same association.json always gives the same sample
SEED = 42

# Objective 3: candidates found with the articles published before 2021 only
PRE_2021_YEARS = (2005, 2020)
TOP_N = 30
# Temporary manual fix: trials matched by name where the molecule is not what the trial tests,
# checked by hand on ClinicalTrials.gov on 25 Dec 2026. To be replaced by a filter on the structured
# `interventions` field (type DRUG), not done yet.
# Only the trials that decide the comparison were checked: all other trial records are unverified.
FALSE_POSITIVE_TRIALS = {
    "NCT07539662": "dexamethasone, premedication before an umbilical cord blood transplant",
    "NCT07178067": "olive oil, the intervention is \"Mediterranean diet\", type OTHER",
    "NCT07625605": "olive oil, the intervention is \"The MIND diet\", type BEHAVIORAL",
}

# An article mentions ALS when one of these MeSH terms or words is in it, or a PubTator entity with an ALS id
ALS_MESH_TERMS = {"Amyotrophic Lateral Sclerosis", "Motor Neuron Disease"}
ALS_WORDS = ("amyotrophic lateral sclerosis", "motor neuron disease", "motor neurone disease")


def mentions_als(article: dict, keywords: dict) -> bool:
    text = (article["title"] + " " + article["abstract"]).lower()
    # Articles not annotated by PubTator have no entities
    entities = keywords.get(article["pmid"], {}).get("entities", [])
    return (bool(ALS_MESH_TERMS & set(article["mesh_terms"])) or any(word in text for word in ALS_WORDS)
            or any(entity["id"] in ALS_IDS for entity in entities))


# A "|" or a line break would break the Markdown table
def cell(value) -> str:
    return "" if value is None else str(value).replace("|", "\\|").replace("\n", " ")


def table(header: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
    lines += ["| " + " | ".join(cell(value) for value in row) + " |" for row in rows]
    return "\n".join(lines)


def count_table(name: str, counts: Counter) -> str:
    return table([name, "Count"], counts.most_common())


def pipeline_section(pubmed_run: dict, n_downloaded: int, n_mentioning_als: int, n_pre_2021: int, results: dict,
                     stats: dict, triplets: list) -> str:
    statuses = Counter(result["status"] for result in results.values())
    rows = [
        ["Date range", f"{pubmed_run['min_date']} to {pubmed_run['max_date']}"],
        ["Articles downloaded", n_downloaded],
        ["Downloaded articles mentioning ALS", n_mentioning_als],
        ["Articles published before 2021", n_pre_2021],
        ["Articles annotated by PubTator", stats["articles_annotated_by_pubtator"]],
        ["Articles sent to the LLM", statuses["extracted"]],
        ["Articles skipped (no entity)", statuses["skipped"]],
        ["Articles in error", statuses["error"]],
        ["LLM model", ", ".join(sorted({t["model"] for t in triplets}))],
        ["Prompt version", ", ".join(sorted({t["prompt_version"] for t in triplets}))],
        ["PubMed run date", pubmed_run["run_date"]],
    ]
    query_rows = [[MECHANISMS[mechanism_id][0], query["total_count"], query["kept"], f"`{query['query']}`"]
                  for mechanism_id, query in pubmed_run["queries"].items()]
    return "\n\n".join([
        "## 1. Pipeline",
        "PubMed queries, one per mechanism (an article found by several queries is downloaded once):",
        table(["Mechanism", "Articles on PubMed", "Articles kept", "Query"], query_rows),
        table(["Step", "Value"], rows),
    ])


def llm_section(results: dict, stats: dict, triplets: list) -> str:
    rejected = Counter(relation["reason"] for result in results.values() for relation in result["rejected"])
    totals = [["Accepted", len(triplets)], ["Rejected", rejected.total()],
              ["Negated (accepted, not loaded in the graph)", sum(t["negated"] for t in triplets)]]
    return "\n\n".join([
        "## 2. LLM extraction statistics",
        "One relation = one relation extracted by the LLM from one article. Nodes are counted in the merged graph.",
        table(["Relations", "Count"], totals),
        "### Rejection reasons", count_table("Reason", rejected),
        "### Accepted relations by type", count_table("Relation", Counter(t["relation"] for t in triplets)),
        "### Accepted relations by evidence level",
        count_table("Evidence level", Counter(t["evidence_level"] for t in triplets)),
        "### Accepted relations by certainty", count_table("Certainty", Counter(t["certainty"] for t in triplets)),
        "### Nodes by type", count_table("Type", Counter(stats["nodes_by_type"])),
    ])


# Lowercased names of each molecule: its graph name and the mentions PubTator found for it
def molecule_names(keywords: dict, edges: list) -> dict[str, set]:
    names = defaultdict(set)
    for record in keywords.values():
        for entity in record["entities"]:
            if entity["type"] == MOLECULE:
                names[entity["id"]].add(entity["name"].lower())
                names[entity["id"]].update(mention["text"].lower() for mention in entity["mentions"])
    for edge in edges:
        if edge["subject_type"] == MOLECULE:
            names[edge["subject_id"]].add(edge["subject"].lower())
    return names


# Found by MeSH id, or else by name (graph name and PubTator mentions, case-insensitive)
def find_molecule_edges(molecule: str, ids: set, edges: list, names: dict) -> tuple[str, list]:
    by_id = [edge for edge in edges if edge["subject_id"] in ids]
    if by_id:
        return "yes", by_id
    ids_by_name = {molecule_id for molecule_id, molecule_names in names.items() if molecule.lower() in molecule_names}
    by_name = [edge for edge in edges if edge["subject_id"] in ids_by_name]
    return ("found by name" if by_name else "no"), by_name


def known_molecules_section(edges: list, names: dict, als_pmids: set) -> str:
    rows = []
    for molecule, ids in KNOWN_ALS_MOLECULES.items():
        found, molecule_edges = find_molecule_edges(molecule, ids, edges, names)
        effects = [edge for edge in molecule_edges if edge["object_type"] == MECHANISM]
        beneficial = [ALS_BENEFICIAL_EFFECT.get(edge["object_id"]) == edge["relation"] for edge in effects]
        pmids = {pmid for edge in molecule_edges for pmid in edge["pmids"]}
        rows.append([
            molecule,
            found,
            "yes" if any(beneficial) else "no",
            "; ".join(f"{edge['relation']} {edge['object']}" for edge in effects),
            "; ".join("yes" if is_beneficial else "no" for is_beneficial in beneficial),
            len(pmids),
            len(pmids & als_pmids),
        ])
    n_found = sum(row[1] != "no" for row in rows)
    n_candidates = sum(row[2] == "yes" for row in rows)
    header = ["Molecule", "Found", "Candidate", "Mechanisms", "Beneficial direction in ALS", "Articles",
              "Articles mentioning ALS"]
    return "\n\n".join([
        "## 3. Known ALS molecules",
        "Does the graph rediscover molecules already known in ALS, from the literature on other diseases? "
        "Searched by MeSH id (KNOWN_ALS_MOLECULES in src/graph_model.py), or else by name, case-insensitive, "
        "including the mentions found by PubTator. \"Beneficial direction\" follows the order of the mechanisms. "
        "\"Candidate\" = at least one effect on a mechanism in the beneficial direction. "
        "\"Articles mentioning ALS\" counts the supporting articles with ALS or motor neuron disease "
        "in their MeSH terms, title or abstract, or an ALS entity found by PubTator.",
        table(header, rows),
        f"**{n_candidates} / {len(KNOWN_ALS_MOLECULES)} found as candidates (beneficial direction)**",
        f"{n_found} / {len(KNOWN_ALS_MOLECULES)} present in the graph",
    ])


# Correct and Comment of the rows already in section 4, by (pmid, subject, relation, object)
def read_answers() -> dict[tuple, tuple]:
    if not VALIDATION_FILE.exists():
        return {}
    section = VALIDATION_FILE.read_text("utf-8").split("## 4. Manual check sample")[1].split("## 5.")[0]
    answers = {}
    for line in section.splitlines():
        cells = [value.strip().replace("\\|", "|") for value in re.split(r"(?<!\\)\|", line)[1:-1]]
        if cells and cells[0].isdigit():
            pmid = re.search(r"\[(\d+)\]", cells[1]).group(1)
            answers[(pmid, cells[3], cells[4], cells[5])] = (cells[8], cells[9])
    return answers


def sample_section(triplets: list, years: dict, answers: dict) -> str:
    sample = random.Random(SEED).sample(triplets, min(SAMPLE_SIZE, len(triplets)))
    rows = []
    for number, t in enumerate(sample, 1):
        relation = t["relation"] + (" (negated)" if t["negated"] else "")
        key = (t["pmid"], t["subject"]["text"], relation, t["object"]["text"])
        rows.append([number, f"[{t['pmid']}](https://pubmed.ncbi.nlm.nih.gov/{t['pmid']}/)", years.get(t["pmid"]),
                     t["subject"]["text"], relation, t["object"]["text"], t["evidence_level"], t["evidence"],
                     *answers.get(key, ("", ""))])
    header = ["#", "PMID", "Year", "Subject", "Relation", "Object", "Evidence level", "Evidence sentence",
              "Correct (yes / partly / no)", "Comment"]
    return "\n\n".join([
        "## 4. Manual check sample",
        f"{len(sample)} relations drawn at random (seed {SEED}) among the relations accepted per article.",
        table(header, rows),
        "Correct = right entities, right relation and direction, right evidence level, "
        "and the sentence really supports the relation.",
    ])


# Approved drugs only (ChEMBL max_phase 4): top candidates of the pre-2021 graph, as many random molecules
# of this graph (lists of (id, name)), and the number of approved drugs in this graph
def pre_2021_molecules(edges: list, phases: dict) -> tuple[list[tuple], list[tuple], int]:
    relations = pd.DataFrame(edges).apply(recompute_relation, axis=1, years=PRE_2021_YEARS)
    relations = relations[relations["n_articles"] > 0]
    approved = {molecule_id for molecule_id, phase in phases.items() if phase["max_phase"] == 4}
    candidates = summarize_candidates(candidate_relations(relations))
    top = candidates[candidates["molecule_id"].isin(approved)].head(TOP_N)
    # Molecules are always subjects (RELATIONS in src/graph_model.py)
    is_approved_molecule = (relations["subject_type"] == MOLECULE) & relations["subject_id"].isin(approved)
    molecules = dict(zip(relations["subject_id"][is_approved_molecule], relations["subject"][is_approved_molecule]))
    others = sorted(set(molecules) - set(top["molecule_id"]))
    random_ids = random.Random(SEED).sample(others, min(TOP_N, len(others)))
    return list(zip(top["molecule_id"], top["molecule"])), [(i, molecules[i]) for i in random_ids], len(molecules)


# Graph name, and the ChEMBL preferred name when it differs
def trial_search_names(name: str, pref_name: str | None) -> list[str]:
    return [name, pref_name] if pref_name and pref_name.lower() != name.lower() else [name]


def trials_rows(molecules: list[tuple], trials: dict) -> list[list]:
    rows = []
    for rank, (molecule_id, name) in enumerate(molecules, 1):
        checked_trials = [trial for trial in trials[molecule_id] if trial["nct_id"] not in FALSE_POSITIVE_TRIALS]
        before, after = split_trials_at_2021(checked_trials)
        links = ", ".join(f"[{nct_id}](https://clinicaltrials.gov/study/{nct_id})" for nct_id in before + after)
        rows.append([rank, name, len(before), len(after), links])
    return rows


# Among the molecules without an ALS trial before 2021, how many have one from 2021
def share_tested_from_2021(label: str, rows: list[list]) -> str:
    not_tested = [row for row in rows if row[2] == 0]
    tested_later = sum(row[3] > 0 for row in not_tested)
    share = f" ({tested_later / len(not_tested):.0%})" if not_tested else ""
    return (f"**{label}: {tested_later} / {len(not_tested)}{share}** of the molecules not tested in ALS "
            "before 2021 were tested from 2021.")


# [tested from 2021, not tested from 2021], among the molecules without an ALS trial before 2021
def tested_from_2021_counts(rows: list[list]) -> list[int]:
    not_tested = [row for row in rows if row[2] == 0]
    tested_later = sum(row[3] > 0 for row in not_tested)
    return [tested_later, len(not_tested) - tested_later]


def excluded_trials_sentence() -> str:
    trials = ", ".join(f"{nct_id} ({reason})" for nct_id, reason in FALSE_POSITIVE_TRIALS.items())
    return (f"{len(FALSE_POSITIVE_TRIALS)} trials matched by name were excluded after manual "
            f"checking on ClinicalTrials.gov (25 Dec 2026): {trials}.")


# Two-sided Fisher exact test, top candidates against random molecules, and its detection threshold
def fisher_test(top_rows: list[list], random_rows: list[list]) -> str:
    top, other = tested_from_2021_counts(top_rows), tested_from_2021_counts(random_rows)
    p_value = fisher_exact([top, other])[1]
    n_top = sum(top)
    # Fewest top hits above the random share giving p < 0.05, the random molecules kept as observed
    threshold = next((hits for hits in range(n_top + 1) if hits * sum(other) > other[0] * n_top
                      and fisher_exact([[hits, n_top - hits], other])[1] < 0.05), None)
    needed = (f"at least {threshold} / {n_top}" if threshold is not None else
              f"more than {n_top} / {n_top}, which is impossible,")
    return "\n\n".join([
        f"**Fisher exact test, two-sided:** {top[0]} / {n_top} (top {TOP_N}) against {other[0]} / {sum(other)} "
        "(random molecules) of the molecules not tested in ALS before 2021 were tested from 2021: "
        f"**p = {p_value:.3f}**.",
        f"Detection threshold: with the random molecules kept at {other[0]} / {sum(other)}, the top {TOP_N} would "
        f"need {needed} molecules tested from 2021 for p < 0.05.",
    ])


def objective_3_section(edges: list, n_pre_2021: int) -> str:
    phases = json.loads(DRUG_PHASE_FILE.read_text("utf-8"))
    top, random_molecules, n_approved = pre_2021_molecules(edges, phases)
    trials = als_trials({molecule_id: trial_search_names(name, phases[molecule_id]["pref_name"])
                         for molecule_id, name in top + random_molecules})
    top_rows, random_rows = trials_rows(top, trials), trials_rows(random_molecules, trials)
    header = ["Rank", "Molecule", "Trials before 2021", "Trials from 2021", "NCT ids"]
    return "\n\n".join([
        "## 5. Objective 3: pre-2021 candidates and later ALS clinical trials",
        f"Graph rebuilt from the articles published from {PRE_2021_YEARS[0]} to {PRE_2021_YEARS[1]} only. "
        "Top candidates and random molecules are both approved drugs (ChEMBL max_phase 4) of this graph. "
        f"Top {TOP_N} candidates (same rule and ranking as the Candidates page) compared with {len(random_rows)} "
        f"molecules drawn at random (seed {SEED}) among the other approved drugs of this graph. ALS trials searched "
        "on ClinicalTrials.gov (condition: amyotrophic lateral sclerosis, intervention: graph name and ChEMBL "
        "preferred name, merged without duplicate NCT ids) and split by start date; trials without a start date "
        "are left out.",
        f"Articles published before 2021: **{n_pre_2021}**. Approved drugs in the pre-2021 graph: **{n_approved}**",
        f"### Top {TOP_N} candidates", table(header, top_rows),
        "### Random molecules", table(header, random_rows),
        *([excluded_trials_sentence()] if FALSE_POSITIVE_TRIALS else []),
        share_tested_from_2021(f"Top {TOP_N}", top_rows),
        share_tested_from_2021("Random molecules", random_rows),
        fisher_test(top_rows, random_rows),
        "The remaining NCT ids must be checked by hand: the search by name can match a trial where the molecule is only "
        "a comparator or part of a combination.",
    ])


def run(force: bool) -> None:
    if VALIDATION_FILE.exists() and not force:
        raise SystemExit(f"{VALIDATION_FILE} already exists and may contain your answers: use --force to overwrite it.")
    for path in (PUBMED_RUN_FILE, ABSTRACT_FILE, KEYWORDS_FILE, ASSOCIATION_FILE):
        if not path.exists():
            raise SystemExit(f"{path} not found: run the pipeline first.")
    if not DRUG_PHASE_FILE.exists():
        raise SystemExit(f"{DRUG_PHASE_FILE} not found: run python -m src.drug_phase first.")

    pubmed_run = json.loads(PUBMED_RUN_FILE.read_text("utf-8"))
    articles = json.loads(ABSTRACT_FILE.read_text("utf-8"))
    keywords = json.loads(KEYWORDS_FILE.read_text("utf-8"))
    association = json.loads(ASSOCIATION_FILE.read_text("utf-8"))
    results, stats = association["articles"], association["stats"]
    triplets = [t for result in results.values() for t in result["accepted"]]
    edges = [a for a in association["associations"] if not a["negated"]]
    als_pmids = {article["pmid"] for article in articles if mentions_als(article, keywords)}
    n_pre_2021 = sum(article["year"] is not None and article["year"] <= PRE_2021_YEARS[1] for article in articles)

    sections = [
        pipeline_section(pubmed_run, len(articles), len(als_pmids), n_pre_2021, results, stats, triplets),
        llm_section(results, stats, triplets),
        known_molecules_section(edges, molecule_names(keywords, edges), als_pmids),
        sample_section(triplets, {a["pmid"]: a["year"] for a in articles}, read_answers()),
        objective_3_section(edges, n_pre_2021),
        "The manual analysis of this report is in data/validation-notes.md.",
    ]
    VALIDATION_FILE.write_text("# Validation report\n\n" + "\n\n".join(sections) + "\n", encoding="utf-8")
    print(f"Report written to {VALIDATION_FILE}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true",
                        help="Overwrite data/validation.md (the Correct and Comment columns of section 4 are kept)")
    args = parser.parse_args()
    run(force=args.force)
