"""Étape 1, lecture descriptive : mêmes événements, mêmes dates, autres références (SPY, QQQ).

Ne change pas le verdict de la porte E1 (référence pré-enregistrée : IWM).
    .venv/bin/python -I src/e1_indices.py
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REFS = {"IWM": "Russell 2000 (IWM)", "SPY": "S&P 500 (SPY)", "QQQ": "Nasdaq-100 (QQQ)"}
DIR = ROOT / "data" / "indices"


def load(t):
    p = DIR / f"{t}.csv"
    if not p.exists():
        import yfinance as yf
        df = yf.download(t, start="2016-12-01", auto_adjust=True, progress=False, actions=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df[["Open", "Close"]].to_csv(p)
    return pd.read_csv(p, index_col=0, parse_dates=True)


def main():
    ev = pd.read_csv(ROOT / "results" / "e1_evenements.csv", parse_dates=["entry_date", "exit_date"])
    ok = ev[ev["status"] == "ok"].copy()
    ok["early_exit"] = ok["early_exit"].astype(str) == "True"
    ok["annee"] = ok["entry_date"].dt.year
    rows, years = [], {}
    for t, label in REFS.items():
        px = load(t)
        r_in = px["Open"].asof(ok["entry_date"]).values
        r_out = (px["Close"].asof(ok["exit_date"]).values * ok["early_exit"]
                 + px["Open"].asof(ok["exit_date"]).values * ~ok["early_exit"])
        ok[f"ret_{t}"] = r_out / r_in - 1
        x = ok["ret_stock"] - ok[f"ret_{t}"]
        top = x.quantile(0.99)
        m, wo = x.mean(), x[x <= top].mean()
        rows.append((label, ok[f"ret_{t}"].mean(), m, (1 + m) ** 4 - 1, x.median(), (x > 0).mean(), (1 + wo) ** 4 - 1))
        years[t] = x.groupby(ok["annee"]).mean()
    if abs(rows[0][2] - ok["excess"].mean()) > 1e-6:
        raise SystemExit("Contrôle : l'excès recalculé sur IWM ne retrouve pas celui de e1.md")
    pct = lambda v: f"{v * 100:+.2f} %".replace(".", ",")
    L = ["# E1, lecture descriptive : contre le S&P 500 et le Nasdaq", "",
         "Mêmes 12 752 événements, mêmes dates d'entrée et de sortie que `results/e1.md` ; seule la référence change.",
         "**Ne change pas le verdict de la porte E1**, dont la référence pré-enregistrée est IWM.", "",
         f"Rendement moyen des titres achetés sur 3 mois : **{pct(ok['ret_stock'].mean())}**.", "",
         "| Référence | Rendement moyen de la référence (3 mois) | Excès moyen (3 mois) | Excès annualisé | Excès médian | Événements gagnants | Annualisé sans le 1 % meilleur |",
         "|---|---|---|---|---|---|---|"]
    for lab, rr, m, a, med, w, wo in rows:
        L.append(f"| {lab} | {pct(rr)} | {pct(m)} | **{pct(a)}** | {pct(med)} | {w * 100:.1f} %".replace(".", ",") + f" | {pct(wo)} |")
    L += ["", "## Excès moyen par année d'entrée (3 mois)", "", "| Année | " + " | ".join(REFS) + " |", "|---|---|---|---|"]
    for y in sorted(years["IWM"].index):
        L.append(f"| {y} | " + " | ".join(pct(years[t][y]) for t in REFS) + " |")
    out = ROOT / "results" / "e1_indices.md"
    out.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
