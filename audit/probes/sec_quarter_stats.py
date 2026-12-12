"""Sonde de faisabilité : statistiques sur un trimestre des « Insider Transactions Data Sets » de la SEC.

Usage :
    python3 -I sec_quarter_stats.py <dossier_dézippé_du_trimestre>

Bibliothèque standard uniquement.

v2 (12/12/2026, après red team) :
- amendements 4/A exclus (ils doublonnent le dépôt d'origine) ;
- rôles classés par expression régulière (« vice president » n'est plus compté CEO) ;
- acheteurs comptés par couple (société, déclarant), pas par ligne ;
- clusters stricts : personnes physiques, dirigeants ou administrateurs, hors actionnaires > 10 % ;
- délais calculés depuis la dernière transaction du dépôt, jours fériés US exclus ;
- 10b5-1 : drapeau structuré + recherche dans les notes de bas de page ;
- émetteurs sans ticker négociable (symbole NONE) comptés à part.
"""

import csv
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

csv.field_size_limit(10**9)

# Jours fériés de la bourse US utiles aux trimestres sondés (à compléter si besoin).
US_HOLIDAYS = {
    date(2025, 1, 1), date(2025, 1, 9), date(2025, 1, 20), date(2025, 2, 17), date(2025, 4, 18),
    date(2025, 5, 26), date(2025, 6, 19), date(2025, 7, 4), date(2025, 9, 1), date(2025, 11, 27),
    date(2025, 12, 25),
}

ENTITY = re.compile(r"\b(LP|L\.P\.|LLC|L\.L\.C\.|INC|CORP|FUND|TRUST|PARTNERS|CAPITAL|HOLDINGS|LTD|MANAGEMENT|ADVISORS|GROUP)\b", re.I)
VP = re.compile(r"\b(senior|executive|sr\.?|exec\.?)?\s*(vice[- ]president|vp|svp|evp)\b", re.I)
CFO = re.compile(r"\b(chief financial officer|cfo|principal financial officer)\b", re.I)
CEO = re.compile(r"\b(chief executive officer|ceo|principal executive officer|president)\b", re.I)


def read_tsv(path):
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        yield from csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)


