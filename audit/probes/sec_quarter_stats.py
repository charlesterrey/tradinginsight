"""Sonde de faisabilité : statistiques sur un trimestre des « Insider Transactions Data Sets » de la SEC.

Usage :
    python3 -I sec_quarter_stats.py <dossier_dézippé_du_trimestre>

Bibliothèque standard uniquement. Mesure :
- volume de Form 4 et d'achats sur le marché (code P, non dérivés) ;
- délai entre transaction et dépôt ;
- montants, rôles des acheteurs, part des plans 10b5-1 ;
- nombre de « clusters » (≥ 2 dirigeants distincts achetant la même société dans une fenêtre de 30 jours).
"""

import csv
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

csv.field_size_limit(10**9)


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
    """Jours ouvrés entre d1 (exclu) et d2 (inclus), sans jours fériés."""
    if d2 < d1:
        return -1
    n, d = 0, d1
    from datetime import timedelta
    while d < d2:
        d += timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    return n


def pct(values, q):
    values = sorted(values)
    if not values:
        return None
    k = int(round((len(values) - 1) * q))
    return values[k]


def main(folder):
    folder = Path(folder)
    subs = {}
    for r in read_tsv(folder / "SUBMISSION.tsv"):
        if r["DOCUMENT_TYPE"] in ("4", "4/A"):
            subs[r["ACCESSION_NUMBER"]] = r

    owners = defaultdict(list)
    for r in read_tsv(folder / "REPORTINGOWNER.tsv"):
        if r["ACCESSION_NUMBER"] in subs:
            owners[r["ACCESSION_NUMBER"]].append(r)

    purchases = []
    codes = Counter()
    for r in read_tsv(folder / "NONDERIV_TRANS.tsv"):
        acc = r["ACCESSION_NUMBER"]
        if acc not in subs:
            continue
        codes[r["TRANS_CODE"]] += 1
        if r["TRANS_CODE"] != "P" or r["TRANS_ACQUIRED_DISP_CD"] != "A":
            continue
        try:
            shares = float(r["TRANS_SHARES"] or 0)
            price = float(r["TRANS_PRICEPERSHARE"] or 0)
        except ValueError:
            continue
        purchases.append({
            "acc": acc,
            "sub": subs[acc],
            "trans_date": parse_date(r["TRANS_DATE"]),
            "amount": shares * price,
            "price": price,
        })

    n4 = sum(1 for s in subs.values() if s["DOCUMENT_TYPE"] == "4")
    print(f"Form 4 (hors amendements) : {n4}")
    print(f"Lignes de transactions non dérivées : {sum(codes.values())}")
    print("Codes les plus fréquents :", ", ".join(f"{c}={n}" for c, n in codes.most_common(8)))
    print(f"Lignes d'achat sur le marché (P) : {len(purchases)}")

    # Regrouper par dépôt (un dépôt = une décision d'achat, parfois en plusieurs lignes)
    by_filing = defaultdict(list)
    for p in purchases:
        by_filing[p["acc"]].append(p)
    print(f"Dépôts contenant au moins un achat P : {len(by_filing)}")
    issuers = {p["sub"]["ISSUERCIK"] for p in purchases}
    print(f"Sociétés distinctes concernées : {len(issuers)}")

    lags, amounts, aff = [], [], Counter()
    roles = Counter()
    events = []  # (issuer, owner, date)
    for acc, rows in by_filing.items():
        sub = rows[0]["sub"]
        fdate = parse_date(sub["FILING_DATE"])
        tdate = min((r["trans_date"] for r in rows if r["trans_date"]), default=None)
        amount = sum(r["amount"] for r in rows)
        amounts.append(amount)
        if fdate and tdate:
            lags.append(business_days(tdate, fdate))
        aff[(sub.get("AFF10B5ONE") or "").strip().lower() or "vide"] += 1
        for o in owners.get(acc, []):
            rel = (o["RPTOWNER_RELATIONSHIP"] or "").lower()
            title = (o["RPTOWNER_TITLE"] or "").lower()
            if any(k in title for k in ("chief executive", "ceo", "president")):
                roles["CEO / président"] += 1
            elif any(k in title for k in ("chief financial", "cfo")):
                roles["CFO"] += 1
            elif "officer" in rel:
                roles["autre dirigeant"] += 1
            elif "director" in rel:
                roles["administrateur"] += 1
            elif "tenpercentowner" in rel.replace(" ", "") or "10%" in rel:
                roles["actionnaire > 10 %"] += 1
            else:
                roles["autre"] += 1
            if tdate:
                events.append((sub["ISSUERCIK"], o["RPTOWNERCIK"], tdate))

    print("\nDélai transaction → dépôt (jours ouvrés) :")
    print(f"  médiane {statistics.median(lags)} ; P75 {pct(lags, .75)} ; P90 {pct(lags, .90)} ; P99 {pct(lags, .99)}")
    print(f"  ≤ 2 jours ouvrés : {sum(1 for l in lags if 0 <= l <= 2) / len(lags):.1%}")
    print(f"  > 10 jours ouvrés (dépôts tardifs) : {sum(1 for l in lags if l > 10) / len(lags):.1%}")

    print("\nMontant par dépôt (USD) :")
    for q in (.25, .5, .75, .9):
        print(f"  P{int(q*100)} : {pct(amounts, q):,.0f}")
    for seuil in (10_000, 100_000, 1_000_000):
        print(f"  ≥ {seuil:,} $ : {sum(1 for a in amounts if a >= seuil)} dépôts")

    print("\nRôle des acheteurs (par dirigeant et par dépôt) :")
    for r, n in roles.most_common():
        print(f"  {r} : {n}")
    print("\nIndicateur 10b5-1 sur les dépôts d'achat :", dict(aff))

    # Clusters : ≥ 2 dirigeants distincts, même société, fenêtre de 30 jours
    by_issuer = defaultdict(list)
    for iss, own, d in events:
        by_issuer[iss].append((d, own))
    clusters = 0
    for iss, evs in by_issuer.items():
        evs.sort()
        found = False
        for i, (d, _) in enumerate(evs):
            window = {o for dd, o in evs if 0 <= (dd - d).days <= 30}
            if len(window) >= 2:
                found = True
                break
        clusters += found
    print(f"\nSociétés avec un cluster (≥ 2 dirigeants en 30 jours) : {clusters}")


if __name__ == "__main__":
    main(sys.argv[1])
