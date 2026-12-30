"""Un graphique par fonction, dessiné sur l'axe reçu : les images, le site et la fenêtre partagent les mêmes calculs."""
import numpy as np

from lpwan import adr, energy, network, radio, technologies

SHOWN = (7, 9, 12)
GATEWAY_COLORS = {1: "#1565C0", 3: "#2E7D32", 5: "#E65100"}
DAILY_COUNTS = np.array([1, 2, 5, 10, 24, 48, 96, 144, 288])
color = lambda sf: radio.MODES[sf].color


def dress(ax, title, xlabel, ylabel, percent=False):
    ax.set_title(title, fontsize=10.5, fontweight="bold", pad=9)
    ax.set_xlabel(xlabel, fontsize=9)
    ax.set_ylabel(ylabel, fontsize=9)
    ax.grid(True, color="#E0E0E0", linewidth=.6, linestyle="--")
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=8)
    if percent:
        ax.set_ylim(0, 105)
        ax.axhline(90, color="gray", ls=":", lw=1.2)
    if ax.get_legend_handles_labels()[1]:
        ax.legend(fontsize=8, framealpha=.85)


def bars(ax, values, text="{:.0f}"):
    drawn = ax.bar(radio.SPREADING_FACTORS, values, color=[color(sf) for sf in radio.SPREADING_FACTORS], alpha=.85, width=.55)
    ax.bar_label(drawn, [text.format(v) for v in values], fontsize=8, fontweight="bold")
    ax.set_xticks(radio.SPREADING_FACTORS)


# ---- Portée ----
def distance(ax, sfs=SHOWN, env="suburban", far_km=18):
    km = np.linspace(.1, far_km, 300)
    for sf in sfs:
        reach = radio.range_m(radio.MODES[sf].sensitivity, .9, env) / 1000
        ax.plot(km, 100 * radio.heard_probability(km * 1000, radio.MODES[sf].sensitivity, env), color=color(sf), lw=2.2, label=f"SF{sf} : 90 % jusqu'à {reach:.1f} km".replace(".", ","))
    dress(ax, "Messages entendus selon la distance", "Distance à la passerelle (km)", "Messages entendus (%)", percent=True)


def gateways_distance(ax, sfs=(7, 12), env="suburban"):
    km = np.linspace(.05, 5.5, 60)
    for count in (1, 3, 5):
        for sf, style in zip(sfs, ("-", "--")):
            ax.plot(km, [100 * network.coverage_ring(d * 1000, count, sf, env) for d in km], color=GATEWAY_COLORS[count], ls=style, lw=2, label=f"SF{sf}, {count} passerelle{'s' if count > 1 else ''}")
    dress(ax, "Couverture selon la distance au centre", "Distance au centre (km)", "Messages entendus (%)", percent=True)


def gateways_plan(ax, seed=0):
    turn, km = np.linspace(0, 2 * np.pi, 200), radio.AREA_RADIUS_M / 1000
    ax.plot(km * np.cos(turn), km * np.sin(turn), color="#999", lw=1)
    nodes = network.place_nodes(200, np.random.default_rng(seed)) / 1000
    ax.scatter(*nodes.T, color="#90A4AE", s=12, alpha=.6, label="Appareils")
    for count, marker, size in ((5, "D", 90), (3, "s", 90), (1, "^", 110)):
        ax.scatter(*(network.gateway_positions(count) / 1000).T, color=GATEWAY_COLORS[count], marker=marker, s=size, edgecolors="white", label=f"{count} passerelle{'s' if count > 1 else ''}")
    ax.set_aspect("equal")
    dress(ax, "Emplacement des passerelles", "x (km)", "y (km)")
    ax.legend(fontsize=7.5, loc="upper center", bbox_to_anchor=(.5, -.14), ncol=4)


def coverage(ax, gateways=1, sf=7, env="suburban", size=61):
    axis, covered = network.coverage_map(gateways, sf, env, size)
    image = ax.imshow(100 * covered, extent=(axis[0], axis[-1], axis[0], axis[-1]), origin="lower", cmap="viridis", vmin=0, vmax=100)
    ax.scatter(*(network.gateway_positions(gateways) / 1000).T, color="white", marker="^", s=120, edgecolors="black")
    ax.figure.colorbar(image, ax=ax, shrink=.8, label="Messages entendus (%)")
    dress(ax, f"SF{sf}, {gateways} passerelle{'s' if gateways > 1 else ''} : {100 * np.nanmean(covered):.0f} % en moyenne", "x (km)", "y (km)")
    ax.grid(False)
    return covered


