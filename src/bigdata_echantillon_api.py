"""Échantillon big data : DPE France entière sur une période, via l'API ADEME (pagination) -> Parquet.
Remplace l'export CSV de la vue tableau quand il se bloque. La base complète sera lue en PySpark sur Colab."""
import argparse, time
from pathlib import Path
import pandas as pd
import requests

BASE = "https://data.ademe.fr/data-fair/api/v1/datasets/dpe03existant/lines"
OUT = Path(__file__).resolve().parents[1] / "data" / "raw"

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--debut", default="2026-11-01")
    p.add_argument("--fin", default="2026-11-30")
    p.add_argument("--size", type=int, default=5000)
    a = p.parse_args()
    url = BASE
    params = {"size": a.size, "date_etablissement_dpe_gte": a.debut, "date_etablissement_dpe_lte": a.fin}
    rows, total = [], None
    while url:
        r = requests.get(url, params=params, timeout=120)
        if r.status_code == 429:
            time.sleep(int(r.headers.get("retry-after", 10))); continue
        r.raise_for_status()
        d = r.json()
        if total is None:
            total = d["total"]
            print(f"Total annoncé : {total:,} lignes")
            if total > 2_000_000:
                raise SystemExit("Filtre de dates non pris en compte : arrêt.")
        rows += d["results"]
        url, params = d.get("next"), None
        print(f"{len(rows):,} / {total:,}")
        time.sleep(0.3)
    df = pd.DataFrame(rows)
    f = OUT / f"dpe_bigdata_echantillon_{a.debut[:7]}.parquet"
    df.to_parquet(f, index=False)
    print(f"OK -> {f.name} : {df.shape[0]:,} lignes, {df.shape[1]} colonnes, {f.stat().st_size / 1e6:.0f} Mo")
