# Validation report

## 1. Pipeline

PubMed queries, one per mechanism (an article found by several queries is downloaded once):

| Mechanism | Articles on PubMed | Articles kept | Query |
| --- | --- | --- | --- |
| autophagy | 2414 | 500 | `(("Autophagy"[MeSH] OR autophag*[tiab]) AND (inhibitor*[tiab] OR activator*[tiab] OR inducer*[tiab] OR agonist*[tiab] OR "drug therapy"[Subheading] OR "Drug Therapy"[MeSH]) AND ("Neurodegenerative Diseases"[MeSH] OR neurodegenerat*[tiab])) NOT "Amyotrophic Lateral Sclerosis"[Majr] NOT review[pt] AND hasabstract` |
| oxidative stress | 7448 | 500 | `(("Oxidative Stress"[MeSH] OR "oxidative stress"[tiab]) AND (inhibitor*[tiab] OR activator*[tiab] OR inducer*[tiab] OR agonist*[tiab] OR "drug therapy"[Subheading] OR "Drug Therapy"[MeSH]) AND ("Neurodegenerative Diseases"[MeSH] OR neurodegenerat*[tiab])) NOT "Amyotrophic Lateral Sclerosis"[Majr] NOT review[pt] AND hasabstract` |
| excitotoxicity | 978 | 500 | `((excitotoxic*[tiab]) AND (inhibitor*[tiab] OR activator*[tiab] OR inducer*[tiab] OR agonist*[tiab] OR "drug therapy"[Subheading] OR "Drug Therapy"[MeSH]) AND ("Neurodegenerative Diseases"[MeSH] OR neurodegenerat*[tiab])) NOT "Amyotrophic Lateral Sclerosis"[Majr] NOT review[pt] AND hasabstract` |
| neuroinflammation | 6453 | 500 | `((neuroinflammat*[tiab]) AND (inhibitor*[tiab] OR activator*[tiab] OR inducer*[tiab] OR agonist*[tiab] OR "drug therapy"[Subheading] OR "Drug Therapy"[MeSH]) AND ("Neurodegenerative Diseases"[MeSH] OR neurodegenerat*[tiab])) NOT "Amyotrophic Lateral Sclerosis"[Majr] NOT review[pt] AND hasabstract` |
| axonal transport | 133 | 133 | `(("Axonal Transport"[MeSH] OR "axonal transport"[tiab]) AND (inhibitor*[tiab] OR activator*[tiab] OR inducer*[tiab] OR agonist*[tiab] OR "drug therapy"[Subheading] OR "Drug Therapy"[MeSH]) AND ("Neurodegenerative Diseases"[MeSH] OR neurodegenerat*[tiab])) NOT "Amyotrophic Lateral Sclerosis"[Majr] NOT review[pt] AND hasabstract` |
| TDP-43 proteinopathy | 606 | 500 | `(("TDP-43 Proteinopathies"[MeSH] OR "TDP-43"[tiab] OR TARDBP[tiab]) AND (inhibitor*[tiab] OR activator*[tiab] OR inducer*[tiab] OR agonist*[tiab] OR "drug therapy"[Subheading] OR "Drug Therapy"[MeSH]) AND ("Neurodegenerative Diseases"[MeSH] OR neurodegenerat*[tiab])) NOT "Amyotrophic Lateral Sclerosis"[Majr] NOT review[pt] AND hasabstract` |

| Step | Value |
| --- | --- |
| Date range | 2005 to 2026 |
| Articles downloaded | 2489 |
| Downloaded articles mentioning ALS | 299 |
| Articles published before 2021 | 1402 |
| Articles annotated by PubTator | 2480 |
| Articles sent to the LLM | 2455 |
| Articles skipped (no entity) | 24 |
| Articles in error | 1 |
| LLM model | openai/gpt-oss-120b |
| Prompt version | v6-model-toxins-formulations |
| PubMed run date | 2026-12-05 |

## 2. LLM extraction statistics

One relation = one relation extracted by the LLM from one article. Nodes are counted in the merged graph.

| Relations | Count |
| --- | --- |
| Accepted | 4953 |
| Rejected | 1387 |
| Negated (accepted, not loaded in the graph) | 20 |

### Rejection reasons

| Reason | Count |
| --- | --- |
| unnormalized_entity | 1049 |
| als_excluded | 202 |
| evidence_not_found | 61 |
| wrong_entity_types | 53 |
| unknown_entity | 16 |
| self_relation | 6 |

### Accepted relations by type

| Relation | Count |
| --- | --- |
| involved_in | 1907 |
| inhibits | 1371 |
| tested | 1166 |
| activates | 462 |
| treatment | 47 |

### Accepted relations by evidence level

