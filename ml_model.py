"""
ml_model.py
===========
Modèle de scoring de crédit par apprentissage supervisé (régression
logistique), entraîné sur un historique de remboursements.

En production, remplace `generer_historique_simule()` par une vraie
requête SQL sur une table d'historique de crédits déjà remboursés ou
en défaut. Pour l'instant, aucune donnée réelle de remboursement
n'existe encore : ce modèle tourne donc sur des données simulées et
sert de brique technique à recalibrer dès que l'historique réel sera
disponible.

Le modèle est entraîné une fois puis sauvegardé sur disque
(model.joblib) pour éviter de le ré-entraîner à chaque appel de l'API.
"""

import os
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
import joblib

MODEL_PATH = os.path.join(os.path.dirname(__file__), "model.joblib")
FEATURES = ["revenu_annuel", "montant_demande", "deficit_zone_pourcentage"]


def generer_historique_simule(n_samples: int = 1000, seed: int = 42) -> pd.DataFrame:
    """Historique de remboursement SIMULÉ — à remplacer par de vraies données dès que possible."""
    rng = np.random.default_rng(seed)
    return pd.DataFrame({
        "revenu_annuel": rng.integers(150_000, 1_200_000, n_samples),
        "montant_demande": rng.integers(50_000, 400_000, n_samples),
        "deficit_zone_pourcentage": rng.uniform(-40, 10, n_samples),
        "rembourse": rng.choice([0, 1], size=n_samples, p=[0.2, 0.8]),
    })


def entrainer_modele() -> LogisticRegression:
    df_train = generer_historique_simule()
    X = df_train[FEATURES]
    y = df_train["rembourse"]
    model = LogisticRegression()
    model.fit(X, y)
    joblib.dump(model, MODEL_PATH)
    return model


def charger_modele() -> LogisticRegression:
    """Charge le modèle depuis le disque, ou l'entraîne s'il n'existe pas encore."""
    if os.path.exists(MODEL_PATH):
        return joblib.load(MODEL_PATH)
    return entrainer_modele()


def predire_score(revenu_annuel: float, montant_demande: float, deficit_zone_pourcentage: float) -> float:
    """Retourne un score /100 = probabilité estimée de remboursement * 100."""
    model = charger_modele()
    nouvelle_demande = pd.DataFrame([{
        "revenu_annuel": revenu_annuel,
        "montant_demande": montant_demande,
        "deficit_zone_pourcentage": deficit_zone_pourcentage,
    }])
    probabilite = model.predict_proba(nouvelle_demande)[0][1]
    return round(probabilite * 100, 2)


if __name__ == "__main__":
    # Petit test manuel : cas d'Ibrahim Sani (Maradi, déficit -26.19%)
    score = predire_score(revenu_annuel=350000, montant_demande=150000, deficit_zone_pourcentage=-26.19)
    print(f"[TEST] Score ML estimé : {score}%")
