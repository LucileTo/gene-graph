# Shared definition of the knowledge graph: node types, closed list of mechanisms, relations, ALS ids and ALS beneficial effects.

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