# ---- Partage du canal ----
def density(ax, per_hour=6.0, sfs=SHOWN, channels=1, most=1000, now=None):
    nodes = np.linspace(1, most, 200)
    for sf in sfs:
        ax.plot(nodes, [100 * network.no_collision(n, per_hour, sf, channels) for n in nodes], color=color(sf), lw=2.2, label=f"SF{sf}")
    if now:
        ax.axvline(now, color="#444", lw=1.2, ls="--")
    dress(ax, f"Messages qui échappent aux collisions\n{per_hour:.3g} messages/heure par appareil, {channels} {'canal' if channels == 1 else 'canaux'}", "Nombre d'appareils", "Sans collision (%)", percent=True)


def duty_limit(ax, duty_cycle=network.DUTY_CYCLE):
    bars(ax, [network.max_messages_per_hour(sf, duty_cycle) for sf in radio.SPREADING_FACTORS])
    ax.set_yscale("log")
    dress(ax, f"Messages permis par heure\navec {100 * duty_cycle:.3g} % du temps d'antenne", "Facteur d'étalement (SF)", "Messages par heure")


def duty_effect(ax, duty_cycle=network.DUTY_CYCLE):
    wanted = np.arange(1, 121)
    for sf in (7, 10, 11, 12):
        ax.plot(wanted, [100 * network.allowed_rate(sf, w, duty_cycle) / w for w in wanted], color=color(sf), lw=2.2, label=f"SF{sf}")
    dress(ax, "Part des messages voulus qu'on a le droit d'émettre", "Messages voulus par heure et par appareil", "Émis (%)", percent=True)


def duty_delivery(ax, wanted=60, duty_cycle=network.DUTY_CYCLE, channels=1):
    nodes = np.linspace(1, 100, 150)
    for sf in (7, 12):
        sent = network.allowed_rate(sf, wanted, duty_cycle)
        ax.plot(nodes, [100 * network.no_collision(n, wanted, sf, channels) for n in nodes], color=color(sf), ls="--", lw=1.6, label=f"SF{sf} sans limite")
        ax.plot(nodes, [100 * sent / wanted * network.no_collision(n, sent, sf, channels) for n in nodes], color=color(sf), lw=2.2, label=f"SF{sf} avec 1 %")
    dress(ax, f"Messages voulus qui arrivent\n{wanted} voulus par heure et par appareil", "Nombre d'appareils", "Arrivés (%)", percent=True)


def throughput(ax):
    load = np.linspace(0, 3, 300)
    ax.plot(load, 100 * load * np.exp(-2 * load), color="#1565C0", lw=2.4, label="Débit utile")
    ax.axvline(.5, color="#B71C1C", ls="--", label="Débit maximal : 63 % de messages perdus")
    ax.axvline(-np.log(.9) / 2, color="#2E7D32", ls="--", label="10 % de messages perdus")
    dress(ax, "Débit utile d'un canal (ALOHA pur)", "Charge G du canal", "Temps d'antenne utile (%)")


def capacity(ax, per_hour=6.0, channels=1):
    place, width = np.arange(6), .38
    good = ax.bar(place - width / 2, [network.max_nodes(per_hour, sf, .9, channels) for sf in radio.SPREADING_FACTORS], width, color="#2E7D32", label="90 % des messages arrivent")
    busy = ax.bar(place + width / 2, [network.busiest_nodes(per_hour, sf, channels) for sf in radio.SPREADING_FACTORS], width, color="#E0A0A0", label="Débit maximal : 37 % arrivent")
    for group in (good, busy):
        ax.bar_label(group, fontsize=7.5)
    ax.set_yscale("log")
    ax.set_xticks(place, [f"SF{sf}" for sf in radio.SPREADING_FACTORS])
    dress(ax, f"Combien d'appareils par passerelle ?\n{per_hour:.3g} messages/heure, {channels} {'canal' if channels == 1 else 'canaux'}", "", "Appareils")


def day(ax, nodes=300, per_hour=6.0, channels=1):
    activity = network.daily_activity()
    for sf in SHOWN:
        ax.plot(range(24), [100 * network.no_collision(nodes * a, per_hour, sf, channels) for a in activity], color=color(sf), lw=2.2, marker="o", ms=3.5, label=f"SF{sf}")
    ax.fill_between(range(24), 100 * activity, color="#90A4AE", alpha=.2, label="Activité supposée")
    ax.set_xticks(range(0, 24, 4), [f"{h} h" for h in range(0, 24, 4)])
    dress(ax, f"Une journée, {nodes} appareils au plus fort", "Heure", "Sans collision (%)", percent=True)


