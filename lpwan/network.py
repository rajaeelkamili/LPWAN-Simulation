"""Le réseau : où sont les appareils, quand ils parlent, et quels messages arrivent."""
from dataclasses import dataclass
from math import ceil, exp, log

import numpy as np

from lpwan.radio import AREA_RADIUS_M, MODES, SHADOWING_DB, heard_probability, received_dbm

DUTY_CYCLE = 0.01
CAPTURE_DB = 6.0
# Les trois canaux par défaut (868,1, 868,3 et 868,5 MHz) partagent la même sous-bande, donc le même budget de 1 %.
DEFAULT_CHANNELS = 3


def gateway_positions(count: int, radius: float = AREA_RADIUS_M) -> np.ndarray:
    ring = 0.65 * radius
    around = lambda n: [(ring * np.cos(2 * np.pi * i / n), ring * np.sin(2 * np.pi * i / n)) for i in range(n)]
    layouts = {1: [(0.0, 0.0)], 3: around(3), 5: [(0.0, 0.0), *around(4)]}
    if count not in layouts:
        raise ValueError("1, 3 ou 5 passerelles")
    return np.array(layouts[count])


def place_nodes(count: int, rng, radius: float = AREA_RADIUS_M) -> np.ndarray:
    """Répartition uniforme sur la surface : la racine carrée évite d'entasser les appareils au centre."""
    distance, angle = radius * np.sqrt(rng.random(count)), 2 * np.pi * rng.random(count)
    return np.column_stack((distance * np.cos(angle), distance * np.sin(angle)))


def coverage_at(points, gateways: int, sf: int, env: str = "suburban"):
    """Chance d'être entendu par au moins une passerelle."""
    away = np.linalg.norm(np.asarray(points, dtype=float)[..., None, :] - gateway_positions(gateways), axis=-1)
    return 1 - np.prod(1 - heard_probability(away, MODES[sf].sensitivity, env), axis=-1)


def coverage_ring(distance_m: float, gateways: int, sf: int, env: str = "suburban", angles: int = 72) -> float:
    """Couverture moyenne sur tout le cercle situé à cette distance du centre."""
    turn = np.linspace(0, 2 * np.pi, angles, endpoint=False)
    return float(coverage_at(distance_m * np.column_stack((np.cos(turn), np.sin(turn))), gateways, sf, env).mean())


def coverage_map(gateways: int, sf: int, env: str = "suburban", size: int = 61):
    axis = np.linspace(-AREA_RADIUS_M, AREA_RADIUS_M, size)
    points = np.stack(np.meshgrid(axis, axis), axis=-1)
    covered = coverage_at(points, gateways, sf, env)
    covered[np.linalg.norm(points, axis=-1) > AREA_RADIUS_M] = np.nan
    return axis / 1000, covered


# ---- Le partage du canal ----
def max_messages_per_hour(sf: int, duty_cycle: float = DUTY_CYCLE) -> int:
    return int(duty_cycle * 3600 / MODES[sf].airtime_s)


def allowed_rate(sf: int, wanted_per_hour: float, duty_cycle: float = DUTY_CYCLE) -> float:
    return min(wanted_per_hour, duty_cycle * 3600 / MODES[sf].airtime_s)


def channel_load(nodes: float, messages_per_hour: float, sf: int, channels: int = 1) -> float:
    """G : nombre moyen d'émissions en cours sur un canal. Répartir sur plusieurs canaux divise la charge."""
    return nodes * messages_per_hour / 3600 * MODES[sf].airtime_s / channels


def no_collision(nodes: float, messages_per_hour: float, sf: int, channels: int = 1) -> float:
    """ALOHA pur : e^(-2G)."""
    return exp(-2 * channel_load(nodes, messages_per_hour, sf, channels))


def max_nodes(messages_per_hour: float, sf: int, target: float = 0.9, channels: int = 1) -> int:
    """Combien d'appareils avant que les collisions fassent passer la réussite sous l'objectif."""
    return int(-log(target) / 2 * channels / (messages_per_hour / 3600 * MODES[sf].airtime_s))


