# Shared definition of the knowledge graph: node types, closed list of mechanisms, relations, evidence levels and ALS knowledge.

from collections import Counter

MECHANISM, DISEASE, MOLECULE = "Mechanism", "Disease", "Molecule"

# Closed list of mechanisms: id -> (name, what it covers, given to the LLM to map synonyms)
MECHANISMS = {
    "MECH:autophagy": (
        "autophagy",
        "autophagy, macroautophagy, mitophagy, autophagic flux, autophagosome formation, "
        "autophagy-lysosome pathway, clearance of protein aggregates by autophagy"),
    "MECH:oxidative_stress": (
        "oxidative stress",
        "oxidative stress, reactive oxygen species (ROS), free radicals, oxidative damage, "
        "lipid peroxidation, loss of antioxidant defenses (Nrf2, glutathione, SOD)"),
    "MECH:excitotoxicity": (
        "excitotoxicity",
        "excitotoxicity, glutamate toxicity, overactivation of NMDA/AMPA/kainate receptors, "
        "glutamate-induced calcium overload"),
    "MECH:neuroinflammation": (
        "neuroinflammation",
        "neuroinflammation, microglial or astrocyte activation, pro-inflammatory cytokines in the "
        "nervous system (TNF-alpha, IL-1beta, IL-6), NLRP3 inflammasome in the brain"),
    "MECH:axonal_transport": (
        "axonal transport",
        "axonal transport, anterograde or retrograde transport, kinesin/dynein motors, "
        "microtubule-based transport along axons"),
    "MECH:tdp43_proteinopathy": (
        "TDP-43 proteinopathy",
        "TDP-43 aggregation, cytoplasmic mislocalization of TDP-43, TDP-43 hyperphosphorylation, "
        "loss of nuclear TDP-43 function (cryptic exon inclusion, e.g. STMN2, UNC13A), TARDBP"),
}

# Relations: name -> (subject type, object type)
RELATIONS = {
    "involved_in": (MECHANISM, DISEASE),   # the mechanism takes part in the disease
    "inhibits": (MOLECULE, MECHANISM),
    "activates": (MOLECULE, MECHANISM),
    "tested": (MOLECULE, DISEASE),         # pre-clinical or clinical study
    "treatment": (MOLECULE, DISEASE),      # established treatment
}

# Ordered from the strongest to the weakest
EVIDENCE_LEVELS = ["human", "in_vivo", "in_vitro", "in_silico", "not_stated"]


# Strongest level of an edge, None when the edge has no article left
def best_evidence_level(levels: list) -> str | None:
    levels = [level for level in levels if level]
    return min(levels, key=EVIDENCE_LEVELS.index) if levels else None


# Most frequent outcome ('inconclusive' on a tie)
def summarize_outcome(outcomes: list) -> str | None:
    ranked = Counter(o for o in outcomes if o).most_common()
    if not ranked:
        return None
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        return "inconclusive"
    return ranked[0][0]

# ALS is excluded from the graph: relations that mention it are rejected (ALS, ALS type 1, motor neuron disease)
ALS_IDS = {"MESH:D000690", "MESH:C531617", "MESH:D016472"}

# Effect a molecule must have on a mechanism to be an ALS candidate.
# Harmful processes must be inhibited, protective ones activated.
ALS_BENEFICIAL_EFFECT = {
    "MECH:autophagy": "activates",
    "MECH:oxidative_stress": "inhibits",
    "MECH:excitotoxicity": "inhibits",
    "MECH:neuroinflammation": "inhibits",
    "MECH:axonal_transport": "activates",
    "MECH:tdp43_proteinopathy": "inhibits",
}

# The mechanisms closest to ALS pathology (TDP-43 aggregates in most ALS cases, glutamate excitotoxicity targeted by riluzole, axonal transport in long motor axons)
ALS_CORE_MECHANISMS = {"MECH:tdp43_proteinopathy", "MECH:excitotoxicity", "MECH:axonal_transport"}

# Molecules already studied in ALS -> MeSH ids of the forms that count as the same drug.
# Ids checked on NCBI (E-utilities, db=mesh) on 2026-12-03.
KNOWN_ALS_MOLECULES = {
    "riluzole": {"MESH:D019782"},
    "edaravone": {"MESH:D000077553"},
    "sodium phenylbutyrate": {"MESH:C075773", "MESH:D010654"},  # 4-phenylbutyric acid, Phenylbutyrates
    "tauroursodeoxycholic acid": {"MESH:C031655"},
    "masitinib": {"MESH:C526575"},
    "ibudilast": {"MESH:C038366"},
    "sirolimus": {"MESH:D020123"},  # also named rapamycin
    "lithium": {"MESH:D008094", "MESH:D018021", "MESH:D016651"},  # Lithium, Lithium Chloride, Lithium Carbonate
    "ceftriaxone": {"MESH:D002443"},
    "minocycline": {"MESH:D008911"},
    "memantine": {"MESH:D008559"},
    "coenzyme Q10": {"MESH:C024989", "MESH:D014451"},  # Ubiquinone
    "pioglitazone": {"MESH:D000077205"},
    "tamoxifen": {"MESH:D013629"},
    "dexpramipexole": {"MESH:D000097662"},
    "creatine": {"MESH:D003401"},
    "vitamin E": {"MESH:D014810", "MESH:D024502", "MESH:D024505"},  # alpha-Tocopherol, Tocopherols
    "celecoxib": {"MESH:D000068579"},
    "talampanel": {"MESH:C085266"},
    "methylcobalamin": {"MESH:C019476"},  # also named mecobalamin
}
