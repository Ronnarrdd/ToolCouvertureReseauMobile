import requests
import csv
import math
import os
import sys

SOURCE_DIR = "source"
CSV_FILE = os.path.join(SOURCE_DIR, "2025_T4_sites_Metropole.csv")

OPERATEURS_GPKG = {
    "Orange": {
        "url": "https://data.arcep.fr/mobile/couvertures_theoriques/last/Metropole/00_Metropole/2025_T4_couv_Metropole_OF_4G_data.gpkg.7z",
        "7z": os.path.join(SOURCE_DIR, "2025_T4_couv_Metropole_OF_4G_data.gpkg.7z"),
        "gpkg": os.path.join(SOURCE_DIR, "2025_T4_couv_Metropole_OF_4G_data.gpkg"),
    },
    "Bouygues Telecom": {
        "url": "https://data.arcep.fr/mobile/couvertures_theoriques/last/Metropole/00_Metropole/2025_T4_couv_Metropole_BOUY_4G_data.gpkg.7z",
        "7z": os.path.join(SOURCE_DIR, "2025_T4_couv_Metropole_BOUY_4G_data.gpkg.7z"),
        "gpkg": os.path.join(SOURCE_DIR, "2025_T4_couv_Metropole_BOUY_4G_data.gpkg"),
    }
}

def get_coordinates(adresse):
    url = "https://api-adresse.data.gouv.fr/search/"
    params = {"q": adresse, "limit": 1}
    
    print(f"🌍 Recherche des coordonnées pour : {adresse}...")
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        if data["features"]:
            feature = data["features"][0]
            lon, lat = feature["geometry"]["coordinates"]
            label = feature["properties"]["label"]
            print(f"✅ Adresse trouvée : {label} (Lat: {lat}, Lon: {lon})")
            return lat, lon
        else:
            print("❌ Adresse introuvable.")
            return None, None
    except requests.exceptions.RequestException as e:
        print(f"❌ Erreur lors de la connexion à l'API Adresse : {e}")
        return None, None

