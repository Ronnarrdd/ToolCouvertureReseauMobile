import requests
import csv
import math
import os

def get_coordinates(adresse):
    """
    Récupère les coordonnées GPS (latitude, longitude) d'une adresse française 
    en utilisant l'API Base Adresse Nationale (Gouvernement).
    """
    url = "https://api-adresse.data.gouv.fr/search/"
    params = {
        "q": adresse,
        "limit": 1
    }
    
    print(f"🌍 Recherche des coordonnées pour : {adresse}...")
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        if data["features"]:
            # On récupère le premier résultat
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
    """
    Calcule la distance en kilomètres entre deux points GPS (formule de Haversine).
    """
    R = 6371.0 # Rayon de la Terre en km

    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)

    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad

    a = math.sin(dlat / 2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    distance = R * c
    return distance

def check_eligibility_csv(lat, lon, rayon_km=2.0):
    """
    Vérifie l'éligibilité 4G/5G pour Orange et Bouygues Telecom.
    """
    print(f"\n📡 Vérification de l'éligibilité Orange / Bouygues Telecom dans un rayon de {rayon_km}km...")
    
    fichier_csv = "2025_T4_sites_Metropole.csv"
    
    if not os.path.exists(fichier_csv):
        print(f"❌ Le fichier {fichier_csv} est introuvable dans le répertoire courant.")
        return
    
    antennes_trouvees = []
    
    try:
        with open(fichier_csv, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f, delimiter=";")
            
            for row in reader:
                nom_op = row.get("nom_op", "").strip()
                
                # Filtrer uniquement sur Orange et Bouygues Telecom
                if nom_op not in ["Orange", "Bouygues Telecom"]:
                    continue
                
                # Récupérer les coordonnées
                lat_str = row.get("latitude", "").replace(",", ".")
                lon_str = row.get("longitude", "").replace(",", ".")
                
                if not lat_str or not lon_str:
                    continue
                
                try:
                    site_lat = float(lat_str)
                    site_lon = float(lon_str)
                except ValueError:
                    continue
                
                # Calculer la distance
                distance = haversine_distance(lat, lon, site_lat, site_lon)
                
                if distance <= rayon_km:
                    is_4g = row.get("site_4g", "0") == "1"
                    is_5g = row.get("site_5g", "0") == "1"
                    
                    if is_4g or is_5g:
                        antennes_trouvees.append({
                            "distance": distance,
                            "operateur": nom_op,
                            "4G": is_4g,
                            "5G": is_5g
                        })
                        
        # Trier les antennes par distance croissante
        antennes_trouvees.sort(key=lambda x: x["distance"])
        
        print("\n📊 --- RÉSULTAT D'ÉLIGIBILITÉ ---")
        
        if not antennes_trouvees:
            print(f"❌ Non éligible : Aucune antenne Orange ou Bouygues 4G/5G trouvée à moins de {rayon_km}km.")
            return

        # Grouper les résultats par opérateur pour faire une synthèse claire
        resultats_par_op = {"Orange": {"4G": False, "5G": False, "distance": float('inf')}, 
                            "Bouygues Telecom": {"4G": False, "5G": False, "distance": float('inf')}}

        for antenne in antennes_trouvees:
            op = antenne["operateur"]
            if antenne["4G"]: resultats_par_op[op]["4G"] = True
            if antenne["5G"]: resultats_par_op[op]["5G"] = True
            if antenne["distance"] < resultats_par_op[op]["distance"]:
                resultats_par_op[op]["distance"] = antenne["distance"]

        # Affichage final
        for op in ["Orange", "Bouygues Telecom"]:
            data = resultats_par_op[op]
            if data["4G"] or data["5G"]:
                technos = []
                if data["4G"]: technos.append("4G")
                if data["5G"]: technos.append("5G")
                technos_str = " et ".join(technos)
                dist_m = int(data["distance"] * 1000)
                print(f"✅ Éligible {op} : Couverture {technos_str} détectée (antenne la plus proche à {dist_m}m).")
            else:
                print(f"❌ Non éligible {op} : Aucune antenne 4G/5G à proximité.")

    except Exception as e:
        print(f"❌ Une erreur est survenue lors de la lecture du fichier CSV : {e}")

if __name__ == "__main__":
    print("=== TESTEUR D'ÉLIGIBILITÉ 4G/5G (ORANGE / BOUYGUES) ===")
    adresse_utilisateur = input("Entrez une adresse en France : ")
    
    latitude, longitude = get_coordinates(adresse_utilisateur)
    
    if latitude and longitude:
        check_eligibility_csv(latitude, longitude, rayon_km=2.0)
