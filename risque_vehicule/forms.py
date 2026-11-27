from django import forms

from . import services

GROUPES = ["Voiture", "Moto", "Taxi", "Utilitaire", "Poids lourd", "Bus/Car", "Agricole", "Autre"]
ICONES = services.ICONES

# Codes cachés dans les puces (rares ou « inconnu ») ; le modèle les connaît quand même.
CACHES = {
    "speed_limit": {"-1"},
    "road_type": {"-1", "9", "12"},
    "light_conditions": {"-1", "5", "7"},
    "weather_conditions": {"-1", "8", "9", "4", "5", "6"},
    "road_surface_conditions": {"-1", "5", "6", "7", "9"},
    "urban_or_rural_area": {"-1", "3"},
    "sex_of_driver": {"0", "3", "-1"},
    "vehicle_group": {"Autre"},
}


class RangeInput(forms.NumberInput):
    input_type = "range"


class Puces(forms.RadioSelect):
    pass


class PredictionForm(forms.Form):
    vehicle_group = forms.ChoiceField(label="Véhicule", widget=Puces)
    speed_limit = forms.ChoiceField(label="Limitation de vitesse", widget=Puces)
    urban_or_rural_area = forms.ChoiceField(label="Zone", widget=Puces)
    road_type = forms.ChoiceField(label="Type de route", widget=Puces)
    light_conditions = forms.ChoiceField(label="Luminosité", widget=Puces)
    weather_conditions = forms.ChoiceField(label="Météo", widget=Puces)
    road_surface_conditions = forms.ChoiceField(label="Chaussée", widget=Puces)
    day_of_week = forms.ChoiceField(label="Jour", widget=Puces)
    hour = forms.IntegerField(label="Heure", min_value=0, max_value=23, initial=14,
                              widget=RangeInput(attrs={"min": 0, "max": 23, "step": 1}))
    age_of_driver = forms.IntegerField(label="Âge du conducteur", min_value=17, max_value=95,
                                       initial=38,
                                       widget=RangeInput(attrs={"min": 17, "max": 95, "step": 1}))
    sex_of_driver = forms.ChoiceField(label="Sexe du conducteur", widget=Puces)

    # Options avancées
    engine_capacity_cc = forms.IntegerField(label="Cylindrée (cm³)", min_value=10, max_value=20000,
                                            initial=1600)
    fuel = forms.ChoiceField(label="Carburant")
    age_of_vehicle = forms.IntegerField(label="Âge du véhicule (ans)", min_value=0, max_value=40,
                                        initial=8)
    journey_purpose_of_driver = forms.ChoiceField(label="Motif du trajet")
    driver_imd_decile = forms.IntegerField(
        label="Décile de défavorisation du conducteur (1 = zone la plus défavorisée)",
        min_value=1, max_value=10, initial=5,
        widget=RangeInput(attrs={"min": 1, "max": 10, "step": 1}))
    tow = forms.BooleanField(label="Avec remorque ou attelage", required=False)

    INITIAUX = {
        "vehicle_group": "Voiture", "fuel": "Essence", "sex_of_driver": "1",
        "journey_purpose_of_driver": "9", "speed_limit": "30", "road_type": "6",
        "urban_or_rural_area": "1", "light_conditions": "1", "weather_conditions": "1",
        "road_surface_conditions": "1", "day_of_week": "4",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nom, champ in self.fields.items():
            if not isinstance(champ, forms.ChoiceField):
                continue
            ch = services.choix(nom)
            if isinstance(champ.widget, Puces):
                ch = [c for c in ch if c[0] not in CACHES.get(nom, set())]
            if nom == "journey_purpose_of_driver":
                ch = [c for c in ch if c[0] != "0"]          # doublon de « Inconnu » (code 6)
            if nom == "vehicle_group":
                ch = sorted(ch, key=lambda c: GROUPES.index(c[0]) if c[0] in GROUPES else 99)
            champ.choices = ch
            if nom in self.INITIAUX:
                champ.initial = self.INITIAUX[nom]

    def entree_modele(self):
        d = dict(self.cleaned_data)
        d["tow"] = 1 if d["tow"] else 0
        return d

    # Groupes pour le template
    def champs(self, *noms):
        return [self[n] for n in noms]
