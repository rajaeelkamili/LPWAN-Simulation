"""Le lien radio : durée d'un message, affaiblissement avec la distance, chance d'être entendu."""
from dataclasses import dataclass
from math import ceil

import numpy as np

FREQ_MHZ = 868.0
BANDWIDTH_KHZ = 125
TX_POWER_DBM = 14.0
SHADOWING_DB = 6.0          # écart-type de l'effet de masque (obstacles), banlieue
AREA_RADIUS_M = 5000.0
GATEWAY_HEIGHT_M, NODE_HEIGHT_M = 30.0, 1.5

# Un message court : 7 octets de mesures et 13 octets d'en-tête LoRaWAN.
APP_BYTES, LORAWAN_BYTES = 7, 13
FRAME_BYTES = APP_BYTES + LORAWAN_BYTES
SPREADING_FACTORS = (7, 8, 9, 10, 11, 12)


def airtime_ms(sf: int, frame_bytes: int = FRAME_BYTES, preamble: int = 8) -> float:
    """Durée d'émission, formule de la fiche technique SX1276 (codage 4/5, en-tête explicite, CRC).

    À 125 kHz, SF11 et SF12 imposent le mode « low data rate », qui allonge le message.
    """
    symbol = 2 ** sf / BANDWIDTH_KHZ
    slow = 1 if sf >= 11 else 0
    blocks = ceil((8 * frame_bytes - 4 * sf + 44) / (4 * (sf - 2 * slow)))
    return (preamble + 4.25 + 8 + max(blocks, 0) * 5) * symbol


def bit_rate_kbps(sf: int) -> float:
    return sf * BANDWIDTH_KHZ / 2 ** sf * 4 / 5


@dataclass(frozen=True)
class Mode:
    """Un réglage LoRa : plus le facteur d'étalement est grand, plus on porte loin et plus on émet longtemps."""
    sf: int
    sensitivity: float
    color: str

    @property
    def airtime_s(self) -> float:
        return airtime_ms(self.sf) / 1000

    @property
    def rate_kbps(self) -> float:
        return bit_rate_kbps(self.sf)


# Sensibilités à 125 kHz, bande 868 MHz : fiche technique Semtech SX1276, révision 7, tableau 10 (RFS_L125_HF).
MODES = {sf: Mode(sf, sensitivity, color) for sf, sensitivity, color in (
    (7, -123, "#1565C0"), (8, -126, "#1976D2"), (9, -129, "#FF6F00"),
    (10, -132, "#E65100"), (11, -133, "#B71C1C"), (12, -136, "#880E4F"))}


def path_loss_db(distance_m, env: str = "suburban"):
    """Okumura-Hata, établi entre 1 et 20 km. En dessous de 1 km, c'est une extrapolation."""
    f, km = FREQ_MHZ, np.maximum(np.asarray(distance_m, dtype=float), 1.0) / 1000
    log_f, log_h = np.log10(f), np.log10(GATEWAY_HEIGHT_M)
    node = (1.1 * log_f - 0.7) * NODE_HEIGHT_M - (1.56 * log_f - 0.8)
    urban = 69.55 + 26.16 * log_f - 13.82 * log_h - node + (44.9 - 6.55 * log_h) * np.log10(km)
    if env == "urban":
        return urban
    if env == "suburban":
        return urban - 2 * np.log10(f / 28) ** 2 - 5.4
    if env == "rural":
        return urban - 4.78 * log_f ** 2 + 18.33 * log_f - 40.94
    raise ValueError(f"Environnement inconnu : {env}")


def received_dbm(distance_m, env: str = "suburban", tx_dbm: float = TX_POWER_DBM):
    return tx_dbm - path_loss_db(distance_m, env)


def _normal_tail(z):
    """P(Z > z) pour une loi normale, à 1,2e-7 près (Numerical Recipes), sans dépendre de SciPy."""
    x = np.asarray(z, dtype=float) / np.sqrt(2)
    t = 1 / (1 + np.abs(x) / 2)
    series = (-1.26551223, 1.00002368, 0.37409196, 0.09678418, -0.18628806, 0.27886807, -1.13520398, 1.48851587, -0.82215223, 0.17087277)
    power = sum(c * t ** i for i, c in enumerate(series))
    tail = t * np.exp(-x * x + power) / 2
    return np.where(x >= 0, tail, 1 - tail)


def heard_probability(distance_m, sensitivity: float, env: str = "suburban", margin_db: float = 0.0,
                      tx_dbm: float = TX_POWER_DBM, extra_loss_db=0.0):
    """Chance que le signal dépasse la sensibilité malgré les obstacles. Calcul exact, sans tirage."""
    return _normal_tail((sensitivity + margin_db + extra_loss_db - received_dbm(distance_m, env, tx_dbm)) / SHADOWING_DB)


def range_m(sensitivity: float, target: float = 0.9, env: str = "suburban", tx_dbm: float = TX_POWER_DBM) -> float:
    """La plus grande distance où l'on est encore entendu avec la probabilité voulue."""
    low, high = 1.0, 200_000.0
    for _ in range(60):
        middle = (low + high) / 2
        low, high = (middle, high) if heard_probability(middle, sensitivity, env, tx_dbm=tx_dbm) >= target else (low, middle)
    return low


# Recommandation UIT-R P.838-3, ligne 1 GHz, polarisation horizontale. Le tableau commence à 1 GHz :
# à 868 MHz, l'effet réel est encore un peu plus faible.
RAIN_K, RAIN_ALPHA = 0.0000259, 0.9691


def rain_db_per_km(rate_mm_h: float) -> float:
    return RAIN_K * rate_mm_h ** RAIN_ALPHA
