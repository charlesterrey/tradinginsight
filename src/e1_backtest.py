"""Étape 1, test éliminatoire : achats de dirigeants US (Form 4) contre IWM.

Configuration unique : config/e1.yaml, figée par le tag git `cfg-e1`.
Les étapes `prices`, `returns` et `report` refusent de tourner si la
configuration du répertoire diffère de celle du tag.

Usage (depuis la racine du dépôt, avec l'environnement local) :
    .venv/bin/python -I src/e1_backtest.py fetch     # SEC : TSV trimestriels, frames XBRL, tickers (cache data/)
    .venv/bin/python -I src/e1_backtest.py events    # événements, sans aucun prix
    .venv/bin/python -I src/e1_backtest.py prices    # cours Yahoo (cache data/prices/)
    .venv/bin/python -I src/e1_backtest.py returns   # rendements à 3 mois et excès sur IWM
    .venv/bin/python -I src/e1_backtest.py report    # results/e1.md
    .venv/bin/python -I src/e1_backtest.py all

Aucun ordre de bourse n'est passé. Les fichiers téléchargés sont lus, jamais exécutés.
"""

from __future__ import annotations

import io
import json
import math
import os
import re
import subprocess
import sys
import time
import zipfile
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config" / "e1.yaml"
DATA = ROOT / "data"
SEC_DIR = DATA / "sec"
PRICES_DIR = DATA / "prices"
WORK = DATA / "e1"
RESULTS = ROOT / "results"
TAG = "cfg-e1"
PRICE_START = "2016-12-01"
EVENTS_OUT = "e1_evenements.csv"

TSV_NEEDED = ("SUBMISSION", "REPORTINGOWNER", "NONDERIV_TRANS", "FOOTNOTES")
ENTITY = re.compile(r"\b(?:LP|L\.P\.|LLC|L\.L\.C\.|INC|CORP|FUND|TRUST|PARTNERS|CAPITAL|HOLDINGS|LTD|MANAGEMENT|ADVISORS|GROUP)\b", re.I)
NOT_COMMON = re.compile(r"prefer|pfd|note|debenture|bond|warrant|right|convertible", re.I)
NO_TICKER = {"", "NONE", "N/A", "NA", "NULL", "-"}


# ---------------------------------------------------------------- configuration

def load_config() -> dict:
    with open(CONFIG, encoding="utf-8") as f:
        return yaml.safe_load(f)


def check_frozen() -> str:
    """La configuration doit exister au tag cfg-e1 et être identique dans le répertoire."""
    def git(*args):
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)

    rel = str(CONFIG.relative_to(ROOT))
    if git("rev-parse", "-q", "--verify", f"refs/tags/{TAG}").returncode != 0:
        sys.exit(f"Refus : le tag {TAG} n'existe pas. Commiter puis taguer {rel} avant tout calcul de prix.")
    if git("diff", "--quiet", TAG, "--", rel).returncode != 0:
        sys.exit(f"Refus : {rel} diffère de la version taguée {TAG}.")
    return git("rev-parse", "--short", f"{TAG}^{{commit}}").stdout.strip()


def quarters(cfg) -> list[tuple[int, int]]:
    first, last = cfg["donnees"]["trimestres"]["premier"], cfg["donnees"]["trimestres"]["dernier"]
    fy, fq = int(first[:4]), int(first[-1])
    ly, lq = int(last[:4]), int(last[-1])
    out, y, q = [], fy, fq
    while (y, q) <= (ly, lq):
        out.append((y, q))
        y, q = (y + 1, 1) if q == 4 else (y, q + 1)
    return out


# ---------------------------------------------------------------- SEC

