"""Extraction fichier : INSEE RP Logement 2023 (format long DS_RP_LOGEMENT_PRINC) -> 1 ligne par commune.
Indicateurs : parts des résidences principales par période d'achèvement, type de logement, énergie de chauffage."""
import argparse
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DIMS = ["OCS", "L_STAY", "TDW", "CARS", "CARPARK", "NOR", "TSH", "BUILD_END", "NRG_SRC"]
# Périodes sans chevauchement (le fichier contient aussi des cumuls « avant 2015 », etc.)
PERIODES = ["Y_LT1919", "Y1919T1945", "Y1946T1970", "Y1971T1990", "Y1991T2005", "Y2006TAAAA"]
CIBLES = {"BUILD_END": "periode", "TDW": "type", "NRG_SRC": "energie"}


def lire(path: Path, dep: str) -> pd.DataFrame:
    parts = []
    for ch in pd.read_csv(path, sep=None, engine="python", dtype=str, chunksize=500_000):
        ch["GEO"] = ch["GEO"].str.zfill(5)
        parts.append(ch[(ch["GEO_OBJECT"] == "COM") & ch["GEO"].str.startswith(dep)])
    df = pd.concat(parts)
    if df.empty:
        raise SystemExit("Aucune commune trouvée : vérifier les valeurs de GEO_OBJECT")
    df["OBS_VALUE"] = pd.to_numeric(df["OBS_VALUE"], errors="coerce")
    an = df["TIME_PERIOD"].max()
    return df[(df["TIME_PERIOD"] == an) & (df["RP_MEASURE"] == "DWELLINGS")]


def parts_par(df: pd.DataFrame, dim: str, labels: dict) -> pd.DataFrame:
    s = df[df[dim] != "_T"]
    if dim == "BUILD_END" and s[dim].isin(PERIODES).any():
        s = s[s[dim].isin(PERIODES)]
    for d in DIMS:  # garder les totaux des autres dimensions pour ne pas double-compter
        if d != dim and d in s and (s[d] == "_T").any():
            s = s[s[d] == "_T"]
    t = s.groupby(["GEO", dim])["OBS_VALUE"].sum().unstack(fill_value=0)
    t = t.div(t.sum(axis=1), axis=0).round(4)
    t.columns = [f"part_{CIBLES[dim]}_{labels.get((dim, c), c)}" for c in t.columns]
    return t


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("data", type=Path)
    p.add_argument("--meta", type=Path, default=None)
    p.add_argument("--dep", default="02")
    a = p.parse_args()
    meta = a.meta or a.data.with_name(a.data.name.replace("_data", "_metadata"))
    m = pd.read_csv(meta, sep=None, engine="python", dtype=str)
    labels = {(r.COD_VAR, r.COD_MOD): r.LIB_MOD for r in m.itertuples()}

    df = lire(a.data, a.dep)
    df = df[df["OCS"] == "DW_MAIN"] if (df["OCS"] == "DW_MAIN").any() else df  # résidences principales
    print(f"{len(df):,} lignes brutes, {df['GEO'].nunique()} communes, année {df['TIME_PERIOD'].iloc[0]}")

    tot = df[(df[DIMS].drop(columns="OCS") == "_T").all(axis=1)].groupby("GEO")["OBS_VALUE"].sum().rename("nb_res_principales")
    out = pd.concat([tot] + [parts_par(df, d, labels) for d in CIBLES], axis=1).reset_index()
    out = out.rename(columns={"GEO": "code_insee"})
    print(out.shape, "\nManquants (%) :\n", out.isna().mean().mul(100).round(1).sort_values(ascending=False).head(8))
    (ROOT / "data" / "processed").mkdir(parents=True, exist_ok=True)
    out.to_csv(ROOT / "data" / "processed" / f"insee_logement_{a.dep}.csv", index=False)
    print("OK -> data/processed/insee_logement_" + a.dep + ".csv")
