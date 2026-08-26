"""
api.py
======
API temps réel pour le moteur Agro-Fintech Niger.

Deux façons de l'utiliser :
- POST /api/v1/evaluer-credit : évalue une demande envoyée directement
  dans le corps de la requête (ex: depuis une appli mobile partenaire).
- GET  /api/v1/zones/{zone_id} : consulte le niveau de risque actuel
  d'une zone (utile pour qu'un partenaire vérifie avant de soumettre).

Lancement local :
    uvicorn api:app --reload
Puis ouvre http://127.0.0.1:8000/docs
"""

import pymysql
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from ml_model import predire_score

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "agro_fintech_db",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
}

SEUIL_APPROBATION = 50

app = FastAPI(
    title="Agro-Fintech Niger API",
    description="API de scoring de crédit couplée au suivi agro-climatique (SIG)",
    version="1.0.0",
)


class DemandeCredit(BaseModel):
    emprunteur_id: str
    nom_complet: str
    revenu_annuel: float = Field(gt=0)
    montant_demande: float = Field(gt=0)
    deficit_zone_pourcentage: float
    niveau_risque_zone: str  # NORMAL, MODERE, CRITIQUE


def get_connection():
    try:
        return pymysql.connect(**DB_CONFIG)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Base de données indisponible : {e}")


@app.get("/")
def read_root():
    return {"message": "Bienvenue sur le moteur Agro-Fintech Niger. L'API est opérationnelle !"}


@app.post("/api/v1/evaluer-credit")
def evaluer_demande_credit(demande: DemandeCredit):
    # Règle dure issue du SIG : une zone critique bloque toujours, quel que soit le score ML
    if demande.niveau_risque_zone == "CRITIQUE":
        return {
            "emprunteur_id": demande.emprunteur_id,
            "statut": "REFUSE_RISQUE_CLIMATIQUE",
            "motif": "Zone géographique en situation de risque climatique critique (sécheresse)",
        }

    score = predire_score(
        revenu_annuel=demande.revenu_annuel,
        montant_demande=demande.montant_demande,
        deficit_zone_pourcentage=demande.deficit_zone_pourcentage,
    )
    statut = "APPROUVE" if score >= SEUIL_APPROBATION else "REFUSE_SCORE_INSUFFISANT"

    return {
        "emprunteur_id": demande.emprunteur_id,
        "score_calcule": score,
        "statut_decision": statut,
    }


@app.get("/api/v1/zones/{zone_id}")
def consulter_zone(zone_id: str):
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT zone_id, nom_zone, niveau_risque, deficit_pourcentage, "
                "indice_vegetation_ndvi, derniere_mise_a_jour "
                "FROM zones_agricoles WHERE zone_id = %s",
                (zone_id,),
            )
            zone = cursor.fetchone()
    finally:
        connection.close()

    if not zone:
        raise HTTPException(status_code=404, detail=f"Zone '{zone_id}' introuvable")
    return zone
