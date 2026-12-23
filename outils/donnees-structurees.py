#!/usr/bin/env python3
"""Ajoute à chaque page du site ses données structurées (JSON-LD) : ce que lisent Google, Bing et les moteurs de réponse.

- Accueil : Organization, WebSite, MobileApplication.
- Pages de contenu (puis-je, est-ce-normal, conseils, grossesse, semaines) : Article + fil d'Ariane.
Le script ne change aucun texte visible. Il est rejouable : il remplace le bloc qu'il a déjà posé.
Pas de bloc « FAQ » pour l'instant : il mettrait en avant des réponses de santé qui doivent d'abord être relues.
"""
import html
import json
import re
import subprocess
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SITE = "https://www.nova-mama.com"
DEBUT, FIN = "<!-- donnees-structurees:debut -->", "<!-- donnees-structurees:fin -->"
RUBRIQUES = {"puis-je": "Puis-je ?", "est-ce-normal": "Est-ce normal ?", "conseils": "Conseils", "grossesse": "Grossesse semaine par semaine", "semaines": "Semaines de grossesse"}
EDITEUR = {"@type": "Organization", "@id": f"{SITE}/#organisation", "name": "Nova Mama", "url": f"{SITE}/", "logo": {"@type": "ImageObject", "url": f"{SITE}/apple-touch-icon.png"}}


def balise(src, motif):
    m = re.search(motif, src, re.S)
    return html.unescape(re.sub(r"\s+", " ", m.group(1)).strip()) if m else None


def date_git(chemin, premiere=False):
    args = ["git", "-C", str(RACINE), "log", "--format=%cI", "--follow", "--", str(chemin.relative_to(RACINE))]
    lignes = subprocess.run(args, capture_output=True, text=True).stdout.split()
    return (lignes[-1] if premiere else lignes[0]) if lignes else None


def bloc(objets):
    return DEBUT + '\n<script type="application/ld+json">\n' + json.dumps({"@context": "https://schema.org", "@graph": objets}, ensure_ascii=False, indent=1) + "\n</script>\n" + FIN


def poser(src, texte):
    src = re.sub(re.escape(DEBUT) + r".*?" + re.escape(FIN) + r"\n?", "", src, flags=re.S)
    return src.replace("</head>", texte + "\n</head>", 1)


def page_contenu(chemin):
    src = chemin.read_text(encoding="utf-8")
    rel = chemin.relative_to(RACINE)
    rubrique = rel.parts[0]
    titre = balise(src, r"<h1[^>]*>(.*?)</h1>")
    desc = balise(src, r'<meta name="description" content="([^"]*)"')
    canon = balise(src, r'<link rel="canonical" href="([^"]*)"')
    if not (titre and desc and canon):
        return False
    titre = re.sub(r"<[^>]+>", "", titre)
    article = {"@type": "Article", "@id": canon + "#article", "headline": titre[:110], "description": desc, "inLanguage": "fr-FR", "mainEntityOfPage": canon, "url": canon,
               "author": EDITEUR, "publisher": EDITEUR, "isAccessibleForFree": True,
               "about": {"@type": "Thing", "name": "Grossesse"}}
    pub, modif = date_git(chemin, premiere=True), date_git(chemin)
    if pub:
        article["datePublished"] = pub
    if modif:
        article["dateModified"] = modif
    fil = {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Nova Mama", "item": f"{SITE}/"},
        {"@type": "ListItem", "position": 2, "name": RUBRIQUES[rubrique], "item": f"{SITE}/{rubrique}/"},
        {"@type": "ListItem", "position": 3, "name": titre[:110], "item": canon}]}
    chemin.write_text(poser(src, bloc([article, fil])), encoding="utf-8")
    return True


def accueil():
    chemin = RACINE / "index.html"
    src = chemin.read_text(encoding="utf-8")
    desc = balise(src, r'<meta name="description" content="([^"]*)"')
    objets = [EDITEUR | {"description": desc, "email": "contact@nova-mama.com"},
              {"@type": "WebSite", "@id": f"{SITE}/#site", "url": f"{SITE}/", "name": "Nova Mama", "inLanguage": "fr-FR", "publisher": {"@id": f"{SITE}/#organisation"}},
              {"@type": "MobileApplication", "name": "Nova Mama", "applicationCategory": "HealthApplication", "operatingSystem": "iOS, Android", "inLanguage": ["fr", "en"],
               "description": desc, "publisher": {"@id": f"{SITE}/#organisation"}, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"}}]
    chemin.write_text(poser(src, bloc(objets)), encoding="utf-8")


if __name__ == "__main__":
    accueil()
    n = 0
    for rubrique in RUBRIQUES:
        for chemin in sorted((RACINE / rubrique).glob("*.html")):
            if chemin.name != "index.html" and page_contenu(chemin):
                n += 1
    print(f"Données structurées posées : accueil + {n} pages")