| Evidence level | Count |
| --- | --- |
| in_vivo | 2474 |
| not_stated | 1366 |
| in_vitro | 874 |
| human | 222 |
| in_silico | 17 |

### Accepted relations by certainty

| Certainty | Count |
| --- | --- |
| established | 4384 |
| suggested | 569 |

### Nodes by type

| Type | Count |
| --- | --- |
| Molecule | 865 |
| Disease | 97 |
| Mechanism | 6 |

## 3. Known ALS molecules

Does the graph rediscover molecules already known in ALS, from the literature on other diseases? Searched by MeSH id (KNOWN_ALS_MOLECULES in src/graph_model.py), or else by name, case-insensitive, including the mentions found by PubTator. "Beneficial direction" follows the order of the mechanisms. "Candidate" = at least one effect on a mechanism in the beneficial direction. "Articles mentioning ALS" counts the supporting articles with ALS or motor neuron disease in their MeSH terms, title or abstract, or an ALS entity found by PubTator.

| Molecule | Found | Candidate | Mechanisms | Beneficial direction in ALS | Articles | Articles mentioning ALS |
| --- | --- | --- | --- | --- | --- | --- |
| riluzole | yes | yes | inhibits excitotoxicity; inhibits TDP-43 proteinopathy; inhibits neuroinflammation | yes; yes; yes | 10 | 6 |
| edaravone | yes | yes | inhibits oxidative stress; inhibits neuroinflammation | yes; yes | 5 | 2 |
| sodium phenylbutyrate | yes | no |  |  | 1 | 1 |
| tauroursodeoxycholic acid | yes | yes | activates autophagy; inhibits neuroinflammation | yes; yes | 2 | 0 |
| masitinib | yes | yes | inhibits neuroinflammation | yes | 1 | 0 |
| ibudilast | yes | yes | inhibits neuroinflammation; activates axonal transport; activates autophagy; inhibits TDP-43 proteinopathy | yes; yes; yes; yes | 2 | 1 |
| sirolimus | yes | yes | activates autophagy; inhibits neuroinflammation; inhibits oxidative stress; inhibits TDP-43 proteinopathy | yes; yes; yes; yes | 36 | 4 |
| lithium | yes | yes | activates autophagy; activates autophagy; inhibits oxidative stress; inhibits excitotoxicity; inhibits excitotoxicity | yes; yes; yes; yes; yes | 13 | 0 |
| ceftriaxone | yes | yes | inhibits excitotoxicity | yes | 4 | 0 |
| minocycline | yes | yes | inhibits oxidative stress; inhibits neuroinflammation; activates axonal transport | yes; yes; yes | 10 | 2 |
| memantine | yes | yes | inhibits oxidative stress; inhibits excitotoxicity; inhibits neuroinflammation | yes; yes; yes | 42 | 0 |
| coenzyme Q10 | yes | yes | activates autophagy; inhibits oxidative stress; inhibits oxidative stress | yes; yes; yes | 7 | 1 |
| pioglitazone | yes | yes | inhibits oxidative stress; inhibits neuroinflammation | yes; yes | 4 | 0 |
| tamoxifen | yes | yes | activates autophagy | yes | 2 | 1 |
| dexpramipexole | found by name | yes | activates autophagy; inhibits neuroinflammation; inhibits oxidative stress | yes; yes; yes | 11 | 0 |
| creatine | yes | yes | inhibits excitotoxicity; inhibits oxidative stress; inhibits neuroinflammation | yes; yes; yes | 4 | 1 |
| vitamin E | yes | yes | inhibits oxidative stress; inhibits oxidative stress; inhibits neuroinflammation | yes; yes; yes | 10 | 0 |
| celecoxib | yes | yes | inhibits neuroinflammation | yes | 2 | 1 |
| talampanel | no | no |  |  | 0 | 0 |
| methylcobalamin | no | no |  |  | 0 | 0 |

**17 / 20 found as candidates (beneficial direction)**

18 / 20 present in the graph

## 4. Manual check sample

30 relations drawn at random (seed 42) among the relations accepted per article.

