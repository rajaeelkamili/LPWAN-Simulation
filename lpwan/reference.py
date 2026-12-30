"""Valeurs de contrôle pour le site : python -m lpwan.reference

Le site refait les calculs en JavaScript. Ses tests les comparent à ce fichier, produit par Python.
"""
import json
from pathlib import Path

import numpy as np

from lpwan import energy, network, radio

FILE = Path(__file__).resolve().parents[1] / "tests" / "reference.json"
KM, ENVIRONMENTS = (.05, .5, 1, 2, 4, 8, 16, 30), ("rural", "suburban", "urban")


def settle(times, senders, channels, power, sf: int, capture_db: float = network.CAPTURE_DB) -> list[list[str]]:
    """Le sort de chaque message à chaque passerelle, écrit naïvement : chacun est comparé à tous les autres."""
    limit, airtime, fate = radio.MODES[sf].sensitivity, radio.MODES[sf].airtime_s, []
    for i, sender in enumerate(senders):
        rivals = [senders[j] for j in range(len(senders)) if senders[j] != sender and channels[j] == channels[i] and abs(times[i] - times[j]) < airtime]
        fate.append(["far" if mine < limit else "ok" if all(power[r][g] < limit or mine >= power[r][g] + capture_db for r in rivals) else "hit"
                     for g, mine in enumerate(power[sender])])
    return fate


def experiment(sf: int, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    away = np.linalg.norm(network.place_nodes(40, rng)[:, None, :] - network.gateway_positions(3), axis=-1)
    power = np.round(radio.received_dbm(away) + rng.normal(0, radio.SHADOWING_DB, away.shape), 6).tolist()
    times = np.round(np.sort(rng.random(250)) * 60 * radio.MODES[sf].airtime_s, 6).tolist()
    senders, channels = rng.integers(40, size=250).tolist(), rng.integers(3, size=250).tolist()
    return {"sf": sf, "times": times, "senders": senders, "channels": channels, "power": power, "fate": settle(times, senders, channels, power, sf)}


def build() -> dict:
    modes = {}
    for sf, mode in radio.MODES.items():
        modes[sf] = {"airtime_s": mode.airtime_s, "per_hour": network.max_messages_per_hour(sf),
                     "battery": [energy.battery_years(sf, n) for n in (1, 24, 144, 1440)],
                     "heard": {env: [float(radio.heard_probability(km * 1000, mode.sensitivity, env)) for km in KM] for env in ENVIRONMENTS},
                     "range_km": {env: radio.range_m(mode.sensitivity, .9, env) / 1000 for env in ENVIRONMENTS}}
    return {"km": KM, "loss_db": {env: [float(radio.path_loss_db(km * 1000, env)) for km in KM] for env in ENVIRONMENTS},
            "modes": modes, "experiments": [experiment(sf, seed) for seed, sf in enumerate((7, 9, 12))]}


if __name__ == "__main__":
    FILE.write_text(json.dumps(build(), separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(FILE)
