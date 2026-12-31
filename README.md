# Mechanism Knowledge Graph for ALS (gene-graph)

A pipeline that reads scientific abstracts about **neurodegenerative diseases** (Alzheimer, Parkinson,
Huntington…), pulls out "who is linked to whom" around **mechanisms of action**, and stores it as a
**knowledge graph**. The goal is **drug repurposing for ALS** (amyotrophic lateral sclerosis): finding
molecules that act on mechanisms known to matter in ALS, in articles about *other* diseases.

The graph is centered on 6 mechanisms, not on genes. Genes are no longer extracted.


## What is a knowledge graph?

A knowledge graph is a network of **things** (nodes) connected by **relationships** (arrows).

```
 [rapamycin] --activates--> [autophagy] --involved_in--> [Parkinson disease]
  (molecule)               (mechanism)                     (disease)
```

Read as sentences: *"Rapamycin activates autophagy. Autophagy is involved in Parkinson disease."*
Once many sentences like this are stored together, we can ask: **which molecules act on mechanisms
known to matter in ALS?**


## The graph model

**Nodes (3 types)**

| Type | What it is | Normalization |
|------|------------|---------------|
| `Mechanism` | Closed list of 6: autophagy, oxidative stress, excitotoxicity, neuroinflammation, axonal transport, TDP-43 proteinopathy | Any mechanism in an abstract is mapped to one of the 6 (e.g. *mitophagy* → autophagy, *ROS* → oxidative stress), otherwise ignored |
| `Disease` | Neurodegenerative diseases cited in the abstracts | One node per PubTator identifier (MeSH), named with its most frequent name |
| `Molecule` | Drugs and compounds cited in the abstracts | Same: one node per identifier, synonyms merged |

The list of mechanisms and the relations are defined in one place: `src/graph_model.py`.

**Edges (each one keeps the PMIDs that support it)**

| Relation | Direction | Meaning |
|----------|-----------|---------|
| `involved_in` | Mechanism → Disease | the mechanism takes part in the disease |
| `inhibits` | Molecule → Mechanism | reduces or blocks it (e.g. an antioxidant inhibits oxidative stress) |
| `activates` | Molecule → Mechanism | enhances, restores or triggers it (e.g. rapamycin activates autophagy) |
| `tested` | Molecule → Disease | pre-clinical or clinical study, with an outcome (positive, negative, inconclusive, ongoing) |
| `treatment` | Molecule → Disease | established treatment |

`activates` and `inhibits` describe the effect on the process itself. Oxidative stress, excitotoxicity,
neuroinflammation and TDP-43 proteinopathy are harmful: a molecule that boosts antioxidant defenses
*inhibits* oxidative stress; clearing TDP-43 aggregates *inhibits* TDP-43 proteinopathy. Autophagy and
axonal transport are protective: a molecule that restores them *activates* them.

**Evidence level.** Each supporting article also says in which model it shows the relation:
`human` (clinical or observational study), `in_vivo` (animals), `in_vitro` (cells, organoids),
`in_silico` (docking, network pharmacology) or `not_stated`. One article can support the same edge at
several levels. The edge keeps all the levels (`evidence_levels`) and shows the strongest one
(`evidence_level`). `n_articles` counts each article once.

**ALS is left out.** The goal is to find molecules in articles about *other* diseases, so articles
mainly about ALS are not downloaded, and any relation that mentions ALS is rejected.


## The pipeline

### Step 1: Download articles (`src/pubmed_extraction.py`)
- **What it does:** searches PubMed (the big database of medical papers) and downloads titles and abstracts.
- **Search symbols:** `AND` = both conditions; `OR` = either one; `NOT` = leave out; `*` = any ending
  (`autophag*` matches *autophagy*, *autophagic*…); `[MeSH]` = official topic label put on each paper;
  `[tiab]` = the word appears in the title or abstract; `hasabstract` = only papers with an abstract.
- **One query per mechanism.** Each query has 3 parts joined by `AND`:
  1. the **mechanism** (autophagy, oxidative stress, excitotoxicity, neuroinflammation,
     axonal transport or TDP-43 / TARDBP);
  2. a **drug effect** (inhibitor, activator, inducer, agonist, drug therapy);
  3. a **neurodegenerative disease**;

  `NOT` articles whose main topic is ALS (`[Majr]`), `NOT` reviews (`review[pt]`).
- **Equal quota:** each query keeps its 500 most relevant articles (3000 / 6 mechanisms), or all of them
  when it has fewer: axonal transport has fewer matching articles (about 130), so all of them are kept. With a single query, oxidative stress and autophagy filled the corpus and the
  mechanisms that matter most in ALS (TDP-43, excitotoxicity, axonal transport) were almost absent.
  An article found by several queries is downloaded once and keeps the list of its queries (`queries`).
