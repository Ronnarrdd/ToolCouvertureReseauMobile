# Testeur de couverture 4G/5G (Orange et Bouygues Telecom)

Ce script Python permet de verifier l'eligibilite d'une adresse francaise a la couverture reseau 4G et 5G pour les operateurs Orange et Bouygues Telecom, en combinant deux sources de donnees de l'ARCEP : les antennes physiques et les cartes de couverture theorique (qui prennent en compte le relief).

## Fonctionnement

1. **Geolocalisation de l'adresse** : Le script interroge l'API officielle de l'Etat (api-adresse.data.gouv.fr) pour convertir l'adresse textuelle saisie en coordonnees GPS (latitude et longitude).
2. **Recherche des antennes physiques (CSV)** : Il lit le fichier `2025_T4_sites_Metropole.csv` situe dans le dossier `source/`. Grace a la formule mathematique de Haversine, il verifie si des antennes d'Orange ou Bouygues se trouvent a moins de 2 kilometres.
3. **Analyse de la couverture theorique (Cartes ARCEP)** : Il utilise la bibliotheque d'analyse spatiale `geopandas` pour croiser vos coordonnees avec les cartes officielles (GeoPackage) de l'ARCEP. S'ils ne sont pas presents, le script proposera de telecharger ces lourds fichiers (environ 300 Mo) dans le dossier `source/`.

## Prerequis

- Python 3.x
- Les bibliotheques requises : `requests`, `geopandas`, `shapely`, `py7zr`.

Pour les installer, executez cette commande :

```bash
pip install requests geopandas shapely py7zr
```

- Le fichier de donnees de l'ARCEP nomme `2025_T4_sites_Metropole.csv` doit obligatoirement etre place dans le dossier `source/`.

## Utilisation

Lancez simplement le script depuis votre terminal :

```bash
python couverture.py
```

Saisissez ensuite l'adresse a tester lorsqu'elle vous est demandee et laissez-vous guider.
