"""Les 25 graphiques du projet, en 12 images : python -m lpwan.figures"""
import sys
from pathlib import Path

import matplotlib

if __name__ == "__main__":
    matplotlib.use("Agg")
import matplotlib.pyplot as plt

from lpwan import panels as p

TEAM = "Groupe G9 : Rajae ELKAMILI · Safaa OUARD · Ibtissam IRAOUI · Houda RIAD, ENSA El Jadida"


def _capture():
    data = p.capture_runs()
    return [lambda ax: p.capture_delivery(ax, data), lambda ax: p.capture_gain(ax, data), p.capture_drawing]


PARTS = {
    "partie1_base_lorawan": ("Distance et nombre d'appareils", lambda: [p.distance, p.density]),
    "partie2_duty_cycle": ("Scénario A : 1 % du temps d'antenne", lambda: [p.duty_limit, p.duty_effect, p.duty_delivery]),
    "partie3_multi_gateway": ("Scénario B : plusieurs passerelles", lambda: [p.simulated_gateways, p.gateways_distance, p.gateways_plan]),
    "partie4_capture_effect": ("Scénario C : effet de capture", _capture),
    "partie5_energie_batterie": ("Énergie et durée de vie", lambda: [p.message_energy, p.battery]),
    "partie6_formule_et_simulation": ("Formule et simulation", lambda: [p.simulated_against_formula]),
    "partie7_intervalles_confiance": ("Intervalles de confiance à 95 %", lambda: [p.confidence]),
    "partie8_debit_aloha": ("Débit utile et nombre d'appareils", lambda: [p.throughput, p.capacity]),
    "partie9_heatmap_couverture": ("Carte de couverture", lambda: [lambda ax: p.coverage(ax, 1), lambda ax: p.coverage(ax, 5)]),
    "partie10_comparaison_technologies": ("LoRa, NB-IoT, Sigfox et GPRS", lambda: [p.technology_distance, p.technology_reach]),
    "partie11_adr_adaptatif": ("Réglage adapté à la distance (ADR)", lambda: [p.adr_choice, p.adr_delivery]),
    "partie12_analyse_temporelle": ("Une journée, et la pluie", lambda: [p.day, p.rain]),
}


def build(name: str):
    title, panels = PARTS[name]
    drawn = panels()
    figure, axes = plt.subplots(1, len(drawn), figsize=(5.6 * len(drawn) + 1.4, 5.4), squeeze=False, layout="constrained")
    for draw, ax in zip(drawn, axes[0]):
        draw(ax)
    figure.suptitle(f"{title}\n{TEAM}", fontsize=9, fontweight="bold")
    return figure


def main(folder: str = "graphs") -> None:
    Path(folder).mkdir(exist_ok=True)
    for name in PARTS:
        figure = build(name)
        figure.savefig(Path(folder) / f"{name}.png", dpi=130, facecolor="white")
        plt.close(figure)
        print(f"{folder}/{name}.png")


if __name__ == "__main__":
    main(*sys.argv[1:2])