class Sec:
    """Client SEC poli : User-Agent avec contact (.env), au plus ~6 requêtes par seconde, cache disque."""

    MIN_INTERVAL = 0.16

    def __init__(self):
        import requests
        from dotenv import load_dotenv

        load_dotenv(ROOT / ".env")
        contact = os.environ.get("SEC_CONTACT", "").strip()
        if "@" not in contact or contact.endswith("exemple.fr"):
            sys.exit("SEC_CONTACT manquant dans .env (voir .env.example). Aucune requête envoyée à la SEC.")
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": f"tradinginsight personal research {contact}",
                               "Accept-Encoding": "gzip, deflate"})
        self.last = 0.0

    def get(self, url: str, dest: Path, allow_404=False) -> bool:
        if dest.exists() and dest.stat().st_size > 0:
            return True
        dest.parent.mkdir(parents=True, exist_ok=True)
        for attempt in range(5):
            wait = self.MIN_INTERVAL - (time.monotonic() - self.last)
            if wait > 0:
                time.sleep(wait)
            self.last = time.monotonic()
            r = self.s.get(url, timeout=120)
            if r.status_code == 200:
                tmp = dest.with_suffix(dest.suffix + ".part")
                tmp.write_bytes(r.content)
                tmp.replace(dest)
                return True
            if r.status_code == 404 and allow_404:
                return False
            if r.status_code in (403, 429, 500, 502, 503):
                time.sleep(10 * (attempt + 1))
                continue
            r.raise_for_status()
        raise RuntimeError(f"Échec répété : {url}")


def cmd_fetch(cfg):
    sec = Sec()
    tpls = cfg["donnees"]["sec_datasets"]
    for y, q in quarters(cfg):
        dest = SEC_DIR / "zips" / f"{y}q{q}_form345.zip"
        ok = any(sec.get(t.format(annee=y, trimestre=q), dest, allow_404=True) for t in tpls)
        print(f"{y}q{q} : ok ({dest.stat().st_size / 1e6:.0f} Mo)" if ok else f"{y}q{q} : ABSENT")
    ftpl = cfg["donnees"]["actions_en_circulation"]
    first_year = quarters(cfg)[0][0] - 2
    for y in range(first_year, date.today().year + 1):
        for q in range(1, 5):
            ok = sec.get(ftpl.format(annee=y, trimestre=q), SEC_DIR / "frames" / f"CY{y}Q{q}I.json", allow_404=True)
            if not ok:
                print(f"frame CY{y}Q{q}I absente")
    sec.get(cfg["donnees"]["tickers_actuels"], SEC_DIR / "company_tickers.json")
    print("Téléchargements SEC terminés (cache : data/sec/).")


# ---------------------------------------------------------------- événements

def read_tsv_from_zip(zf: zipfile.ZipFile, name: str, usecols=None) -> pd.DataFrame:
    member = next(m for m in zf.namelist() if Path(m).name.upper() == f"{name}.TSV")
    with zf.open(member) as raw:
        text = io.TextIOWrapper(raw, encoding="utf-8", errors="replace", newline="")
        df = pd.read_csv(text, sep="\t", quoting=3, dtype=str, keep_default_na=False,
                         usecols=lambda c: usecols is None or c in usecols, on_bad_lines="skip")
    return df


def parse_dates(s: pd.Series) -> pd.Series:
    d = pd.to_datetime(s.str.strip(), format="%d-%b-%Y", errors="coerce")
    miss = d.isna()
    if miss.any():
        d[miss] = pd.to_datetime(s[miss].str.strip(), format="%Y-%m-%d", errors="coerce")
    return d


def to_float(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.str.replace(",", "", regex=False), errors="coerce")


