# Validation notes

Manual analysis of data/validation.md. Written by hand: src/validation.py never writes nor reads this file.

## 4. Manual check sample

A relation is marked **yes** when the extraction faithfully represents what the cited sentence asserts. Where that sentence is itself weak — a background enumeration, a vague disease term, a premise rather than a result — the comment is tagged **Source limitation** and the verdict stays yes: the criterion is the quality of the extraction, not the quality of the literature. Comments tagged **Extraction defect** are errors of the pipeline itself.

**23 yes, 4 partly, 3 no**: 6 extraction defects (rows 4, 11, 18, 20, 21, 30), 1 retracted source (row 7), and 8 faithful extractions of weak source statements (rows 3, 5, 15, 16, 19, 25, 28, 29). All 30 evidence sentences are verbatim from their abstract, and no relation has an inverted direction.

## 5. Objective 3: pre-2021 candidates and later ALS clinical trials

### Verification of the deciding trials

The headline comparison rests on only three molecules: the ones with no ALS trial before 2021 but at least one from 2021. Each of their trial records was opened on ClinicalTrials.gov (25 Dec 2026) and checked for whether the molecule is an actual intervention rather than an incidental mention.

| Molecule | NCT | Verdict | Why |
| --- | --- | --- | --- |
| Dexamethasone | [NCT07539662](https://clinicaltrials.gov/study/NCT07539662) | **false positive** | Umbilical cord blood transplantation for ALS. Every intervention is a `PROCEDURE`; dexamethasone 5 mg appears only as premedication 30 min before the cord blood infusion. There is no dexamethasone arm. |
| Melatonin | [NCT06429059](https://clinicaltrials.gov/study/NCT06429059) | **true positive** | ROAR-DIGAP (Duke, phase 2, randomised, n = 50, completed). Melatonin is a `DRUG` intervention with its own arm, "Impaired Autophagy and Axonal Transport", in an ALS trial. |
| Olive Oil | [NCT07178067](https://clinicaltrials.gov/study/NCT07178067) | **false positive** | Observational study of short-chain fatty acids; the intervention is "Mediterranean diet" (type `OTHER`). Olive oil appears only inside the description of that diet. |
| Olive Oil | [NCT07625605](https://clinicaltrials.gov/study/NCT07625605) | **false positive** | MIND diet feasibility study; the intervention is "The MIND diet" (type `BEHAVIORAL`). Olive oil is one of ten food categories and a material handed to participants, and the record states that daily olive oil measures were not collected. |

Three of the four deciding trials are false matches, all of the kind the name search was expected to produce: the molecule occurs somewhere in the record but is not what the trial tests.

### Result, before and after verification

| | Top 30 | Random | Fisher two-sided | one-sided |
| --- | --- | --- | --- | --- |
| Name search alone | 2 / 15 (13.3%) | 1 / 25 (4.0%) | p = 0.545 | p = 0.312 |
| **After verification** | **1 / 15 (6.7%)** | **0 / 25 (0.0%)** | **p = 0.375** | **p = 0.375** |

**Neither version is statistically significant.** The comparison rests on one molecule against none, so objective 3 does not support a claim that the ranking enriches for molecules later taken into ALS trials. What it does support is that the enrichment, if any, is too small for 30 + 30 molecules to detect. Reporting the figure without the test would overstate it; the p-values above replace the values computed outside the repository, which should not be cited.

Two consequences for the method:

- The name search must be replaced by a filter on the structured `interventions` field of the API: keep a trial only when the molecule appears as an intervention `name` of type `DRUG`, not when it appears anywhere in the record. **Fix pending.**
- The same flaw affects the "trials before 2021" column, which was built the same way and was not verified. A false match there wrongly removes a molecule from the denominator, so both denominators (15 and 25) are themselves uncertain. The molecules most exposed are those with generic, food or endogenous names: in the top 30, Vitamin E (3 trials), Caffeine (3), Acetylcysteine (2), Melatonin (1), Testosterone (1); in the random list, Cysteine (3), Olive Oil (2), Vitamin D (2). 139 trial records in total would need the same check.

One incidental observation worth the discussion: NCT06429059, the single confirmed hit, stratifies ALS patients into neuroinflammation, oxidative stress, impaired autophagy and axonal transport, and mitochondrial dysfunction, and assigns a different compound to each. Four of those five categories are the mechanisms of this graph, chosen independently. That a 2024 ALS trial organises itself the same way is external support for the mechanism schema, independent of anything this pipeline computed.
