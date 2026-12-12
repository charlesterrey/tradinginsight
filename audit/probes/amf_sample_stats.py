"""Sonde de faisabilité : échantillon des déclarations de dirigeants publiées par l'AMF (BDIF).

Usage :
    python3 -I amf_sample_stats.py <dossier_de_travail> [nombre_de_declarations]

- Liste les déclarations (type DD) via l'API JSON publique utilisée par le site BDIF.
- Télécharge chaque PDF (1 requête par seconde au plus) et en extrait le texte avec `pdftotext`.
- Mesure : part des acquisitions, délai transaction → publication, montants, fonctions.

Bibliothèque standard + `pdftotext` (poppler) déjà présent sur la machine.
"""

import json
import re
import statistics
import subprocess
import sys
import time
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

API = "https://bdif.amf-france.org/back/api/v1"
UA = {"User-Agent": "Mozilla/5.0 tradinginsight-research"}
MOIS = {m: i for i, m in enumerate(
    ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
     "septembre", "octobre", "novembre", "décembre"], start=1)}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def fr_date(s):
    m = re.search(r"(\d{1,2})\s+([a-zéû]+)\s+(\d{4})", s or "")
    if not m or m.group(2) not in MOIS:
        return None
    return date(int(m.group(3)), MOIS[m.group(2)], int(m.group(1)))


def business_days(d1, d2):
    if d2 < d1:
        return -1
    n, d = 0, d1
    while d < d2:
        d += timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    return n


def field(text, label):
    m = re.search(label + r"\s*:\s*(.+)", text)
    return m.group(1).strip() if m else None


def num(s):
    if not s:
        return None
    s = s.replace(" ", "").replace(" ", "")
    m = re.search(r"[\d.,]+", s)
    if not m:
        return None
    v = m.group(0)
    if "," in v and "." in v:
        v = v.replace(",", "")
    v = v.replace(",", ".")
    try:
        return float(v)
    except ValueError:
        return None


def parse(text):
    fr = text.split("Individual notification")[0]  # partie française seulement
    return {
        "isin": (re.search(r"\b([A-Z]{2}[A-Z0-9]{9}\d)\b", fr) or [None, None])[1],
        "personne": field(fr, r"PERSONNE ETROITEMENT LIEE :\s*\n\s*") or None,
        "date_transaction": fr_date(field(fr, "DATE DE LA TRANSACTION")),
        "date_reception": fr_date(field(fr, "DATE DE RECEPTION DE LA NOTIFICATION")),
        "nature": (field(fr, "NATURE DE LA TRANSACTION") or "").lower(),
        "instrument": (field(fr, "DESCRIPTION DE L’INSTRUMENT FINANCIER") or "").lower(),
        "lieu": field(fr, "LIEU DE LA TRANSACTION"),
        "prix": num(field(fr.split("INFORMATIONS AGREGEES")[-1], "PRIX")),
        "volume": num(field(fr.split("INFORMATIONS AGREGEES")[-1], "VOLUME")),
        "options": "NON" not in (field(fr, r"PERFORMANCES") or "NON"),
    }


def main(workdir, n):
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    items = []
    for start in range(0, n, 100):
        page = json.loads(get(f"{API}/informations?typesInformation=DD&from={start}&size={min(100, n - start)}"))
        items.extend(page["result"])
        time.sleep(1)
    rows = []
    for it in items:
        doc = it["documents"][0]
        pdf = workdir / doc["nomFichier"]
        if not pdf.exists():
            pdf.write_bytes(get(f"{API}/documents/{doc['path']}"))
            time.sleep(1)
        text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout
        r = parse(text)
        r["date_publication"] = datetime.fromisoformat(it["dateMiseEnLigne"][:19]).date()
        r["societe"] = it["societes"][0]["raisonSociale"] if it["societes"] else None
        m = re.search(r",\s*([^\n]+)", text.split("PERSONNE ETROITEMENT LIEE :")[-1].strip().split("\n")[0])
        r["fonction"] = (m.group(1).strip().lower() if m else "?")
        rows.append(r)

    (workdir / "echantillon.json").write_text(json.dumps(rows, default=str, ensure_ascii=False, indent=1))

    print(f"Déclarations analysées : {len(rows)}")
    pubs = [r["date_publication"] for r in rows]
    print(f"Période de publication : {min(pubs)} → {max(pubs)}")
    print(f"Sociétés distinctes : {len({r['societe'] for r in rows})}")
    print("Nature des opérations :", Counter(r["nature"] for r in rows).most_common(8))
    print("Instruments :", Counter(r["instrument"] for r in rows).most_common(5))

    acq = [r for r in rows if r["nature"].startswith("acquisition") and r["instrument"].startswith("action")
           and not r["options"]]
    print(f"\nAcquisitions d'actions hors options/AGA : {len(acq)} ({len(acq) / len(rows):.0%})")
    lieux = Counter((r["lieu"] or "?").split()[0] for r in acq)
    print("Lieux :", lieux.most_common(5))

    lag_pub = [business_days(r["date_transaction"], r["date_publication"]) for r in rows
               if r["date_transaction"] and r["date_publication"]]
    lag_rec = [business_days(r["date_transaction"], r["date_reception"]) for r in rows
               if r["date_transaction"] and r["date_reception"]]
    lag_amf = [business_days(r["date_reception"], r["date_publication"]) for r in rows
               if r["date_reception"] and r["date_publication"]]

    def desc(v):
        v = sorted(x for x in v if x >= 0)
        q = lambda p: v[int(round((len(v) - 1) * p))]
        return f"médiane {statistics.median(v)} ; P75 {q(.75)} ; P90 {q(.9)} ; max {v[-1]}"

    print("\nDélais en jours ouvrés (toutes déclarations) :")
    print("  transaction → réception AMF :", desc(lag_rec))
    print("  réception AMF → mise en ligne :", desc(lag_amf))
    print("  transaction → mise en ligne :", desc(lag_pub))
    print(f"  mise en ligne ≤ 3 jours ouvrés : {sum(1 for l in lag_pub if 0 <= l <= 3) / len(lag_pub):.0%}")
    print(f"  mise en ligne > 10 jours ouvrés : {sum(1 for l in lag_pub if l > 10) / len(lag_pub):.0%}")

    montants = sorted(r["prix"] * r["volume"] for r in acq if r["prix"] and r["volume"])
    if montants:
        q = lambda p: montants[int(round((len(montants) - 1) * p))]
        print(f"\nMontant des acquisitions (€) : P25 {q(.25):,.0f} ; médiane {q(.5):,.0f} ; P75 {q(.75):,.0f} ; P90 {q(.9):,.0f}")
    print("\nFonctions déclarées (acquisitions) :", Counter(r["fonction"] for r in acq).most_common(10))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 200)