def quarter_filings(path: Path, min_amount: float) -> tuple[pd.DataFrame, dict]:
    """Dépôts Form 4 d'un trimestre qui passent les filtres de config/e1.yaml, sauf la capitalisation."""
    st = {}
    with zipfile.ZipFile(path) as zf:
        sub = read_tsv_from_zip(zf, "SUBMISSION")
        sub = sub[sub["DOCUMENT_TYPE"].str.strip() == "4"]
        st["form4"] = len(sub)
        tr = read_tsv_from_zip(zf, "NONDERIV_TRANS", ["ACCESSION_NUMBER", "TRANS_CODE", "TRANS_ACQUIRED_DISP_CD",
                                                       "TRANS_SHARES", "TRANS_PRICEPERSHARE", "TRANS_DATE",
                                                       "SECURITY_TITLE"])
        tr = tr[(tr["TRANS_CODE"].str.strip() == "P") & (tr["TRANS_ACQUIRED_DISP_CD"].str.strip() == "A")
                & tr["ACCESSION_NUMBER"].isin(sub["ACCESSION_NUMBER"])
                & ~tr["SECURITY_TITLE"].str.contains(NOT_COMMON)]
        tr = tr.assign(sh=to_float(tr["TRANS_SHARES"]), px=to_float(tr["TRANS_PRICEPERSHARE"]))
        tr = tr.assign(amt=(tr["sh"] * tr["px"]).fillna(0.0))
        agg = tr.groupby("ACCESSION_NUMBER").agg(amount=("amt", "sum"), shares=("sh", "sum"), n_lines=("amt", "size"))
        st["depots_achat"] = len(agg)
        own = read_tsv_from_zip(zf, "REPORTINGOWNER", ["ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNERNAME",
                                                        "RPTOWNER_RELATIONSHIP", "RPTOWNER_TITLE"])
        own = own[own["ACCESSION_NUMBER"].isin(agg.index)]
        foot = read_tsv_from_zip(zf, "FOOTNOTES", ["ACCESSION_NUMBER", "FOOTNOTE_TXT"])
        foot = foot[foot["ACCESSION_NUMBER"].isin(agg.index)]
        f10b51 = set(foot.loc[foot["FOOTNOTE_TXT"].str.contains("10b5-1", case=False, regex=False), "ACCESSION_NUMBER"])

    rel = own["RPTOWNER_RELATIONSHIP"].str.replace(" ", "", regex=False).str.lower()
    own = own.assign(strict=(rel.str.contains("officer") | rel.str.contains("director"))
                     & ~rel.str.contains("tenpercentowner")
                     & ~own["RPTOWNERNAME"].str.contains(ENTITY))
    og = own.groupby("ACCESSION_NUMBER").agg(all_strict=("strict", "all"), n_owners=("strict", "size"),
                                             owners=("RPTOWNERNAME", lambda x: " | ".join(x)),
                                             titles=("RPTOWNER_TITLE", lambda x: " | ".join(t for t in x if t)),
                                             relationships=("RPTOWNER_RELATIONSHIP", lambda x: " | ".join(x)))
    df = sub.set_index("ACCESSION_NUMBER").join(agg, how="inner").join(og, how="left")
    df["all_strict"] = df["all_strict"].fillna(False).astype(bool)
    aff = df["AFF10B5ONE"].str.strip().str.lower() if "AFF10B5ONE" in df else pd.Series("", index=df.index)
    df["is_10b51"] = aff.isin(["1", "true"]) | df.index.isin(f10b51)
    sym = df["ISSUERTRADINGSYMBOL"].str.strip().str.upper()
    df["tradable"] = ~sym.isin(NO_TICKER)

    keep = df["all_strict"]
    st["personnes_physiques_dirigeants"] = int(keep.sum())
    keep &= ~df["is_10b51"]
    st["hors_10b5_1"] = int(keep.sum())
    keep &= df["amount"] >= min_amount
    st["montant_ok"] = int(keep.sum())
    keep &= df["tradable"]
    st["ticker_ok"] = int(keep.sum())
    out = df[keep].copy()
    out["filing_date"] = parse_dates(out["FILING_DATE"])
    out = out[out["filing_date"].notna()]
    out["wavg_price"] = out["amount"] / out["shares"]
    out = out.reset_index().rename(columns={"index": "ACCESSION_NUMBER"})
    cols = ["ACCESSION_NUMBER", "ISSUERCIK", "ISSUERNAME", "ISSUERTRADINGSYMBOL", "filing_date", "amount", "shares",
            "wavg_price", "n_lines", "n_owners", "owners", "titles", "relationships"]
    return out[cols], st


def load_shares_outstanding() -> dict[int, tuple[np.ndarray, np.ndarray]]:
    rows = []
    for p in sorted((SEC_DIR / "frames").glob("CY*I.json")):
        with open(p, encoding="utf-8") as f:
            js = json.load(f)
        for d in js.get("data", []):
            if d.get("val") and d.get("end"):
                rows.append((int(d["cik"]), d["end"], float(d["val"])))
    so = pd.DataFrame(rows, columns=["cik", "end", "val"]).drop_duplicates(["cik", "end"])
    so["end"] = pd.to_datetime(so["end"])
    so = so.sort_values(["cik", "end"])
    return {cik: (g["end"].values, g["val"].values) for cik, g in so.groupby("cik")}


def shares_at(table, cik: int, d: pd.Timestamp):
    if cik not in table:
        return math.nan, None
    ends, vals = table[cik]
    d64 = np.datetime64(d)
    i = np.searchsorted(ends, d64, side="right") - 1
    if i >= 0 and (d64 - ends[i]) <= np.timedelta64(730, "D"):
        return vals[i], pd.Timestamp(ends[i])
    j = i + 1
    if j < len(ends) and (ends[j] - d64) <= np.timedelta64(365, "D"):
        return vals[j], pd.Timestamp(ends[j])
    return math.nan, None


