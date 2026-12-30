"""LoRa, NB-IoT, Sigfox et GPRS, comparés sur leur portée seulement.

Perte maximale supportée entre l'appareil et l'antenne (MCL), tableau I de Lauridsen et al.,
« Coverage comparison of GPRS, NB-IoT, LoRa, and SigFox in a 7800 km² area », IEEE VTC Spring 2017.
Pour LoRa, 157 dB suppose une passerelle plus sensible que la puce SX1276 utilisée ailleurs dans ce projet.
"""
from lpwan.radio import heard_probability, range_m

MAX_LOSS_DB = {"NB-IoT": (164, "#2E7D32"), "Sigfox": (160, "#6A1B9A"), "LoRa": (157, "#1565C0"), "GPRS": (144, "#616161")}


def reach(distance_m, technology: str, env: str = "suburban", indoor_db: float = 0.0):
    return heard_probability(distance_m, indoor_db - MAX_LOSS_DB[technology][0], env, tx_dbm=0.0)


def reach_km(technology: str, env: str = "suburban", indoor_db: float = 0.0) -> float:
    """Distance où 9 messages sur 10 passent, avec ou sans murs à traverser."""
    return range_m(indoor_db - MAX_LOSS_DB[technology][0], 0.9, env, tx_dbm=0.0) / 1000
