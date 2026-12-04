# Downloads the PubMed abstracts matching one query per mechanism into data/abstract.json.

import argparse
import html
import json
import logging
import os
import re
import warnings
from collections import defaultdict
from datetime import date
from pathlib import Path

from Bio import Entrez
from dotenv import load_dotenv
from tqdm import tqdm

ROOT = Path(__file__).resolve().parent.parent
ABSTRACT_FILE = ROOT / "data" / "abstract.json"
# Queries, date range, number of PubMed matches and run date, read by src/validation.py
PUBMED_RUN_FILE = ROOT / "data" / "pubmed_run.json"
load_dotenv(ROOT / ".env")

# Mechanism part of the PubMed query of each mechanism of MECHANISMS (graph_model.py)
MECHANISM_TERMS = {
    "MECH:autophagy": '"Autophagy"[MeSH] OR autophag*[tiab]',
    "MECH:oxidative_stress": '"Oxidative Stress"[MeSH] OR "oxidative stress"[tiab]',
    "MECH:excitotoxicity": 'excitotoxic*[tiab]',
    "MECH:neuroinflammation": 'neuroinflammat*[tiab]',
    "MECH:axonal_transport": '"Axonal Transport"[MeSH] OR "axonal transport"[tiab]',
    "MECH:tdp43_proteinopathy": '"TDP-43 Proteinopathies"[MeSH] OR "TDP-43"[tiab] OR TARDBP[tiab]',
}

# One query per mechanism: the mechanism x a drug effect x neurodegenerative diseases, ALS as major topic and reviews excluded
QUERY_TEMPLATE = (
    '(({mechanism}) '
    'AND (inhibitor*[tiab] OR activator*[tiab] OR inducer*[tiab] OR agonist*[tiab] '
    'OR "drug therapy"[Subheading] OR "Drug Therapy"[MeSH]) '
    'AND ("Neurodegenerative Diseases"[MeSH] OR neurodegenerat*[tiab])) '
    'NOT "Amyotrophic Lateral Sclerosis"[Majr] NOT review[pt] '
    'AND hasabstract'
)
QUERIES = {mechanism_id: QUERY_TEMPLATE.format(mechanism=terms) for mechanism_id, terms in MECHANISM_TERMS.items()}

MIN_DATE, MAX_DATE = "2005", "2026"
MAX_ARTICLES = 2000  # split equally between the mechanism queries
SORT = "relevance"  # or "pub_date" (very recent articles are often not yet in PubTator3)
BATCH_SIZE = 200

logger = logging.getLogger("pubmed_extraction")


def configure_entrez() -> None:
    # Biopython handles the NCBI rate limit and retries by itself
    Entrez.email = os.getenv("NCBI_EMAIL", "").strip() or None
    Entrez.api_key = os.getenv("NCBI_API_KEY", "").strip() or None
    Entrez.max_tries = 5
    if not Entrez.email:
        warnings.filterwarnings("ignore", message=r"\s*Email address is not specified")
        logger.warning("NCBI_EMAIL is empty in .env (recommended by NCBI).")


def parse_article(article: dict) -> dict:
    citation = article["MedlineCitation"]
    art = citation["Article"]

    # Structured abstracts have labelled parts (BACKGROUND, METHODS...)
    parts = []
    for section in art.get("Abstract", {}).get("AbstractText", []):
        label = getattr(section, "attributes", {}).get("Label")
        parts.append(f"{label}: {section}" if label else str(section))

    pub_date = art["Journal"]["JournalIssue"]["PubDate"]
    year = pub_date.get("Year") or str(pub_date.get("MedlineDate", ""))[:4]

    return {
        "pmid": str(citation["PMID"]),
        "title": clean_text(art.get("ArticleTitle", "")),
        "abstract": clean_text("\n".join(parts)),
        "year": int(year) if year.isdigit() else None,
        "mesh_terms": [str(h["DescriptorName"]) for h in citation.get("MeshHeadingList", [])],
    }


# Removes the HTML tags kept by PubMed (<i>in vivo</i> -> in vivo)
def clean_text(text) -> str:
    return html.unescape(re.sub(r"</?(i|b|u|sub|sup)>", "", str(text))).strip()


def run(limit: int | None = None, force: bool = False) -> None:
    configure_entrez()
    articles = [] if force or not ABSTRACT_FILE.exists() else json.loads(ABSTRACT_FILE.read_text("utf-8"))

    # 1. esearch: the most relevant PMIDs of each mechanism query
    quota = (limit or MAX_ARTICLES) // len(QUERIES)
    queries_by_pmid = defaultdict(list)  # pmid -> ids of the mechanisms whose query found it
    pubmed_run = {"min_date": MIN_DATE, "max_date": MAX_DATE, "run_date": date.today().isoformat(), "queries": {}}
    for mechanism_id, query in QUERIES.items():
        handle = Entrez.esearch(db="pubmed", term=query, mindate=MIN_DATE, maxdate=MAX_DATE,
                                datetype="pdat", retmax=quota, sort=SORT)
        result = Entrez.read(handle)
        for pmid in result["IdList"]:
            queries_by_pmid[pmid].append(mechanism_id)
        pubmed_run["queries"][mechanism_id] = {"query": query, "total_count": int(result["Count"]),
                                               "kept": len(result["IdList"])}
        logger.info("%s: %s articles match the query, keeping %d.", mechanism_id, result["Count"], len(result["IdList"]))

    # Articles already downloaded get the queries of this run
    for article in articles:
        if article["pmid"] in queries_by_pmid:
            article["queries"] = queries_by_pmid[article["pmid"]]
    done = {a["pmid"] for a in articles}
    to_fetch = [p for p in queries_by_pmid if p not in done]
    logger.info("%d distinct articles, %d already downloaded, %d to fetch.",
                len(queries_by_pmid), len(queries_by_pmid) - len(to_fetch), len(to_fetch))

    # 2. efetch: download the articles by batches
    ABSTRACT_FILE.parent.mkdir(exist_ok=True)
    PUBMED_RUN_FILE.write_text(json.dumps(pubmed_run, indent=1), encoding="utf-8")
    for start in tqdm(range(0, len(to_fetch), BATCH_SIZE), desc="PubMed", unit="batch"):
        handle = Entrez.efetch(db="pubmed", id=",".join(to_fetch[start:start + BATCH_SIZE]),
                               rettype="abstract", retmode="xml")
        batch = [parse_article(a) for a in Entrez.read(handle)["PubmedArticle"]]
        articles += [{**a, "queries": queries_by_pmid[a["pmid"]]} for a in batch if a["abstract"]]
        ABSTRACT_FILE.write_text(json.dumps(articles, ensure_ascii=False, indent=1), encoding="utf-8")
    logger.info("%d articles saved in %s", len(articles), ABSTRACT_FILE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help=f"Max number of articles, split between the mechanisms (default: {MAX_ARTICLES})")
    parser.add_argument("--force", action="store_true", help="Download all articles again")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-7s | %(message)s",
                        datefmt="%H:%M:%S")
    run(limit=args.limit, force=args.force)