def haversine_distance(lat1, lon1, lat2, lon2):
    R = 6371.0
    lat1_rad, lon1_rad = math.radians(lat1), math.radians(lon1)
    lat2_rad, lon2_rad = math.radians(lat2), math.radians(lon2)
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    a = math.sin(dlat / 2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def prepare_source_dir():
    if not os.path.exists(SOURCE_DIR):
        os.makedirs(SOURCE_DIR)

def check_eligibility_csv(lat, lon, rayon_km=2.0):
    print(f"\n📡 [1/2] Recherche d'antennes physiques proches (Rayon: {rayon_km}km)...")
    
    if not os.path.exists(CSV_FILE):
        print(f"   ⚠️ Le fichier CSV ({CSV_FILE}) est introuvable.")
        print("   Veuillez le placer dans le dossier 'source/'.")
        return
    
    antennes_trouvees = []
    
    try:
        with open(CSV_FILE, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f, delimiter=";")
            for row in reader:
                nom_op = row.get("nom_op", "").strip()
                if nom_op not in ["Orange", "Bouygues Telecom"]:
                    continue
                
                lat_str = row.get("latitude", "").replace(",", ".")
                lon_str = row.get("longitude", "").replace(",", ".")
                if not lat_str or not lon_str: continue
                
                try:
                    site_lat, site_lon = float(lat_str), float(lon_str)
                except ValueError:
                    continue
                
                distance = haversine_distance(lat, lon, site_lat, site_lon)
                if distance <= rayon_km:
                    is_4g = row.get("site_4g", "0") == "1"
                    is_5g = row.get("site_5g", "0") == "1"
                    if is_4g or is_5g:
                        antennes_trouvees.append({
                            "distance": distance, "operateur": nom_op, "4G": is_4g, "5G": is_5g
                        })
                        
        antennes_trouvees.sort(key=lambda x: x["distance"])
        
        resultats_par_op = {
            "Orange": {"4G": False, "5G": False, "distance": float('inf')}, 
            "Bouygues Telecom": {"4G": False, "5G": False, "distance": float('inf')}
        }

        for antenne in antennes_trouvees:
            op = antenne["operateur"]
            if antenne["4G"]: resultats_par_op[op]["4G"] = True
            if antenne["5G"]: resultats_par_op[op]["5G"] = True
            if antenne["distance"] < resultats_par_op[op]["distance"]:
                resultats_par_op[op]["distance"] = antenne["distance"]

        for op in ["Orange", "Bouygues Telecom"]:
            data = resultats_par_op[op]
            if data["4G"] or data["5G"]:
                technos = []
                if data["4G"]: technos.append("4G")
                if data["5G"]: technos.append("5G")
                print(f"   📍 {op} : Antenne {' et '.join(technos)} la plus proche à {int(data['distance'] * 1000)}m.")
            else:
                print(f"   ❌ {op} : Aucune antenne trouvée.")

    except Exception as e:
        print(f"❌ Erreur CSV : {e}")

def telecharger_fichier_gpkg(op_name, data):
    if os.path.exists(data["gpkg"]):
        return True

    print(f"\n⚠️ La carte théorique (GeoPackage) de l'ARCEP pour {op_name} n'est pas présente.")
    print("   C'est un fichier volumineux (environ 100 à 300 Mo) à télécharger une seule fois.")
    print("   Il sera sauvegardé et extrait dans le dossier 'source/'.")
    choix = input(f"   Voulez-vous télécharger ce fichier maintenant ? (o/n) : ").strip().lower()
    
    if choix != 'o':
        print(f"   ⏭️ Téléchargement ignoré pour {op_name}.")
        return False
        
    print(f"   📥 Téléchargement en cours pour {op_name} (veuillez patienter)...")
    try:
        response = requests.get(data["url"], stream=True)
        response.raise_for_status()
        
        with open(data["7z"], 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
                
        print(f"   📦 Extraction de l'archive {op_name}...")
        import py7zr
        with py7zr.SevenZipFile(data["7z"], mode='r') as z:
            z.extractall(path=SOURCE_DIR)
        
        os.remove(data["7z"])
        print(f"   ✅ Fichier cartographique {op_name} prêt !")
        return True
    except Exception as e:
        print(f"   ❌ Erreur lors du téléchargement ou de l'extraction pour {op_name} : {e}")
        return False

def check_coverage_gpkg(lat, lon):
    print(f"\n🗺️  [2/2] Vérification sur les cartes théoriques de l'ARCEP (Prise en compte du relief)...")
    
    try:
        import geopandas as gpd
        from shapely.geometry import Point
        import py7zr # On vérifie aussi que py7zr est là pour l'extraction
    except ImportError:
        print("   ❌ Bibliothèques d'analyse spatiale manquantes.")
        print("   Pour utiliser cette fonctionnalité, installez-les avec :")
        print("   pip install geopandas shapely py7zr requests")
        return

    adresse_gps = Point(lon, lat) # Attention, geopandas/shapely utilise (Longitude, Latitude)
    df_point = gpd.GeoDataFrame(geometry=[adresse_gps], crs="EPSG:4326")
    df_point = df_point.to_crs("EPSG:2154") # Projection française (Lambert 93)

    for op_name, data in OPERATEURS_GPKG.items():
        if not telecharger_fichier_gpkg(op_name, data):
            continue
            
        print(f"   🔍 Analyse de la carte {op_name} 4G...")
        try:
            # L'attribut mask charge uniquement le polygone situé sous notre adresse (très rapide)
            carte = gpd.read_file(data["gpkg"], mask=df_point)
            
            if not carte.empty:
                # La colonne "niveau" n'est pas toujours renseignée selon les années ARCEP
                niveau = carte.iloc[0].get('niveau', 'Non spécifié')
                
                if not isinstance(niveau, str) or not niveau:
                    niveau_texte = "Couverture Standard"
                elif niveau == "TBC": niveau_texte = "Très Bonne Couverture"
                elif niveau == "BC":  niveau_texte = "Bonne Couverture"
                elif niveau == "CL":  niveau_texte = "Couverture Limitée"
                else:                 niveau_texte = str(niveau)
                
                print(f"   ✅ Couvert par {op_name} (Estimation ARCEP : {niveau_texte}).")
            else:
                print(f"   ❌ Non couvert par {op_name} (Zone blanche théorique sur cette technologie).")
                
        except Exception as e:
            print(f"   ❌ Impossible d'analyser le fichier {op_name} : {e}")

if __name__ == "__main__":
    prepare_source_dir()
    print("=== TESTEUR D'ÉLIGIBILITÉ 4G/5G (ORANGE / BOUYGUES) ===")
    adresse_utilisateur = input("Entrez une adresse en France : ")
    
    latitude, longitude = get_coordinates(adresse_utilisateur)
    
    if latitude and longitude:
        check_eligibility_csv(latitude, longitude, rayon_km=2.0)
        check_coverage_gpkg(latitude, longitude)
