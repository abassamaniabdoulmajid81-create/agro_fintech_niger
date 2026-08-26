"""
data_loader.py
==============
Charge/actualise les zones agro-climatiques dans MySQL à partir d'une
analyse SIG (ici simulée — à remplacer plus tard par de vraies données
satellite : NDVI, pluviométrie CHIRPS, etc.).

Exécute-le avant scoring_engine.py si tu veux rafraîchir les niveaux
de risque des zones (par exemple après une mise à jour météo).
"""

import pymysql
import pandas as pd

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "agro_fintech_db",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
}


def evaluer_risque(row):
    deficit = ((row["pluviometrie_actuelle_mm"] - row["pluviometrie_normale_mm"])
               / row["pluviometrie_normale_mm"]) * 100
    if deficit <= -30 or row["indice_vegetation_ndvi"] < 0.18:
        niveau = "CRITIQUE"
    elif deficit <= -15:
        niveau = "MODERE"
    else:
        niveau = "NORMAL"
    return pd.Series([round(deficit, 2), niveau], index=["deficit_pourcentage", "niveau_risque"])


def main():
    # Remplace ceci par la lecture d'un vrai flux SIG / API météo
    data = {
        "zone_id": ["Z_Maradi_01", "Z_Zinder_01", "Z_Tahoua_01", "Z_Niamey_01"],
        "nom_zone": ["Maradi Centre", "Zinder Rural", "Tahoua Nord", "Niamey Rive Droite"],
        "type_sol": ["Sableux-Limoneux", "Argileux", "Sableux", "Limoneux"],
        "pluviometrie_actuelle_mm": [310, 280, 220, 450],
        "pluviometrie_normale_mm": [420, 400, 350, 430],
        "indice_vegetation_ndvi": [0.22, 0.35, 0.15, 0.40],
    }
    df = pd.DataFrame(data)
    df[["deficit_pourcentage", "niveau_risque"]] = df.apply(evaluer_risque, axis=1)

    try:
        connection = pymysql.connect(**DB_CONFIG)
    except Exception as e:
        print(f"[ERREUR] Connexion MySQL impossible : {e}")
        return

    with connection.cursor() as cursor:
        for _, row in df.iterrows():
            cursor.execute(
                """
                INSERT INTO zones_agricoles
                    (zone_id, nom_zone, type_sol, pluviometrie_actuelle_mm, pluviometrie_normale_mm,
                     indice_vegetation_ndvi, deficit_pourcentage, niveau_risque)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    pluviometrie_actuelle_mm = VALUES(pluviometrie_actuelle_mm),
                    deficit_pourcentage = VALUES(deficit_pourcentage),
                    niveau_risque = VALUES(niveau_risque)
                """,
                (row["zone_id"], row["nom_zone"], row["type_sol"], row["pluviometrie_actuelle_mm"],
                 row["pluviometrie_normale_mm"], row["indice_vegetation_ndvi"],
                 row["deficit_pourcentage"], row["niveau_risque"]),
            )
        connection.commit()

    connection.close()
    print("[SUCCÈS] Zones agro-climatiques mises à jour.")
    print(df[["zone_id", "niveau_risque", "deficit_pourcentage"]].to_string(index=False))


if __name__ == "__main__":
    main()
