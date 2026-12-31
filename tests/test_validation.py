# Tests the functions behind the manual check sample and objective 3 of the validation report.

import src.validation as validation
from src.clinical_trials import split_trials_at_2021

REPORT = """# Validation report

## 4. Manual check sample

| # | PMID | Year | Subject | Relation | Object | Evidence level | Evidence sentence | Correct (yes / partly / no) | Comment |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | [111](https://pubmed.ncbi.nlm.nih.gov/111/) | 2014 | Caffeine | activates | autophagy | in_vitro | Caffeine induced autophagy. | yes | Measured result. |
| 2 | [222](https://pubmed.ncbi.nlm.nih.gov/222/) | 2020 | naringin | inhibits (negated) | oxidative stress | in_vivo | Naringin did not reduce it. | partly | Extract only. |

## 5. Objective 3
"""


def test_read_answers_keys_by_pmid_subject_relation_object(tmp_path, monkeypatch):
    report_file = tmp_path / "validation.md"
    report_file.write_text(REPORT, encoding="utf-8")
    monkeypatch.setattr(validation, "VALIDATION_FILE", report_file)
    assert validation.read_answers() == {
        ("111", "Caffeine", "activates", "autophagy"): ("yes", "Measured result."),
        ("222", "naringin", "inhibits (negated)", "oxidative stress"): ("partly", "Extract only."),
    }


def test_split_trials_at_2021_boundary():
    trials = [{"nct_id": "NCT1", "start_date": "2020-05"}, {"nct_id": "NCT2", "start_date": "2021"},
              {"nct_id": "NCT3", "start_date": "2021-01-15"}, {"nct_id": "NCT4", "start_date": None}]
    assert split_trials_at_2021(trials) == (["NCT1"], ["NCT2", "NCT3"])


def test_tested_from_2021_counts_leaves_out_molecules_tested_before_2021():
    # [rank, molecule, trials before 2021, trials from 2021, NCT ids]
    rows = [[1, "tested before and after", 2, 1, ""], [2, "tested before only", 1, 0, ""],
            [3, "tested from 2021", 0, 2, ""], [4, "never tested", 0, 0, ""], [5, "never tested either", 0, 0, ""]]
    tested_later, not_tested_later = validation.tested_from_2021_counts(rows)
    assert tested_later == 1
    assert tested_later + not_tested_later == 3
