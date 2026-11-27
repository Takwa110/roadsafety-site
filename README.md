# UK Road Safety : site Django

Projet commun `roadsafety`, avec une app par axe. Cette version contient l'app
`risque_vehicule` (facteurs de risque véhicule / conducteur) :

- `/risque/` : « Ce que disent les données », un récit en chapitres (lieu, vitesse, moment, véhicule, conducteur, profils ACP + K-means, modèle)
- `/risque/prediction/` : simulateur en direct (scène animée, compteur, leviers qui feraient baisser le risque)
- `/risque/api/prediction/` : API JSON utilisée par le simulateur

## Installation (Windows)

```bash
cd roadsafety_site
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Sur Mac ou Linux, active l'environnement avec `source venv/bin/activate`.

## Données

Copie les fichiers de `export_django` (Google Drive) dans `risque_vehicule/data/`.
Le site n'utilise que Django : le modèle XGBoost est lu depuis `modele_xgb.json` en Python pur
(`risque_vehicule/xgb_pur.py`), donc pas besoin de numpy, pandas ni xgboost sur le serveur.

## Lancer

```bash
python manage.py migrate
python manage.py runserver
```

Puis ouvre http://127.0.0.1:8000/

## Ajouter l'axe d'un autre membre

1. `python manage.py startapp nom_axe`
2. Ajouter `"nom_axe"` dans `INSTALLED_APPS` (`roadsafety/settings.py`)
3. Ajouter `path("nom_axe/", include("nom_axe.urls"))` dans `roadsafety/urls.py`
4. Ses templates peuvent hériter de `risque_vehicule/base.html` (à déplacer plus tard dans un template commun)
