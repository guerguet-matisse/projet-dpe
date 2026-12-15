-- Caractéristiques physiques du bâtiment pour chaque DPE (jointure + regroupement)
-- Exclues (fuite de données) : dpe_mix_arrete_*, audit_energetique_*, rpls_*classe*, dpe_ter_*
SELECT
    r.identifiant_dpe,
    MAX(b.code_commune_insee)            AS code_commune_bdnb,
    MAX(b.code_iris)                     AS code_iris,
    MAX(b.usage_principal_bdnb_open)     AS usage_principal,
    MAX(b.ffo_bat_mat_mur_txt)           AS mat_mur,
    MAX(b.ffo_bat_mat_toit_txt)          AS mat_toit,
    MAX(b.bdtopo_bat_l_usage_1)          AS usage_bdtopo,
    MAX(b.alea_argile)                   AS alea_argile,
    MAX(b.alea_radon)                    AS alea_radon,
    MAX(b.ffo_bat_annee_construction)    AS annee_construction_ffo,
    MAX(b.ffo_bat_nb_niveau)             AS nb_niveaux,
    MAX(b.ffo_bat_nb_log)                AS nb_log_batiment,
    MAX(b.s_geom_groupe)                 AS emprise_sol_m2,
    MAX(b.bdtopo_bat_hauteur_mean)       AS hauteur_moy,
    MAX(b.bdtopo_bat_altitude_sol_mean)  AS altitude_sol,
    MAX(b.merimee_distance_batiment_historique_plus_proche) AS dist_monument_hist,
    COUNT(DISTINCT r.batiment_groupe_id) AS nb_batiments_lies
FROM rel_batiment_groupe_dpe_logement AS r
JOIN batiment_groupe_compile AS b
     ON b.batiment_groupe_id = r.batiment_groupe_id
WHERE r.code_departement_insee = '02'
GROUP BY r.identifiant_dpe;