# ---- Simulation ----
def _runs(counts, runs, seed, measure, **options):
    return np.array([network.repeat(runs, seed, measure, nodes=int(n), **options) for n in counts]).T * 100


def simulated_against_formula(ax, runs=8, seed=1):
    counts = np.array([10, 50, 100, 200, 300, 400, 500])
    for sf in SHOWN:
        heard = float(np.nanmean(network.coverage_map(1, sf)[1]))      # un appareil hors de portée ne gêne personne
        ax.plot(counts, [100 * network.no_collision(n * heard, 6, sf) for n in counts], color=color(sf), ls="--", lw=1.8, label=f"SF{sf} formule")
        mean, error = _runs(counts, runs, seed, "survival", sf=sf, messages_per_hour=6)
        ax.errorbar(counts, mean, error, color=color(sf), fmt="o", ms=5, capsize=3, label=f"SF{sf} simulation")
    dress(ax, "La simulation retrouve la formule e^(−2G)\nmêmes hypothèses des deux côtés : ce n'est pas une mesure de terrain", "Nombre d'appareils", "Sans collision (%)", percent=True)


def simulated_gateways(ax, sf=7, per_hour=60, runs=5, seed=2):
    counts = np.array([20, 100, 200, 300, 400, 500])
    for gateways in (1, 3, 5):
        mean, error = _runs(counts, runs, seed, "delivery", sf=sf, messages_per_hour=per_hour, gateways=gateways, capture=True)
        ax.errorbar(counts, mean, error, color=GATEWAY_COLORS[gateways], marker="o", ms=4, lw=2, capsize=3, label=f"{gateways} passerelle{'s' if gateways > 1 else ''}")
    dress(ax, f"Messages reçus, portée et collisions comprises\nSF{sf}, {per_hour} messages/heure par appareil", "Nombre d'appareils", "Reçus (%)", percent=True)


def capture_runs(runs=8, seed=3):
    counts = np.array([10, 50, 100, 200, 300, 400])
    return counts, {(sf, kept): _runs(counts, runs, seed, "survival", sf=sf, messages_per_hour=10, capture=kept) for sf in SHOWN for kept in (False, True)}


def capture_delivery(ax, data):
    counts, series = data
    for sf in SHOWN:
        for kept in (False, True):
            mean, error = series[sf, kept]
            ax.errorbar(counts, mean, error, color=color(sf), ls="-" if kept else "--", lw=2, capsize=3, alpha=1 if kept else .55, label=f"SF{sf} avec capture" if kept else None)
    dress(ax, "Avec et sans effet de capture\ntirets : sans", "Nombre d'appareils", "Sans perte par collision (%)", percent=True)


def capture_gain(ax, data):
    counts, series = data
    for sf in SHOWN:
        ax.plot(counts, series[sf, True][0] - series[sf, False][0], color=color(sf), lw=2.2, marker="o", ms=4, label=f"SF{sf}")
    ax.axhline(0, color="black", lw=.8)
    dress(ax, "Messages sauvés par la capture", "Nombre d'appareils", "Gain (points)")


def capture_drawing(ax):
    for y, start, level, shade, verdict in ((2, 0, -100, "#1565C0", "reçu"), (1, 1.2, -110, "#B71C1C", "perdu")):
        ax.barh(y, 4, left=start, height=.5, color=shade)
        ax.text(start + 2, y, f"{level} dBm : {verdict}", color="white", ha="center", va="center", fontweight="bold", fontsize=9)
    ax.axvspan(1.2, 4, color="#FFB300", alpha=.18, lw=0)
    ax.text(2.6, 2.6, f"Ils se chevauchent, mais 10 dB d'écart\ndépassent le seuil de {network.CAPTURE_DB:.0f} dB", ha="center", fontsize=9)
    ax.set(xlim=(-.3, 5.6), ylim=(.4, 3.2), yticks=[], xticks=[])
    dress(ax, "Le plus fort couvre le plus faible", "Temps", "")


def confidence(ax, sf=9, seed=4):
    counts = np.array([20, 100, 200, 300, 400, 500])
    for runs, shade, width in ((5, "#FFB300", .28), (30, "#0D47A1", .6)):
        mean, error = _runs(counts, runs, seed, "delivery", sf=sf, messages_per_hour=6)
        ax.fill_between(counts, mean - error, mean + error, color=shade, alpha=width, lw=0, label=f"{runs} réseaux tirés au hasard")
    ax.plot(counts, mean, color="#0D47A1", lw=1.5)
    dress(ax, f"Incertitude à 95 % sur les messages reçus (SF{sf})", "Nombre d'appareils", "Reçus (%)", percent=True)


