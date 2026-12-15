"""Extraction API REST : communes (geo.api.gouv.fr) + climat annuel (Open-Meteo archive)."""
import argparse, json, time
from pathlib import Path
import pandas as pd
import requests

OUT = Path(__file__).resolve().parents[1] / "data" / "raw"
GEO = "https://geo.api.gouv.fr/departements/{dep}/communes"
METEO = "https://archive-api.open-meteo.com/v1/archive"


def communes(dep):
    r = requests.get(GEO.format(dep=dep), params={"fields": "nom,code,centre,population,surface"}, timeout=30)
    r.raise_for_status()
    return r.json()


def meteo(coms, year, batch=50):
    rows = []
    for i in range(0, len(coms), batch):
        chunk = [c for c in coms[i:i + batch] if c.get("centre")]
        lat = ",".join(str(c["centre"]["coordinates"][1]) for c in chunk)
        lon = ",".join(str(c["centre"]["coordinates"][0]) for c in chunk)
        r = requests.get(METEO, params={
            "latitude": lat, "longitude": lon,
            "start_date": f"{year}-01-01", "end_date": f"{year}-12-31",
            "daily": "temperature_2m_mean", "timezone": "Europe/Paris"}, timeout=120)
        if r.status_code == 429:
            time.sleep(60); r = requests.get(r.url, timeout=120)
        r.raise_for_status()
        res = r.json()
        res = res if isinstance(res, list) else [res]
        for c, m in zip(chunk, res):
            t = pd.Series(m["daily"]["temperature_2m_mean"], dtype=float)
            rows.append({"code_insee": c["code"], "temp_moy": t.mean(),
                         "dju_chauffage": (18 - t).clip(lower=0).sum(),  # degrés-jours base 18
                         "jours_gel": int((t < 0).sum())})
        time.sleep(1)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--dep", default="02")
    p.add_argument("--year", type=int, default=2024)
    a = p.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    coms = communes(a.dep)
    (OUT / f"communes_{a.dep}.json").write_text(json.dumps(coms, ensure_ascii=False), encoding="utf-8")
    print(len(coms), "communes")
    df = meteo(coms, a.year)
    df.to_csv(OUT / f"meteo_{a.dep}_{a.year}.csv", index=False)
    print("OK ->", len(df), "communes avec météo")