def busiest_nodes(messages_per_hour: float, sf: int, channels: int = 1) -> int:
    """Le débit total est maximal à G = 0,5, mais 63 % des messages y sont perdus : ce n'est pas un objectif."""
    return int(0.5 * channels / (messages_per_hour / 3600 * MODES[sf].airtime_s))


# ---- La simulation événement par événement ----
@dataclass(frozen=True)
class Result:
    sent: int
    heard: int
    received: int

    @property
    def delivery(self) -> float:
        """Part des messages émis qui arrivent, portée et collisions comprises."""
        return self.received / self.sent if self.sent else 1.0

    @property
    def survival(self) -> float:
        """Parmi les messages assez forts, part qui échappe aux collisions."""
        return self.received / self.heard if self.heard else 1.0


def simulate(nodes: int, sf: int, messages_per_hour: float, rng, *, gateways: int = 1, channels: int = 1, capture: bool = False,
             env: str = "suburban", hours: float = 1.0) -> Result:
    """Chaque appareil émet au hasard (Poisson) sur un canal au hasard. Un message arrive si une passerelle au moins le décode."""
    airtime, duration = MODES[sf].airtime_s, hours * 3600
    away = np.linalg.norm(place_nodes(nodes, rng)[:, None, :] - gateway_positions(gateways), axis=-1)
    power = received_dbm(away, env) + rng.normal(0, SHADOWING_DB, away.shape)
    sender = np.repeat(np.arange(nodes), rng.poisson(messages_per_hour * hours, nodes))
    channel = rng.integers(channels, size=sender.size)
    # Un canal après l'autre sur une seule ligne de temps, séparés par un vide : deux canaux ne se croisent jamais.
    start = rng.random(sender.size) * duration + channel * (duration + 2 * airtime)
    order = np.argsort(start)
    start, sender = start[order], sender[order]
    level = power[sender]
    audible = level >= MODES[sf].sensitivity
    loudest = np.full(level.shape, -np.inf)     # l'émission gênante la plus forte, pour chaque passerelle
    for shift in range(1, sender.size):
        together = start[shift:] - start[:-shift] < airtime
        if not together.any():
            break
        rival = (together & (sender[shift:] != sender[:-shift]))[:, None]
        first, second = level[:-shift], level[shift:]
        loudest[:-shift] = np.where(rival & audible[shift:], np.maximum(loudest[:-shift], second), loudest[:-shift])
        loudest[shift:] = np.where(rival & audible[:-shift], np.maximum(loudest[shift:], first), loudest[shift:])
    clear = level >= loudest + CAPTURE_DB if capture else np.isneginf(loudest)
    return Result(int(sender.size), int(audible.any(axis=1).sum()), int((audible & clear).any(axis=1).sum()))


def repeat(runs: int, seed: int, measure: str = "delivery", **options) -> tuple[float, float]:
    """Moyenne et demi-largeur de l'intervalle de confiance à 95 % sur plusieurs réseaux tirés au hasard."""
    values = [getattr(simulate(rng=np.random.default_rng((seed, run)), **options), measure) for run in range(runs)]
    # Facteurs de Student : 1,96 serait trop optimiste avec si peu de répétitions.
    student = {5: 2.776, 8: 2.365, 10: 2.262, 20: 2.093, 30: 2.045}[runs]
    return float(np.mean(values)), float(student * np.std(values, ddof=1) / np.sqrt(runs))


# ---- Une journée ----
def daily_activity() -> np.ndarray:
    """Profil supposé, avec des pointes à 8 h, 12 h 30 et 19 h. Ce ne sont pas des mesures."""
    hour = np.arange(24)
    bump = lambda height, centre, width: height * np.exp(-((hour - centre) / width) ** 2 / 2)
    profile = .15 + bump(.55, 8, 1.2) + bump(.30, 12.5, .9) + bump(.50, 19, 1.3)
    return profile / profile.max()