# ---- Énergie ----
def message_energy(ax):
    send, listen = np.array([energy.message_energy_mj(sf) for sf in radio.SPREADING_FACTORS]).T
    ax.bar(radio.SPREADING_FACTORS, send, color=[color(sf) for sf in radio.SPREADING_FACTORS], width=.55, label="Émission")
    top = ax.bar(radio.SPREADING_FACTORS, listen, bottom=send, color="#B0BEC5", width=.55, label="Écoute")
    ax.bar_label(top, [f"{v:.0f}" for v in send + listen], fontsize=8, fontweight="bold")
    ax.set_xticks(radio.SPREADING_FACTORS)
    dress(ax, "Énergie d'un message", "Facteur d'étalement (SF)", "Énergie (mJ)")


def battery(ax, now=None):
    for sf in SHOWN:
        ax.plot(DAILY_COUNTS, [energy.battery_years(sf, n) for n in DAILY_COUNTS], color=color(sf), lw=2.2, marker="o", ms=4, label=f"SF{sf}")
    ax.axhline(energy.SHELF_LIFE_YEARS, color="gray", ls=":", label="Vieillissement de la pile")
    if now:
        ax.axvline(now, color="#444", ls="--", lw=1.2)
    ax.set_xscale("log")
    ax.set_ylim(0, 11)
    dress(ax, "Durée de vie, radio seule\ndeux piles AA de 2 500 mAh", "Messages par jour", "Années")


# ---- Comparaison, ADR, pluie ----
def technology_distance(ax, indoor_db=0.0):
    km = np.linspace(.1, 40, 300)
    for name, (loss, shade) in technologies.MAX_LOSS_DB.items():
        ax.plot(km, 100 * technologies.reach(km * 1000, name, indoor_db=indoor_db), color=shade, lw=2.2, label=f"{name} ({loss} dB)")
    ax.axvspan(20, 40, color="#EEE", lw=0)
    ax.text(30, 60, "au-delà de 20 km,\nle modèle n'est plus établi", ha="center", fontsize=8, color="#555")
    dress(ax, "Portée des technologies, à l'extérieur", "Distance (km)", "Messages entendus (%)", percent=True)


def technology_reach(ax):
    names, place = list(technologies.MAX_LOSS_DB), np.arange(4)
    for shift, indoor, shade, label in ((-.2, 0, "#90CAF9", "Dehors"), (.2, 20, "#1565C0", "Dans un bâtiment (20 dB de murs)")):
        drawn = ax.bar(place + shift, [technologies.reach_km(name, indoor_db=indoor) for name in names], .38, color=shade, label=label)
        ax.bar_label(drawn, [f"{bar.get_height():.1f}".replace(".", ",") for bar in drawn], fontsize=8)
    ax.set_xticks(place, names)
    dress(ax, "Distance où 9 messages sur 10 passent", "", "Kilomètres")


def adr_choice(ax, env="suburban", margin_db=0.0):
    km = np.linspace(.1, 12, 200)
    ax.step(km, [adr.best_sf(d * 1000, env, margin_db) for d in km], color="#333", lw=1.8, where="mid")
    ax.set_yticks(radio.SPREADING_FACTORS, [f"SF{sf}" for sf in radio.SPREADING_FACTORS])
    dress(ax, f"Réglage choisi, marge de {margin_db:.0f} dB", "Distance (km)", "")


def adr_delivery(ax, env="suburban", margin_db=0.0, fixed=9):
    km = np.linspace(.1, 12, 200)
    chosen = [adr.best_sf(d * 1000, env, margin_db) for d in km]
    ax.plot(km, [100 * float(radio.heard_probability(d * 1000, radio.MODES[sf].sensitivity, env)) for d, sf in zip(km, chosen)], color="#2E7D32", lw=2.4, label="Réglage adapté")
    ax.plot(km, 100 * radio.heard_probability(km * 1000, radio.MODES[fixed].sensitivity, env), color=color(fixed), lw=2, ls="--", label=f"SF{fixed} pour tous")
    dress(ax, "Adapter le réglage prolonge la portée\npuis même SF12 ne suffit plus", "Distance (km)", "Messages entendus (%)", percent=True)


def rain(ax):
    km = np.linspace(0, 20, 50)
    for rate, shade in ((5, "#90CAF9"), (20, "#1E88E5"), (50, "#0D47A1")):
        ax.plot(km, radio.rain_db_per_km(rate) * km, color=shade, lw=2.2, label=f"{rate} mm/h")
    ax.set_ylim(0, 1)
    dress(ax, "La pluie ne compte presque pas à 868 MHz\nà comparer aux 6 dB des obstacles", "Distance (km)", "Affaiblissement ajouté (dB)")