| # | PMID | Year | Subject | Relation | Object | Evidence level | Evidence sentence | Correct (yes / partly / no) | Comment |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | [24938171](https://pubmed.ncbi.nlm.nih.gov/24938171/) | 2014 | Caffeine | activates | autophagy | in_vitro | The protein expression of the autophagosomal marker, LC3‑II, was increased by caffeine in a dose‑dependent manner, and the autophagy induced by caffeine protected the neuronal cells against PrP(106‑126)‑induced cell death. | yes | Measured result; autophagy confirmed by reversal with 3-MA and wortmannin. |
| 2 | [34199295](https://pubmed.ncbi.nlm.nih.gov/34199295/) | 2021 | butylidenephthalide | activates | autophagy | in_vivo | n-BP-promoted autophagy protected the loss of Purkinje cell in the cerebellum that regulates the network associated with motor functions. | yes | Measured result; autophagy confirmed by reversal with Bafilomycin A1 and wortmannin. |
| 3 | [27230386](https://pubmed.ncbi.nlm.nih.gov/27230386/) | 2016 | oxidative stress | involved_in | Alzheimer Disease | not_stated | Alzheimer's disease is a multifactorial disease that is characterized mainly by Amyloid-beta (A-beta) deposits, cholinergic deficit and extensive metal (copper, iron)-induced oxidative stress. | yes | **Source limitation** — background sentence restating established knowledge rather than a finding of this paper. Faithful extraction, `not_stated` correct. |
| 4 | [37658797](https://pubmed.ncbi.nlm.nih.gov/37658797/) | 2024 | naringin | inhibits | oxidative stress | in_vivo | The neuro-protective effect of Citrus trifoliata extract was achieved through the antioxidant and anti-inflammatory activities of its flavonoids, particularly hesperidin and naringin. | partly | **Extraction defect** — only the extract was administered (rats, 50 and 100 mg/kg); naringin is an authors' inference. The extract-level relation, with the correct result sentence, was extracted but rejected as `unnormalized_entity`.  extract-level relation, with the correct result sentence, was extracted but rejected as unnormalized_entity. |
| 5 | [31430865](https://pubmed.ncbi.nlm.nih.gov/31430865/) | 2019 | neuroinflammation | involved_in | Parkinson Disease | not_stated | These conditions lead to neuronal cell death in aging-related neurodegenerative disorders such as Alzheimer's disease (AD) and Parkinson's disease. | yes | **Source limitation** — Parkinson Disease appears only in a background enumeration and the study is a d-galactose AD-like model with no Parkinson data. Faithful to the sentence, which does assert the relation. |
| 6 | [40316879](https://pubmed.ncbi.nlm.nih.gov/40316879/) | 2025 | Docosahexaenoic Acids | inhibits | oxidative stress | in_vitro | DHA treatment reduced PAD4 expression, enhanced autophagy-related gene expression, and attenuated inflammatory and oxidative stress markers. | yes | Measured result in an in vitro AD model. |
| 7 | [31180515](https://pubmed.ncbi.nlm.nih.gov/31180515/) | 2019 | autophagy | involved_in | Parkinson Disease | in_vitro | Furthermore, the results suggested that the underlying mechanism for the SAL-induced protection of PD model neurons may involve the preservation of autophagy, which attenuates the phosphorylation of alpha-syn in neurons predominantly via mTOR/p70S6K, and is independent of the PI3K/Akt signaling pathway. | no | **Retracted source** — Europe PMC lists the article as a Retracted Publication (retraction in Mol Med Rep 2027;35(1):14, doi 10.3892/mmr.2026.14072); Crossref carries no notice yet. The extraction itself is correct. Dropping the article removes two sole-source edges and the rhodioloside node; no presented candidate changes, as rhodioloside has no ChEMBL id. |
| 8 | [36379926](https://pubmed.ncbi.nlm.nih.gov/36379926/) | 2022 | neuroinflammation | involved_in | Glaucoma | in_vivo | Peptains block RGC somal and axonal damage and neuroinflammation in animal models of glaucoma. | yes | Measured in mouse ocular hypertension models; glial activation and neuroinflammation quantified. |
| 9 | [40619245](https://pubmed.ncbi.nlm.nih.gov/40619245/) | 2025 | PNU-282987 | tested | Alzheimer Disease | in_vivo | PNU282987 injection reduced Abeta accumulation in the brain of a mouse model. | yes | PNU282987 correctly normalised to PNU-282987; the cited sentence is the study's in vivo arm. |
| 10 | [41571758](https://pubmed.ncbi.nlm.nih.gov/41571758/) | 2026 | TDP-43 proteinopathy | involved_in | Neurodegenerative Diseases | not_stated | TDP-43 proteinopathies, such as amyotrophic lateral sclerosis (ALS) and frontotemporal dementia (FTD), are marked by the pathological cytoplasmic accumulation of TAR DNA-binding protein 43 (TDP-43), leading to progressive neuronal dysfunction and degeneration. | yes | The ALS filter worked as designed on this article: from this same sentence `--> Amyotrophic Lateral Sclerosis` was rejected (`als_excluded`) while `--> Frontotemporal Dementia` was kept. |
| 11 | [26930443](https://pubmed.ncbi.nlm.nih.gov/26930443/) | 2016 | neuroinflammation | involved_in | Neuroinflammatory Diseases | in_vivo | The lesion was accompanied by severe and progressive neuroinflammation | no | **Extraction defect** — tautological pair: the object node is the subject word re-mapped to a disease id, and the abstract never says "neuroinflammatory disease". The `self_relation` check missed it because the strings differ.  because the strings differ. |
| 12 | [37494840](https://pubmed.ncbi.nlm.nih.gov/37494840/) | 2023 | autophagy | involved_in | Tauopathies | in_vivo | clemastine fumarate indeed triggered autophagy and promoted the degradation of Tau protein | yes | Measured in hTau mice; autophagy confirmed by reversal with chloroquine. |
| 13 | [31783699](https://pubmed.ncbi.nlm.nih.gov/31783699/) | 2019 | Verapamil | tested | CLN3 disease | in_vitro | Follow-up analysis on fluspirilene, nicardipine, and verapamil, in particular, confirmed activity in reducing GFP-LC3 vesicle burden, while also demonstrating activity in normalizing lysosomal positioning and, for verapamil, in promoting storage material clearance in CLN3 disease neuronal cells. | yes | Verapamil named explicitly, with confirmed activity in CLN3 disease neuronal cells. |
| 14 | [32568105](https://pubmed.ncbi.nlm.nih.gov/32568105/) | 2020 | fasudil | tested | Parkinson Disease | in_vivo | treatment with Fasudil (5 mg/kg rat weight/day) for 8 weeks significantly improved the motor deficits in the Cylinder and Rotarod tests. | yes | Measured result: 5 mg/kg/day for 8 weeks, motor deficits improved in the Cylinder and Rotarod tests. |
| 15 | [27055779](https://pubmed.ncbi.nlm.nih.gov/27055779/) | 2017 | oxidative stress | involved_in | Neurodegenerative Diseases | not_stated | oxidative stress is the cause of neurodegeneration in numerous neurodegenerative or inflammatory disease situations. | yes | **Source limitation** — background premise. The paper's own conclusion is negative (inhibiting beta-oxidation is not a useful way to lower oxidative stress), which does not affect this relation. |
| 16 | [24266731](https://pubmed.ncbi.nlm.nih.gov/24266731/) | 2013 | oxidative stress | involved_in | Neurodegenerative Diseases | in_vivo | Here, we report the in vivo characteristics of custom-synthesized cerium oxide nanoparticles (CeNPs) in an animal model of immunological and free-radical mediated oxidative injury leading to neurodegenerative disease. | yes | **Source limitation** — the animal model is murine multiple sclerosis, which the authors themselves describe as oxidative injury "leading to neurodegenerative disease". The generic node is faithful to the sentence. |
| 17 | [41520885](https://pubmed.ncbi.nlm.nih.gov/41520885/) | 2026 | swertisin | inhibits | neuroinflammation | in_vivo | Swertisin improved learning and memory in 5XFAD mice while reducing Abeta deposition and neuroinflammation. | yes | Measured in 5XFAD mice. |
| 18 | [25624003](https://pubmed.ncbi.nlm.nih.gov/25624003/) | 2015 | binimetinib | tested | Frontotemporal Lobar Degeneration | in_vitro | In this work, we have investigated the effects of PGRN enhancers drugs and ERK1/2 inhibitors, in these cellular models of PGRN-deficient FTLD. | partly | **Extraction defect** — the cited sentence names no molecule, only "PGRN enhancers drugs and ERK1/2 inhibitors". Binimetinib appears in the next sentence, and the TDP-43 result was obtained with selumetinib. The MEK162 to binimetinib normalisation is itself correct. |
| 19 | [27695292](https://pubmed.ncbi.nlm.nih.gov/27695292/) | 2016 | autophagy | involved_in | Nerve Degeneration | in_vitro | Autophagic clearance of the insoluble aggregates demonstrated the feasibility of OC-13 in alleviating neuronal disorders because of expanded glutamine stretches. | yes | **Source limitation** — the authors say only "neuronal disorders"; no more precise disease was available to map. Relation and evidence level correct. |
| 20 | [39589168](https://pubmed.ncbi.nlm.nih.gov/39589168/) | 2026 | axonal transport | involved_in | Glaucoma | in_vivo | Glaucoma directly impairs retinal ganglion cells and their axons, leading to axonal transport dysfuntion, subsequently causing secondary damage to anterior or posterior ends of the visual system. | partly | **Extraction defect** — evidence level should be `not_stated`: the sentence is a background assertion and the paper never measures axonal transport (it measures synapses, dendritic spines, soma size and glial activation). |
| 21 | [28778752](https://pubmed.ncbi.nlm.nih.gov/28778752/) | 2018 | Docosahexaenoic Acids | inhibits | neuroinflammation | in_vitro | the most efficient ratio for reducing changes in ROS and GSH and for decreasing TNF-alpha appeared at ratio of 1:2 and 1:1, respectively. | partly | The quoted sentence names no molecule — it reports DHA/EPA ratios, and DHA alone appears only in the previous sentence. The TNF-α drop at ratio 1:1 involves EPA. Neuroinflammation is inferred from a single marker in SH-SY5Y neuroblastoma cells; the abstract never mentions microglia. Same sentence produced four relations (two molecules × two mechanisms). Extraction defect |
| 22 | [27997532](https://pubmed.ncbi.nlm.nih.gov/27997532/) | 2016 | Phosphatidylserines | activates | axonal transport | in_vivo | Further PS treatment resulted in recovery of axonal outgrowth and enhanced retrograde axonal transport by decreasing histone deacetylase 6 (HDAC6) levels and thus increasing acetylation of alpha-tubulin levels. | yes |  |
| 23 | [20361801](https://pubmed.ncbi.nlm.nih.gov/20361801/) | 2010 | Memantine | inhibits | excitotoxicity | human | AD patients benefit from reduction of pathologic glutamate-induced, Ca(2+)-mediated excitotoxicity by the N-methyl-d-aspartate receptor (NR) antagonist memantine. | yes |  |
| 24 | [40739177](https://pubmed.ncbi.nlm.nih.gov/40739177/) | 2025 | coniferaldehyde | tested | Huntington Disease | in_vivo | CFA treatment significantly improved motor function, preserved neuronal architecture, and reduced apoptosis, as confirmed by Nissl and TUNEL staining. | yes |  |
| 25 | [26916918](https://pubmed.ncbi.nlm.nih.gov/26916918/) | 2016 | neuroinflammation | involved_in | Neurodegenerative Diseases | not_stated | Additionally, study results indicated that DMLE may have therapeutic potential as a neuroinflammation‑suppressing treatment for neurodegenerative diseases. | yes |  |
| 26 | [34445680](https://pubmed.ncbi.nlm.nih.gov/34445680/) | 2021 | tideglusib | inhibits | TDP-43 proteinopathy | in_vitro | Treatment with Tideglusib decreased not only phospho-TDP-43 levels but also recovered its nuclear localization in ALS lymphoblasts and in a human TDP-43 neuroblastoma model. | yes |  |
| 27 | [39983818](https://pubmed.ncbi.nlm.nih.gov/39983818/) | 2025 | idebenone | inhibits | oxidative stress | in_vitro | IDE effectively alleviated apoptosis and mitochondrial dysfunction, reduced mitochondrial reactive oxygen species (ROS), attenuated lipid peroxidation, improved glutathione percentages, increased important antioxidant enzyme (superoxide dismutase (SOD) and catalase) activities, and elevated mitochondrial DNA levels. | yes |  |
| 28 | [39313012](https://pubmed.ncbi.nlm.nih.gov/39313012/) | 2024 | oxidative stress | involved_in | Parkinson Disease | not_stated | Mitochondrial dysfunction and oxidative stress are pivotal in PD pathogenesis, with impaired mitophagy contributing to the accumulation of mitochondrial damage. | yes |  |
| 29 | [32183056](https://pubmed.ncbi.nlm.nih.gov/32183056/) | 2020 | neuroinflammation | involved_in | Neurodegenerative Diseases | not_stated | Oxidative stress-mediated neuroinflammatory events are the hallmark of neurodegenerative diseases. | yes |  |
| 30 | [21112316](https://pubmed.ncbi.nlm.nih.gov/21112316/) | 2011 | oxidative stress | involved_in | Huntington Disease-Like Syndrome | in_vivo | Involvement of calcium overload mediated oxidative damage and excitotoxicity have been suggested to play a central role in quinolinic acid induced Huntington like symptoms. | no | Wrong disease node: Huntington Disease-Like Syndrome (C580174) denotes inherited human HD phenocopies, but the paper uses a quinolinic acid rat model mimicking HD symptoms. The same abstract correctly yields Huntington Disease (D006816) on another relation. Evidence level in_vivo is also wrong: the sentence reports prior literature ("have been suggested"), not a measurement. Extraction defect. |

Correct = right entities, right relation and direction, right evidence level, and the sentence really supports the relation.

A relation is marked **yes** when the extraction faithfully represents what the cited sentence asserts. Where that sentence is itself weak — a background enumeration, a vague disease term, a premise rather than a result — the comment is tagged **Source limitation** and the verdict stays yes: the criterion is the quality of the extraction, not the quality of the literature. Comments tagged **Extraction defect** are errors of the pipeline itself.

**15 yes, 3 partly, 2 no**: 4 extraction defects (rows 4, 11, 18, 20), 1 retracted source (row 7), and 5 faithful extractions of weak source statements (rows 3, 5, 15, 16, 19). All 20 evidence sentences are verbatim from their abstract, and no relation has an inverted direction.

## 5. Objective 3: pre-2021 candidates and later ALS clinical trials

Graph rebuilt from the articles published from 2005 to 2020 only. Top candidates and random molecules are both approved drugs (ChEMBL max_phase 4) of this graph. Top 30 candidates (same rule and ranking as the Candidates page) compared with 30 molecules drawn at random (seed 42) among the other approved drugs of this graph. ALS trials searched on ClinicalTrials.gov (condition: amyotrophic lateral sclerosis, intervention: graph name and ChEMBL preferred name, merged without duplicate NCT ids) and split by start date; trials without a start date are left out.

Articles published before 2021: **1402**. Approved drugs in the pre-2021 graph: **181**

### Top 30 candidates

| Rank | Molecule | Trials before 2021 | Trials from 2021 | NCT ids |
| --- | --- | --- | --- | --- |
| 1 | Sirolimus | 1 | 0 | [NCT03359538](https://clinicaltrials.gov/study/NCT03359538) |
| 2 | Memantine | 5 | 0 | [NCT00353665](https://clinicaltrials.gov/study/NCT00353665), [NCT00409721](https://clinicaltrials.gov/study/NCT00409721), [NCT01020331](https://clinicaltrials.gov/study/NCT01020331), [NCT02118727](https://clinicaltrials.gov/study/NCT02118727), [NCT04302870](https://clinicaltrials.gov/study/NCT04302870) |
| 3 | Minocycline | 2 | 0 | [NCT00047723](https://clinicaltrials.gov/study/NCT00047723), [NCT00355576](https://clinicaltrials.gov/study/NCT00355576) |
| 4 | Vitamin E | 2 | 1 | [NCT00372879](https://clinicaltrials.gov/study/NCT00372879), [NCT04140136](https://clinicaltrials.gov/study/NCT04140136), [NCT04244630](https://clinicaltrials.gov/study/NCT04244630) |
| 5 | Deferoxamine | 0 | 0 |  |
| 6 | Progesterone | 0 | 0 |  |
| 7 | Dexamethasone | 0 | 0 |  |
| 8 | Nicotine | 0 | 0 |  |
| 9 | rofecoxib | 0 | 0 |  |
| 10 | Atorvastatin | 0 | 0 |  |
| 11 | Pramipexole | 11 | 0 | [NCT00140218](https://clinicaltrials.gov/study/NCT00140218), [NCT00600873](https://clinicaltrials.gov/study/NCT00600873), [NCT00647296](https://clinicaltrials.gov/study/NCT00647296), [NCT00931944](https://clinicaltrials.gov/study/NCT00931944), [NCT01281189](https://clinicaltrials.gov/study/NCT01281189), [NCT01424163](https://clinicaltrials.gov/study/NCT01424163), [NCT01424176](https://clinicaltrials.gov/study/NCT01424176), [NCT01449578](https://clinicaltrials.gov/study/NCT01449578), [NCT01511029](https://clinicaltrials.gov/study/NCT01511029), [NCT01536249](https://clinicaltrials.gov/study/NCT01536249), [NCT01622088](https://clinicaltrials.gov/study/NCT01622088) |
| 12 | Berberine | 0 | 0 |  |
| 13 | temsirolimus | 1 | 0 | [NCT03359538](https://clinicaltrials.gov/study/NCT03359538) |
| 14 | Edaravone | 12 | 5 | [NCT00330681](https://clinicaltrials.gov/study/NCT00330681), [NCT00415519](https://clinicaltrials.gov/study/NCT00415519), [NCT00424463](https://clinicaltrials.gov/study/NCT00424463), [NCT01492686](https://clinicaltrials.gov/study/NCT01492686), [NCT03272802](https://clinicaltrials.gov/study/NCT03272802), [NCT04097158](https://clinicaltrials.gov/study/NCT04097158), [NCT04176224](https://clinicaltrials.gov/study/NCT04176224), [NCT04254913](https://clinicaltrials.gov/study/NCT04254913), [NCT04259255](https://clinicaltrials.gov/study/NCT04259255), [NCT04391361](https://clinicaltrials.gov/study/NCT04391361), [NCT04569084](https://clinicaltrials.gov/study/NCT04569084), [NCT04577404](https://clinicaltrials.gov/study/NCT04577404), [NCT05151471](https://clinicaltrials.gov/study/NCT05151471), [NCT05178810](https://clinicaltrials.gov/study/NCT05178810), [NCT05568615](https://clinicaltrials.gov/study/NCT05568615), [NCT07138014](https://clinicaltrials.gov/study/NCT07138014), [NCT07467746](https://clinicaltrials.gov/study/NCT07467746) |
| 15 | Acetylcysteine | 1 | 1 | [NCT04557410](https://clinicaltrials.gov/study/NCT04557410), [NCT07414212](https://clinicaltrials.gov/study/NCT07414212) |
| 16 | Metformin | 1 | 0 | [NCT04220021](https://clinicaltrials.gov/study/NCT04220021) |
| 17 | Probucol | 0 | 0 |  |
| 18 | Verapamil | 0 | 0 |  |
| 19 | ursodoxicoltaurine | 5 | 5 | [NCT00877604](https://clinicaltrials.gov/study/NCT00877604), [NCT03127514](https://clinicaltrials.gov/study/NCT03127514), [NCT03488524](https://clinicaltrials.gov/study/NCT03488524), [NCT03800524](https://clinicaltrials.gov/study/NCT03800524), [NCT04516096](https://clinicaltrials.gov/study/NCT04516096), [NCT04244630](https://clinicaltrials.gov/study/NCT04244630), [NCT04987671](https://clinicaltrials.gov/study/NCT04987671), [NCT05021536](https://clinicaltrials.gov/study/NCT05021536), [NCT05619783](https://clinicaltrials.gov/study/NCT05619783), [NCT05753852](https://clinicaltrials.gov/study/NCT05753852) |
| 20 | Etoricoxib | 0 | 0 |  |
| 21 | Melatonin | 0 | 1 | [NCT06429059](https://clinicaltrials.gov/study/NCT06429059) |
| 22 | Testosterone | 1 | 0 | [NCT00004771](https://clinicaltrials.gov/study/NCT00004771) |
| 23 | Riluzole | 33 | 13 | [NCT00231140](https://clinicaltrials.gov/study/NCT00231140), [NCT00353665](https://clinicaltrials.gov/study/NCT00353665), [NCT00403104](https://clinicaltrials.gov/study/NCT00403104), [NCT00542412](https://clinicaltrials.gov/study/NCT00542412), [NCT00560287](https://clinicaltrials.gov/study/NCT00560287), [NCT00635960](https://clinicaltrials.gov/study/NCT00635960), [NCT00690118](https://clinicaltrials.gov/study/NCT00690118), [NCT00694941](https://clinicaltrials.gov/study/NCT00694941), [NCT00818389](https://clinicaltrials.gov/study/NCT00818389), [NCT00868166](https://clinicaltrials.gov/study/NCT00868166), [NCT00876772](https://clinicaltrials.gov/study/NCT00876772), [NCT01020331](https://clinicaltrials.gov/study/NCT01020331), [NCT01277315](https://clinicaltrials.gov/study/NCT01277315), [NCT01285583](https://clinicaltrials.gov/study/NCT01285583), [NCT01378676](https://clinicaltrials.gov/study/NCT01378676), [NCT01486849](https://clinicaltrials.gov/study/NCT01486849), [NCT01709149](https://clinicaltrials.gov/study/NCT01709149), [NCT01879241](https://clinicaltrials.gov/study/NCT01879241), [NCT02166944](https://clinicaltrials.gov/study/NCT02166944), [NCT02238626](https://clinicaltrials.gov/study/NCT02238626), [NCT02588677](https://clinicaltrials.gov/study/NCT02588677), [NCT02645461](https://clinicaltrials.gov/study/NCT02645461), [NCT03039673](https://clinicaltrials.gov/study/NCT03039673), [NCT03272802](https://clinicaltrials.gov/study/NCT03272802), [NCT03359538](https://clinicaltrials.gov/study/NCT03359538), [NCT03457753](https://clinicaltrials.gov/study/NCT03457753), [NCT03520517](https://clinicaltrials.gov/study/NCT03520517), [NCT03679975](https://clinicaltrials.gov/study/NCT03679975), [NCT03693781](https://clinicaltrials.gov/study/NCT03693781), [NCT04326283](https://clinicaltrials.gov/study/NCT04326283), [NCT04454840](https://clinicaltrials.gov/study/NCT04454840), [NCT04518540](https://clinicaltrials.gov/study/NCT04518540), [NCT04950933](https://clinicaltrials.gov/study/NCT04950933), [NCT03127267](https://clinicaltrials.gov/study/NCT03127267), [NCT04745299](https://clinicaltrials.gov/study/NCT04745299), [NCT04820478](https://clinicaltrials.gov/study/NCT04820478), [NCT05508074](https://clinicaltrials.gov/study/NCT05508074), [NCT06676423](https://clinicaltrials.gov/study/NCT06676423), [NCT07093268](https://clinicaltrials.gov/study/NCT07093268), [NCT07138014](https://clinicaltrials.gov/study/NCT07138014), [NCT07142291](https://clinicaltrials.gov/study/NCT07142291), [NCT07174492](https://clinicaltrials.gov/study/NCT07174492), [NCT07414212](https://clinicaltrials.gov/study/NCT07414212), [NCT07467746](https://clinicaltrials.gov/study/NCT07467746), [NCT07813858](https://clinicaltrials.gov/study/NCT07813858), [NCT07834450](https://clinicaltrials.gov/study/NCT07834450) |
| 24 | Caffeine | 1 | 2 | [NCT02655614](https://clinicaltrials.gov/study/NCT02655614), [NCT05292690](https://clinicaltrials.gov/study/NCT05292690), [NCT07883590](https://clinicaltrials.gov/study/NCT07883590) |
| 25 | Methylene Blue | 0 | 0 |  |
| 26 | ibudilast | 3 | 0 | [NCT02238626](https://clinicaltrials.gov/study/NCT02238626), [NCT02714036](https://clinicaltrials.gov/study/NCT02714036), [NCT04057898](https://clinicaltrials.gov/study/NCT04057898) |
| 27 | Celecoxib | 3 | 1 | [NCT00355576](https://clinicaltrials.gov/study/NCT00355576), [NCT04090684](https://clinicaltrials.gov/study/NCT04090684), [NCT04165850](https://clinicaltrials.gov/study/NCT04165850), [NCT05357950](https://clinicaltrials.gov/study/NCT05357950) |
| 28 | Fluoxetine | 0 | 0 |  |
| 29 | Galantamine | 0 | 0 |  |
| 30 | Ibuprofen | 0 | 0 |  |

### Random molecules

| Rank | Molecule | Trials before 2021 | Trials from 2021 | NCT ids |
| --- | --- | --- | --- | --- |
| 1 | Pioglitazone | 2 | 0 | [NCT00690118](https://clinicaltrials.gov/study/NCT00690118), [NCT00919555](https://clinicaltrials.gov/study/NCT00919555) |
| 2 | plerixafor | 0 | 0 |  |
| 3 | Cysteine | 1 | 2 | [NCT04557410](https://clinicaltrials.gov/study/NCT04557410), [NCT04244630](https://clinicaltrials.gov/study/NCT04244630), [NCT07414212](https://clinicaltrials.gov/study/NCT07414212) |
| 4 | Carbidopa | 1 | 0 | [NCT03929068](https://clinicaltrials.gov/study/NCT03929068) |
| 5 | Auranofin | 0 | 0 |  |
| 6 | Zolpidem | 0 | 0 |  |
| 7 | Olive Oil | 0 | 0 |  |
| 8 | Bupropion | 0 | 0 |  |
| 9 | Sitagliptin Phosphate | 0 | 0 |  |
| 10 | Piracetam | 0 | 0 |  |
| 11 | abacavir | 1 | 2 | [NCT02868580](https://clinicaltrials.gov/study/NCT02868580), [NCT05193994](https://clinicaltrials.gov/study/NCT05193994), [NCT06658977](https://clinicaltrials.gov/study/NCT06658977) |
| 12 | montelukast | 0 | 0 |  |
| 13 | Rituximab | 0 | 0 |  |
| 14 | Ascorbic Acid | 0 | 0 |  |
| 15 | Betaine | 0 | 0 |  |
| 16 | Vitamin D | 2 | 0 | [NCT01823380](https://clinicaltrials.gov/study/NCT01823380), [NCT02893605](https://clinicaltrials.gov/study/NCT02893605) |
| 17 | Sodium Benzoate | 0 | 0 |  |
| 18 | Allopurinol | 0 | 0 |  |
| 19 | Phenacetin | 0 | 0 |  |
| 20 | Aspirin | 0 | 0 |  |
| 21 | Spironolactone | 0 | 0 |  |
| 22 | Dantrolene | 0 | 0 |  |
| 23 | vinpocetine | 0 | 0 |  |
| 24 | Alitretinoin | 0 | 0 |  |
| 25 | Ketoprofen | 0 | 0 |  |
| 26 | Apomorphine | 0 | 0 |  |
| 27 | Panobinostat | 0 | 0 |  |
| 28 | beta Carotene | 0 | 0 |  |
| 29 | Rivastigmine | 0 | 0 |  |
| 30 | Rosiglitazone | 0 | 0 |  |

Trials matched by name and excluded after manual checking on ClinicalTrials.gov (25 Dec 2026), 3: NCT07539662 (dexamethasone, premedication before an umbilical cord blood transplant), NCT07178067 (olive oil, the intervention is "Mediterranean diet", type OTHER), NCT07625605 (olive oil, the intervention is "The MIND diet", type BEHAVIORAL).

**Fisher exact test, two-sided:** 1 / 15 (top 30) against 0 / 25 (random molecules) of the molecules not tested in ALS before 2021 were tested from 2021: **p = 0.375**.

Detection threshold: with the random molecules kept at 0 / 25, the top 30 would need at least 3 / 15 molecules tested from 2021 for p < 0.05.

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
