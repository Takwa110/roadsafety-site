# UK Road Safety : site Django

Projet 6 · Machine Learning avancé · 3ALINFO3

Site qui réunit les sept axes d'analyse des accidents de la route britanniques (données STATS19 du Department for Transport). Chaque axe est une application Django, avec ses analyses, ses modèles et, pour certains, un simulateur en direct.

| Axe | Membre | Thème | Page |
|---|---|---|---|
| A1 | Mariem Oueslati | Gravité dès la déclaration et prévisions 2026 | `/gravite/` |
| A2 | Islem Korbi | Conditions routières les plus accidentogènes | `/conditions/` |
| A3 | Eya Trabelsi | Piétons et usagers vulnérables | `/pietons/` |
| A4 | Yasmine Jebali | Conducteurs à risque : dérapages, sorties de route | `/conducteurs/` |
| A5 | Takwa Ouertani | Facteurs de risque véhicule et conducteur | `/risque/` et `/risque/prediction/` |
| A6 | Yasmine Tlemsani | Hotspots d'accidents graves et patrouilles | `/hotspots/` |
| A7 | Manar Ghmem | Présence policière | `/police/` |

## Lancer le site (Windows)

```
git clone https://github.com/Takwa110/roadsafety-site.git
cd roadsafety-site
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
python manage.py runserver
```

Puis ouvrir http://127.0.0.1:8000/

Sur Mac ou Linux, activer l'environnement avec `source venv/bin/activate`.

## Comment c'est construit

- **Seulement Django** : aucune dépendance scientifique sur le serveur (pas de numpy, pandas, scikit-learn ni xgboost).
- **Modèles XGBoost en Python pur** : les arbres sont relus depuis le fichier JSON de chaque modèle (`save_model`). Les résultats ont été comparés à ceux du modèle d'origine.
- **Données agrégées** : chaque application lit de petits fichiers CSV et JSON dans son dossier `data/`, jamais les données brutes.
- **Graphiques et cartes** : Chart.js et Leaflet, chargés depuis internet. Le fond de carte (Esri, puis Stadia Maps en secours) est géré par `risque_vehicule/static/risque_vehicule/fond-carte.js`.

## Structure

```
roadsafety/        réglages, URL et page d'accueil
templates/         gabarit commun (base.html) et accueil
gravite/           A1      conditions/   A2      pietons/      A3
conducteurs/       A4      risque_vehicule/  A5  hotspots/     A6
police/            A7
```

Chaque application contient `services.py` (lecture des données, calculs), `views.py`, `urls.py`, `templates/`, `static/` et `data/`.