def cmd_events(cfg):
    ev_cfg = cfg["evenement"]
    min_amount, min_cap = float(ev_cfg["montant_min_usd"]), float(ev_cfg["capitalisation_min_usd"])
    frames, stats = [], []
    for y, q in quarters(cfg):
        path = SEC_DIR / "zips" / f"{y}q{q}_form345.zip"
        if not path.exists():
            sys.exit(f"Manque {path} : lancer d'abord `fetch`.")
        f, st = quarter_filings(path, min_amount)
        st["trimestre"] = f"{y}q{q}"
        stats.append(st)
        frames.append(f)
        print(f"{y}q{q} : {st['form4']} Form 4, {st['depots_achat']} dépôts d'achat, {st['ticker_ok']} retenus avant capitalisation")
    ev = pd.concat(frames, ignore_index=True)
    ev = ev.drop_duplicates("ACCESSION_NUMBER")

    so = load_shares_outstanding()
    caps = [shares_at(so, int(c), d) for c, d in zip(ev["ISSUERCIK"].astype(int), ev["filing_date"])]
    ev["shares_outstanding"] = [c[0] for c in caps]
    ev["shares_outstanding_date"] = [c[1] for c in caps]
    ev["market_cap"] = ev["wavg_price"] * ev["shares_outstanding"]
    ev["cap_status"] = np.where(ev["market_cap"].isna(), "inconnue",
                                np.where(ev["market_cap"] >= min_cap, "ok", "trop_petite"))

    WORK.mkdir(parents=True, exist_ok=True)
    ev.to_csv(WORK / "filings.csv", index=False)
    pd.DataFrame(stats).to_csv(WORK / "filter_stats.csv", index=False)
    print(f"\nDépôts retenus avant capitalisation : {len(ev)}")
    print(ev["cap_status"].value_counts().to_string())


# ---------------------------------------------------------------- prix

def yahoo_symbol(raw: str) -> str | None:
    s = re.sub(r"[\"'\[\]()]", "", (raw or "")).strip().upper()  # guillemets et crochets parasites du TSV
    s = re.split(r"[,;\s]+", s)[0] if s else s
    if s in NO_TICKER:
        return None
    return s.replace(".", "-").replace("/", "-")


def current_tickers() -> dict[int, str]:
    p = SEC_DIR / "company_tickers.json"
    if not p.exists():
        return {}
    with open(p, encoding="utf-8") as f:
        js = json.load(f)
    out = {}
    for v in js.values():  # premier ticker listé = principal
        out.setdefault(int(v["cik_str"]), v["ticker"])
    return out


def candidates(row, cur: dict[int, str]) -> list[str]:
    c = []
    a = yahoo_symbol(row["ISSUERTRADINGSYMBOL"])
    if a:
        c.append(a)
    b = cur.get(int(row["ISSUERCIK"]))
    b = yahoo_symbol(b) if b else None
    if b and b not in c:
        c.append(b)
    return c


def price_path(t: str) -> Path:
    return PRICES_DIR / f"{t}.csv"


def rate_limited(yf, ticker: str) -> bool:
    """yfinance 1.x renvoie un tableau vide sans lever d'erreur ; un appel unitaire, lui, lève YFRateLimitError."""
    try:
        yf.Ticker(ticker).history(period="5d")
    except Exception as e:
        return "rate" in type(e).__name__.lower() or "too many" in str(e).lower()
    return False


