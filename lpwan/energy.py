"""L'énergie d'un message et la durée de vie des piles."""
from lpwan.radio import BANDWIDTH_KHZ, MODES

# SX1276 : 11,5 mA en réception. En émission, la fiche donne 29 mA à 13 dBm et 87 mA à 17 dBm ;
# pour 14 dBm, 44 mA est une hypothèse prudente.
TX_MA, RX_MA, SLEEP_UA = 44.0, 11.5, 1.5
VOLTAGE_V, BATTERY_MAH = 3.0, 2500.0      # deux piles AA en série : 3 V, et la capacité d'une seule
WINDOW_SYMBOLS = 8                        # hypothèse : durée d'écoute quand personne ne répond
SELF_DISCHARGE_PER_YEAR = 0.03            # hypothèse : une pile rangée dans un tiroir se vide aussi
SHELF_LIFE_YEARS = 10.0                   # au-delà, la pile vieillit : le calcul ne vaut plus rien


def listening_s(sf: int) -> float:
    """Après chaque envoi, deux courtes fenêtres d'écoute : la première au même réglage, la seconde en SF12.

    Entre les deux, la radio dort. Elle n'écoute pas pendant toute la seconde d'attente.
    """
    symbol = lambda factor: 2 ** factor / BANDWIDTH_KHZ / 1000
    return WINDOW_SYMBOLS * (symbol(sf) + symbol(12))


def message_charge_mas(sf: int) -> tuple[float, float]:
    return TX_MA * MODES[sf].airtime_s, RX_MA * listening_s(sf)


def message_energy_mj(sf: int) -> tuple[float, float]:
    """Énergie d'émission et d'écoute."""
    send, listen = message_charge_mas(sf)
    return send * VOLTAGE_V, listen * VOLTAGE_V


def battery_years(sf: int, messages_per_day: float) -> float:
    """Durée de vie de la partie radio seule : ni capteur ni calcul. Plafonnée à la durée de conservation."""
    active = messages_per_day * (MODES[sf].airtime_s + listening_s(sf))
    per_day = messages_per_day * sum(message_charge_mas(sf)) + SLEEP_UA / 1000 * (86400 - active)     # mA·s
    per_year = per_day * 365 / 3600 + SELF_DISCHARGE_PER_YEAR * BATTERY_MAH
    return min(BATTERY_MAH / per_year, SHELF_LIFE_YEARS)
