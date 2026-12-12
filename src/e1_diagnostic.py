"""Étape 1, diagnostic : le paramétrage a-t-il laissé passer des achats qui ne sont pas des achats en bourse ?

Lecture descriptive des événements déjà calculés (results/e1_evenements.csv). Ne change pas le verdict E1.
    .venv/bin/python -I src/e1_diagnostic.py
"""
import re
import zipfile
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CATS = {
    "offre": r"offering|underwrit|private placement|initial public|\bIPO\b|subscription|purchase agreement|"
             r"rights offering|registered direct|\bPIPE\b|directly from the (?:issuer|company)|from the issuer|units? consisting",
    "plan_salarie": r"employee stock purchase|\bESPP\b|dividend reinvest|\bDRIP\b|401\(k\)|deferred compensation|in lieu of",
    "conversion_ou_fusion": r"conversion|converted|merger|spin-?off|exchange for",
}


def main():
    ev = pd.read_csv(ROOT / "results" / "e1_evenements.csv", parse_dates=["filing_date", "entry_date"])
    ok = ev[ev["status"] == "ok"].copy()
    det = pd.read_csv(ROOT / "data" / "e1" / "events.csv", usecols=["ACCESSION_NUMBER", "titles", "relationships", "n_owners"])
    ok = ok.merge(det, on="ACCESSION_NUMBER", how="left")
    acc = set(ok["ACCESSION_NUMBER"])
    feet, tdates = [], []
    for z in sorted((ROOT / "data" / "sec" / "zips").glob("*.zip")):
        with zipfile.ZipFile(z) as zf:
            names = {Path(n).stem.upper(): n for n in zf.namelist()}
            f = pd.read_csv(zf.open(names["FOOTNOTES"]), sep="\t", dtype=str, usecols=["ACCESSION_NUMBER", "FOOTNOTE_TXT"])
            feet.append(f[f["ACCESSION_NUMBER"].isin(acc)])
            t = pd.read_csv(zf.open(names["NONDERIV_TRANS"]), sep="\t", dtype=str,
                            usecols=["ACCESSION_NUMBER", "TRANS_CODE", "TRANS_DATE"])
            tdates.append(t[t["ACCESSION_NUMBER"].isin(acc) & (t["TRANS_CODE"].str.strip() == "P")])
    foot = pd.concat(feet).groupby("ACCESSION_NUMBER")["FOOTNOTE_TXT"].apply(lambda s: " ".join(s.fillna("")))
    for c, pat in CATS.items():
        hit = foot[foot.str.contains(pat, flags=re.I, regex=True)].index
        ok[c] = ok["ACCESSION_NUMBER"].isin(hit)
    td = pd.concat(tdates)
    td["d"] = pd.to_datetime(td["TRANS_DATE"], format="%d-%b-%Y", errors="coerce")
    first = td.groupby("ACCESSION_NUMBER")["d"].min()
    ok["retard_j"] = (ok["filing_date"] - ok["ACCESSION_NUMBER"].map(first)).dt.days
    t = ok["titles"].fillna("").str.upper()
    ok["ceo_cfo"] = t.str.contains(r"\bCEO\b|CHIEF EXECUTIVE|\bCFO\b|CHIEF FINANCIAL|PRESIDENT", regex=True)
    ok["plusieurs_dirigeants"] = (ok["n_owners"].fillna(1) > 1) | (ok["n_filings"] > 1)

    def line(lab, m):
        x = ok.loc[m, "excess"]
        if len(x) < 30:
            return f"| {lab} | {len(x)} | n.s. | | | |"
        se = x.std() / np.sqrt(len(x))
        f = lambda v: f"{v * 100:+.2f} %".replace(".", ",")
        return (f"| {lab} | {len(x):,} | {f(x.mean())} ± {se * 100:.2f} | {f((1 + x.mean()) ** 4 - 1)} | {f(x.median())} | "
                f"{(x > 0).mean() * 100:.0f} % |").replace(",", " ", 1) if False else \
               (f"| {lab} | {len(x):,} | {f(x.mean())} (± {se * 100:.2f}) | {f((1 + x.mean()) ** 4 - 1)} | {f(x.median())} | "
                f"{(x > 0).mean() * 100:.0f} % |".replace("(± 0.", "(± 0,").replace("(± 1.", "(± 1,").replace("(± 2.", "(± 2,"))

    any_flag = ok["offre"] | ok["plan_salarie"] | ok["conversion_ou_fusion"]
    H = "| Groupe | Événements | Excès moyen 3 mois (± erreur-type) | Annualisé | Médian | Gagnants |\n|---|---|---|---|---|---|"
    L = ["# E1, diagnostic du paramétrage", "",
         "Lecture descriptive des 12 752 événements de `results/e1.md`, contre IWM. **Ne change pas le verdict E1.**", "",
         "## 1. Achats qui ne sont peut-être pas des achats en bourse",
         "Repérés par mots-clés dans les notes de bas de page du Form 4 (souscription à une offre, plan salarié, conversion).", "", H,
         line("Tous", ok.index == ok.index),
         line("Note « offre » (IPO, placement, souscription)", ok["offre"]),
         line("Note « plan salarié » (ESPP, DRIP, 401(k))", ok["plan_salarie"]),
         line("Note « conversion ou fusion »", ok["conversion_ou_fusion"]),
         line("**Sans aucune de ces notes**", ~any_flag), "",
         "## 2. Retard de déclaration (dépôt − 1er achat)", "", H]
    for lab, m in [("0 à 2 jours (dans les règles)", ok["retard_j"] <= 2), ("3 à 10 jours", ok["retard_j"].between(3, 10)),
                   ("Plus de 10 jours", ok["retard_j"] > 10)]:
        L.append(line(lab, m))
    L += ["", "## 3. Deux signaux de la littérature, pour information", "",
          "Sous-groupes regardés **après** avoir vu les données : ils ne peuvent servir qu'à formuler une hypothèse à tester ailleurs.", "", H,
          line("Titre CEO, CFO ou président", ok["ceo_cfo"]), line("Administrateur ou autre dirigeant", ~ok["ceo_cfo"]),
          line("Plusieurs dirigeants le même jour", ok["plusieurs_dirigeants"]), line("Un seul dirigeant", ~ok["plusieurs_dirigeants"]),
          line("CEO/CFO sans note « offre », retard ≤ 2 j", ok["ceo_cfo"] & ~any_flag & (ok["retard_j"] <= 2))]
    (ROOT / "results" / "e1_diagnostic.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    ok.loc[ok["offre"], ["filing_date", "ISSUERNAME", "amount", "excess", "ACCESSION_NUMBER"]].head(8).to_csv("/dev/stdout", index=False)
    print(foot[foot.index.isin(ok.loc[ok["offre"], "ACCESSION_NUMBER"])].str[:220].head(6).to_string())


if __name__ == "__main__":
    main()