def cmd_prices(cfg):
    check_frozen()
    import yfinance as yf

    ev = pd.read_csv(WORK / "filings.csv", dtype={"ISSUERTRADINGSYMBOL": str})
    ev = ev[ev["cap_status"] == "ok"]
    cur = current_tickers()
    tickers = {cfg["donnees"]["reference"]}
    for _, r in ev.iterrows():
        tickers.update(candidates(r, cur))
    PRICES_DIR.mkdir(parents=True, exist_ok=True)
    missing_file = PRICES_DIR / "_sans_donnees.txt"
    missing = set(missing_file.read_text().split()) if missing_file.exists() else set()
    todo = sorted(t for t in tickers if not price_path(t).exists() and t not in missing)
    print(f"{len(tickers)} tickers candidats, {len(todo)} à télécharger")
    start = PRICE_START
    i, pause = 0, 2.0
    while i < len(todo):
        batch = todo[i:i + 50]
        try:
            df = yf.download(batch, start=start, auto_adjust=True, group_by="ticker", threads=False,
                             progress=False, actions=False)
        except Exception:
            df = pd.DataFrame()
        if df.dropna(how="all").empty and rate_limited(yf, batch[0]):
            # limitation de débit : rien n'est marqué absent, on attend et on rejoue le lot
            pause = min(max(pause, 30) * 2, 600)
            print(f"  limitation de débit Yahoo : pause {pause:.0f} s", flush=True)
            time.sleep(pause)
            continue
        for t in batch:
            try:
                sub = df[t] if isinstance(df.columns, pd.MultiIndex) else df
                sub = sub[["Open", "Close"]].dropna(how="all")
            except KeyError:
                sub = pd.DataFrame()
            if len(sub):
                sub.to_csv(price_path(t))
            else:
                missing.add(t)
        missing_file.write_text("\n".join(sorted(missing)))
        i += len(batch)
        pause = max(2.0, pause / 2)
        print(f"  {i}/{len(todo)} ; sans données : {len(missing)}", flush=True)
        time.sleep(pause)


# ---------------------------------------------------------------- rendements

_cache: dict[str, pd.DataFrame | None] = {}


def load_prices(t: str) -> pd.DataFrame | None:
    if t not in _cache:
        p = price_path(t)
        if not p.exists():
            _cache[t] = None
        else:
            df = pd.read_csv(p, index_col=0, parse_dates=True)
            df = df[(df["Open"] > 0) & (df["Close"] > 0)]
            _cache[t] = df if len(df) else None
    return _cache[t]


def simulate(row, cur, cal: pd.DatetimeIndex, ref: pd.DataFrame, tol: int):
    f = pd.Timestamp(row["filing_date"])
    i = cal.searchsorted(f, side="right")  # 1er jour de bourse strictement après le dépôt
    if i + 1 >= len(cal):
        return {"status": "incomplet"}
    entry_target = cal[i + 1]
    exit_target = entry_target + pd.DateOffset(months=3)
    if exit_target > cal[-1]:
        return {"status": "incomplet", "entry_target": entry_target}
    latest_entry = cal[min(i + 1 + tol, len(cal) - 1)]
    for t in candidates(row, cur):
        px = load_prices(t)
        if px is None:
            continue
        after = px.loc[entry_target:latest_entry]
        if after.empty:
            continue
        entry_date, entry_px = after.index[0], after["Open"].iloc[0]
        exit_target = entry_date + pd.DateOffset(months=3)
        if exit_target > cal[-1]:
            return {"status": "incomplet", "entry_target": entry_target}
        post = px.loc[exit_target:]
        early = post.empty
        if early:
            exit_date, exit_px = px.index[-1], px["Close"].iloc[-1]
            if exit_date <= entry_date:
                continue
            ref_exit = ref["Close"].asof(exit_date)
        else:
            exit_date, exit_px = post.index[0], post["Open"].iloc[0]
            ref_exit = ref["Open"].asof(exit_date)
        ref_entry = ref["Open"].asof(entry_date)
        r_s, r_m = exit_px / entry_px - 1, ref_exit / ref_entry - 1
        return {"status": "ok", "ticker": t, "ticker_source": "depot" if t == yahoo_symbol(row["ISSUERTRADINGSYMBOL"]) else "cik_actuel",
                "entry_target": entry_target, "entry_date": entry_date, "entry_open": entry_px,
                "exit_date": exit_date, "exit_price": exit_px, "early_exit": early,
                "ret_stock": r_s, "ret_iwm": r_m, "excess": r_s - r_m}
    return {"status": "sans_prix", "entry_target": entry_target}


