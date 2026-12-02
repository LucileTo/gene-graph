# Changes to make: new LLM extraction logic

## Scope (read first)
- The pipeline already works. Make ONLY the changes listed below, in the files listed below.
- Do not refactor, rename, reorder or reformat anything else. Do not touch other files.
- Do not run the pipeline (no PubMed download, no LLM extraction, no Neo4j load): I will run it myself.
- Follow `CLAUDE.md` for code style.


## 1. `src/pubmed_extraction.py`

In `QUERY`, only two edits:
1. Add the TDP-43 terms at the end of the mechanism block (after `"axonal transport"[tiab]`):
   `OR "TDP-43"[tiab] OR TARDBP[tiab]`
2. Replace the whole ALS exclusion
   `NOT ("Amyotrophic Lateral Sclerosis"[MeSH] OR "amyotrophic lateral sclerosis"[tiab] OR "motor neuron disease"[tiab])`
   with
   `NOT "Amyotrophic Lateral Sclerosis"[Majr] NOT review[pt]`

Update the comment above `QUERY`: "the 6 mechanisms x a drug effect x neurodegenerative diseases, ALS as major topic and reviews excluded".


## 2. `src/graph_model.py`

1. `MECHANISMS`: add this entry at the end:
```python
    "MECH:tdp43_proteinopathy": (
        "TDP-43 proteinopathy",
        "TDP-43 aggregation, cytoplasmic mislocalization of TDP-43, TDP-43 hyperphosphorylation, "
        "loss of nuclear TDP-43 function (cryptic exon inclusion, e.g. STMN2, UNC13A), TARDBP"),
```
2. `MECHANISMS["MECH:oxidative_stress"]`: in the description, replace
   `antioxidant defenses (Nrf2, glutathione, SOD activity)` with `loss of antioxidant defenses (Nrf2, glutathione, SOD)`.
3. `RELATIONS`: delete the `induces` and `agonist_of` lines.
4. Delete `ALS_NAME` and `ALS_RELATION`. Keep `ALS_ID`. Update the comment above `ALS_ID`: "ALS is excluded from the graph: relations that mention it are rejected".
5. Header comment: replace "ALS node" with "ALS id".


## 3. `src/associations_llm.py`

### 3.1 Import
Remove `ALS_NAME` and `ALS_RELATION` from the `graph_model` import.

### 3.2 Prompt (`PROMPT`)
- Set `PROMPT_VERSION = "v3-evidence-levels"`.
- Remove the number of mechanisms everywhere so it never goes stale: "the 5 Mechanism entities of a CLOSED list" -> "the Mechanism entities of a CLOSED list"; "to one of the 5 Mechanism entities" -> "to one of the Mechanism entities"; "If a mechanism fits none of the 5" -> "If a mechanism fits none of them".
- In ALLOWED RELATIONS: delete the `induces` and `agonist_of` lines. Change the `activates` example to: `(e.g. a drug that restores axonal transport, rapamycin induces autophagy)`.
- Add these rules at the end of STRICT RULES (after rule 7, numbered 8 to 11):
```
8. "activates" and "inhibits" always refer to the mechanism as a harmful process, as described in its "covers" field. A molecule that boosts antioxidant defenses (e.g. activates Nrf2) INHIBITS oxidative stress. An anti-inflammatory effect INHIBITS neuroinflammation. Clearing TDP-43 aggregates or restoring nuclear TDP-43 INHIBITS TDP-43 proteinopathy.
9. Never use as a molecule a toxin or inducer used to create a disease model (e.g. rotenone, MPTP, 6-OHDA, LPS, kainate, H2O2, scopolamine), nor an endogenous molecule that is part of the mechanism itself (e.g. ROS, nitric oxide, ATP). Example: "X attenuated rotenone-induced oxidative stress" gives only "X inhibits oxidative stress".
10. "evidence_level": the model in which THIS article shows the relation: "in_silico" (docking, network pharmacology), "in_vitro" (cell lines, primary cultures, organoids), "in_vivo" (any animal), "human" (clinical trial or observational study), "not_stated" (the text does not say). If the same relation is shown at several levels, return one relation per level, each with its own evidence sentence. Do not extract results only cited from other studies.
11. "tested" is never "in_silico". "treatment" is always "human".
```
- In the OUTPUT format: change the relation line to `"relation": "involved_in | inhibits | activates | tested | treatment"` and add, after the `"outcome"` line:
  `"evidence_level": "in_silico | in_vitro | in_vivo | human | not_stated"`

### 3.3 Pydantic
Add, next to `Outcome`:
```python
# Ordered from the strongest to the weakest
class EvidenceLevel(str, Enum):
    HUMAN = "human"
    IN_VIVO = "in_vivo"
    IN_VITRO = "in_vitro"
    IN_SILICO = "in_silico"
    NOT_STATED = "not_stated"
```
Add the field `evidence_level: EvidenceLevel` to `ExtractedRelation` (after `outcome`). Nothing else changes in the validators.

### 3.4 `check_relation`
Rename the rejection reason `"als_is_added_manually"` to `"als_excluded"`. Nothing else.

### 3.5 `merge_triplets`
Goal: the same relation shown at two levels in the same article (e.g. in vitro and in vivo) must keep both entries. Only the same relation at the same level in the same article is a duplicate. The group key `(subject, relation, object, negated)` does not change.
1. In the new group dict, add `"evidence_levels": []`.
2. Replace
```python
        if t["pmid"] in group["pmids"]:
            continue  # same relation twice in the same abstract
```
   with
```python
        if (t["pmid"], t["evidence_level"]) in zip(group["pmids"], group["evidence_levels"]):
            continue  # same relation at the same level in the same abstract
```
3. Append `t["evidence_level"]` to `group["evidence_levels"]` together with the other appends.
4. In the returned dict:
   - `"n_articles": len(set(g["pmids"]))` (an article showing the effect at two levels counts once);
   - add `"evidence_level": best_evidence_level(g["evidence_levels"]),` after `"outcome"`;
   - add `"evidence_levels": g["evidence_levels"],` after `"outcomes"`.
5. Add this function above `merge_triplets`:
```python
# Strongest level of an edge, only used for display
def best_evidence_level(levels: list) -> str:
    order = [level.value for level in EvidenceLevel]
    return min(levels, key=order.index)
```

### 3.6 ALS manual edges
Delete the function `als_edges()` and the line `associations += als_edges()` in `save()`.


## 4. `neo4j/query_connection.py`

In `edge_properties`, add two keys:
```python
        "evidence_level": item.get("evidence_level"),
        "evidence_levels": [level or "" for level in item.get("evidence_levels", [])],
```
Nothing else (negated relations stay filtered out).


## 5. `ui/common.py`

1. In `load_data`: add `r.evidence_level AS evidence_level, r.evidence_levels AS evidence_levels` to the query, add `"evidence_level"` and `"evidence_levels"` to `columns`, and add `"evidence_levels"` to the tuple of list columns.
2. Replace
```python
    # The manual edges (fictive ALS node) are not shown
    filtered = relations[in_years & (relations["source"] != "manual")]
```
   with
```python
    filtered = relations[in_years]
```


## 6. `ui/table.py`

1. In `columns`, add `"evidence_level"` after `"n_articles"`.
2. In the evidence list, show the level of each entry: zip `row["evidence_levels"]` with the other lists and add it next to the year, e.g. `({year}, {level})`.


## 7. `CLAUDE.md`

Translate it into English, without changing its rules, except one: in the "Language" section, remove the exception that allows user-facing text in French. Everything in the repository is in English (code, comments, UI, prints, file names).