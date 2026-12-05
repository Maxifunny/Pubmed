"""
Rule-based KG v4.1 population.
Uses a temporary sqlite file.
"""

import sqlite3

import knowledge_graph_v41 as kg
import populate_kg_v41 as pop


SENTENCE = (
    "The most interesting in the series of meta-substituted "
    "compounds is 2f (R = CN) which, in addition to being the "
    "most active on PDE4B1 (IC 50 = 0.73 nM), shows a decrease "
    "of affinity for PDE4D3 (IC 50 = 17.0 nM)."
)


def test_find_measurements():
    found = pop.find_measurements(SENTENCE)

    assert [(m["activity_type"], m["value"], m["unit"]) for m in found] == [
        ("IC50", 0.73, "nM"),
        ("IC50", 17.0, "nM"),
    ]
    assert found[0]["comparator"] == "="
    assert found[0]["raw_value"] == "IC 50 = 0.73 nM"


def test_find_measurements_comparator_and_units():
    found = pop.find_measurements("Ki < 5 uM and the EC50 was 2.5 µM.")

    assert [(m["activity_type"], m["comparator"], m["unit"]) for m in found] == [
        ("KI", "<", "µM"),
        ("EC50", "=", "µM"),
    ]


def test_standard_deviation_and_spaced_ki():
    found = pop.find_measurements(
        "erlotinib (IC 50 = 80 ± 05 nM) and 2k (K i = 0.21 µM)."
    )

    assert [(m["activity_type"], m["value"], m["unit"]) for m in found] == [
        ("IC50", 80.0, "nM"),
        ("KI", 0.21, "µM"),
    ]


def test_range_is_skipped():
    assert pop.find_measurements("with IC 50 = 0.73–8.91 nM") == []
    assert pop.find_measurements("IC50 values from 2 to 9 µM") == []


def test_find_compounds_labels_and_drugs():
    sentence = (
        "Compound 7 and 5a (Figure 3b) were tested for 24h "
        "against erlotinib, while the 1st triazole series failed."
    )
    found = [(c["text"], c["kind"]) for c in pop.find_compounds(sentence)]

    assert ("7", "label") in found
    assert ("5a", "label") in found
    assert ("erlotinib", "drug") in found
    assert ("3b", "label") not in found
    assert ("24h", "label") not in found
    assert ("1st", "label") not in found
    assert all(text != "triazole" for text, _ in found)


def test_protein_lexicon_uses_corpus_contexts():
    texts = [
        "EGFR inhibitors are known. Inhibition of EGFR was strong.",
        "MCF-7 cells were used. MCF-7 cells responded. "
        "MCF-7 inhibitors are rare.",
        "AChE inhibitors only once.",
    ]
    sentences = ["EGFR, MCF-7 and AChE (IC50 = 1 nM)."]

    lexicon = pop.build_protein_lexicon(texts, sentences)

    assert lexicon == {"EGFR"}


def test_protein_lexicon_isoforms_and_exclusions():
    texts = [
        "PDE4 inhibitors were studied. Inhibition of PDE4 helps. "
        "PDE4B1 was tested. hCA IV inhibitors and hCA IV inhibitors. "
        "EGFR T790M inhibitors and T790M inhibitors.",
    ]
    sentences = ["PDE4B1, IV and T790M (IC50 = 1 nM)."]

    assert pop.build_protein_lexicon(texts, sentences) == {"PDE4B1"}


def test_protein_lexicon_rejects_words_and_identifiers():
    texts = [
        "STUDIES inhibitors and STUDIES inhibitors. These studies "
        "and other studies. PDB inhibitors, inhibition of PDB, "
        "PDB ID 6W63, PDB ID 7L10, PDB code 6LU7.",
    ]
    sentences = ["STUDIES and PDB (IC50 = 1 nM)."]

    assert pop.build_protein_lexicon(texts, sentences) == set()


def test_rare_lower_case_spelling_keeps_symbol():
    texts = [
        "AChE inhibitors. Inhibition of AChE. AChE inhibitors. "
        "Some authors write ache inhibitors and ache enzyme.",
    ]

    assert pop.build_protein_lexicon(texts, ["AChE (IC50 = 1 nM)."]) == {"AChE"}


def test_reference_drug_takes_its_own_value():
    facts = pop.extract_facts(
        "Compound 23j was the most potent VEGFR-2 inhibitor with an "
        "IC 50 value of 3.7 nM, nearly equal to that of sorafenib "
        "(IC 50 = 3.12 nM).",
        {"VEGFR-2"},
    )

    summary = {(c["text"], m["value"]) for c, _, _, ms in facts for m in ms}

    assert summary == {("23j", 3.7), ("sorafenib", 3.12)}


def test_target_after_measurement_requires_link():
    linked = pop.extract_facts(
        "Compound 5a showed IC50 = 12 nM against EGFR.", {"EGFR"}
    )
    unlinked = pop.extract_facts(
        "Compound 5a showed IC50 = 12 nM, while EGFR was unaffected.",
        {"EGFR"},
    )

    assert [(c["text"], p["text"]) for c, _, p, _ in linked] == [("5a", "EGFR")]
    assert unlinked == []


def test_extract_facts_pairs_nearest_entities():
    facts = pop.extract_facts(SENTENCE, {"PDE4B1", "PDE4D3"})

    summary = {
        (c["text"], relation, p["text"], tuple(m["value"] for m in ms))
        for c, relation, p, ms in facts
    }

    assert summary == {
        ("2f", "INHIBITS", "PDE4B1", (0.73,)),
        ("2f", "INHIBITS", "PDE4D3", (17.0,)),
    }


def _setup(monkeypatch, tmp_path):
    db = tmp_path / "kg.db"
    monkeypatch.setattr(kg, "DATABASE", str(db))
    monkeypatch.setattr(pop, "DATABASE", str(db))

    conn = sqlite3.connect(str(db))
    conn.execute(
        """
        CREATE TABLE articles (
            id INTEGER PRIMARY KEY,
            pmid TEXT,
            pmcid TEXT,
            full_text TEXT
        )
        """
    )
    conn.execute(
        "INSERT INTO articles (id, pmid, pmcid, full_text) "
        "VALUES (1, '999', 'PMC999', ?)",
        (SENTENCE,),
    )
    conn.commit()
    conn.close()

    kg.create_knowledge_graph_tables()


def test_process_article_writes_graph_once(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)

    article = pop.load_articles()[0]
    candidates = pop.measurement_sentences(article["full_text"])

    assert not pop.already_processed(article["id"])

    counts = pop.process_article(article, candidates, {"PDE4B1", "PDE4D3"})

    assert counts["assertions"] == 2
    assert counts["activities"] == 2
    assert pop.already_processed(article["id"])

    stats = kg.get_statistics()
    assert stats["entities"] == 3
    assert stats["relations"] == 2
    assert stats["activities"] == 2

    conn = sqlite3.connect(str(tmp_path / "kg.db"))
    names = {row[0] for row in conn.execute(
        "SELECT canonical_name FROM kg_entities_v41"
    )}
    conn.close()

    assert "2f [PMID 999]" in names