def cmd_returns(cfg):
    check_frozen()
    ref_t = cfg["donnees"]["reference"]
    ref = load_prices(ref_t)
    if ref is None:
        sys.exit("Pas de cours IWM : lancer `prices`.")
    cal = ref.index
    tol = int(cfg["simulation"]["entree_tolerance_jours_bourse"])
    ev = pd.read_csv(WORK / "filings.csv", dtype={"ISSUERTRADINGSYMBOL": str}, parse_dates=["filing_date"])
    ev = ev[ev["cap_status"] == "ok"].sort_values(["filing_date", "ACCESSION_NUMBER"])
    cur = current_tickers()
    sims = [simulate(r, cur, cal, ref, tol) for _, r in ev.iterrows()]
    res = pd.concat([ev.reset_index(drop=True), pd.DataFrame(sims)], axis=1)
    # Dédoublonnage : un événement par (émetteur, date d'entrée théorique).
    res["entry_key"] = res["entry_target"].astype(str)
    agg = {c: "first" for c in res.columns if c not in ("ISSUERCIK", "entry_key")}
    agg.update({"amount": "sum", "ACCESSION_NUMBER": lambda x: " ".join(x), "owners": lambda x: " | ".join(map(str, x))})
    res["n_filings"] = 1
    agg["n_filings"] = "sum"
    events = res.groupby(["ISSUERCIK", "entry_key"], as_index=False, sort=False, dropna=False).agg(agg)
    events = events.sort_values("filing_date")
    events.to_csv(WORK / "events.csv", index=False)
    RESULTS.mkdir(exist_ok=True)
    keep = ["filing_date", "ISSUERCIK", "ISSUERNAME", "ISSUERTRADINGSYMBOL", "ticker", "ticker_source", "n_filings",
            "amount", "market_cap", "status", "entry_date", "exit_date", "early_exit", "ret_stock", "ret_iwm", "excess",
            "ACCESSION_NUMBER"]
    events[keep].to_csv(RESULTS / EVENTS_OUT, index=False, float_format="%.6g")
    print(events["status"].value_counts().to_string())


# ---------------------------------------------------------------- rapport

def pct(x, d=1):
    return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x * 100:+.{d}f} %"


def french_numbers(text: str) -> str:
    """1,234 -> 1 234 ; 0.92 -> 0,92 ; -1 -> −1 (typographie française)."""
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "\u202f", text)
    text = re.sub(r"(?<=\d)\.(?=\d)", ",", text)
    return re.sub(r"(?<![\w/.])-(?=\d)", "−", text)


