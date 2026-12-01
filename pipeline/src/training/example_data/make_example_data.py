#!/usr/bin/env python3
"""Write the small synthetic example corpus read by src/training/run_example.py (deterministic, seed 7).

All text is generated from the word lists below; no real abstract is used. Layout (the schemas of the real inputs):

    paper/work_<year>.parquet             1976-1979  training_corpora.paper_by_year and .paper_by_year_with_id
                                          columns: openalex_id, title, abstract, publication_date, type
    patent_filing/patents_<year>.parquet  1976-1979  training_corpora.patent_filing_year
                                          columns: patent_id, abstract, year (= filing year)
    pairs/PPP_df_wabstract.parquet        pairs.ppp_links: paperid, patent_id, paper_abstract, patent_abstract,
                                          paper_year, filing_year, grant_year, ppp_score

Each year adds a few new terms, so the lag-one scores of a year's documents meet vocabulary the previous checkpoint
has not seen. Rows that exercise the loaders' filters are included on purpose: in the paper files a null abstract, a
row dated in the next year (both dropped by the training loader), rows without a work id and an abstract of fewer than
ten words (trained on, not scored); one long abstract per year and domain (more than 254 WordPieces, scored in
several windows). The 1979 paper file has fewer than 100 usable abstracts, so the paper chain saves its 1979
checkpoint unchanged (the rule that applies to the 2025 paper corpus).

    python src/training/example_data/make_example_data.py
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
YEARS = [1976, 1977, 1978, 1979]
N_PAPERS = {1976: 112, 1977: 112, 1978: 112, 1979: 40}
N_PATENTS = {1976: 108, 1977: 108, 1978: 108, 1979: 108}
RNG = np.random.default_rng(7)

# ── word lists; later years add terms ──────────────────────────────────────────────────────────────────────────────
P_MATERIAL = {1976: ["copper oxide", "quartz", "cellulose", "carbon black", "alumina", "glass fiber"],
              1977: ["silicon nitride"], 1978: ["polyimide", "zinc selenide"], 1979: ["gallium arsenide", "aramid"]}
P_ORGANISM = {1976: ["yeast", "soil bacteria", "green algae", "wheat seedlings"],
              1977: ["marine diatoms"], 1978: ["root fungi"], 1979: ["salt marsh grasses"]}
P_METHOD = {1976: ["a calibrated spectrometer", "a controlled flow cell", "repeated titration", "a simple lattice model",
                   "numerical integration", "field sampling at several sites", "a torsion balance"],
            1977: ["electron diffraction"], 1978: ["a minicomputer simulation", "gel electrophoresis"],
            1979: ["laser doppler velocimetry", "a microprocessor data logger"]}
P_QUANTITY = ["conductivity", "growth rate", "tensile strength", "absorption", "yield", "viscosity", "heat capacity",
              "uptake", "decay constant", "surface tension"]
P_VARIABLE = ["temperature", "pressure", "humidity", "pH", "light intensity", "particle size", "nutrient level",
              "field strength", "strain rate", "concentration"]
P_FIELD = ["materials research", "plant physiology", "process engineering", "environmental monitoring",
           "solid state physics", "food science", "applied mathematics", "water treatment"]
P_TYPES = ["article"] * 93 + ["book-chapter"] * 3 + ["book"] * 2 + ["report", "dissertation"]

T_DEVICE = {1976: ["valve assembly", "fastening clip", "pump housing", "hand tool", "storage container", "lamp fixture",
                   "conveyor guide", "spray nozzle"],
            1977: ["thermostat unit"], 1978: ["microprocessor controller", "solar collector panel"],
            1979: ["optical fiber coupler", "ink jet printhead"]}
T_PART = ["spring", "lever", "seal ring", "bracket", "piston", "shaft", "sleeve", "cam", "gasket", "frame", "plate",
          "nozzle", "sensor", "switch", "coil", "rotor"]
T_FUNCTION = ["regulate the flow of fluid", "hold the panel in place", "reduce vibration", "limit the travel of the arm",
              "seal the chamber", "transfer heat to the outer wall", "align the two members", "dispense a measured dose"]
T_SIGNAL = {1976: ["a pressure change", "a temperature change", "manual input", "a timer signal"],
            1977: ["a thermocouple output"], 1978: ["a digital control signal", "a photocell output"],
            1979: ["a modulated light signal", "a stored program"]}
T_PROBLEM = ["wear", "leakage", "noise", "assembly cost", "misalignment", "corrosion", "heat loss", "jamming"]


def pool(table, year):
    """Every term introduced up to `year`."""
    return [w for y, ws in table.items() if y <= year for w in ws]


def pick(xs):
    return xs[int(RNG.integers(len(xs)))]


def paper_sentences(year):
    mat, org, met = pool(P_MATERIAL, year), pool(P_ORGANISM, year), pool(P_METHOD, year)
    subject = pick([f"the {pick(P_QUANTITY)} of {pick(mat)}", f"the {pick(P_QUANTITY)} of {pick(org)}",
                    f"how {pick(P_VARIABLE)} affects the {pick(P_QUANTITY)} of {pick(mat)}"])
    return [
        f"{pick(['We report', 'This study examines', 'We describe', 'Here we analyze', 'The present work investigates'])} {subject}.",
        f"Measurements were made using {pick(met)} over a range of {pick(P_VARIABLE)}.",
        f"The {pick(P_QUANTITY)} {pick(['increases with', 'decreases with', 'is nearly independent of', 'varies smoothly with'])} "
        f"{pick(P_VARIABLE)}, and {pick(['two distinct regimes appear', 'the response saturates at high values', 'no hysteresis is observed', 'a simple linear model fits the data'])}.",
        f"{pick(['These results', 'The findings', 'The observations'])} {pick(['are relevant to', 'suggest new questions for', 'may be useful in'])} {pick(P_FIELD)}.",
    ]


def patent_sentences(year):
    dev, sig = pool(T_DEVICE, year), pool(T_SIGNAL, year)
    d, p1, p2 = pick(dev), pick(T_PART), pick(T_PART)
    return [
        f"a {d} includes a {p1} and a {p2} arranged to {pick(T_FUNCTION)}.",
        f"the {p1} is mounted on a {pick(T_PART)} so that the {p2} moves between an open and a closed position.",
        f"in one embodiment a {pick(T_PART)} adjusts the position of the {p2} in response to {pick(sig)}.",
        f"the arrangement reduces {pick(T_PROBLEM)} and simplifies {pick(['assembly', 'cleaning', 'replacement', 'adjustment'])}.",
    ]


def long_text(fn, year, n_sentences=22):
    out = []
    while len(out) < n_sentences:
        out += fn(year)
    return " ".join(out[:n_sentences])


def papers(year):
    rows = []
    for i in range(N_PAPERS[year]):
        text = " ".join(paper_sentences(year))
        rows.append(dict(openalex_id=f"W{year}{i:05d}", title=f"Synthetic study {year}-{i}", abstract=text,
                         publication_date=f"{year}-{1 + i % 12:02d}-{1 + i % 28:02d}", type=pick(P_TYPES)))
    rows[0]["abstract"] = long_text(paper_sentences, year)          # several scoring windows
    rows[1]["openalex_id"] = None                                    # no work id: trained on, not scored
    rows[2]["abstract"] = "Short note on " + pick(pool(P_MATERIAL, year)) + "."   # < 10 words: not scored
    extra = [dict(openalex_id=f"W{year}90001", title="Synthetic study, no abstract", abstract=None,
                  publication_date=f"{year}-06-01", type="article"),           # dropped by the loader
             dict(openalex_id=f"W{year}90002", title="Synthetic study, next-year date",
                  abstract=" ".join(paper_sentences(year)), publication_date=f"{year + 1}-01-15",
                  type="article")]                                             # dropped by the loader's year check
    return pd.DataFrame(rows + extra)


def patents(year):
    rows = []
    for i in range(N_PATENTS[year]):
        rows.append(dict(patent_id=str(3900000 + (year - 1976) * 1000 + i),
                         abstract=" ".join(patent_sentences(year)), year=year))
    rows[0]["abstract"] = long_text(patent_sentences, year, 30)      # several scoring windows
    rows[1]["abstract"] = "a " + pick(pool(T_DEVICE, year)) + " with a " + pick(T_PART) + "."   # < 10 words
    return pd.DataFrame(rows)


def main():
    os.makedirs(f"{HERE}/paper", exist_ok=True)
    os.makedirs(f"{HERE}/patent_filing", exist_ok=True)
    os.makedirs(f"{HERE}/pairs", exist_ok=True)
    P, T = {}, {}
    for y in YEARS:
        P[y], T[y] = papers(y), patents(y)
        P[y].to_parquet(f"{HERE}/paper/work_{y}.parquet", index=False)
        T[y].to_parquet(f"{HERE}/patent_filing/patents_{y}.parquet", index=False, compression="zstd")
        print(f"{y}: {len(P[y])} paper rows, {len(T[y])} patent rows")
    # Pairs: five per year 1977-1979, a paper and a patent of the same year (rows 10-14 of each file)
    pairs = []
    for y in (1977, 1978, 1979):
        for i in range(10, 15):
            pa, pt = P[y].iloc[i], T[y].iloc[i]
            pairs.append(dict(paperid=pa.openalex_id, patent_id=pt.patent_id, paper_abstract=pa.abstract,
                              patent_abstract=pt.abstract, paper_year=y, filing_year=y, grant_year=y + 2,
                              ppp_score=int(1 + i % 4)))
    pd.DataFrame(pairs).to_parquet(f"{HERE}/pairs/PPP_df_wabstract.parquet", index=False)
    print(f"pairs: {len(pairs)}")


if __name__ == "__main__":
    main()
