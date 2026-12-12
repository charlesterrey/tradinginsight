"""Sonde de faisabilité : échantillon des déclarations de dirigeants publiées par l'AMF (BDIF).

Usage :
    python3 -I amf_sample_stats.py <dossier_de_travail> [nombre_de_declarations]

- Liste les déclarations (type DD) via l'API JSON publique utilisée par le site BDIF.
- Télécharge chaque PDF (1 requête par seconde au plus) et en extrait le texte avec `pdftotext`.
- Mesure : part des acquisitions, délai transaction → publication, montants, fonctions.

Bibliothèque standard + `pdftotext` (poppler) déjà présent sur la machine.

v2 (12/12/2026, après red team) :
- une ligne par opération (blocs « DETAIL DE LA TRANSACTION N »), plus de mélange entre blocs ;
- acquisition stricte : nature « Acquisition », action, prix > 0, sur un marché, hors options et actions gratuites ;
- dates invalides (hors [réception - 120 jours, réception]) écartées et comptées ;
- fonction lue après la dernière virgule ; personnes morales repérées ;
- liste des déclarations mise en cache (`liste.json`) pour rejouer sans requête.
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


ENTITE = re.compile(r"\b(SAS|SA|SARL|SCA|SE|SCI|HOLDING|FONDS|FUND|PERSONNE MORALE|SOCIETE|SOCIÉTÉ|INVEST|PARTICIPATIONS|LIMITED|LTD|BV|GMBH)\b", re.I)


def parse(text):
    fr = text.split("Individual notification")[0]  # partie française seulement
    head = fr.split("DETAIL DE LA TRANSACTION")[0]
    m = re.search(r"PERSONNE ETROITEMENT LIEE :\s*\n\s*(.+)", head)
    declarant = m.group(1).strip() if m else ""
    nom, _, fonction = declarant.rpartition(",")
    decl = {
        "declarant": nom.strip() or declarant,
        "fonction": fonction.strip().lower() if nom else "?",
        "personne_morale": bool(ENTITE.search(nom or declarant)) or "lié" in declarant.lower(),
        "modification": "modification" in (field(head, r"MODIFICATION:\s*\n\s*") or "").lower(),
        "date_reception": fr_date(field(fr, "DATE DE RECEPTION DE LA NOTIFICATION")),
    }
    blocs = re.split(r"DETAIL DE LA TRANSACTION(?: \d+)?\s*\n", fr)[1:]
    ops = []
    for b in blocs:
        agg = b.split("INFORMATIONS AGREGEES")[-1]
        ops.append({
            "date_transaction": fr_date(field(b, "DATE DE LA TRANSACTION")),
            "lieu": field(b, "LIEU DE LA TRANSACTION") or "",
            "nature": (field(b, "NATURE DE LA TRANSACTION") or "").lower(),
            "instrument": (field(b, "DESCRIPTION DE L’INSTRUMENT FINANCIER") or "").lower(),
            "isin": (re.search(r"\b([A-Z]{2}[A-Z0-9]{9}\d)\b", b) or re.search(r"\b([A-Z]{2}[A-Z0-9]{9}\d)\b", head) or [None, None])[1],
            "prix": num(field(agg, "PRIX")),
            "volume": num(field(agg, "VOLUME")),
            "devise": (re.search(r"PRIX\s*:\s*[\d.,\s]+([A-Za-z]+)", agg) or [None, "?"])[1],
            "options": "NON" not in (field(b, r"PERFORMANCES") or "NON"),
        })
    return decl, ops


def utile(op):
    return (op["nature"] == "acquisition" and op["instrument"].startswith("action") and not op["options"]
            and (op["prix"] or 0) > 0 and not op["lieu"].lower().startswith("hors"))


def main(workdir, n):
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    cache = workdir / "liste.json"
    if cache.exists():
        items = json.loads(cache.read_text())
    else:
        items = []
        for start in range(0, n, 100):
            page = json.loads(get(f"{API}/informations?typesInformation=DD&from={start}&size={min(100, n - start)}"))
            items.extend(page["result"])
            time.sleep(2)
        cache.write_text(json.dumps(items, ensure_ascii=False))
    decls, ops = [], []
    for it in items:
        doc = it["documents"][0]
        pdf = workdir / doc["nomFichier"]
        if not pdf.exists():
            pdf.write_bytes(get(f"{API}/documents/{doc['path']}"))
            time.sleep(2)
        text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout
        d, o = parse(text)
        d["numero"] = it["numero"]
        d["date_publication"] = datetime.fromisoformat(it["dateMiseEnLigne"][:19])
        d["societe"] = it["societes"][0]["raisonSociale"] if it["societes"] else None
        invalides = 0
        for x in o:
            x["numero"] = it["numero"]
            t, r = x["date_transaction"], d["date_reception"]
            if t and r and not (r - timedelta(days=120) <= t <= r):
                x["date_transaction"], invalides = None, invalides + 1
        d["dates_invalides"] = invalides
        d["ops"] = o
        decls.append(d)
        ops.extend(o)

    (workdir / "echantillon.json").write_text(json.dumps(decls, default=str, ensure_ascii=False, indent=1))

    print(f"Déclarations : {len(decls)} ; opérations : {len(ops)} ; déclarations à plusieurs opérations : {sum(len(d['ops']) > 1 for d in decls)}")
    pubs = [d["date_publication"] for d in decls]
    print(f"Période de publication : {min(pubs).date()} → {max(pubs).date()} ; sociétés distinctes : {len({d['societe'] for d in decls})}")
    print("Nature des opérations :", Counter(o["nature"] for o in ops).most_common(8))
    print(f"Dates de transaction invalides écartées : {sum(d['dates_invalides'] for d in decls)}")
    print(f"Déclarants personnes morales ou liées : {sum(d['personne_morale'] for d in decls)}")

    util_ops = [o for o in ops if utile(o)]
    util_decls = [d for d in decls if any(utile(o) for o in d["ops"])]
    jours = len({p.date() for p in pubs})
    print(f"\nAcquisitions utiles : {len(util_decls)} déclarations ({len(util_decls) / len(decls):.0%}), {len(util_ops)} opérations")
    print(f"  soit {len(util_decls) / jours:.1f} déclarations utiles par jour de publication ({jours} jours)")
    print(f"  dont par des personnes physiques : {sum(not d['personne_morale'] for d in util_decls)}")
    print("Devises :", Counter(o["devise"] for o in util_ops))

    def desc(v):
        v = sorted(x for x in v if x >= 0)
        qq = lambda p: v[int(round((len(v) - 1) * p))]
        return f"médiane {statistics.median(v)} ; P75 {qq(.75)} ; P90 {qq(.9)} ; ≤ 3 j {sum(x <= 3 for x in v) / len(v):.0%} ; > 10 j {sum(x > 10 for x in v) / len(v):.0%}"

    def lags(ds, a, b):
        out = []
        for d in ds:
            ts = [o["date_transaction"] for o in d["ops"] if o["date_transaction"]]
            if not ts:
                continue
            ref = {"tx": max(ts), "rec": d["date_reception"], "pub": d["date_publication"].date()}
            if ref[a] and ref[b]:
                out.append(business_days(ref[a], ref[b]))
        return out

    print("\nDélais en jours ouvrés (dernière opération de la déclaration) :")
    print("  toutes déclarations, transaction → mise en ligne :", desc(lags(decls, "tx", "pub")))
    print("  acquisitions utiles, transaction → mise en ligne :", desc(lags(util_decls, "tx", "pub")))
    print("  réception AMF → mise en ligne :", desc(lags(decls, "rec", "pub")))
    heures = Counter(d["date_publication"].hour for d in decls)
    print("Heure de mise en ligne (heure de Paris) :", sorted(heures.items()))

    montants = sorted(sum(o["prix"] * o["volume"] for o in d["ops"] if utile(o) and o["volume"]) for d in util_decls)
    qq = lambda p: montants[int(round((len(montants) - 1) * p))]
    print(f"\nMontant par déclaration utile (€) : P25 {qq(.25):,.0f} ; médiane {qq(.5):,.0f} ; P75 {qq(.75):,.0f} ; P90 {qq(.9):,.0f}")
    print(f"  ≥ 100 000 € : {sum(m >= 1e5 for m in montants)}")
    print("Fonctions (déclarations utiles) :", Counter(d["fonction"] for d in util_decls).most_common(8))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 200)
