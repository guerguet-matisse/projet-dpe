"""Extraction API REST : DPE logements existants (ADEME, data-fair), paginée."""
import argparse, json, os, time
from pathlib import Path
import requests
from dotenv import load_dotenv

BASE = "https://data.ademe.fr/data-fair/api/v1/datasets/dpe03existant/lines"
OUT = Path(__file__).resolve().parents[1] / "data" / "raw"


def fetch(dep: str, size: int, max_rows: int | None):
    load_dotenv()
    headers = {"x-apiKey": k} if (k := os.getenv("ADEME_API_KEY")) else {}
    url, params = BASE, {"size": size, "code_departement_ban_eq": dep}
    n = 0
    while url:
        r = requests.get(url, params=params, headers=headers, timeout=60)
        if r.status_code == 429:
            time.sleep(int(r.headers.get("retry-after", 10)))
            continue
        r.raise_for_status()
        data = r.json()
        for row in data.get("results", []):
            yield row
            n += 1
            if max_rows and n >= max_rows:
                return
        url, params = data.get("next"), None  # "next" contient déjà les paramètres
        time.sleep(0.5)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--dep", default="02")
    p.add_argument("--size", type=int, default=1000)
    p.add_argument("--max", type=int, default=None, help="limite de lignes (test)")
    a = p.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / f"dpe_api_{a.dep}.jsonl"
    with f.open("w", encoding="utf-8") as out:
        for i, row in enumerate(fetch(a.dep, a.size, a.max), 1):
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            if i % 5000 == 0:
                print(i, "lignes")
    print("OK ->", f)
