"""
scoring_engine.py
==================
Moteur de jonction Agro-Fintech.

Ce script :
1. Se connecte à MySQL.
2. Lit les demandes de crédit en attente, avec le profil de l'emprunteur
   et le niveau de risque agro-climatique de sa zone.
3. Calcule un score de crédit (0-100) combinant :
      - le risque climatique de la zone (NDVI + déficit pluviométrique)
      - le ratio revenu / montant demandé
4. Applique la règle de décision et enregistre le résultat dans
   credit_scoring, puis marque la demande comme traitée.

Pré-requis : avoir exécuté database.sql au préalable.
"""

import pymysql
from ml_model import predire_score

# ----------------------------------------------------------------
# Configuration de connexion (adapte selon ton serveur local)
# ----------------------------------------------------------------
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "agro_fintech_db",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
}

SEUIL_APPROBATION = 50


def calculer_score(niveau_risque: str, revenu_annuel: float, montant_demande: float,
                    deficit_zone_pourcentage: float = -45.0) -> float:
    """
    Score /100 = probabilité de remboursement estimée par le modèle ML
    (ml_model.py), entraîné sur historique de remboursement.
    Le paramètre niveau_risque n'entre plus dans le calcul du score lui-même
    (il sert de garde-fou dur dans decider_statut) mais deficit_zone_pourcentage
    est la variable climatique réellement utilisée par le modèle.
    """
    return predire_score(revenu_annuel, montant_demande, deficit_zone_pourcentage)


def decider_statut(niveau_risque: str, score: float) -> str:
    if niveau_risque == "CRITIQUE":
        return "REFUSE_RISQUE_CLIMATIQUE"
    if score < SEUIL_APPROBATION:
        return "REFUSE_SCORE_INSUFFISANT"
    return "APPROUVE"


def main():
    print("=== MOTEUR DE SCORING AGRO-FINTECH ===\n")

    try:
        connection = pymysql.connect(**DB_CONFIG)
    except Exception as e:
        print(f"[ERREUR] Connexion MySQL impossible : {e}")
        print("Vérifie que ton serveur MySQL est démarré et que database.sql a été importé.")
        return

    print("[DB] Connexion réussie.\n")

    with connection.cursor() as cursor:
        # Jointure : demandes en attente + emprunteur + zone
        cursor.execute("""
            SELECT
                d.demande_id,
                d.montant_demande,
                e.emprunteur_id,
                e.nom_complet,
                e.revenu_estime_annuel,
                z.zone_id,
                z.nom_zone,
                z.niveau_risque,
                z.deficit_pourcentage
            FROM demandes_credit d
            JOIN emprunteurs e ON d.emprunteur_id = e.emprunteur_id
            LEFT JOIN zones_agricoles z ON e.zone_id = z.zone_id
            WHERE d.traitee = FALSE
        """)
        demandes = cursor.fetchall()

        if not demandes:
            print("Aucune demande en attente à traiter.")
            connection.close()
            return

        print(f"{len(demandes)} demande(s) à évaluer.\n")

        for d in demandes:
            niveau_risque = d["niveau_risque"] or "CRITIQUE"  # zone inconnue = prudence maximale
            deficit = float(d["deficit_pourcentage"]) if d["deficit_pourcentage"] is not None else -45.0
            score = calculer_score(niveau_risque, float(d["revenu_estime_annuel"]),
                                    float(d["montant_demande"]), deficit)
            statut = decider_statut(niveau_risque, score)

            # Enregistrement de la décision
            cursor.execute(
                """
                INSERT INTO credit_scoring
                    (demande_id, emprunteur_id, score_credit, montant_demande, statut_demande)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (d["demande_id"], d["emprunteur_id"], score, d["montant_demande"], statut),
            )
            # Marquer la demande comme traitée
            cursor.execute(
                "UPDATE demandes_credit SET traitee = TRUE WHERE demande_id = %s",
                (d["demande_id"],),
            )

            print(f"- {d['nom_complet']:<15} | Zone: {d['nom_zone'] or 'N/A':<18} "
                  f"| Risque: {niveau_risque:<9} | Score: {score:>6} | Statut: {statut}")

        connection.commit()

    connection.close()
    print("\n[SUCCÈS] Toutes les demandes ont été évaluées et enregistrées dans credit_scoring.")


if __name__ == "__main__":
    main()