def cmd_report(cfg):
    commit = check_frozen()
    seuil = float(cfg["porte_e1"]["seuil"])
    ev = pd.read_csv(WORK / "events.csv", parse_dates=["filing_date", "entry_date", "exit_date"])
    filings = pd.read_csv(WORK / "filings.csv", parse_dates=["filing_date"])
    fstats = pd.read_csv(WORK / "filter_stats.csv")
    ok = ev[ev["status"] == "ok"].copy()
    x = ok["excess"]
    mean, med = x.mean(), x.median()
    ann = (1 + mean) ** 4 - 1
    passed = ann >= seuil
    lo, hi = x.quantile([0.01, 0.99])
    wins = x.clip(lo, hi).mean()
    monthly = ok.groupby(ok["entry_date"].dt.to_period("M"))["excess"].mean()
    se_m = monthly.std(ddof=1) / math.sqrt(len(monthly))
    ok["annee"] = ok["filing_date"].dt.year
    by_year = ok.groupby("annee").agg(n=("excess", "size"), excess_moyen=("excess", "mean"),
                                      excess_median=("excess", "median"), r_titre=("ret_stock", "mean"),
                                      r_iwm=("ret_iwm", "mean"))
    status = ev["status"].value_counts()
    n_cap = filings["cap_status"].value_counts()
    eligible = int(status.get("ok", 0) + status.get("sans_prix", 0))
    coverage = status.get("ok", 0) / eligible if eligible else float("nan")

    L = []
    L.append("# Étape 1, test éliminatoire : résultat\n")
    L.append(f"*Généré le {date.today():%d/%m/%Y} par `src/e1_backtest.py report`. Configuration : `config/e1.yaml`, tag `{TAG}` (commit {commit}). "
             "Sources : SEC Insider Transactions Data Sets 2017T1-2026T3, frames XBRL dei de la SEC, cours Yahoo (yfinance, ajustés).*\n")
    L.append("## Verdict de la porte E1\n")
    L.append(f"- Excès moyen par événement sur 3 mois, contre IWM : **{pct(mean, 2)}** ({len(ok):,} événements).")
    L.append(f"- Annualisé, (1 + m)^4 − 1 : **{pct(ann, 2)}**. Seuil : {pct(seuil, 0)}.")
    L.append(f"- **Porte E1 : {'PASSE' if passed else 'ÉCHOUE'}.** "
             + ("Cela autorise seulement l'étape 2 : les biais des données gratuites jouent en faveur de la stratégie, une réussite ne prouve rien."
                if passed else "Règle pré-enregistrée : arrêt du projet. Les biais des données gratuites jouent en faveur de la stratégie, l'échec est donc concluant."))
    L.append("")
    top = x.sort_values(ascending=False)
    k = max(1, len(x) // 100)
    mean_wo_top = top.iloc[k:].mean()
    neg_years = [int(yr) for yr, r in by_year.iterrows() if r.excess_moyen < 0]
    L.append("## Lecture\n")
    L.append(f"- L'écart au seuil est faible ({pct(ann, 2)} contre {pct(seuil, 0)}), mais **le résultat repose sur une queue de distribution** : "
             f"l'excès médian est de {pct(med, 2)}, {(x > 0).mean() * 100:.0f} % des événements seulement battent IWM, et sans le 1 % "
             f"des meilleurs événements ({k}), l'excès moyen tombe à {pct(mean_wo_top, 2)} par trimestre (annualisé {pct((1 + mean_wo_top) ** 4 - 1, 2)}).")
    L.append(f"- Années à excès moyen négatif : {', '.join(map(str, neg_years)) or 'aucune'}.")
    L.append("- Ce chiffre est **brut et gonflé** : sans frais (0,5 à 3 % par aller-retour sur les petites valeurs, soit 2 à 12 points par an "
             "pour quatre rotations, d'après l'audit), et sans les sociétés radiées absentes de Yahoo. Corriger ces deux biais ne peut que le baisser.")
    L.append("- Un seul choix joue **contre** la stratégie : l'entrée au 2e jour de bourse, faute d'heure de dépôt. L'étape 2 aurait pris l'heure "
             "d'acceptation EDGAR ; mais le gain du 1er jour se fait surtout dans l'écart à l'ouverture (H3 de l'audit), difficile à capter pour un particulier, "
             "et les frais à eux seuls dépassent l'écart au seuil.")
    L.append("- La porte a été fixée avant le calcul et la période 2017-2026 n'est lue qu'une fois : on n'ajuste pas la configuration pour la repasser.")
    L.append("")
    L.append("## Chiffres descriptifs (sans effet sur la porte)\n")
    L.append("| Mesure | Valeur |\n|---|---|")
    L.append(f"| Excès médian sur 3 mois | {pct(med, 2)} |")
    L.append(f"| Part d'événements avec excès > 0 | {(x > 0).mean() * 100:.1f} % |")
    L.append(f"| Excès moyen winsorisé 1 % / 99 % | {pct(wins, 2)} (annualisé {pct((1 + wins) ** 4 - 1, 2)}) |")
    L.append(f"| Rendement moyen des titres / d'IWM sur 3 mois | {pct(ok['ret_stock'].mean(), 2)} / {pct(ok['ret_iwm'].mean(), 2)} |")
    L.append(f"| Erreur-type par moyennes mensuelles ({len(monthly)} mois) | {se_m * 100:.2f} pt ; moyenne des mois {pct(monthly.mean(), 2)} |")
    L.append(f"| Sorties anticipées (cotation interrompue sur Yahoo) | {int(ok['early_exit'].sum())} |")
    L.append("")
    L.append("### Répartition des excès sur 3 mois\n")
    qs = [0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95]
    L.append("| " + " | ".join(f"P{int(q * 100)}" for q in qs) + " |")
    L.append("|" + "---|" * len(qs))
    L.append("| " + " | ".join(pct(x.quantile(q), 1) for q in qs) + " |")
    L.append("")
    L.append("### Par année de dépôt\n")
    L.append("| Année | Événements | Excès moyen | Excès médian | Titres | IWM |\n|---|---|---|---|---|---|")
    for yr, r in by_year.iterrows():
        L.append(f"| {yr} | {int(r.n)} | {pct(r.excess_moyen)} | {pct(r.excess_median)} | {pct(r.r_titre)} | {pct(r.r_iwm)} |")
    L.append("")
    L.append("## Entonnoir et couverture des prix\n")
    L.append("| Étape | Nombre |\n|---|---|")
    L.append(f"| Form 4 (hors 4/A), 2017T1-2026T3 | {int(fstats['form4'].sum()):,} |")
    L.append(f"| Dépôts contenant un achat sur le marché (P, A) | {int(fstats['depots_achat'].sum()):,} |")
    L.append(f"| … dont tous les déclarants sont dirigeants ou administrateurs, personnes physiques, hors > 10 % | {int(fstats['personnes_physiques_dirigeants'].sum()):,} |")
    L.append(f"| … hors plan 10b5-1 | {int(fstats['hors_10b5_1'].sum()):,} |")
    L.append(f"| … montant ≥ 100 000 $ | {int(fstats['montant_ok'].sum()):,} |")
    L.append(f"| … ticker négociable | {int(fstats['ticker_ok'].sum()):,} |")
    L.append(f"| Capitalisation ≥ 50 M$ / < 50 M$ / inconnue | {int(n_cap.get('ok', 0)):,} / {int(n_cap.get('trop_petite', 0)):,} / {int(n_cap.get('inconnue', 0)):,} |")
    L.append(f"| Événements après dédoublonnage (émetteur, date d'entrée) | {len(ev):,} |")
    L.append(f"| … fenêtre incomplète (sortie après le dernier cours) | {int(status.get('incomplet', 0)):,} |")
    L.append(f"| … **sans prix Yahoo** | {int(status.get('sans_prix', 0)):,} |")
    L.append(f"| … **avec prix (base de la porte)** | {int(status.get('ok', 0)):,} |")
    L.append(f"| **Taux de couverture des prix** (avec prix / fenêtres complètes) | **{coverage * 100:.1f} %** |")
    if len(ok):
        src = ok["ticker_source"].value_counts()
        L.append(f"| Ticker trouvé via le symbole du dépôt / via le ticker actuel du CIK | {int(src.get('depot', 0)):,} / {int(src.get('cik_actuel', 0)):,} |")
    L.append("")
    L.append("## Limites connues\n")
    L.append("- **Biais du survivant** : Yahoo n'a pas les sociétés radiées (faillites, rachats). Les événements sans prix sont exclus ; "
             "les faillites manquent davantage que les rachats, ce qui gonfle le résultat. C'est voulu : le test sert à éliminer.")
    L.append("- **Frais ignorés** : écart achat-vente, impact, courtage, change et impôt (0,5 à 3 % aller-retour sur les petites valeurs, selon l'audit). Résultat brut.")
    L.append("- **Pas d'heure de dépôt** : entrée à l'ouverture du 2e jour de bourse après la date de dépôt, par prudence ; "
             "une partie de la réaction du 1er jour est donc perdue (voir H3 de l'audit).")
    L.append("- **Capitalisation approchée** : prix moyen des achats × actions en circulation déclarées (dei XBRL), à une date proche. "
             "Les sociétés à plusieurs classes d'actions ou sans XBRL tombent en « inconnue » et sont exclues.")
    L.append("- **Tickers** : symbole déclaré dans le Form 4, sinon ticker actuel du CIK. Un symbole réattribué à une autre société peut donner un faux cours ; non contrôlé.")
    L.append("- **Données SEC brutes** : quelques prix par action aberrants dans les Form 4 (micro-capitalisations à plus de 2 000 $ l'action) faussent la capitalisation ; "
             "cela ne joue que près du seuil de 50 M$. Symboles nettoyés des guillemets et crochets parasites du TSV.")
    L.append("- **Aucune sortie anticipée** observée : Yahoo n'a pas l'historique des titres radiés, qui tombent donc tous en « sans prix ».")
    L.append("- **Chevauchement** : les positions de 3 mois se recouvrent ; l'erreur-type mensuelle est indicative, pas un test formel (étape 2).")
    L.append("- **Référence IWM**, pas un groupe de comparaison apparié (taille, momentum) : c'est l'objet de l'étape 2.")
    L.append("")
    L.append("Liste complète des événements : [`results/e1_evenements.csv`](e1_evenements.csv).")
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "e1.md").write_text(french_numbers("\n".join(L)) + "\n", encoding="utf-8")
    print("\n".join(L[:8]))


def main():
    cmds = {"fetch": cmd_fetch, "events": cmd_events, "prices": cmd_prices, "returns": cmd_returns, "report": cmd_report}
    if len(sys.argv) != 2 or sys.argv[1] not in [*cmds, "all"]:
        sys.exit(__doc__)
    cfg = load_config()
    for name in (list(cmds) if sys.argv[1] == "all" else [sys.argv[1]]):
        print(f"== {name} ({datetime.now():%H:%M:%S})")
        cmds[name](cfg)


if __name__ == "__main__":
    main()
