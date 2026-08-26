-- ============================================================
-- Base de données : agro_fintech_db
-- Projet : Agro-Fintech Niger
-- ============================================================

CREATE DATABASE IF NOT EXISTS agro_fintech_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE agro_fintech_db;

-- Table 1 : Zones géographiques et agro-climatiques (SIG)
CREATE TABLE IF NOT EXISTS zones_agricoles (
    zone_id VARCHAR(50) PRIMARY KEY,
    nom_zone VARCHAR(100) NOT NULL,
    type_sol VARCHAR(50),
    pluviometrie_actuelle_mm DECIMAL(6,2),
    pluviometrie_normale_mm DECIMAL(6,2),
    indice_vegetation_ndvi DECIMAL(4,3),
    deficit_pourcentage DECIMAL(5,2),
    niveau_risque VARCHAR(50),
    derniere_mise_a_jour TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Table 2 : Emprunteurs / Agriculteurs / PME
CREATE TABLE IF NOT EXISTS emprunteurs (
    emprunteur_id INT AUTO_INCREMENT PRIMARY KEY,
    nom_complet VARCHAR(150) NOT NULL,
    telephone VARCHAR(20) UNIQUE,
    zone_id VARCHAR(50),
    activite_principale VARCHAR(100),
    revenu_estime_annuel DECIMAL(12,2),
    FOREIGN KEY (zone_id) REFERENCES zones_agricoles(zone_id) ON DELETE SET NULL
);

-- Table 3 : Demandes de crédit à évaluer (file d'attente)
CREATE TABLE IF NOT EXISTS demandes_credit (
    demande_id INT AUTO_INCREMENT PRIMARY KEY,
    emprunteur_id INT,
    montant_demande DECIMAL(12,2) NOT NULL,
    date_demande TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    traitee BOOLEAN DEFAULT FALSE,
    FOREIGN KEY (emprunteur_id) REFERENCES emprunteurs(emprunteur_id) ON DELETE CASCADE
);

-- Table 4 : Résultats du moteur de scoring (historique des décisions)
CREATE TABLE IF NOT EXISTS credit_scoring (
    credit_id INT AUTO_INCREMENT PRIMARY KEY,
    demande_id INT,
    emprunteur_id INT,
    score_credit DECIMAL(5,2),
    montant_demande DECIMAL(12,2),
    statut_demande ENUM('EN_ATTENTE', 'APPROUVE', 'REFUSE_RISQUE_CLIMATIQUE', 'REFUSE_SCORE_INSUFFISANT'),
    date_evaluation TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (demande_id) REFERENCES demandes_credit(demande_id) ON DELETE CASCADE,
    FOREIGN KEY (emprunteur_id) REFERENCES emprunteurs(emprunteur_id) ON DELETE CASCADE
);

-- ============================================================
-- Données de démonstration (à retirer en production)
-- ============================================================

INSERT INTO zones_agricoles
(zone_id, nom_zone, type_sol, pluviometrie_actuelle_mm, pluviometrie_normale_mm, indice_vegetation_ndvi, deficit_pourcentage, niveau_risque)
VALUES
('Z_Maradi_01', 'Maradi Centre', 'Sableux-Limoneux', 310, 420, 0.220, -26.19, 'MODERE'),
('Z_Zinder_01', 'Zinder Rural', 'Argileux', 280, 400, 0.350, -30.00, 'CRITIQUE'),
('Z_Tahoua_01', 'Tahoua Nord', 'Sableux', 220, 350, 0.150, -37.14, 'CRITIQUE'),
('Z_Niamey_01', 'Niamey Rive Droite', 'Limoneux', 450, 430, 0.400, 4.65, 'NORMAL')
ON DUPLICATE KEY UPDATE nom_zone = VALUES(nom_zone);

INSERT INTO emprunteurs (nom_complet, telephone, zone_id, activite_principale, revenu_estime_annuel)
VALUES
('Ibrahim Sani', '+22790000000', 'Z_Maradi_01', 'Culture de mil', 350000.00),
('Fatima Idi', '+22791111111', 'Z_Niamey_01', 'Maraîchage', 620000.00),
('Moussa Garba', '+22792222222', 'Z_Zinder_01', 'Élevage', 280000.00)
ON DUPLICATE KEY UPDATE revenu_estime_annuel = VALUES(revenu_estime_annuel);

INSERT INTO demandes_credit (emprunteur_id, montant_demande)
SELECT emprunteur_id, 150000.00 FROM emprunteurs WHERE telephone = '+22790000000';
INSERT INTO demandes_credit (emprunteur_id, montant_demande)
SELECT emprunteur_id, 400000.00 FROM emprunteurs WHERE telephone = '+22791111111';
INSERT INTO demandes_credit (emprunteur_id, montant_demande)
SELECT emprunteur_id, 200000.00 FROM emprunteurs WHERE telephone = '+22792222222';