def parse_date(s):
    for fmt in ("%d-%b-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s.strip(), fmt).date()
        except (ValueError, AttributeError):
            pass
    return None


def business_days(d1, d2):
    if d2 < d1:
        return -1
    n, d = 0, d1
    while d < d2:
        d += timedelta(days=1)
        if d.weekday() < 5 and d not in US_HOLIDAYS:
            n += 1
    return n


def q(values, p):
    v = sorted(values)
    return v[int(round((len(v) - 1) * p))] if v else None


def role_of(owner):
    rel = (owner["RPTOWNER_RELATIONSHIP"] or "").replace(" ", "").lower()
    title = owner["RPTOWNER_TITLE"] or ""
    title_wo_vp = VP.sub(" ", title)
    if "officer" in rel or "director" in rel:
        if CFO.search(title):
            return "CFO"
        if CEO.search(title_wo_vp):
            return "CEO / président"
        if "officer" in rel:
            return "autre dirigeant"
        return "administrateur"
    if "tenpercentowner" in rel:
        return "actionnaire > 10 %"
    return "autre"


def main(folder):
    folder = Path(folder)
    subs = {r["ACCESSION_NUMBER"]: r for r in read_tsv(folder / "SUBMISSION.tsv") if r["DOCUMENT_TYPE"] == "4"}
    owners = defaultdict(list)
    for r in read_tsv(folder / "REPORTINGOWNER.tsv"):
        if r["ACCESSION_NUMBER"] in subs:
            owners[r["ACCESSION_NUMBER"]].append(r)
    foot_10b51 = {r["ACCESSION_NUMBER"] for r in read_tsv(folder / "FOOTNOTES.tsv")
                  if r["ACCESSION_NUMBER"] in subs and "10b5-1" in (r["FOOTNOTE_TXT"] or "")}

    codes, lines = Counter(), defaultdict(list)
    for r in read_tsv(folder / "NONDERIV_TRANS.tsv"):
        acc = r["ACCESSION_NUMBER"]
        if acc not in subs:
            continue
        codes[r["TRANS_CODE"]] += 1
        if r["TRANS_CODE"] != "P" or r["TRANS_ACQUIRED_DISP_CD"] != "A":
            continue
        try:
            amount = float(r["TRANS_SHARES"] or 0) * float(r["TRANS_PRICEPERSHARE"] or 0)
        except ValueError:
            amount = 0.0
        lines[acc].append((parse_date(r["TRANS_DATE"]), amount))

    print(f"Form 4 (hors amendements 4/A) : {len(subs)}")
    print("Codes de transaction les plus fréquents :", ", ".join(f"{c}={n}" for c, n in codes.most_common(8)))
    print(f"Lignes d'achat sur le marché (P, acquisition) : {sum(len(v) for v in lines.values())}")
    print(f"Dépôts contenant au moins un achat : {len(lines)}")
    no_ticker = [a for a in lines if (subs[a]["ISSUERTRADINGSYMBOL"] or "").strip().upper() in ("", "NONE", "N/A")]
    print(f"  dont émetteurs sans ticker négociable : {len(no_ticker)}")
    tradable = [a for a in lines if a not in set(no_ticker)]
    print(f"Sociétés distinctes (toutes / négociables) : {len({subs[a]['ISSUERCIK'] for a in lines})} / {len({subs[a]['ISSUERCIK'] for a in tradable})}")

    lags_last, lags_first, amounts, amounts_people = [], [], [], []
    pairs = {}  # (issuer, owner) -> rôle
    events = []  # (issuer, owner, date, strict)
    flag = Counter()
    for acc in tradable:
        sub, rows = subs[acc], lines[acc]
        fdate = parse_date(sub["FILING_DATE"])
        dates = [d for d, _ in rows if d]
        amount = sum(a for _, a in rows)
        if dates and fdate:
            lags_last.append(business_days(max(dates), fdate))
            lags_first.append(business_days(min(dates), fdate))
        if amount > 0:
            amounts.append(amount)
        aff = (sub.get("AFF10B5ONE") or "").strip().lower()
        flag["oui" if aff in ("1", "true") or acc in foot_10b51 else "non"] += 1
        people_only = True
        for o in owners.get(acc, []):
            role = role_of(o)
            is_entity = bool(ENTITY.search(o["RPTOWNERNAME"] or ""))
            strict = role in ("CEO / président", "CFO", "autre dirigeant", "administrateur") and not is_entity \
                and "tenpercentowner" not in (o["RPTOWNER_RELATIONSHIP"] or "").replace(" ", "").lower()
            people_only &= strict
            pairs[(sub["ISSUERCIK"], o["RPTOWNERCIK"])] = role
            if dates:
                events.append((sub["ISSUERCIK"], o["RPTOWNERCIK"], max(dates), strict))
        if people_only and amount > 0:
            amounts_people.append(amount)

    print("\nDélai dernière transaction → dépôt (jours ouvrés US) :")
    print(f"  médiane {statistics.median(lags_last)} ; P90 {q(lags_last, .9)}")
    print(f"  ≤ 2 jours : {sum(0 <= x <= 2 for x in lags_last) / len(lags_last):.1%} ; > 10 jours : {sum(x > 10 for x in lags_last) / len(lags_last):.1%}")
    print(f"  (depuis la première transaction : ≤ 2 jours {sum(0 <= x <= 2 for x in lags_first) / len(lags_first):.1%})")

    for label, vals in (("tous déclarants", amounts), ("dirigeants et administrateurs, personnes physiques", amounts_people)):
        print(f"\nMontant par dépôt, {label} ({len(vals)} dépôts, montant > 0) :")
        print(f"  P25 {q(vals, .25):,.0f} $ ; médiane {q(vals, .5):,.0f} $ ; P75 {q(vals, .75):,.0f} $ ; P90 {q(vals, .9):,.0f} $")
        print(f"  ≥ 100 000 $ : {sum(v >= 1e5 for v in vals)} ; ≥ 1 M$ : {sum(v >= 1e6 for v in vals)}")

    print("\nAcheteurs distincts par couple (société, déclarant) :")
    for r, n in Counter(pairs.values()).most_common():
        print(f"  {r} : {n}")
    print(f"\nPlan 10b5-1 (drapeau ou note de bas de page) : {flag['oui']} sur {sum(flag.values())} ({flag['oui'] / sum(flag.values()):.1%})")

    def clusters(min_people, strict_only):
        by_issuer = defaultdict(list)
        for iss, own, d, strict in events:
            if strict or not strict_only:
                by_issuer[iss].append((d, own))
        n = 0
        for evs in by_issuer.values():
            evs.sort()
            n += any(len({o for dd, o in evs if 0 <= (dd - d).days <= 30}) >= min_people for d, _ in evs)
        return n, len(by_issuer)

    for mp, so, label in ((2, False, "≥ 2 déclarants, tous"), (2, True, "≥ 2 personnes, dirigeants/administrateurs"),
                          (3, True, "≥ 3 personnes, dirigeants/administrateurs")):
        n, tot = clusters(mp, so)
        print(f"Sociétés avec cluster sur 30 jours ({label}) : {n} sur {tot}")


if __name__ == "__main__":
    main(sys.argv[1])
