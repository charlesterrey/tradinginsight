"""Étape 1 bis, test hors échantillon 2009-2016 : achats « opportunistes » (Cohen, Malloy et Pomorski 2012).

Configuration unique : config/e2.yaml, figée par le tag `cfg-e2` avant tout téléchargement de prix.
Réutilise le moteur d'E1 (src/e1_backtest.py) ; seul ajout : le classement opportuniste / routinier.

    .venv/bin/python -I src/e2_backtest.py fetch      # SEC 2006-2016 (cache data/sec/)
    .venv/bin/python -I src/e2_backtest.py events     # événements + classement, sans aucun prix
    .venv/bin/python -I src/e2_backtest.py prices     # refusé tant que cfg-e2 n'existe pas
    .venv/bin/python -I src/e2_backtest.py returns
    .venv/bin/python -I src/e2_backtest.py report     # results/e2.md

Aucun ordre de bourse n'est passé.
"""
from __future__ import annotations

import math
import sys
import zipfile
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e1_backtest as E  # noqa: E402

E.CONFIG = E.ROOT / "config" / "e2.yaml"
E.WORK = E.DATA / "e2"
E.TAG = "cfg-e2"
E.PRICES_DIR = E.DATA / "prices_e2"
E.PRICE_START = "2008-12-01"
E.EVENTS_OUT = "e2_evenements.csv"
E._cache.clear()


def history(cfg) -> pd.DataFrame:
    """Transactions P ou S de chaque déclarant (tous émetteurs), avec l'année et le mois."""
    out = []
    for y, q in E.quarters(cfg):
        with zipfile.ZipFile(E.SEC_DIR / "zips" / f"{y}q{q}_form345.zip") as zf:
            sub = E.read_tsv_from_zip(zf, "SUBMISSION", ["ACCESSION_NUMBER", "DOCUMENT_TYPE"])
            sub = sub[sub["DOCUMENT_TYPE"].str.strip().isin(["4", "4/A"])]
            tr = E.read_tsv_from_zip(zf, "NONDERIV_TRANS", ["ACCESSION_NUMBER", "TRANS_CODE", "TRANS_DATE"])
            tr = tr[tr["TRANS_CODE"].str.strip().isin(["P", "S"]) & tr["ACCESSION_NUMBER"].isin(sub["ACCESSION_NUMBER"])]
            own = E.read_tsv_from_zip(zf, "REPORTINGOWNER", ["ACCESSION_NUMBER", "RPTOWNERCIK"])
        t = tr.merge(own, on="ACCESSION_NUMBER")
        t["d"] = E.parse_dates(t["TRANS_DATE"])
        t = t.dropna(subset=["d"])
        out.append(pd.DataFrame({"owner": pd.to_numeric(t["RPTOWNERCIK"], errors="coerce"),
                                 "y": t["d"].dt.year, "m": t["d"].dt.month}).dropna().drop_duplicates())
        print(f"historique {y}q{q} : {len(t)} lignes P/S")
    h = pd.concat(out).drop_duplicates().astype(int)
    return h


def classify(h: pd.DataFrame, owner: int, year: int, years: dict, months: dict) -> str:
    ys = years.get(owner, set())
    if not all(year - k in ys for k in (1, 2, 3)):
        return "non_classable"
    ms = months.get(owner, {})
    common = ms.get(year - 1, set()) & ms.get(year - 2, set()) & ms.get(year - 3, set())
    return "routinier" if common else "opportuniste"


def owners_by_accession(cfg, acc: set) -> dict:
    res = {}
    for y, q in E.quarters(cfg):
        with zipfile.ZipFile(E.SEC_DIR / "zips" / f"{y}q{q}_form345.zip") as zf:
            own = E.read_tsv_from_zip(zf, "REPORTINGOWNER", ["ACCESSION_NUMBER", "RPTOWNERCIK"])
        own = own[own["ACCESSION_NUMBER"].isin(acc)]
        for a, g in own.groupby("ACCESSION_NUMBER"):
            res[a] = [int(c) for c in pd.to_numeric(g["RPTOWNERCIK"], errors="coerce").dropna()]
    return res


def cmd_events(cfg):
    E.cmd_events(cfg)  # filtres d'E1 sur 2006-2016 -> data/e2/filings.csv
    f = pd.read_csv(E.WORK / "filings.csv", dtype={"ISSUERTRADINGSYMBOL": str}, parse_dates=["filing_date"])
    p = cfg["periode_test"]
    f = f[(f["filing_date"] >= p["depots_du"]) & (f["filing_date"] <= p["depots_au"])].copy()
    h = history(cfg)
    years = h.groupby("owner")["y"].apply(set).to_dict()
    months = {o: g.groupby("y")["m"].apply(set).to_dict() for o, g in h.groupby("owner")}
    owners = owners_by_accession(cfg, set(f["ACCESSION_NUMBER"]))
    cls = []
    for a, d in zip(f["ACCESSION_NUMBER"], f["filing_date"]):
        c = [classify(h, o, d.year, years, months) for o in owners.get(a, [])]
        cls.append("routinier" if "routinier" in c else "opportuniste" if "opportuniste" in c else "non_classable")
    f["classement"] = cls
    f["cap_status_e1"] = f["cap_status"]
    f.loc[f["classement"] != "opportuniste", "cap_status"] = "exclu_classement"
    f.to_csv(E.WORK / "filings.csv", index=False)
    print("\nClassement (dépôts 2009-2016 retenus par les filtres d'E1) :")
    print(pd.crosstab(f["classement"], f["cap_status_e1"], margins=True).to_string())