- **Years:** 2005 to 2026, sorted by relevance. The publication-year slider of the app is used to rebuild the graph as it was before 2021 (evaluation against ClinicalTrials.gov).
- **Output:** `data/abstract.json`, and `data/pubmed_run.json` (each query, its number of PubMed matches
  and of articles kept, shown in `data/validation.md`)

### Step 2: Find the important words (`src/keyword_builder.py`)
- **What it does:** sends each abstract to **PubTator**, which highlights diseases and chemicals in the
  text and gives each one a standard ID (e.g. Parkinson disease is always `MESH:D010300`, whatever
  the wording). Genes, species, cell lines are ignored. Chemicals become `Molecule` nodes.
- Mechanisms are not tagged by PubTator: they are handled by the LLM in step 3.
- **Output:** `data/keywords.json`

### Step 3: Find the relationships (`src/associations_llm.py`)
- **What it does:** gives an **LLM** each abstract, its diseases and molecules, and the 6 mechanisms
  (with a description of what each one covers), and asks which of them are connected, how, and at
  which evidence level.
- **Prompt rules:** only results shown by this article (not cited from other studies); any compound used
  to create, induce or worsen a disease model, whatever its name (rotenone, MPTP, LPS… are only examples),
  and molecules that are part of the mechanism itself (ROS, ATP…) are never used as molecules; a molecule
  used only as an experimental tool or a positive control to switch a mechanism on or off (3-methyladenine,
  chloroquine, bafilomycin A1…) does not act on it: only molecules studied as a potential treatment are kept.
  For a formulation (nanoparticle, liposome, extract…), the molecule is its active compound, never the
  formulation itself.
- **Safety checks:** every answer is verified. IDs must come from the list (so an unknown mechanism is
  rejected), the types must fit the relation (a molecule cannot be `involved_in` a disease), and the
  sentence the LLM quotes as proof must really be in the abstract. Bad answers are thrown away.
  One exception: when the subject and object are reversed (a disease `involved_in` a mechanism), the
  pair is swapped back and the relation is kept, corrected rather than discarded.
  Relations that mention ALS are rejected too, and so are molecules and diseases without a PubTator
  identifier (`TEXT:` ids).
- **Normalization:** synonyms are merged across the whole corpus (one node per molecule or disease).
- **Output:** `data/association.json` (each relation comes with its PMIDs, proof sentences and evidence levels)

### Step 4: Store the graph (`neo4j/query_connection.py`)
- **What it does:** loads `association.json` into **Neo4j**. Each node gets the label `Entity` plus its
  type (`Mechanism`, `Disease` or `Molecule`).
- Use `--reset` to empty the database first (otherwise new data is added to the old one).

### Step 5: Explore it (`app.py`)
- **What it does:** a **Streamlit** web app that reads Neo4j. `app.py` is only the entry point; the pages
  are in `ui/` and the CSS in `ui/style.css`.
  - **Graph** page: an Obsidian-like force graph (force-graph + d3-force).
    Click a node to highlight it and its links.
  - **Table** page: all the relations of the selected years as a table, with their strongest evidence level. Click a row to
    see, for each article, the exact sentence, its year, its evidence level and the PubMed link.
  - The only filter (sidebar) is the publication years.

## How to run

```bash
pip install -r requirements.txt
```

Create a `.env` file (never commit it):

```
NCBI_EMAIL=...
NCBI_API_KEY=...        # optional
LLM_BASE_URL=https://openrouter.ai/api/v1
open_router_api_key=...   # OpenRouter key
LLM_MODEL=openai/gpt-oss-120b   # must support JSON mode
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=...
```

From the project root:

```bash
python -m src.pubmed_extraction --limit 20   # without --limit: up to 3000 articles
python -m src.keyword_builder
python -m src.associations_llm               # LLM set in .env, 10 articles sent at a time
python -m src.drug_phase                     # clinical phase of each molecule from ChEMBL
python neo4j/query_connection.py --reset     # --reset empties Neo4j first
python -m src.validation                     # writes data/validation.md (--force to overwrite it)
streamlit run app.py
```

Run `src.validation` last, after the pipeline and `src.drug_phase`. It also queries ClinicalTrials.gov
(answers cached in `data/clinical_trials.json`) for objective 3: are the top candidates found with the
articles published before 2021 tested in ALS clinical trials from 2021 more often than random molecules of the graph?
Both are approved drugs (ChEMBL max_phase 4) of the pre-2021 graph. Trials are searched with the graph name and the
ChEMBL preferred name.

The LLM has no command-line option: change it with `LLM_BASE_URL`, `open_router_api_key` and `LLM_MODEL` in `.env`.

To run the tests (pure functions only: no network, no LLM, no Neo4j):

```bash
python -m pytest
```

The scripts resume where they stopped. To start from scratch, move the old files out of `data/`
(or use `--force` on steps 1 to 3).
