"""Libellés français des codes du jeu de données (guide DfT 2024)."""

INCONNU = {"-1": "Inconnu / manquant", "0": "Inconnu"}

LIBELLES_MODALITES = {
    "sex_of_driver": {"1": "Homme", "2": "Femme", "3": "Inconnu"},
    "journey_purpose_of_driver": {
        "1": "Trajet professionnel", "2": "Domicile - travail", "6": "Inconnu",
        "7": "Trajet scolaire", "8": "Véhicule d'urgence en intervention",
        "9": "Loisir / personnel",
    },
    "road_type": {
        "1": "Rond-point", "2": "Rue à sens unique", "3": "Route à chaussées séparées",
        "6": "Route à chaussée unique", "7": "Bretelle", "9": "Inconnu",
        "12": "Sens unique / bretelle",
    },
    "light_conditions": {
        "1": "Jour", "4": "Nuit - éclairage allumé", "5": "Nuit - éclairage éteint",
        "6": "Nuit - sans éclairage", "7": "Nuit - éclairage inconnu",
    },
    "weather_conditions": {
        "1": "Beau temps", "2": "Pluie", "3": "Neige", "4": "Beau temps + vent fort",
        "5": "Pluie + vent fort", "6": "Neige + vent fort", "7": "Brouillard",
        "8": "Autre", "9": "Inconnu",
    },
    "road_surface_conditions": {
        "1": "Sèche", "2": "Mouillée", "3": "Neige", "4": "Gel / verglas",
        "5": "Inondée (> 3 cm)", "6": "Huile / gasoil", "7": "Boue", "9": "Inconnu",
    },
    "urban_or_rural_area": {"1": "Urbaine", "2": "Rurale", "3": "Non attribuée"},
    "day_of_week": {
        "1": "Dimanche", "2": "Lundi", "3": "Mardi", "4": "Mercredi",
        "5": "Jeudi", "6": "Vendredi", "7": "Samedi",
    },
}

LIBELLES_VARIABLES = {
    "urban_or_rural_area": "Zone urbaine / rurale",
    "vehicle_group": "Type de véhicule",
    "speed_limit": "Limitation de vitesse",
    "road_type": "Type de route",
    "weather_conditions": "Météo",
    "light_conditions": "Luminosité",
    "journey_purpose_of_driver": "Motif du trajet",
    "sex_of_driver": "Sexe du conducteur",
    "road_surface_conditions": "État de la chaussée",
    "day_of_week": "Jour de la semaine",
    "fuel": "Carburant",
    "hour": "Heure",
    "log_cc": "Cylindrée",
    "age_of_driver": "Âge du conducteur",
    "tow": "Remorque / attelage",
    "age_of_vehicle": "Âge du véhicule",
    "driver_imd_decile": "Défavorisation (décile IMD)",
}


def libelle_modalite(variable, code):
    if variable == "speed_limit" and code not in INCONNU:
        return f"{code} mph"
    return LIBELLES_MODALITES.get(variable, {}).get(code) or INCONNU.get(code) or code


_PREFIXES = ["vehicle_group", "fuel", "sex_of_driver", "journey_purpose_of_driver", "speed_limit",
             "road_type", "light_conditions", "weather_conditions", "road_surface_conditions",
             "urban_or_rural_area", "day_of_week"]


def libelle_colonne(colonne):
    """Nom lisible d'une colonne du modèle, y compris les colonnes one-hot (ex. fuel_Diesel)."""
    if colonne in LIBELLES_VARIABLES:
        return LIBELLES_VARIABLES[colonne]
    for p in _PREFIXES:
        if colonne.startswith(p + "_"):
            code = colonne[len(p) + 1:]
            lib = libelle_modalite(p, code)
            if p == "journey_purpose_of_driver" and code == "6":
                return "Motif inconnu"
            if p == "sex_of_driver" and code in ("0", "3"):
                return "Sexe inconnu"
            if p == "fuel" and code == "Inconnu":
                return "Carburant inconnu"
            return lib
    return colonne
