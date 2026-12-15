"""Extraction base de données : BDNB département (GeoPackage = SQLite) via SQL écrit à la main.
Sortie : 1 ligne par DPE avec les caractéristiques physiques du bâtiment."""
import sqlite3, sys, time
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    db = Path(sys.argv[1])
    con = sqlite3.connect(db)
    # index temporaire pour accélérer la jointure (sans effet si déjà présent)
    con.execute("CREATE INDEX IF NOT EXISTS idx_bgc_id ON batiment_groupe_compile(batiment_groupe_id)")
    q = (ROOT / "sql" / "extract_bdnb.sql").read_text(encoding="utf-8")
    t = time.time()
    df = pd.read_sql(q, con)
    print(f"{len(df):,} DPE liés à un bâtiment, {df.shape[1]} colonnes ({time.time() - t:.0f} s)")
    print("Manquants (%) :\n", df.isna().mean().mul(100).round(1).sort_values(ascending=False))
    out = ROOT / "data" / "processed" / "bdnb_dpe_02.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print("OK ->", out)
