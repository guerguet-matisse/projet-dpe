"""Vérifie robots.txt des pages candidates au scraping (Scrapy vu le 4 janvier).
robots.txt est téléchargé avec un User-Agent identifié : Wikipédia renvoie 403 au User-Agent par défaut
de urllib, ce qui ferait croire à tort que tout est interdit."""
import os
from urllib import robotparser
from urllib.parse import urlparse
import requests
from dotenv import load_dotenv

load_dotenv()
CONTACT = os.getenv("SCRAPER_CONTACT", "contact-non-renseigne")
UA = f"ProjetDPE-Simplon/0.1 (projet pedagogique; {CONTACT})"
CANDIDATS = {
    "Wikipédia - liste communes Aisne": "https://fr.wikipedia.org/wiki/Liste_des_communes_de_l%27Aisne",
    "Wikipédia - fiche commune (ex. Belleu)": "https://fr.wikipedia.org/wiki/Belleu",
    "Wikipédia - fiche commune (ex. Soissons)": "https://fr.wikipedia.org/wiki/Soissons",
}
# Champs visés : code INSEE, population, superficie, densité (liste) ; altitude min/max (fiche)

cache = {}
for nom, url in CANDIDATS.items():
    u = urlparse(url)
    robots = f"{u.scheme}://{u.netloc}/robots.txt"
    if robots not in cache:
        r = requests.get(robots, headers={"User-Agent": UA}, timeout=30)
        rp = robotparser.RobotFileParser()
        rp.parse(r.text.splitlines())
        cache[robots] = (rp, r.status_code)
    rp, code = cache[robots]
    ok = rp.can_fetch(UA, url) and rp.can_fetch("Scrapy", url)
    print(f"{'OK      ' if ok else 'INTERDIT'} | {nom} | robots.txt HTTP {code} | delai={rp.crawl_delay(UA)}")
