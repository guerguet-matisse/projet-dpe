"""Big data : échantillon du DPE France entière (CSV volumineux) -> Parquet.
Lecture par morceaux pour ne pas saturer la RAM. L'exploitation complète se fera en PySpark sur Colab."""
import argparse
from pathlib import Path
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "data" / "raw"

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("csv", type=Path)
    p.add_argument("--dep", default="02")
    p.add_argument("--chunk", type=int, default=200_000)
    a = p.parse_args()
    total, parts = 0, []
    for ch in pd.read_csv(a.csv, chunksize=a.chunk, dtype=str, low_memory=False):
        total += len(ch)
        col = next((c for c in ch.columns if "departement" in c.lower()), None)
        if col:
            parts.append(ch[ch[col] == a.dep])
    print(f"Lignes totales : {total:,} | colonnes : {len(ch.columns)}")
    ech = pd.concat(parts) if parts else pd.DataFrame()
    ech.to_parquet(OUT / f"dpe_bigdata_ech_{a.dep}.parquet", index=False)
    print(f"Échantillon {a.dep} : {len(ech):,} lignes -> Parquet")
