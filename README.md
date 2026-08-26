# Agro-Fintech Niger

Prototype de moteur de scoring de crédit agricole basé sur le risque
agro-climatique (déficit pluviométrique + NDVI).

## Installation

```bash
pip install -r requirements.txt
```

Assure-toi qu'un serveur MySQL tourne en local (XAMPP, WampServer, ou autre).

## Mise en place de la base

```bash
mysql -u root -p < database.sql
```

Ce script crée la base `agro_fintech_db`, ses 4 tables, et insère des
données de démonstration (zones, emprunteurs, demandes de crédit).

## Utilisation

1. **(Optionnel) Rafraîchir les données de zones** — à faire chaque fois
   que tu as de nouvelles données météo/NDVI :
   ```bash
   python data_loader.py
   ```

2. **Lancer le moteur de scoring** — lit les demandes en attente,
   calcule le score, décide, et enregistre :
   ```bash
   python scoring_engine.py
   ```

## Structure

```
agro_fintech_niger/
├── database.sql        # Schéma + données de démo
├── requirements.txt    # Dépendances Python
├── data_loader.py       # Met à jour les zones agro-climatiques
├── ml_model.py          # Modèle de scoring par régression logistique (scikit-learn)
├── scoring_engine.py    # Traite les demandes en attente en base (batch)
├── api.py               # API FastAPI pour évaluer une demande en temps réel
└── README.md
```

## Logique de décision

- Zone en risque **CRITIQUE** → refus automatique (`REFUSE_RISQUE_CLIMATIQUE`),
  quel que soit le score. C'est une règle dure, volontairement non
  soumise au modèle ML.
- Sinon, le score est la probabilité de remboursement estimée par le
  modèle de régression logistique (`ml_model.py`), sur 100.
  - score < 50 → `REFUSE_SCORE_INSUFFISANT`
  - score ≥ 50 → `APPROUVE`

**⚠️ Le modèle ML est entraîné sur des données simulées**
(`generer_historique_simule()` dans `ml_model.py`), faute d'historique
réel de remboursement pour l'instant. Le modèle est structurellement
prêt, mais ses prédictions n'ont aucune valeur prédictive tant qu'il
n'est pas ré-entraîné sur de vraies données de crédits déjà remboursés
ou en défaut. Ne pas utiliser tel quel pour de vraies décisions de
crédit.

## Deux façons d'exécuter le scoring

1. **Batch** (traite toutes les demandes en attente en base) :
   ```bash
   python scoring_engine.py
   ```

2. **API temps réel** (pour qu'un système externe interroge le moteur) :
   ```bash
   uvicorn api:app --reload
   ```
   Puis ouvre http://127.0.0.1:8000/docs pour tester les requêtes en
   direct via l'interface Swagger générée automatiquement.

## Prochaines étapes possibles

- Automatiser `data_loader.py` avec de vraies données satellite (Sentinel,
  CHIRPS via Google Earth Engine) au lieu des valeurs simulées actuelles.
- Remplacer l'historique simulé de `ml_model.py` par un vrai historique
  de remboursement dès qu'il existe, et ré-entraîner le modèle dessus.
- Ajouter l'authentification sur l'API avant toute exposition publique.
