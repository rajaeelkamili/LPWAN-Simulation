"""Choix du réglage selon la distance. Version idéale : le vrai ADR apprend des messages déjà reçus."""
from lpwan.radio import MODES, SPREADING_FACTORS, heard_probability


def best_sf(distance_m: float, env: str = "suburban", margin_db: float = 0.0, target: float = 0.9) -> int:
    """Le réglage le plus rapide qui atteint l'objectif. Une marge plus grande rend le choix plus prudent."""
    for sf in SPREADING_FACTORS:
        if heard_probability(distance_m, MODES[sf].sensitivity, env, margin_db) >= target:
            return sf
    return SPREADING_FACTORS[-1]