def cmd_report(cfg):
    commit = E.check_frozen()
    ev = pd.read_csv(E.WORK / "events.csv", parse_dates=["filing_date", "entry_date", "exit_date"])
    f = pd.read_csv(E.WORK / "filings.csv")
    ok = ev[ev["status"] == "ok"].copy()
    x = ok["excess"]
    mean, ann = x.mean(), (1 + x.mean()) ** 4 - 1
    monthly = ok.groupby(ok["entry_date"].dt.to_period("M"))["excess"].mean()
    t = monthly.mean() / (monthly.std(ddof=1) / math.sqrt(len(monthly)))
    n = len(ok)
    conds = [("Excès annualisé ≥ 4 %", ann >= 0.04, E.pct(ann, 2)),
             ("t des moyennes mensuelles ≥ 3", t >= 3, f"{t:.2f}"),
             ("Au moins 300 événements avec prix", n >= 300, f"{n:,}")]
    passed = all(c[1] for c in conds)
    k = max(1, int(round(0.01 * n)))
    wo = x.sort_values().iloc[:-k].mean()
    ok["annee"] = ok["filing_date"].dt.year
    by = ok.groupby("annee").agg(n=("excess", "size"), m=("excess", "mean"), med=("excess", "median"),
                                 rs=("ret_stock", "mean"), ri=("ret_iwm", "mean"))
    st = ev["status"].value_counts()
    L = [f"# E2 : achats opportunistes, hors échantillon 2009-2016 : **{'LA PORTE PASSE' if passed else 'ÉCHEC'}**", "",
         f"Configuration `config/e2.yaml`, tag `cfg-e2` (commit {commit}), un seul passage, calculé le {datetime.now():%d/%m/%Y}.", "",
         "## Porte", "", "| Condition | Résultat | Valeur |", "|---|---|---|"]
    L += [f"| {a} | {'oui' if b else 'non'} | {v} |" for a, b, v in conds]
    L += ["", "## Chiffres", "",
          f"- Excès moyen par événement sur 3 mois contre IWM : **{E.pct(mean, 2)}** ; médian {E.pct(x.median(), 2)} ; "
          f"{(x > 0).mean() * 100:.1f} % d'événements gagnants.",
          f"- Sans le 1 % des meilleurs événements ({k}) : {E.pct(wo, 2)} par trimestre (annualisé {E.pct((1 + wo) ** 4 - 1, 2)}).",
          f"- Rendement moyen des titres / d'IWM sur 3 mois : {E.pct(ok['ret_stock'].mean(), 2)} / {E.pct(ok['ret_iwm'].mean(), 2)}.",
          f"- Mois d'entrée : {len(monthly)} ; excès mensuel moyen {E.pct(monthly.mean(), 2)}.",
          f"- Statuts : {', '.join(f'{a} {b}' for a, b in st.items())}. Couverture des prix : "
          f"{st.get('ok', 0) / max(1, st.get('ok', 0) + st.get('sans_prix', 0)) * 100:.1f} %.", "",
          "## Classement des dépôts 2009-2016 (après les filtres d'E1, avant capitalisation)", "",
          "| Classement | Dépôts |", "|---|---|"]
    L += [f"| {a} | {b:,} |" for a, b in f["classement"].value_counts().items()]
    L += ["", "## Par année de dépôt", "", "| Année | Événements | Excès moyen | Excès médian | Titres | IWM |", "|---|---|---|---|---|---|"]
    L += [f"| {y} | {int(r.n)} | {E.pct(r.m, 2)} | {E.pct(r.med, 2)} | {E.pct(r.rs, 2)} | {E.pct(r.ri, 2)} |" for y, r in by.iterrows()]
    L += ["", "## Limites", "",
          "- Brut : aucun frais, alors que ces titres sont souvent petits et peu liquides.",
          "- Survivant : Yahoo n'a pas les cours de nombreuses sociétés radiées entre 2009 et 2016 ; biais en faveur de la stratégie.",
          "- Capitalisation : les actions en circulation XBRL sont rares avant 2011 ; les événements sans capitalisation sont exclus.",
          "- 2009 suit le creux de mars : période très favorable aux petites valeurs et aux achats de dirigeants."]
    (E.RESULTS / "e2.md").write_text(E.french_numbers("\n".join(L)) + "\n")
    print("\n".join(L[:12]))


def main():
    cmds = {"fetch": E.cmd_fetch, "events": cmd_events, "prices": E.cmd_prices, "returns": E.cmd_returns, "report": cmd_report}
    if len(sys.argv) != 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    cfg = E.load_config()
    print(f"== {sys.argv[1]} ({datetime.now():%H:%M:%S})")
    cmds[sys.argv[1]](cfg)


if __name__ == "__main__":
    main()
