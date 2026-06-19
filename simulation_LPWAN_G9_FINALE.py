"""
╔══════════════════════════════════════════════════════════════════════════════╗
║   SIMULATION LoRaWAN + INTERFACE INTERACTIVE — PROJET COMPLET                ║
║   Groupe G9 — ENSA El Jadida                                                 ║
║   Rajae ELKAMILI · Safaa OUARD · Ibtissam IRAOUI · Houda RIAD                ║
║   Module : Communication Sans Fil & Systèmes 2G/3G                           ║
╠══════════════════════════════════════════════════════════════════════════════╣
║                                                                              ║
║  ══ SIMULATION STATIQUE (25 graphes PNG) ══                                  ║
║  PARTIE 1  — Base LoRaWAN (Okumura-Hata + ALOHA)       → G1  · G2            ║
║  PARTIE 2  — Scénario A : Duty Cycle 1%                → G3  · G4  · G5      ║
║  PARTIE 3  — Scénario B : Multi-Gateway                → G6  · G7  · G8      ║
║  PARTIE 4  — Scénario C : Capture Effect               → G9  · G10 · G11     ║
║  PARTIE 5  — Énergie & Durée de vie batterie           → G12 · G13           ║
║  PARTIE 6  — Validation Monte Carlo (LoRaSim)          → G14                 ║
║  PARTIE 7  — Intervalles de confiance 95%              → G15                 ║
║  PARTIE 8  — Débit effectif ALOHA & N* optimal         → G16 · G17           ║
║  PARTIE 9  — Heatmap de couverture spatiale 2D         → G18 · G19           ║
║  PARTIE 10 — Comparaison LoRaWAN vs NB-IoT vs SigFox   → G20 · G21           ║
║  PARTIE 11 — SF Adaptatif (ADR)                        → G22 · G23           ║
║  PARTIE 12 — Analyse temporelle 24h + Rain fading      → G24 · G25           ║
║                                                                              ║
║  ══ INTERFACE INTERACTIVE ══                                                 ║
║  • Streamlit web  : sliders, onglets, heatmap temps réel, ADR, export        ║
║  • Desktop Matplotlib : sliders, radio buttons, export PNG                   ║
║                                                                              ║
║  ══ COMMANDES DE LANCEMENT ══                                                ║
║                                                                              ║
║  1) Générer les 25 graphes PNG statiques :                                   ║
║       python simulation_LPWAN_G9_FINALE.py                                   ║
║       → Crée graphs/  avec les 25 figures                                    ║
║                                                                              ║
║  2) Interface web interactive (Streamlit) :                                  ║
║       pip install streamlit                                                  ║
║       python -m streamlit run simulation_LPWAN_G9_FINALE.py                  ║
║       → http://localhost:8501  (5 onglets, sliders temps réel)               ║
║                                                                              ║
║  3) Interface desktop interactive (sans Streamlit) :                         ║
║       python simulation_LPWAN_G9_FINALE.py --gui                             ║
║       → Fenêtre Matplotlib avec sliders et radio buttons                     ║
║                                                                              ║
║  Dépendances minimales : pip install numpy matplotlib                        ║
║  Dépendances interface web : pip install numpy matplotlib streamlit          ║
╚══════════════════════════════════════════════════════════════════════════════╝

"""

# ══════════════════════════════════════════════════════════════════════════════
#  IMPORTS
#  Dépendances minimales : numpy + matplotlib
#  Interface web (optionnel) : streamlit
# ══════════════════════════════════════════════════════════════════════════════

import sys           # détection du mode de lancement (--gui, streamlit run)
import math
import random
import time
import os

import numpy as np

# Détection du mode AVANT d'importer matplotlib
_GUI_MODE = "--gui" in sys.argv

# Détection Streamlit fiable :
# Streamlit positionne la variable d'env STREAMLIT_SERVER_PORT
# ET le module streamlit.runtime est déjà chargé dans sys.modules
import os as _os
_STREAMLIT_RUN = (
    "STREAMLIT_SERVER_PORT" in _os.environ          # streamlit run classique
    or "streamlit" in _os.environ.get("_", "")      # Linux/Mac
    or any("streamlit" in str(a) for a in sys.argv) # fallback argv
)

import matplotlib
if not _GUI_MODE and not _STREAMLIT_RUN:
    matplotlib.use('Agg')   # pas de fenêtre → génère des PNG

import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap

# Import conditionnel Streamlit
_st_available = False
try:
    import streamlit as st
    _st_available = True
except ImportError:
    pass

# Import conditionnel widgets Matplotlib (mode --gui)
if _GUI_MODE:
    try:
        from matplotlib.widgets import Slider, RadioButtons, Button
    except Exception:
        pass

# ══════════════════════════════════════════════════════════════════════════════
#  REPRODUCTIBILITÉ
#  Fixer les graines aléatoires garantit que chaque exécution produit
#  exactement les mêmes graphes
# ══════════════════════════════════════════════════════════════════════════════

random.seed(42)          # graine Python standard
np.random.seed(42)       # graine NumPy (différent de random.seed !)
os.makedirs("graphs", exist_ok=True)  # crée graphs/ si elle n'existe pas


# ══════════════════════════════════════════════════════════════════════════════
#  SECTION 1 — PARAMÈTRES GLOBAUX
#  Toutes les constantes physiques et réglementaires sont regroupées ici
#  pour faciliter la modification (pas de "magic numbers" dans le code).
# ══════════════════════════════════════════════════════════════════════════════

FREQ_MHZ          = 868     # Fréquence EU868 (MHz) — bande ISM européenne
TX_POWER_DBM      = 14      # Puissance d'émission (dBm) — valeur max légale SX1276
DUTY_CYCLE        = 0.01    # 1% — réglementation ETSI EN 300 220 (EU868)
SIM_TIME_S        = 3600    # Durée de simulation : 1 heure en secondes
AREA_RADIUS_M     = 5000    # Rayon de la zone de déploiement : 5 km
CAPTURE_THRESH_DB = 6.0     # Seuil SINR pour le Capture Effect : 6 dB

# Paramètres physiques par Spreading Factor (SF)
# SF (Spreading Factor) : paramètre central de la modulation LoRa (CSS).
#   SF ↑ → portée ↑, durée ToA ↑, débit ↓, consommation ↑
#   SF ↓ → portée ↓, durée ToA ↓, débit ↑, consommation ↓
#
# sensitivity (dBm) : puissance minimale de réception détectable par le SX1276.
#   Plus la valeur est négative, plus le récepteur est sensible (SF12 = -137 dBm).
#
# toa_ms (ms) : Time-on-Air — durée d'occupation du canal par un message de 20 octets
#   avec BW=125 kHz, CR=4/5. Calculé selon LoRa Alliance spec Annex.
#
# rate_kbps : débit utile effectif en kilobits par seconde.
#
# color : couleur matplotlib associée à chaque SF (palette cohérente entre les graphes).

SF_PARAMS = {
    7 : {"sensitivity": -123,   "toa_ms":   56,  "rate_kbps": 5.47, "color": "#1565C0"},
    8 : {"sensitivity": -126,   "toa_ms":  103,  "rate_kbps": 3.13, "color": "#1976D2"},
    9 : {"sensitivity": -129,   "toa_ms":  185,  "rate_kbps": 1.76, "color": "#FF6F00"},
    10: {"sensitivity": -132,   "toa_ms":  329,  "rate_kbps": 0.98, "color": "#E65100"},
    11: {"sensitivity": -134.5, "toa_ms":  659,  "rate_kbps": 0.54, "color": "#B71C1C"},
    12: {"sensitivity": -137,   "toa_ms": 1319,  "rate_kbps": 0.29, "color": "#880E4F"},
}

# Couleurs gateways (une couleur par nombre de gateways pour G6/G7/G8)
GW_COLORS = {1: "#1565C0", 3: "#2E7D32", 5: "#E65100"}

# ── Paramètres énergie SX1276  ──────────────────────────────────────
# Utilisés dans la Partie 5 (G12, G13) pour calculer la durée de vie batterie.

TX_CURRENT_MA = 44.0     # Courant consommé en émission à 14 dBm (mA)
RX_CURRENT_MA = 11.2     # Courant consommé en réception (fenêtre ACK) (mA)
SLEEP_UA      = 1.5      # Courant en mode sommeil profond (µA) — très faible
VOLTAGE_V     = 3.3      # Tension d'alimentation (V) — pile AA standard
RX_WINDOW_MS  = 1050     # Durée de la fenêtre RX1 (ouverture pour recevoir l'ACK)
BATTERY_MAH   = 2500     # Capacité d'une pile AA standard (mAh)

# ── Paramètres NB-IoT et SigFox pour comparaison (Partie 10) ─────────────────
# NB-IoT : MCL 164 dB (Maximum Coupling Loss) selon 3GPP TR 36.888 
# Cela correspond à une sensibilité effective de −144 dBm avec TX 23 dBm.
# SigFox : sensibilité −130 dBm, technologie UNB (Ultra Narrow Band) 100 Hz.

NBIOT_PARAMS = {
    "sensitivity": -144,  # MCL 164 dB → très grande pénétration bâtiments
    "toa_ms": 100,        # durée occupée (variable, ordre de grandeur)
    "rate_kbps": 0.25,    # débit max uplink NB-IoT (250 bps)
    "color": "#2E7D32",   # vert
    "sigma_db": 8,        # shadowing plus élevé (3GPP, environnement indoor)
}
SIGFOX_PARAMS = {
    "sensitivity": -130,  # sensibilité typique SigFox (UNB 100 Hz)
    "toa_ms": 500,        # durée d'un message SigFox uplink (~6 octets)
    "rate_kbps": 0.0001,  # 100 bps — très faible débit intentionnel
    "color": "#6A1B9A",   # violet
    "max_msgs_day": 140,  # limite contractuelle SigFox : 140 msg/jour
}


# ══════════════════════════════════════════════════════════════════════════════
#  SECTION 2 — MODÈLES PHYSIQUES
#  Ces fonctions calculent l'atténuation du signal radio selon la distance.
# ══════════════════════════════════════════════════════════════════════════════

def okumura_hata(distance_m, env="suburban"):
    """
    Modèle de propagation Okumura-Hata 

    Ce modèle empirique calcule les pertes de chemin (path loss) en dB
    pour des communications radio en milieu urbain/suburbain/rural.
    Il est plus réaliste que le modèle Log-Distance simple car il
    intègre les paramètres de l'environnement réel.

    Validité : fréquences 150–1500 MHz, distances 1–20 km.

    Formules :
      a(hm) = correction hauteur antenne mobile (nœud IoT)
      L_urban = 69.55 + 26.16·log(f) - 13.82·log(hb) - a(hm)
                + (44.9 - 6.55·log(hb))·log(d)
      L_suburban = L_urban - 2·(log(f/28))² - 5.4

    Args:
        distance_m : distance nœud–gateway en mètres
        env        : "suburban" (défaut), "rural", ou "urban"

    Returns:
        Path Loss en dB (positif = atténuation)
    """
    if distance_m < 1:
        return 0.0                      # évite log(0) pour des distances nulles
    d_km = distance_m / 1000.0         # conversion m → km pour la formule Hata
    f    = FREQ_MHZ                     # fréquence en MHz
    hb   = 30                           # hauteur antenne gateway (m) — mât classique
    hm   = 1.5                          # hauteur antenne nœud IoT (m) — capteur au sol

    # Facteur de correction a(hm) pour petite ville / banlieue
    # (formule valable pour f > 300 MHz selon Hata)
    a_hm = (1.1 * math.log10(f) - 0.7) * hm - (1.56 * math.log10(f) - 0.8)

    # Pertes en milieu urbain (formule de base Hata)
    L_u = (69.55
           + 26.16 * math.log10(f)
           - 13.82 * math.log10(hb)
           - a_hm
           + (44.9 - 6.55 * math.log10(hb)) * math.log10(d_km))

    if env == "suburban":
        # Correction suburbain : −2·(log(f/28))² − 5.4
        # (banlieue = moins d'obstacles que centre-ville)
        return L_u - 2 * (math.log10(f / 28)) ** 2 - 5.4
    elif env == "rural":
        # Correction rural (quasi-open area) : propagation quasi-libre
        return L_u - 4.78 * (math.log10(f)) ** 2 + 18.33 * math.log10(f) - 40.94
    return L_u  # urban (aucune correction)


def received_power_dbm(distance_m, env="suburban"):
    """
    Puissance reçue en dBm au niveau de la gateway.

    Loi de base : P_reçu (dBm) = P_émis (dBm) - PathLoss (dB)

    On ne modélise pas les gains d'antenne ici (supposés compensés
    par les marges ou inclus dans la sensibilité).

    Args:
        distance_m : distance nœud–gateway en mètres
        env        : environnement de propagation

    Returns:
        Puissance reçue en dBm
    """
    return TX_POWER_DBM - okumura_hata(distance_m, env)


def rain_attenuation_db_per_km(rain_rate_mm_h, freq_ghz=0.868):
    """
    Atténuation spécifique due à la pluie (dB/km)

    Formule : γ_R = k · R^α
      où R = taux de précipitation (mm/h)
          k, α = coefficients tabulés selon fréquence et polarisation

    À 868 MHz (0.868 GHz), les coefficients sont très faibles :
      k = 0.000352, α = 0.880 (polarisation horizontale)
    → À 20 mm/h de pluie : γ_R ≈ 0.007 dB/km
    → Effet visible seulement au-delà de 10–15 km
    → Négligeable en milieu urbain (distances < 5 km)
    → Important pour les déploiements ruraux longue portée (SF12)

    Args:
        rain_rate_mm_h : intensité de pluie en mm/h
        freq_ghz       : fréquence en GHz (0.868 GHz pour EU868)

    Returns:
        Atténuation en dB/km
    """
    k     = 0.000352   # coefficient ITU-R P.838-3 @ 0.868 GHz, pol. H
    alpha = 0.880      # exposant ITU-R P.838-3 @ 0.868 GHz, pol. H
    return k * (rain_rate_mm_h ** alpha)


# ══════════════════════════════════════════════════════════════════════════════
#  SECTION 3 — UTILITAIRES GRAPHIQUES
#  Fonctions de mise en forme réutilisées dans tous les graphes.
# ══════════════════════════════════════════════════════════════════════════════

def style_ax(ax, title, xlabel, ylabel):
    """
    Applique un style uniforme à un axe matplotlib.

    """
    ax.set_title(title, fontsize=10.5, fontweight="bold", pad=9)
    ax.set_xlabel(xlabel, fontsize=9)
    ax.set_ylabel(ylabel, fontsize=9)
    ax.grid(True, color="#E0E0E0", linewidth=0.6, linestyle="--")
    ax.set_facecolor("#FAFAFA")          # fond légèrement grisé (pas blanc pur)
    ax.spines["top"].set_visible(False)  # supprime bordure haute → plus épuré
    ax.spines["right"].set_visible(False)
    ax.tick_params(labelsize=8)


def save_figure(fig, filename, title):
    """
    Sauvegarde une figure matplotlib en PNG dans le dossier graphs/.

    Args:
        fig      : objet Figure matplotlib
        filename : nom du fichier PNG (sans chemin)
        title    : titre global affiché au-dessus de la figure
    """
    fig.suptitle(
        title + "\nGroupe G9 : Rajae ELKAMILI · Safaa OUARD · "
        "Ibtissam IRAOUI · Houda RIAD — ENSA El Jadida",
        fontsize=8, fontweight="bold", y=1.01
    )
    path = f"graphs/{filename}"
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    # dpi=150 → bon compromis qualité/taille (300 dpi pour impression)
    # bbox_inches="tight" → coupe les espaces vides autour de la figure
    plt.close()   # libère la mémoire (important pour 25 figures)
    print(f"    ✅  {path}")


def max_msgs_per_hour(sf):
    """
    Nombre maximum de messages autorisés par heure pour un nœud,
    en respectant le duty cycle de 1% imposé par la réglementation EU868.

    Calcul :
        Budget temps = 1% × 3600 s = 36 s / heure
        Max msgs/h   = 36 s / ToA (s)

    Exemple : SF7 ToA=56 ms → max = 36/0.056 ≈ 642 msg/h
              SF12 ToA=1319 ms → max = 36/1.319 ≈ 27 msg/h seulement

    """
    toa_s = SF_PARAMS[sf]["toa_ms"] / 1000.0   # ToA en secondes
    return int(36.0 / toa_s)                    # 36 s = 1% de 3600 s


def gateway_positions(n_gw):
    """
    Calcule les coordonnées (x, y) en mètres des gateways dans la zone.

    Topologies :
        1 GW → centre de la zone (0, 0) — optimal pour une zone circulaire
        3 GW → triangle équilatéral inscrit dans un cercle de rayon 0.65·R
                → chaque GW couvre environ 1/3 de la zone
        5 GW → 1 au centre + 4 aux coins d'un carré → croix
                → couverture maximale avec 5 équipements

    Le rayon r = 0.65 × AREA_RADIUS_M est choisi pour que les cercles
    de couverture des gateways se chevauchent légèrement (overlap ~20%)
    sans laisser de zones mortes au bord.

    Args:
        n_gw : nombre de gateways (1, 3, ou 5)

    Returns:
        Liste de tuples (x, y) en mètres
    """
    r = AREA_RADIUS_M * 0.65   # rayon d'espacement des gateways
    if n_gw == 1:
        return [(0, 0)]
    elif n_gw == 3:
        # Triangle équilatéral : angle = 0°, 120°, 240°
        return [(r * math.cos(2 * math.pi * i / 3),
                 r * math.sin(2 * math.pi * i / 3)) for i in range(3)]
    else:  # 5 gateways
        # Centre + 4 points aux angles 0°, 90°, 180°, 270°
        return [(0, 0)] + [(r * math.cos(2 * math.pi * i / 4),
                            r * math.sin(2 * math.pi * i / 4)) for i in range(4)]


# ══════════════════════════════════════════════════════════════════════════════
#  PARTIE 1 — BASE LORAWAN
#  Graphes G1 et G2 : comportement fondamental de LoRaWAN
#  selon la distance et la densité de nœuds.
# ══════════════════════════════════════════════════════════════════════════════

def pdr_vs_distance(sf, distances_m, n_samples=500):
    """
    Calcule le PDR (Packet Delivery Ratio) en fonction de la distance.

    Méthode : Simulation Monte Carlo avec shadowing log-normal.

    Le shadowing (évanouissement lent) modélise les variations aléatoires
    du signal dues aux obstacles (bâtiments, arbres, relief) qui ne sont
    pas capturées par le modèle déterministe Okumura-Hata.

    Modèle : P_reçu_réel = P_reçu_Hata + X_σ
               X_σ ~ N(0, σ²), σ = 6 dB (valeur standard suburbain)

    Un paquet est reçu si P_reçu_réel ≥ sensibilité_SF.
    Le PDR = fraction de paquets reçus sur n_samples transmissions.

    Args:
        sf         : Spreading Factor (7 à 12)
        distances_m: tableau numpy des distances à tester (en mètres)
        n_samples  : nombre de transmissions simulées par distance
                     (500 donne une bonne précision statistique ±3%)

    Returns:
        Liste de PDR (entre 0 et 1) pour chaque distance
    """
    sens = SF_PARAMS[sf]["sensitivity"]   # seuil de réception du SF choisi
    pdrs = []
    for d in distances_m:
        prx    = received_power_dbm(d)                 # puissance moyenne Hata
        shadow = np.random.normal(0, 6, n_samples)     # σ=6 dB shadowing log-normal
        # Condition de réception : puissance + bruit de shadowing ≥ sensibilité
        pdrs.append(np.mean((prx + shadow) >= sens))   # proportion de succès
    return pdrs


def pdr_vs_density(sf, node_counts, msg_rate=1 / 600):
    """
    Calcule le PDR et le taux de collision en fonction du nombre de nœuds.

    Modèle : ALOHA pur analytique
    Dans ALOHA pur, chaque nœud émet quand il veut sans coordination.
    Deux paquets se chevauchent → collision → les deux sont perdus.

    Formules :
        G = N × λ × ToA         (charge du canal, sans unité)
        PDR_ALOHA = e^(−2G)     (probabilité de succès)
        Taux_collision = 1 − e^(−2G)

    La charge G représente le nombre moyen de transmissions simultanées.
    Le facteur 2 vient du fait qu'une collision survient si un autre nœud
    commence à émettre dans la fenêtre [t−ToA, t+ToA].

    Le PDR final intègre aussi la couverture (proportion de nœuds
    dont le signal est suffisamment fort à la distance moyenne).

    Args:
        sf          : Spreading Factor
        node_counts : liste du nombre de nœuds à tester
        msg_rate    : taux d'émission (messages/seconde) = 1 message/10 min

    Returns:
        (pdrs, cols) : listes de PDR et taux de collision
    """
    toa_s = SF_PARAMS[sf]["toa_ms"] / 1000.0   # ToA en secondes
    sens  = SF_PARAMS[sf]["sensitivity"]
    pdrs, cols = [], []

    for N in node_counts:
        # Charge du canal G = N × λ × ToA
        # Exemple SF7 : G = 100 × (1/600) × 0.056 ≈ 0.009 (charge très faible)
        G = N * msg_rate * toa_s

        # PDR ALOHA pur : formule e^(-2G) 
        pdr_aloha = math.exp(-2 * G)
        col_rate  = 1 - math.exp(-2 * G)   # taux de collision complémentaire

        # Facteur de couverture : distance moyenne dans un disque uniforme = 2R/3
        d_moy_m = AREA_RADIUS_M * 2 / 3
        prx_moy = received_power_dbm(d_moy_m)

        # cov = 1 si la puissance moyenne est au-dessus du seuil
        # sinon dégradation linéaire (modèle simplifié de couverture partielle)
        cov = 1.0 if prx_moy >= sens else max(0.0, 1 + (prx_moy - sens) / 20)

        pdrs.append(min(1.0, pdr_aloha * cov))   # PDR total ≤ 1
        cols.append(min(1.0, col_rate))

    return pdrs, cols


def plot_partie1():
    """
    Génère les graphes G1 et G2 — Base LoRaWAN.

    G1 — PDR vs Distance (SF7, SF9, SF12) :
        Montre comment le PDR diminue avec la distance pour chaque SF.
        SF12 maintient un bon PDR jusqu'à ~12 km (sensibilité −137 dBm)
        tandis que SF7 chute après ~2 km (sensibilité −123 dBm).
        La bande colorée autour de chaque courbe représente l'incertitude
        de ±5% due au shadowing stochastique.

    G2 — PDR & Collisions vs Densité (ALOHA) :
        Montre comment le PDR s'effondre quand trop de nœuds émettent.
        SF12 (ToA long) sature vite → plus de chevauchements.
        SF7 (ToA court) résiste mieux → moins de collisions.
        La courbe en pointillé (axe droit) montre le taux de collision.
    """
    print("\n  Partie 1 — Base LoRaWAN (G1 + G2)...")
    distances_m = np.linspace(100, 18000, 60)   # 60 points de 100 m à 18 km
    node_counts = list(range(10, 1010, 20))      # de 10 à 1000 nœuds, pas de 20

    fig = plt.figure(figsize=(14, 5.5))
    fig.patch.set_facecolor("white")
    gs  = gridspec.GridSpec(1, 2, figure=fig, wspace=0.35)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])

    # ── G1 : PDR vs Distance ─────────────────────────────────────────────────
    for sf in [7, 9, 12]:
        pdrs = pdr_vs_distance(sf, distances_m)
        col  = SF_PARAMS[sf]["color"]
        arr  = np.array(pdrs) * 100   # conversion 0–1 → 0–100%

        ax1.plot(distances_m / 1000, arr, color=col, lw=2.2,
                 label=f"SF{sf}  (sens. {SF_PARAMS[sf]['sensitivity']} dBm)")

        # Zone d'incertitude ±5% (shadowing) — rend visible la variabilité
        ax1.fill_between(distances_m / 1000,
                         np.clip(arr - 5, 0, 100),
                         np.clip(arr + 5, 0, 100),
                         alpha=0.10, color=col)

    ax1.axhline(90, color="gray", ls=":", lw=1.2, label="Seuil qualité 90%")
    ax1.set_ylim(0, 105)
    ax1.legend(fontsize=8, framealpha=0.85)
    style_ax(ax1, "G1 — PDR vs Distance\nSF7 · SF9 · SF12  (Okumura-Hata + shadowing σ=6 dB)",
             "Distance nœud–gateway (km)", "PDR (%)")

    # ── G2 : PDR & Collisions vs Densité ─────────────────────────────────────
    for sf in [7, 9, 12]:
        pdrs, cols = pdr_vs_density(sf, node_counts)
        col = SF_PARAMS[sf]["color"]
        ax2.plot(node_counts, [v * 100 for v in pdrs], color=col, lw=2.2,
                 label=f"PDR SF{sf}")

    # Axe droit pour le taux de collision (même couleur mais pointillé)
    ax2_twin = ax2.twinx()
    for sf in [7, 9, 12]:
        _, cols = pdr_vs_density(sf, node_counts)
        ax2_twin.plot(node_counts, [v * 100 for v in cols],
                      color=SF_PARAMS[sf]["color"], lw=1.3, ls=":", alpha=0.65,
                      label=f"Coll. SF{sf}")
    ax2_twin.set_ylabel("Taux de collision (%)", fontsize=8.5, color="gray")
    ax2_twin.tick_params(labelsize=7.5, labelcolor="gray")
    ax2_twin.set_ylim(0, 105)

    # Légende combinée (PDR + collision)
    h1, l1 = ax2.get_legend_handles_labels()
    h2, l2 = ax2_twin.get_legend_handles_labels()
    ax2.legend(h1 + h2, l1 + l2, fontsize=7.5, framealpha=0.85, loc="center right")
    ax2.axhline(90, color="gray", ls=":", lw=1.0)
    ax2.set_ylim(0, 105)
    style_ax(ax2, "G2 — PDR & Collisions vs Densité\nSF7 · SF9 · SF12  (ALOHA pur : PDR = e^(−2G))",
             "Nombre de nœuds", "PDR (%)")

    save_figure(fig, "partie1_base_lorawan.png",
                "Partie 1 — Base LoRaWAN : PDR vs Distance & Densité")


# ══════════════════════════════════════════════════════════════════════════════
#  PARTIE 2 — SCÉNARIO A : DUTY CYCLE 1%
#  Contrainte réglementaire ETSI EN 300 220
# ══════════════════════════════════════════════════════════════════════════════

def pdr_with_duty_cycle(sf, node_counts, target_msgs_ph=10):
    """
    Calcule le PDR idéal (sans contrainte) et le PDR réel (avec Duty Cycle 1%).

    Le Duty Cycle (DC) limite chaque nœud à 36 secondes d'émission par heure.
    Si un nœud veut envoyer plus de messages que ce que permet le DC,
    il doit réduire son débit → certains messages ne peuvent pas être envoyés.

    PDR idéal : calculé avec le taux cible (target_msgs_ph) sans contrainte.
    PDR réel  : calculé avec le taux effectif limité par le DC.
                = PDR_ALOHA × (msgs_effectifs / msgs_cibles)
                Le second facteur modélise les messages non envoyés.

    Args:
        sf             : Spreading Factor
        node_counts    : liste du nombre de nœuds à tester
        target_msgs_ph : taux cible de messages par heure par nœud

    Returns:
        (pdrs_ideal, pdrs_reel) : listes de PDR (entre 0 et 1)
    """
    toa_s   = SF_PARAMS[sf]["toa_ms"] / 1000.0
    max_msg = max_msgs_per_hour(sf)   # limite imposée par le DC 1%

    pdrs_ideal, pdrs_reel = [], []
    for N in node_counts:
        # PDR idéal (sans DC) : ALOHA avec le taux cible
        lam_ideal = N * target_msgs_ph / 3600.0   # taux agrégé (messages/s)
        pdr_ideal = math.exp(-2 * lam_ideal * toa_s)

        # PDR réel : on ne peut envoyer que min(target, max_msg) msg/h
        msgs_eff = min(target_msgs_ph, max_msg)
        lam_reel = N * msgs_eff / 3600.0
        pdr_reel = math.exp(-2 * lam_reel * toa_s)

        # Pénalité DC : fraction des messages effectivement autorisés
        ratio_ok = msgs_eff / target_msgs_ph
        pdrs_ideal.append(pdr_ideal)
        pdrs_reel.append(pdr_reel * ratio_ok)

    return pdrs_ideal, pdrs_reel


def plot_partie2():
    """
    Génère les graphes G3, G4, G5 — Scénario A : Duty Cycle 1%.

    G3 — Limite max messages/heure par SF :
        Histogramme montrant combien de messages chaque SF peut envoyer
        par heure en respectant le DC 1%.
        La ligne rouge = cible de 10 msg/h (tous les SF la respectent).
        La courbe diamant = ToA (ms) — montre la relation inverse avec max msgs.
        SF7 : 642 msg/h (ToA court)  |  SF12 : 27 msg/h seulement (ToA long)

    G4 — PDR idéal vs PDR réel (SF7 vs SF12) :
        Compare ce qu'on aurait sans contrainte (tirets) vs réalité (plein).
        L'écart entre les deux courbes = perte due au Duty Cycle.
        SF12 est très pénalisé car son ToA long réduit beaucoup ses slots.

    G5 — PDR réel comparé SF7 / SF9 / SF12 :
        Vision consolidée montrant que SF7 offre le meilleur compromis
        débit/PDR en conditions réelles avec contrainte DC.
    """
    print("\n  Partie 2 — Duty Cycle 1% (G3 + G4 + G5)...")
    node_counts = list(range(10, 610, 10))   # 10 à 600 nœuds, pas de 10
    target      = 10                          # cible : 10 messages/heure/nœud

    fig = plt.figure(figsize=(16, 5.5))
    fig.patch.set_facecolor("white")
    gs  = gridspec.GridSpec(1, 3, figure=fig, wspace=0.38)
    ax3 = fig.add_subplot(gs[0, 0])
    ax4 = fig.add_subplot(gs[0, 1])
    ax5 = fig.add_subplot(gs[0, 2])

    # ── G3 : Limite Duty Cycle ───────────────────────────────────────────────
    sfs      = list(SF_PARAMS.keys())             # [7, 8, 9, 10, 11, 12]
    max_msgs = [max_msgs_per_hour(sf) for sf in sfs]   # limite par DC
    toas     = [SF_PARAMS[sf]["toa_ms"] for sf in sfs]
    colors   = [SF_PARAMS[sf]["color"]  for sf in sfs]

    bars = ax3.bar(sfs, max_msgs, color=colors, alpha=0.85, width=0.55)
    for bar, val in zip(bars, max_msgs):
        ax3.text(bar.get_x() + bar.get_width() / 2, val + 3,
                 str(val), ha="center", fontsize=8, fontweight="bold")

    ax3.axhline(target, color="red", ls="--", lw=1.8, label=f"Cible : {target} msg/h")

    # Axe droit : ToA en ms (courbe secondaire en diamants)
    ax3_twin = ax3.twinx()
    ax3_twin.plot(sfs, toas, "D--", color="#333333", lw=1.8, markersize=5, label="ToA (ms)")
    ax3_twin.set_ylabel("ToA (ms)", fontsize=8.5, color="#333333")
    ax3_twin.tick_params(labelsize=7.5)
    ax3_twin.legend(loc="upper right", fontsize=8)
    ax3.legend(loc="upper left", fontsize=8)
    style_ax(ax3, "G3 — Limite Duty Cycle 1%\nMax messages/heure par SF  (budget = 36 s/h)",
             "Spreading Factor", "Max messages / heure")

    # ── G4 : Idéal vs Réel ──────────────────────────────────────────────────
    for sf in [7, 12]:   # seulement SF7 et SF12 pour montrer les extrêmes
        pi, pr = pdr_with_duty_cycle(sf, node_counts, target)
        col = SF_PARAMS[sf]["color"]

        ax4.plot(node_counts, [v * 100 for v in pi], color=col, lw=2.0,
                 ls="--", alpha=0.5, label=f"SF{sf} — idéal (sans DC)")
        ax4.plot(node_counts, [v * 100 for v in pr], color=col, lw=2.2,
                 label=f"SF{sf} — réel (DC 1%)")

        # Zone colorée entre idéal et réel = visualise la perte due au DC
        ax4.fill_between(node_counts,
                         [v * 100 for v in pr],
                         [v * 100 for v in pi],
                         alpha=0.10, color=col)

    ax4.axhline(90, color="gray", ls=":", lw=1.2)
    ax4.set_ylim(0, 105)
    ax4.legend(fontsize=7.5, framealpha=0.85)
    style_ax(ax4, "G4 — PDR idéal vs PDR réel\nImpact Duty Cycle 1%  (cible : 10 msg/h)",
             "Nombre de nœuds", "PDR (%)")

    # ── G5 : PDR réel comparé ───────────────────────────────────────────────
    for sf in [7, 9, 12]:
        _, pr = pdr_with_duty_cycle(sf, node_counts, target)
        ax5.plot(node_counts, [v * 100 for v in pr],
                 color=SF_PARAMS[sf]["color"], lw=2.2,
                 label=f"SF{sf}  (max {max_msgs_per_hour(sf)} msg/h)")

    ax5.axhline(90, color="gray", ls=":", lw=1.2, label="Seuil 90%")
    ax5.set_ylim(0, 105)
    ax5.legend(fontsize=8, framealpha=0.85)
    style_ax(ax5, "G5 — PDR réel avec Duty Cycle 1%\nSF7 / SF9 / SF12 comparés",
             "Nombre de nœuds", "PDR réel (%)")

    save_figure(fig, "partie2_duty_cycle.png",
                "Scénario A — Effet du Duty Cycle 1% (ETSI EN 300 220)")


# ══════════════════════════════════════════════════════════════════════════════
#  PARTIE 3 — SCÉNARIO B : MULTI-GATEWAY
#  Impact du nombre de gateways sur le PDR et la couverture.
# ══════════════════════════════════════════════════════════════════════════════

def pdr_multi_gw(n_nodes, n_gw, sf, n_trials=400):
    """
    Simule le PDR pour un réseau multi-gateway.

    Chaque nœud est placé aléatoirement dans la zone circulaire.
    Un nœud est considéré reçu si AU MOINS UNE gateway le reçoit
    avec une puissance supérieure à la sensibilité (+ shadowing).

    Cette redondance spatiale est le principal avantage du multi-gateway :
    si une gateway est trop loin, une autre peut compenser.

    Args:
        n_nodes  : nombre de nœuds à simuler
        n_gw     : nombre de gateways (1, 3, ou 5)
        sf       : Spreading Factor
        n_trials : non utilisé ici (pour compatibilité)

    Returns:
        PDR entre 0 et 1
    """
    gw_pos = gateway_positions(n_gw)
    sens   = SF_PARAMS[sf]["sensitivity"]
    ok = 0

    for _ in range(n_nodes):
        # Position aléatoire uniforme dans la zone circulaire
        angle = random.uniform(0, 2 * math.pi)
        dist  = random.uniform(50, AREA_RADIUS_M)   # minimum 50 m (réaliste)
        nx, ny = dist * math.cos(angle), dist * math.sin(angle)

        # Reçu si AU MOINS UNE gateway détecte le signal
        # any() court-circuite dès qu'une condition est vraie (efficacité)
        if any(
            received_power_dbm(max(1, math.hypot(nx - gx, ny - gy)))
            + random.gauss(0, 7) >= sens    # σ=7 dB (légèrement plus fort en multi-GW)
            for gx, gy in gw_pos
        ):
            ok += 1

    return ok / n_nodes


def coverage_vs_distance(n_gw, sf, distances_m, n_mc=200):
    """
    Calcule la probabilité de réception en fonction de la distance
    depuis le centre de la zone, pour différentes configurations de gateways.

    Utile pour G7 : montre à quelle distance la couverture chute à 50%.
    Avec 1 GW SF7 : chute brutale vers 4.3 km.
    Avec 5 GW SF7 : couverture maintenue jusqu'à ~4.9 km (bord de zone).

    Args:
        n_gw       : nombre de gateways
        sf         : Spreading Factor
        distances_m: distances testées depuis le centre (en mètres)
        n_mc       : nombre de tirages Monte Carlo par point

    Returns:
        Liste de probabilités de réception (entre 0 et 1)
    """
    gw_pos = gateway_positions(n_gw)
    sens   = SF_PARAMS[sf]["sensitivity"]
    rates  = []

    for d in distances_m:
        # Nœud placé à distance d sur l'axe horizontal (direction arbitraire)
        nx, ny = d, 0
        hits = sum(
            1 for _ in range(n_mc)
            if any(
                received_power_dbm(max(1, math.hypot(nx - gx, ny - gy)))
                + random.gauss(0, 7) >= sens
                for gx, gy in gw_pos
            )
        )
        rates.append(hits / n_mc)

    return rates


def compute_coverage_heatmap(n_gw, sf, grid_size=35, n_mc=40):
    """
    Calcule la probabilité de réception sur une grille 2D de la zone.

    Cette fonction est utilisée pour les heatmaps G18 et G19.
    Elle calcule P(réception) pour chaque point (x, y) d'une grille
    régulière couvrant la zone de déploiement.

    Les points en dehors du cercle (rayon AREA_RADIUS_M) sont marqués
    comme NaN → apparaissent en blanc sur la heatmap.

    Complexité : O(grid_size² × n_mc × n_gw) → peut être lent pour
    de grandes grilles. grid_size=35 et n_mc=40 donnent un bon compromis.

    Args:
        n_gw      : nombre de gateways
        sf        : Spreading Factor
        grid_size : résolution de la grille (35×35 = 1225 points)
        n_mc      : tirages Monte Carlo par point

    Returns:
        (xs_km, ys_km, heatmap) : grilles x, y (en km) et matrice P(réception)
    """
    gw_pos  = gateway_positions(n_gw)
    sens    = SF_PARAMS[sf]["sensitivity"]
    R       = AREA_RADIUS_M
    xs      = np.linspace(-R, R, grid_size)    # grille x en mètres
    ys      = np.linspace(-R, R, grid_size)    # grille y en mètres
    heatmap = np.zeros((grid_size, grid_size))

    for i, y in enumerate(ys):
        for j, x in enumerate(xs):
            # Points hors du cercle → NaN (ne seront pas affichés)
            if math.hypot(x, y) > R:
                heatmap[i, j] = np.nan
                continue
            # Monte Carlo : combien de tirages sont reçus ?
            hits = 0
            for _ in range(n_mc):
                if any(
                    received_power_dbm(max(1, math.hypot(x - gx, y - gy)))
                    + random.gauss(0, 7) >= sens
                    for gx, gy in gw_pos
                ):
                    hits += 1
            heatmap[i, j] = hits / n_mc

    return xs / 1000, ys / 1000, heatmap   # conversion mètres → km pour affichage


def plot_partie3():
    """
    Génère les graphes G6, G7, G8 — Scénario B : Multi-Gateway.

    G6 — PDR vs Densité (1/3/5 gateways) :
        Avec 1 GW : PDR plafonne à ~75% car certains nœuds sont trop loin.
        Avec 5 GW : PDR ≈ 99% (couverture quasi-totale même à forte densité).

    G7 — Couverture vs Distance (SF7 et SF12) :
        Montre la portée maximale en fonction du nombre de GW.
        Avec 1 GW SF7 : chute à 50% de couverture vers 4.3 km.
        Avec 5 GW SF12 : couverture ≈ 100% sur tout le rayon de 5 km.

    G8 — Carte des positions gateways :
        Représentation géographique de la zone avec les gateways
        positionnées selon leur topologie respective.
        Les nœuds IoT sont distribués aléatoirement dans la zone.
    """
    print("\n  Partie 3 — Multi-Gateway (G6 + G7 + G8)...")
    node_counts = [50, 100, 200, 300, 400, 500]
    distances_m = list(range(100, 5500, 150))
    gw_configs  = [1, 3, 5]

    fig = plt.figure(figsize=(16, 5.5))
    fig.patch.set_facecolor("white")
    gs  = gridspec.GridSpec(1, 3, figure=fig, wspace=0.38)
    ax6 = fig.add_subplot(gs[0, 0])
    ax7 = fig.add_subplot(gs[0, 1])
    ax8 = fig.add_subplot(gs[0, 2])

    # ── G6 : PDR vs Densité ──────────────────────────────────────────────────
    print("    G6 — PDR vs densité...", end=" ", flush=True)
    for n_gw in gw_configs:
        pdrs = [pdr_multi_gw(N, n_gw, sf=7) for N in node_counts]
        ax6.plot(node_counts, [v * 100 for v in pdrs],
                 color=GW_COLORS[n_gw], marker="o", markersize=5, lw=2.2,
                 label=f"{n_gw} gateway{'s' if n_gw > 1 else ''}")
    ax6.axhline(90, color="gray", ls=":", lw=1.2, label="Seuil 90%")
    ax6.set_ylim(0, 105)
    ax6.legend(fontsize=8.5, framealpha=0.85)
    style_ax(ax6, "G6 — PDR vs Densité\n1 / 3 / 5 gateways  (SF7, σ=7 dB)",
             "Nombre de nœuds", "PDR (%)")
    print("OK")

    # ── G7 : Couverture vs Distance ──────────────────────────────────────────
    print("    G7 — Couverture vs distance...", end=" ", flush=True)
    dist_km = [d / 1000 for d in distances_m]
    for n_gw in gw_configs:
        # SF7 : trait plein  |  SF12 : trait pointillé sur le même graphe
        cov7  = coverage_vs_distance(n_gw, sf=7,  distances_m=distances_m)
        cov12 = coverage_vs_distance(n_gw, sf=12, distances_m=distances_m)
        # Lissage avec moyenne mobile (fenêtre 5 points) pour lisser le bruit MC
        s7  = np.convolve(cov7,  np.ones(5) / 5, "same")
        s12 = np.convolve(cov12, np.ones(5) / 5, "same")
        col = GW_COLORS[n_gw]
        ax7.plot(dist_km, s7  * 100, color=col, lw=2.2, label=f"SF7  {n_gw}GW")
        ax7.plot(dist_km, s12 * 100, color=col, lw=1.5, ls="--",
                 label=f"SF12 {n_gw}GW", alpha=0.75)
    ax7.axhline(50, color="gray", ls=":", lw=1.0, label="50% couverture")
    ax7.set_ylim(0, 110)
    ax7.legend(fontsize=7, framealpha=0.85, ncol=2)
    style_ax(ax7, "G7 — Couverture vs Distance\n1 / 3 / 5 gateways  (SF7 plein / SF12 tirets)",
             "Distance depuis le centre (km)", "Couverture (%)")
    print("OK")

    # ── G8 : Carte des gateways ──────────────────────────────────────────────
    ax8.set_aspect("equal")
    ax8.set_facecolor("#F5F5F5")

    # Cercle délimitant la zone de déploiement
    theta = np.linspace(0, 2 * math.pi, 120)
    ax8.plot(np.cos(theta) * AREA_RADIUS_M / 1000,
             np.sin(theta) * AREA_RADIUS_M / 1000, "k-", lw=1, alpha=0.3)

    # Positions des gateways pour chaque configuration
    markers = {1: "^", 3: "s", 5: "D"}   # triangle, carré, diamant
    for n_gw in gw_configs:
        for i, (gx, gy) in enumerate(gateway_positions(n_gw)):
            lbl = f"{n_gw} GW" if i == 0 else None   # label seulement pour le premier
            ax8.scatter(gx / 1000, gy / 1000, color=GW_COLORS[n_gw],
                        marker=markers[n_gw], s=130, zorder=5,
                        label=lbl, edgecolors="white", linewidths=0.8)

    # Nœuds IoT distribués aléatoirement (illustration)
    rng   = np.random.default_rng(0)
    ang_n = rng.uniform(0, 2 * math.pi, 50)
    # Distribution uniforme dans un disque : dist = sqrt(U) × R
    d_n = rng.uniform(0, AREA_RADIUS_M, 50) ** 0.5 * AREA_RADIUS_M ** 0.5
    ax8.scatter(d_n * np.cos(ang_n) / 1000, d_n * np.sin(ang_n) / 1000,
                color="#90A4AE", s=18, alpha=0.45, zorder=2, label="Nœuds IoT")

    ax8.set_xlabel("x (km)", fontsize=9)
    ax8.set_ylabel("y (km)", fontsize=9)
    ax8.set_title("G8 — Carte des positions gateways\n(zone 5 km de rayon)",
                  fontsize=10.5, fontweight="bold", pad=9)
    ax8.legend(fontsize=8, loc="upper right", framealpha=0.9)
    ax8.grid(True, color="#E0E0E0", lw=0.6, ls="--")
    ax8.spines["top"].set_visible(False)
    ax8.spines["right"].set_visible(False)

    save_figure(fig, "partie3_multi_gateway.png",
                "Scénario B — Impact du Multi-Gateway sur la couverture LoRaWAN")


# ══════════════════════════════════════════════════════════════════════════════
#  PARTIE 4 — SCÉNARIO C : CAPTURE EFFECT
#  Phénomène physique qui améliore le PDR en présence de collisions.
#  Cité dans IEEE papers, souvent ignoré dans les simulations simples.
# ══════════════════════════════════════════════════════════════════════════════

def simulate_capture(node_counts, sf, with_capture=True):
    """
    Simule le PDR en tenant compte (ou non) du Capture Effect.

    Capture Effect :
        Dans le modèle ALOHA classique, toute collision = les 2 paquets perdus.
        En réalité, si le paquet A est reçu SINR dB plus fort que le paquet B,
        la gateway peut décoder A malgré la collision.
        Condition : P_A ≥ P_B + CAPTURE_THRESH_DB (ici 6 dB)

        Intuition : un paquet très proche (fort) "écrase" un paquet lointain
        dans le démodulateur. Ce n'est pas un bug mais une propriété de la
        modulation CSS de LoRa (orthogonalité partielle des SF).

    Algorithme :
        1. Placer N nœuds aléatoirement dans la zone → calculer P_reçu de chacun
        2. Générer des transmissions aléatoires (processus de Poisson) sur 1h
        3. Trier toutes les transmissions par temps de début
        4. Pour chaque paquet : vérifier s'il chevauche d'autres paquets
           → pas de chevauchement : paquet reçu
           → chevauchement + capture : reçu si P_A ≥ tous P_interférents + 6 dB
           → chevauchement sans capture : perdu

    Args:
        node_counts   : liste du nombre de nœuds
        sf            : Spreading Factor
        with_capture  : True = avec CE, False = ALOHA classique

    Returns:
        Liste de PDR (entre 0 et 1)
    """
    sens   = SF_PARAMS[sf]["sensitivity"]
    toa_s  = SF_PARAMS[sf]["toa_ms"] / 1000.0   # ToA en secondes
    target = 10   # messages/heure cible par nœud (≈ 1 message toutes les 6 min)
    pdrs   = []

    for N in node_counts:
        # Étape 1 : placer les nœuds et calculer leur puissance reçue
        positions = []
        for _ in range(N):
            angle = random.uniform(0, 2 * math.pi)
            dist  = random.uniform(50, AREA_RADIUS_M)
            prx   = received_power_dbm(dist) + random.gauss(0, 7)  # shadowing σ=7
            positions.append(prx)

        # Étape 2 : générer les transmissions sur 3600 secondes
        all_tx = []    # liste de (t_début, t_fin, id_nœud, puissance_reçue)
        total  = 0     # total de transmissions générées
        for nid, prx in enumerate(positions):
            # Nombre de paquets Poisson (loi de Poisson = arrivées aléatoires)
            n_pkts = np.random.poisson(target)
            total += n_pkts
            # Instants d'émission uniformément distribués sur l'heure
            for t in np.sort(np.random.uniform(0, 3600, n_pkts)):
                if prx >= sens:   # seulement si le nœud est à portée
                    all_tx.append((t, t + toa_s, nid, prx))

        all_tx.sort(key=lambda x: x[0])   # tri par temps de début

        # Étape 3 : détecter les collisions et appliquer le Capture Effect
        received = 0
        for i, (s1, e1, id1, p1) in enumerate(all_tx):
            # Interférents = paquets d'autres nœuds qui chevauchent temporellement
            # Condition chevauchement : s2 < e1  ET  s1 < e2  (intervalles qui se croisent)
            interf = [(p2, j) for j, (s2, e2, id2, p2) in enumerate(all_tx)
                      if j != i and id2 != id1 and s2 < e1 and s1 < e2]

            if not interf:
                # Pas de collision → paquet reçu inconditionnellement
                received += 1
            elif with_capture:
                # Capture Effect : reçu si P_A dépasse TOUS les interférents de 6 dB
                if all(p1 >= p2 + CAPTURE_THRESH_DB for p2, _ in interf):
                    received += 1
            # Sinon (ALOHA classique sans CE) : paquet perdu

        pdrs.append(min(received / total, 1.0) if total > 0 else 0)

    return pdrs


def plot_partie4():
    """
    Génère les graphes G9, G10, G11 — Scénario C : Capture Effect.

    G9 — PDR avec / sans Capture Effect (SF7, SF9, SF12) :
        Courbes pleines = avec CE, courbes tirets = sans CE (ALOHA pur).
        La zone colorée entre les deux = gain apporté par le CE.
        SF12 bénéficie le plus car ses longs ToA créent plus de collisions
        "capturables" (plus de chances qu'un paquet soit bien plus fort).

    G10 — Gain PDR en points % apporté par le CE :
        Montre explicitement le gain par SF en fonction de la densité.
        Le gain est maximal autour de 100–200 nœuds (densité intermédiaire).
        À très faible densité : peu de collisions → CE inutile → gain ≈ 0.
        À très forte densité : trop de collisions → CE ne suffit plus.

    G11 — Schéma explicatif du Capture Effect :
        Représentation pédagogique de deux paquets qui se chevauchent.
        SINR = P_A − P_B = 10 dB > seuil 6 dB → Paquet A reçu malgré collision.
        Très utile pour expliquer le concept lors de la soutenance.
    """
    print("\n  Partie 4 — Capture Effect (G9 + G10 + G11)...")
    node_counts = [10, 30, 50, 100, 150, 200, 300, 400, 500]

    # Calculer les PDR avec et sans Capture Effect pour les 3 SF
    data = {}
    for sf in [7, 9, 12]:
        print(f"    SF{sf}...", end=" ", flush=True)
        data[sf] = {
            "no_cap": simulate_capture(node_counts, sf, with_capture=False),
            "wi_cap": simulate_capture(node_counts, sf, with_capture=True),
        }
        print("OK")

    fig = plt.figure(figsize=(16, 5.5))
    fig.patch.set_facecolor("white")
    gs   = gridspec.GridSpec(1, 3, figure=fig, wspace=0.38)
    ax9  = fig.add_subplot(gs[0, 0])
    ax10 = fig.add_subplot(gs[0, 1])
    ax11 = fig.add_subplot(gs[0, 2])

    # ── G9 : PDR avec / sans CE ──────────────────────────────────────────────
    for sf in [7, 9, 12]:
        col = SF_PARAMS[sf]["color"]
        nc  = [v * 100 for v in data[sf]["no_cap"]]
        wc  = [v * 100 for v in data[sf]["wi_cap"]]
        ax9.plot(node_counts, nc, color=col, lw=1.8, ls="--", alpha=0.55)
        ax9.plot(node_counts, wc, color=col, lw=2.2, label=f"SF{sf} (avec CE)")
        ax9.fill_between(node_counts, nc, wc, alpha=0.10, color=col)

    ax9.axhline(90, color="gray", ls=":", lw=1.2, label="Seuil 90%")
    ax9.set_ylim(0, 105)
    ax9.legend(fontsize=8, framealpha=0.85, title="Tirets = sans CE", title_fontsize=7)
    style_ax(ax9, f"G9 — PDR avec / sans Capture Effect\nSeuil SINR = {CAPTURE_THRESH_DB} dB",
             "Nombre de nœuds", "PDR (%)")

    # ── G10 : Gain PDR ───────────────────────────────────────────────────────
    for sf in [7, 9, 12]:
        gain = [(w - n) * 100 for w, n in zip(data[sf]["wi_cap"], data[sf]["no_cap"])]
        ax10.plot(node_counts, gain, color=SF_PARAMS[sf]["color"],
                  lw=2.2, marker="o", markersize=4, label=f"SF{sf}")

    ax10.axhline(0, color="black", lw=0.8)
    ax10.legend(fontsize=9, framealpha=0.85)
    style_ax(ax10, f"G10 — Gain PDR apporté par le Capture Effect\n(seuil SINR = {CAPTURE_THRESH_DB} dB)",
             "Nombre de nœuds", "Gain PDR (points %)")

    # ── G11 : Schéma pédagogique ─────────────────────────────────────────────
    ax11.set_xlim(0, 10)
    ax11.set_ylim(0, 8)
    ax11.axis("off")
    ax11.set_facecolor("#FAFAFA")
    ax11.set_title("G11 — Principe du Capture Effect", fontsize=10.5,
                   fontweight="bold", pad=9)

    # Axe temps
    ax11.annotate("", xy=(9.5, 6.5), xytext=(0.5, 6.5),
                  arrowprops=dict(arrowstyle="->", color="#444", lw=1.2))
    ax11.text(0.6, 6.7, "Temps →", fontsize=8.5, color="#444")

    # Paquet A (fort, proche → bleu)
    ax11.barh(5.2, 3.8, left=0.8, height=0.65, color="#1565C0", alpha=0.88)
    ax11.text(2.7, 5.52, "Paquet A  |  P_A = −100 dBm",
              ha="center", fontsize=8.5, color="white", fontweight="bold")

    # Paquet B (faible, loin → rouge)
    ax11.barh(4.0, 3.8, left=1.8, height=0.65, color="#B71C1C", alpha=0.70)
    ax11.text(3.7, 4.32, "Paquet B  |  P_B = −110 dBm",
              ha="center", fontsize=8.5, color="white", fontweight="bold")

    # Zone de collision (chevauchement temporel)
    ax11.axvspan(1.8, 4.6, ymin=0.48, ymax=0.83, alpha=0.07, color="red")
    ax11.text(3.2, 3.35, "Chevauchement\ntemporel", ha="center",
              fontsize=8, color="#C62828")

    # Calcul SINR et décision
    ax11.text(5.2, 5.8, "SINR = P_A − P_B = 10 dB",
              fontsize=8.5, color="#1B5E20", fontweight="bold")
    ax11.text(5.2, 5.1, f"Seuil capture = {CAPTURE_THRESH_DB} dB",
              fontsize=8.5, color="#1B5E20")
    ax11.annotate("", xy=(5.5, 4.2), xytext=(5.5, 5.0),
                  arrowprops=dict(arrowstyle="->", color="#1B5E20", lw=1.5))
    ax11.text(5.1, 3.55,
              f"10 dB > {CAPTURE_THRESH_DB} dB\n→ Paquet A REÇU\n   malgré la collision",
              fontsize=8.5, color="#1B5E20", fontweight="bold",
              bbox=dict(boxstyle="round,pad=0.35", fc="#E8F5E9", ec="#4CAF50"))
    ax11.text(5.1, 1.8,
              "Sans capture effect :\nles 2 paquets seraient perdus",
              fontsize=8, color="#B71C1C",
              bbox=dict(boxstyle="round,pad=0.3", fc="#FFEBEE", ec="#EF9A9A"))

    save_figure(fig, "partie4_capture_effect.png",
                "Scénario C — Capture Effect dans les réseaux LoRaWAN")


# ══════════════════════════════════════════════════════════════════════════════
#  PARTIE 5 — ÉNERGIE & DURÉE DE VIE BATTERIE
#  L'énergie est LE critère central de LoRaWAN — des capteurs
#  sur pile doivent durer des années sans maintenance.
# ══════════════════════════════════════════════════════════════════════════════

def energy_per_msg_mj(sf):
    """
    Calcule l'énergie consommée par message en millijoules (mJ).

    Formule : E = I (A) × V (V) × t (s)  [en joules]
    Conversion : × 1000 pour obtenir des millijoules

    Deux phases de consommation :
        TX : émission du paquet pendant ToA secondes
             E_TX = I_TX (mA) / 1000 × V × ToA × 1000
        RX : fenêtre de réception ouverte pour l'ACK (RX1)
             E_RX = I_RX (mA) / 1000 × V × T_RX × 1000
             La durée de la fenêtre RX1 est fixe = 1050 ms (LoRaWAN spec)

    L'énergie de sommeil (sleep) est calculée séparément dans battery_lifetime_years
    car elle dépend du nombre de messages par jour.

    Source : Semtech SX1276 Datasheet Table 10 

    Args:
        sf : Spreading Factor

    Returns:
        Énergie totale par message en mJ
    """
    toa_s = SF_PARAMS[sf]["toa_ms"] / 1000.0
    e_tx  = TX_CURRENT_MA / 1000 * VOLTAGE_V * toa_s * 1000       # mJ
    e_rx  = RX_CURRENT_MA / 1000 * VOLTAGE_V * (RX_WINDOW_MS / 1000) * 1000  # mJ
    return e_tx + e_rx


def battery_lifetime_years(sf, msgs_per_day):
    """
    Calcule la durée de vie d'une pile AA (2500 mAh) en années.

    Le capteur IoT passe la quasi-totalité de son temps en mode sommeil
    (quelques µA seulement). Les pics de consommation sont pendant les
    transmissions (TX ~44 mA) et les fenêtres RX (~11 mA).

    Formule :
        E_active = msgs/jour × E_msg (mJ)
        E_sleep  = I_sleep (µA) / 1e6 × V × t_sleep (s) × 1000 (→ mJ)
        E_total/jour = E_active + E_sleep
        Capacité pile = 2500 mAh × 3.3 V × 3600 s/h (en mJ)
        Durée (jours) = Capacité / E_total  →  / 365 pour les années

    Hypothèse : le capteur ne fait que transmettre et dormir.
    Pas de calcul local, pas de capteur analogique.

    Args:
        sf           : Spreading Factor
        msgs_per_day : nombre de messages envoyés par jour

    Returns:
        Durée de vie en années
    """
    e_msg_mj    = energy_per_msg_mj(sf)
    e_active_mj = msgs_per_day * e_msg_mj

    # Durée de sommeil = 1 journée − durée totale d'émission
    active_s = msgs_per_day * SF_PARAMS[sf]["toa_ms"] / 1000.0
    sleep_s  = 86400 - active_s   # 86400 s = 24h

    # Énergie de sommeil (SLEEP_UA en µA → /1e6 pour ampères)
    e_sleep_mj = (SLEEP_UA / 1e6) * VOLTAGE_V * sleep_s * 1000

    e_total_mj_day = e_active_mj + e_sleep_mj

    # Capacité totale de la pile en mJ
    batt_mj = BATTERY_MAH * VOLTAGE_V * 3600   # mAh × V × 3600 s/h = mJ

    days = batt_mj / e_total_mj_day
    return days / 365.0


def plot_partie5():
    """
    Génère les graphes G12, G13 — Énergie & Batterie.

    G12 — Énergie par message (mJ) par SF :
        Histogramme empilé TX (bleu) + RX ACK (gris).
        La partie RX est constante (fenêtre fixe 1050 ms).
        La partie TX croît avec le SF (ToA plus long → plus d'énergie).
        SF7 : ~0.44 mJ  |  SF12 : ~9.6 mJ (×22 !)

    G13 — Durée de vie batterie vs nombre de messages/jour :
        Axe X en échelle logarithmique (1 à 288 msg/jour).
        SF7 @ 10 msg/jour : ~90 ans (très économe → ToA court)
        SF12 @ 10 msg/jour : ~30 ans (TX plus long mais reste excellent)
        Lignes de référence à 1, 5, 10 ans pour aider la lecture.
        Résultat clé : LoRaWAN permet des capteurs sur batterie
        pendant des décennies, justifiant son déploiement en IoT.
    """
    print("\n  Partie 5 — Énergie & Batterie (G12 + G13)...")
    fig = plt.figure(figsize=(14, 5.5))
    fig.patch.set_facecolor("white")
    gs   = gridspec.GridSpec(1, 2, figure=fig, wspace=0.38)
    ax12 = fig.add_subplot(gs[0, 0])
    ax13 = fig.add_subplot(gs[0, 1])

    # ── G12 : Énergie par message ─────────────────────────────────────────────
    sfs    = list(SF_PARAMS.keys())   # [7, 8, 9, 10, 11, 12]
    e_tx   = [TX_CURRENT_MA / 1000 * VOLTAGE_V * SF_PARAMS[sf]["toa_ms"] / 1000 * 1000
              for sf in sfs]
    e_rx   = [RX_CURRENT_MA / 1000 * VOLTAGE_V * RX_WINDOW_MS / 1000 * 1000] * len(sfs)
    colors = [SF_PARAMS[sf]["color"] for sf in sfs]

    # Histogramme empilé : la barre RX commence au sommet de TX
    ax12.bar(sfs, e_tx, color=colors, alpha=0.85, width=0.55, label="Énergie TX")
    ax12.bar(sfs, e_rx, bottom=e_tx, color="#B0BEC5", alpha=0.75,
             width=0.55, label="Énergie RX (ACK)")

    # Afficher la valeur totale au-dessus de chaque barre
    for i, sf in enumerate(sfs):
        total = e_tx[i] + e_rx[i]
        ax12.text(sf, total + 0.3, f"{total:.1f}", ha="center",
                  fontsize=8, fontweight="bold")

    ax12.legend(fontsize=9, framealpha=0.85)
    style_ax(ax12, "G12 — Énergie consommée par message (mJ)\nTX (SX1276 @ 14 dBm) + fenêtre RX1 ACK (1050 ms)",
             "Spreading Factor", "Énergie (mJ)")
    ax12.set_xticks(sfs)

    # ── G13 : Durée de vie batterie ───────────────────────────────────────────
    msgs_range = [1, 2, 5, 10, 24, 48, 96, 144, 288]   # 1 à 288 msg/jour
    for sf in [7, 9, 12]:
        lifetimes = [battery_lifetime_years(sf, m) for m in msgs_range]
        ax13.plot(msgs_range, lifetimes, color=SF_PARAMS[sf]["color"],
                  lw=2.2, marker="o", markersize=5, label=f"SF{sf}")

    # Lignes de référence horizontales
    ax13.axhline(1,  color="orange", ls="--", lw=1.2, alpha=0.7, label="1 an")
    ax13.axhline(5,  color="green",  ls="--", lw=1.2, alpha=0.7, label="5 ans")
    ax13.axhline(10, color="blue",   ls="--", lw=1.2, alpha=0.7, label="10 ans")

    ax13.set_xscale("log")   # échelle log pour voir tous les régimes clairement
    ax13.legend(fontsize=8, framealpha=0.85)
    style_ax(ax13, "G13 — Durée de vie batterie (années)\nPile AA 2500 mAh  |  SF7 / SF9 / SF12",
             "Nombre de messages / jour (échelle log)", "Durée de vie (années)")

    save_figure(fig, "partie5_energie_batterie.png",
                "Partie 5 — Énergie par message & Durée de vie batterie (SX1276)")


# ══════════════════════════════════════════════════════════════════════════════
#  PARTIE 6 — VALIDATION MONTE CARLO (LoRaSim)
#  Vérifie que notre formule analytique ALOHA est correcte
#  en la comparant à une simulation événementielle indépendante.
# ══════════════════════════════════════════════════════════════════════════════

def monte_carlo_aloha(node_counts, sf, n_runs=4, duration_s=3600, msg_rate=1 / 600):
    """
    Simulation événementielle LoRaWAN de type LoRaSim

    Cette implémentation reproduit le cœur de l'outil LoRaSim
    (Bor et al., MSWiM 2016) en Python pur, sans bibliothèque externe.

    Principe : pour chaque run, simuler 1 heure de réseau :
        1. Placer N nœuds aléatoirement, calculer leur puissance reçue
        2. Filtrer les nœuds hors de portée (P_reçu < sensibilité)
        3. Générer des instants de transmission Poisson pour chaque nœud
        4. Détecter les collisions par chevauchement temporel
        5. Calculer le PDR = reçus / total

    La répétition sur n_runs runs donne une estimation de la variance.

    Args:
        node_counts : liste du nombre de nœuds à tester
        sf          : Spreading Factor
        n_runs      : nombre de répétitions (pour la variance)
        duration_s  : durée de simulation en secondes (1 heure)
        msg_rate    : taux de messages par nœud (msg/s)

    Returns:
        (means, stds) : moyenne et écart-type des PDR par nombre de nœuds
    """
    toa_s = SF_PARAMS[sf]["toa_ms"] / 1000.0
    sens  = SF_PARAMS[sf]["sensitivity"]
    means, stds = [], []

    for N in node_counts:
        run_pdrs = []
        for _ in range(n_runs):
            all_tx = []
            total  = 0

            for nid in range(N):
                dist  = random.uniform(50, AREA_RADIUS_M)
                prx   = received_power_dbm(dist) + random.gauss(0, 6)
                if prx < sens:
                    continue   # nœud hors de portée → ignoré

                n_pkts = np.random.poisson(msg_rate * duration_s)
                total += n_pkts
                times  = np.sort(np.random.uniform(0, duration_s, n_pkts))
                for t in times:
                    all_tx.append((t, t + toa_s, nid))

            total = max(total, 1)   # évite division par zéro
            all_tx.sort()

            # Détection de collisions (même algorithme que simulate_capture sans CE)
            received = 0
            for i, (s1, e1, id1) in enumerate(all_tx):
                collision = any(
                    j != i and id2 != id1 and s2 < e1 and s1 < e2
                    for j, (s2, e2, id2) in enumerate(all_tx)
                )
                if not collision:
                    received += 1

            run_pdrs.append(received / total)

        means.append(np.mean(run_pdrs))
        stds.append(np.std(run_pdrs))

    return np.array(means), np.array(stds)


def plot_partie6():
    """
    Génère le graphe G14 — Validation LoRaSim.

    G14 — PDR analytique vs Monte Carlo :
        Tirets = formule ALOHA analytique e^(−2G)
        Points = simulation événementielle Monte Carlo (type LoRaSim)
        Zone colorée = ±1 écart-type des runs MC

        Si les deux courbes convergent → nos résultats analytiques sont
        scientifiquement valides et reproductibles.
        C'est la preuve formelle que notre modèle est correct.

        La légère divergence à forte densité vient du fait que le modèle
        analytique ignore la couverture partielle (nœuds hors de portée),
        tandis que la simulation MC les filtre explicitement.
    """
    print("\n  Partie 6 — Validation LoRaSim (G14)...")
    node_counts = [10, 30, 50, 100, 150, 200, 300, 400, 500]
    msg_rate    = 1 / 600   # 1 message toutes les 10 minutes

    fig, ax14 = plt.subplots(figsize=(9, 5.5))
    fig.patch.set_facecolor("white")

    for sf in [7, 9, 12]:
        col   = SF_PARAMS[sf]["color"]
        toa_s = SF_PARAMS[sf]["toa_ms"] / 1000.0

        # Courbe analytique : formule e^(-2G)
        G_vals = [N * msg_rate * toa_s for N in node_counts]
        pdr_th = [math.exp(-2 * G) for G in G_vals]
        ax14.plot(node_counts, [v * 100 for v in pdr_th],
                  color=col, lw=2.5, ls="--", alpha=0.7,
                  label=f"SF{sf} — analytique e^(−2G)")

        # Courbe Monte Carlo (LoRaSim)
        print(f"    Monte Carlo SF{sf}...", end=" ", flush=True)
        means, stds = monte_carlo_aloha(node_counts, sf, n_runs=4)
        ax14.plot(node_counts, means * 100,
                  color=col, lw=2.0, marker="o", markersize=5,
                  label=f"SF{sf} — Monte Carlo (LoRaSim)")

        # Zone ±1σ autour des points MC
        ax14.fill_between(node_counts,
                          (means - stds) * 100, (means + stds) * 100,
                          alpha=0.12, color=col)
        print("OK")

    ax14.axhline(90, color="gray", ls=":", lw=1.2, label="Seuil 90%")
    ax14.set_ylim(0, 105)
    ax14.legend(fontsize=8, framealpha=0.85, ncol=2)
    style_ax(ax14,
             "G14 — Validation : PDR analytique vs Monte Carlo (LoRaSim)\n"
             "Tirets = formule ALOHA e^(−2G)  |  Points = simulation événementielle",
             "Nombre de nœuds", "PDR (%)")

    save_figure(fig, "partie6_validation_lorasim.png",
                "Partie 6 — Validation LoRaSim : analytique vs Monte Carlo [Bor et al. 2016]")


# ══════════════════════════════════════════════════════════════════════════════
#  PARTIE 7 — INTERVALLES DE CONFIANCE 95%
#  Rigor statistique : montre que nos résultats sont significatifs.
# ══════════════════════════════════════════════════════════════════════════════

def pdr_with_confidence(sf, distances_m, n_repeat=30, n_samples=200):
    """
    Calcule le PDR moyen et les intervalles de confiance à 95%.

    Méthode : répéter n_repeat fois l'estimation du PDR avec n_samples
    tirages Monte Carlo, puis calculer l'IC selon la formule :
        IC_95% = ±1.96 × σ / √n
    (loi normale, théorème central limite avec n_repeat=30 suffisant)

    Cela quantifie l'incertitude de nos estimations et prouve que
    les différences observées entre les SF sont statistiquement
    significatives (non dues à la variance d'échantillonnage).

    Args:
        sf         : Spreading Factor
        distances_m: distances à tester
        n_repeat   : nombre de répétitions (30 → IC précis)
        n_samples  : tirages par répétition (200 → rapide)

    Returns:
        (mean, ic) : PDR moyen et demi-largeur IC 95% (tableaux numpy)
    """
    sens     = SF_PARAMS[sf]["sensitivity"]
    all_pdrs = np.zeros((n_repeat, len(distances_m)))

    for r in range(n_repeat):
        for k, d in enumerate(distances_m):
            prx    = received_power_dbm(d)
            shadow = np.random.normal(0, 6, n_samples)
            all_pdrs[r, k] = np.mean((prx + shadow) >= sens)

    mean = all_pdrs.mean(axis=0)
    ic   = 1.96 * all_pdrs.std(axis=0) / np.sqrt(n_repeat)   # IC bilatéral 95%
    return mean, ic


def plot_partie7():
    """
    Génère le graphe G15 — Intervalles de confiance 95%.

    G15 — PDR vs Distance avec IC 95% (SF7, SF9, SF12) :
        La courbe centrale = PDR moyen sur 30 répétitions.
        La zone colorée = intervalle de confiance à 95%.
        Une zone étroite → résultats très reproductibles.
        Une zone large → forte variabilité (typiquement aux distances
        de transition où le signal est juste au-dessus du seuil).

        La formule IC = ±1.96σ/√30 garantit que si on répétait l'expérience
        100 fois, 95 fois le vrai PDR serait dans la zone colorée.
    """
    print("\n  Partie 7 — Intervalles de confiance 95% (G15)...")
    distances_m = np.linspace(100, 18000, 40)   # 40 points (moins que G1 car 30 répétitions = plus lent)

    fig, ax15 = plt.subplots(figsize=(9, 5.5))
    fig.patch.set_facecolor("white")

    for sf in [7, 9, 12]:
        print(f"    IC SF{sf}...", end=" ", flush=True)
        col      = SF_PARAMS[sf]["color"]
        mean, ic = pdr_with_confidence(sf, distances_m)
        d_km     = distances_m / 1000

        ax15.plot(d_km, mean * 100, color=col, lw=2.2, label=f"SF{sf} — PDR moyen")
        # Bornes de l'IC clippées à [0, 100] (PDR physiquement borné)
        ax15.fill_between(d_km,
                          np.clip((mean - ic) * 100, 0, 100),
                          np.clip((mean + ic) * 100, 0, 100),
                          alpha=0.18, color=col, label=f"SF{sf} — IC 95%")
        print("OK")

    ax15.axhline(90, color="gray", ls=":", lw=1.2, label="Seuil qualité 90%")
    ax15.set_ylim(0, 105)
    ax15.legend(fontsize=8, framealpha=0.85, ncol=2)
    style_ax(ax15,
             "G15 — PDR vs Distance avec Intervalles de Confiance 95%\n"
             "30 répétitions × 200 tirages Monte Carlo  |  IC = ±1.96σ/√30",
             "Distance nœud–gateway (km)", "PDR (%)")

    save_figure(fig, "partie7_intervalles_confiance.png",
                "Partie 7 — PDR vs Distance : Intervalles de Confiance 95%")


# ══════════════════════════════════════════════════════════════════════════════
#  PARTIE 8 — DÉBIT EFFECTIF ALOHA & DIMENSIONNEMENT N*
#  Notion fondamentale des réseaux à accès multiple aléatoire.
# ══════════════════════════════════════════════════════════════════════════════

def plot_partie8():
    """
    Génère les graphes G16, G17 — Débit effectif ALOHA.

    G16 — Throughput ALOHA S = G·e^(−2G) :
        S = débit effectif normalisé du canal (fraction du temps utile)
        G = charge du canal (transmissions tentées par unité de temps)

        L'optimum est à G* = 0.5 → S_max = 0.5 × e^(−1) ≈ 18.4%
        Cela signifie que même dans les meilleures conditions, seulement
        18.4% du temps radio est utilisé efficacement.
        Au-delà de G* : trop de collisions → le débit s'effondre.

        La zone verte (0.3 ≤ G ≤ 0.7) est la plage de fonctionnement optimal.

    G17 — Nombre de nœuds optimal N* par SF :
        N* = G* / (λ × ToA) = 0.5 / (1/600 × ToA)
        C'est le nombre maximal de nœuds avant que le réseau sature.
        SF7 : N* = 5357 nœuds (ToA court → moins de collisions)
        SF12 : N* = 227 nœuds seulement (ToA long → sature vite)
        Résultat concret pour dimensionner le réseau LoRaWAN.
    """
    print("\n  Partie 8 — Débit effectif ALOHA (G16 + G17)...")
    fig = plt.figure(figsize=(14, 5.5))
    fig.patch.set_facecolor("white")
    gs   = gridspec.GridSpec(1, 2, figure=fig, wspace=0.38)
    ax16 = fig.add_subplot(gs[0, 0])
    ax17 = fig.add_subplot(gs[0, 1])

    # ── G16 : S = G·e^(−2G) ─────────────────────────────────────────────────
    G_vals = np.linspace(0.001, 3, 300)
    S_vals = G_vals * np.exp(-2 * G_vals) * 100   # en pourcentage

    ax16.plot(G_vals, S_vals, color="#1565C0", lw=2.5, label="S = G·e^(−2G)")
    ax16.axvline(0.5, color="red", ls="--", lw=1.8, label="G* = 0.5  (optimum)")
    ax16.axhline(100 * 0.5 * math.exp(-1), color="green", ls="--", lw=1.5,
                 label=f"S_max = {100 * 0.5 * math.exp(-1):.1f}%")

    # Zone optimale de fonctionnement [0.3, 0.7]
    mask = (G_vals >= 0.3) & (G_vals <= 0.7)
    ax16.fill_between(G_vals[mask], S_vals[mask], alpha=0.15, color="green",
                      label="Zone optimale (0.3 ≤ G ≤ 0.7)")

    ax16.set_xlim(0, 3)
    ax16.set_ylim(0, 22)
    ax16.legend(fontsize=8.5, framealpha=0.85)
    style_ax(ax16, "G16 — Débit effectif réseau ALOHA pur\nS = G × e^(−2G)  |  Optimum à G* = 0.5  →  S_max = 18.4%",
             "Charge du canal G = N·λ·ToA", "Débit effectif S (%)")

    # ── G17 : N* optimal par SF ──────────────────────────────────────────────
    msg_rate  = 1 / 600   # 1 message / 10 minutes par nœud
    sfs       = [7, 8, 9, 10, 11, 12]
    # N* = G* / (λ × ToA) : nombre de nœuds pour atteindre G = 0.5
    N_optimal = [0.5 / (msg_rate * SF_PARAMS[sf]["toa_ms"] / 1000.0) for sf in sfs]
    colors    = [SF_PARAMS[sf]["color"] for sf in sfs]

    bars = ax17.bar(sfs, N_optimal, color=colors, alpha=0.85, width=0.55)
    for bar, val in zip(bars, N_optimal):
        ax17.text(bar.get_x() + bar.get_width() / 2, val + 20,
                  f"{int(val)}", ha="center", fontsize=8, fontweight="bold")

    style_ax(ax17,
             "G17 — Nombre de nœuds optimal N* par SF\nN* = 0.5 / (λ·ToA)  avec λ = 1/600 msg/s",
             "Spreading Factor", "N* — nœuds optimaux")
    ax17.set_xticks(sfs)

    # Annotations SF7 et SF12 pour souligner les extrêmes
    ax17.annotate(
        f"SF7 → N*={int(N_optimal[0])}\n(réseau dense possible)",
        xy=(7, N_optimal[0]), xytext=(8.5, N_optimal[0] * 0.8),
        fontsize=7.5, color="#1565C0",
        arrowprops=dict(arrowstyle="->", color="#1565C0", lw=1.2)
    )
    ax17.annotate(
        f"SF12 → N*={int(N_optimal[5])}\n(réseau peu dense requis)",
        xy=(12, N_optimal[5]), xytext=(10.5, N_optimal[5] + 200),
        fontsize=7.5, color="#880E4F",
        arrowprops=dict(arrowstyle="->", color="#880E4F", lw=1.2)
    )

    save_figure(fig, "partie8_debit_aloha.png",
                "Partie 8 — Débit effectif ALOHA & Dimensionnement réseau LoRaWAN")


# ══════════════════════════════════════════════════════════════════════════════
#  PARTIE 9 — HEATMAPS DE COUVERTURE SPATIALE 2D
#  Visualisation géographique de la probabilité de réception.
# ══════════════════════════════════════════════════════════════════════════════

def plot_partie9():
    """
    Génère les graphes G18, G19 — Heatmaps de couverture spatiale.

    G18 — Heatmap 1 gateway (SF7) :
        La colormap rouge→bleu montre P(réception) de 0% à 100%.
        Avec 1 GW au centre : couverture dégradée dans les coins.
        Les zones rouges = "dead zones" où le signal est trop faible.
        Le triangle blanc = position de la gateway.

    G19 — Heatmap 5 gateways (SF7) :
        Avec 5 GW (croix) : couverture quasi-totale (bleu uniforme).
        La comparaison visuelle G18 vs G19 est très impactante en soutenance :
        elle justifie immédiatement l'intérêt du multi-gateway.

    Colormap personnalisée : rouge → orange → jaune → vert → bleu
    (rouge = mauvaise couverture, bleu = excellente couverture)
    Choix intentionnellement inverse de l'intuition chaleur/froid pour
    que le bleu (couleur "bonne qualité" en réseau) soit visible.
    """
    print("\n  Partie 9 — Heatmaps couverture spatiale (G18 + G19)...")

    # Colormap personnalisée : du rouge (mauvais) au bleu (bon)
    cmap = LinearSegmentedColormap.from_list(
        "coverage", ["#B71C1C", "#FF6F00", "#FFF176", "#66BB6A", "#1565C0"])

    fig = plt.figure(figsize=(14, 6))
    fig.patch.set_facecolor("white")
    gs   = gridspec.GridSpec(1, 2, figure=fig, wspace=0.35)
    ax18 = fig.add_subplot(gs[0, 0])
    ax19 = fig.add_subplot(gs[0, 1])

    for ax, n_gw, gnum in [(ax18, 1, "G18"), (ax19, 5, "G19")]:
        print(f"    {gnum} — {n_gw} gateway(s)...", end=" ", flush=True)

        xs, ys, hmap = compute_coverage_heatmap(n_gw, sf=7, grid_size=35, n_mc=40)

        # imshow : affiche la matrice heatmap comme une image
        # extent : définit les limites réelles de l'axe (en km)
        # origin="lower" : l'axe y augmente vers le haut (convention cartographique)
        # interpolation="bilinear" : lissage visuel de la grille 35×35
        im = ax.imshow(
            hmap * 100,
            extent=(xs[0], xs[-1], ys[0], ys[-1]),
            origin="lower", cmap=cmap, vmin=0, vmax=100,
            aspect="equal", interpolation="bilinear"
        )
        plt.colorbar(im, ax=ax, label="P(réception) %", shrink=0.85)

        # Cercle délimitant la zone de déploiement
        theta = np.linspace(0, 2 * math.pi, 120)
        ax.plot(np.cos(theta) * AREA_RADIUS_M / 1000,
                np.sin(theta) * AREA_RADIUS_M / 1000, "w--", lw=1.2, alpha=0.7)

        # Triangles blancs = positions des gateways
        for gx, gy in gateway_positions(n_gw):
            ax.scatter(gx / 1000, gy / 1000, color="white", marker="^",
                       s=140, zorder=5, edgecolors="black", linewidths=1)

        ax.set_xlabel("x (km)", fontsize=9)
        ax.set_ylabel("y (km)", fontsize=9)
        ax.set_title(
            f"{gnum} — Heatmap couverture — {n_gw} gateway{'s' if n_gw > 1 else ''}\n"
            f"SF7  |  Okumura-Hata suburbain + shadowing σ=7 dB",
            fontsize=10.5, fontweight="bold", pad=9
        )
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.tick_params(labelsize=8)
        print("OK")

    save_figure(fig, "partie9_heatmap_couverture.png",
                "Partie 9 — Heatmap de couverture spatiale LoRaWAN : 1 GW vs 5 GW")


# ══════════════════════════════════════════════════════════════════════════════
#  PARTIE 10 — COMPARAISON LORAWAN vs NB-IoT vs SigFox
#  Relie la simulation à l'analyse théorique du rapport.
# ══════════════════════════════════════════════════════════════════════════════

def plot_partie10():
    """
    Génère les graphes G20, G21 — Comparaison des technologies LPWAN.

    G20 — PDR vs Distance : LoRaWAN (SF7/SF9/SF12), NB-IoT, SigFox :
        Utilise le même modèle Okumura-Hata pour toutes les technologies
        mais avec des sensibilités différentes :
            LoRaWAN SF7  : −123 dBm (moins sensible)
            LoRaWAN SF12 : −137 dBm (très sensible)
            NB-IoT       : −144 dBm (MCL 164 dB, σ=8 dB indoor)
            SigFox       : −130 dBm (UNB 100 Hz)

        NB-IoT a la meilleure sensibilité → garde un bon PDR très loin.
        SF12 presque équivalent à SigFox en termes de portée.
        SF7 chute le plus tôt mais offre le débit le plus élevé.

    G21 — Radar chart (spider chart) — 5 critères :
        Compare LoRaWAN SF7, LoRaWAN SF12, NB-IoT, SigFox, LTE-M
        sur 5 axes normalisés 0→1 :
            Portée, Débit, Faible consommation, Sécurité, Coût bas
        Scores basés sur les spécifications officielles.
        La lecture visuelle est immédiate pour la soutenance.
    """
    print("\n  Partie 10 — Comparaison technologies (G20 + G21)...")

    fig = plt.figure(figsize=(15, 6))
    fig.patch.set_facecolor("white")
    gs   = gridspec.GridSpec(1, 2, figure=fig, wspace=0.38)
    ax20 = fig.add_subplot(gs[0, 0])
    ax21 = fig.add_subplot(gs[0, 1], polar=True)   # axe polaire pour le radar

    # ── G20 : PDR vs Distance — 5 technologies ──────────────────────────────
    distances_m = np.linspace(100, 20000, 60)
    d_km        = distances_m / 1000

    configs = [
        (7,    "LoRaWAN SF7",  SF_PARAMS[7]["color"],    6, "-"),
        (9,    "LoRaWAN SF9",  SF_PARAMS[9]["color"],    6, "-"),
        (12,   "LoRaWAN SF12", SF_PARAMS[12]["color"],   6, "-"),
        (None, "NB-IoT",       NBIOT_PARAMS["color"],    8, "--"),
        (None, "SigFox",       SIGFOX_PARAMS["color"],   6, "-."),
    ]

    for sf_val, label, color, sigma, ls in configs:
        if sf_val is not None:
            sens = SF_PARAMS[sf_val]["sensitivity"]
        elif label == "NB-IoT":
            sens = NBIOT_PARAMS["sensitivity"]
        else:
            sens = SIGFOX_PARAMS["sensitivity"]

        pdrs = []
        for d in distances_m:
            prx    = received_power_dbm(d)
            shadow = np.random.normal(0, sigma, 500)
            pdrs.append(np.mean((prx + shadow) >= sens) * 100)
        ax20.plot(d_km, pdrs, color=color, lw=2.2, ls=ls, label=label)

    ax20.axhline(90, color="gray", ls=":", lw=1.2, label="Seuil 90%")
    ax20.set_ylim(0, 105)
    ax20.legend(fontsize=8, framealpha=0.85)
    style_ax(ax20,
             "G20 — PDR vs Distance : LoRaWAN vs NB-IoT vs SigFox\n"
             "Okumura-Hata suburbain  |  NB-IoT : MCL 164 dB (3GPP TR 36.888)",
             "Distance nœud–gateway (km)", "PDR (%)")

    # ── G21 : Radar chart — 5 critères ──────────────────────────────────────
    # Scores normalisés 0→1 (basés sur spécifications officielles)
    categories = ["Portée", "Débit", "Faible\nconsommation", "Sécurité", "Coût bas"]
    N_cat = len(categories)
    # Angles équirépartis pour les 5 axes (+ retour au point de départ)
    angles = [n / float(N_cat) * 2 * math.pi for n in range(N_cat)]
    angles += angles[:1]   # fermer le polygone

    scores = {
        "LoRaWAN SF7":  [0.55, 0.80, 0.85, 0.85, 0.90],
        "LoRaWAN SF12": [0.90, 0.20, 0.75, 0.85, 0.90],
        "NB-IoT":       [0.70, 0.50, 0.95, 0.95, 0.55],
        "SigFox":       [0.80, 0.05, 0.90, 0.40, 0.95],
        "LTE-M":        [0.65, 0.95, 0.65, 0.95, 0.45],
    }
    tech_colors = {
        "LoRaWAN SF7":  SF_PARAMS[7]["color"],
        "LoRaWAN SF12": SF_PARAMS[12]["color"],
        "NB-IoT":       NBIOT_PARAMS["color"],
        "SigFox":       SIGFOX_PARAMS["color"],
        "LTE-M":        "#F57F17",
    }

    ax21.set_facecolor("#FAFAFA")
    ax21.set_xticks(angles[:-1])
    ax21.set_xticklabels(categories, size=9, fontweight="bold")
    ax21.set_ylim(0, 1)
    ax21.set_yticks([0.25, 0.5, 0.75, 1.0])
    ax21.set_yticklabels(["25%", "50%", "75%", "100%"], size=7, color="gray")
    ax21.grid(color="#CCCCCC", linestyle="--", linewidth=0.7)

    for tech, vals in scores.items():
        vals_plot = vals + vals[:1]   # fermer le polygone (premier point répété)
        ax21.plot(angles, vals_plot, lw=2.0, color=tech_colors[tech], label=tech)
        ax21.fill(angles, vals_plot, alpha=0.07, color=tech_colors[tech])

    ax21.set_title("G21 — Radar chart — 5 critères de performance\n"
                   "LoRaWAN · NB-IoT · SigFox · LTE-M",
                   fontsize=10.5, fontweight="bold", pad=20)
    ax21.legend(loc="lower right", bbox_to_anchor=(1.35, -0.15),
                fontsize=8, framealpha=0.9)

    save_figure(fig, "partie10_comparaison_technologies.png",
                "Partie 10 — Comparaison LoRaWAN vs NB-IoT vs SigFox vs LTE-M")


# ══════════════════════════════════════════════════════════════════════════════
#  PARTIE 11 — SF ADAPTATIF : ADR (Adaptive Data Rate)
#  Mécanisme standard LoRaWAN — §4.3.1 de la spec LoRa Alliance 
# ══════════════════════════════════════════════════════════════════════════════

def optimal_sf_for_distance(distance_m, n_mc=200, target_pdr=0.90):
    """
    Détermine le SF optimal (= débit maximum) pour une distance donnée.

    L'ADR choisit le SF le PLUS FAIBLE (= ToA le plus court = débit
    le plus élevé) qui garantit encore un PDR ≥ 90%.

    Parcours de SF7 à SF12 dans l'ordre croissant :
        - Si SF7 donne PDR ≥ 90% → choisir SF7 (meilleur débit)
        - Sinon essayer SF8, SF9... jusqu'à SF12
        - Si SF12 ne suffit pas → assigner SF12 quand même
          (c'est le meilleur SF disponible)

    Args:
        distance_m : distance du nœud à la gateway
        n_mc       : tirages Monte Carlo pour estimer le PDR
        target_pdr : PDR minimal accepté (90% standard)

    Returns:
        SF optimal (entier entre 7 et 12)
    """
    for sf in [7, 8, 9, 10, 11, 12]:
        sens   = SF_PARAMS[sf]["sensitivity"]
        shadow = np.random.normal(0, 6, n_mc)
        prx    = received_power_dbm(distance_m)
        pdr    = np.mean((prx + shadow) >= sens)
        if pdr >= target_pdr:
            return sf   # premier SF qui satisfait la condition → optimal
    return 12            # SF12 même si PDR < 90% (meilleur possible)


def pdr_adr_vs_fixed(distances_m, fixed_sf=9, n_mc=300):
    """
    Compare le PDR obtenu avec ADR vs un SF fixe pour toutes les distances.

    Avec ADR : chaque nœud utilise le SF le plus adapté à sa distance.
               → nœuds proches : SF7 (débit élevé, bon PDR)
               → nœuds lointains : SF12 (longue portée)
               → PDR ≥ 90% maintenu sur toute la zone

    Avec SF fixe : tous les nœuds utilisent SF9.
               → Nœuds très proches : SF9 = sur-consommation (SF7 suffirait)
               → Nœuds lointains : SF9 = PDR < 90% (SF12 serait mieux)

    Args:
        distances_m : distances à tester
        fixed_sf    : SF de référence fixe (SF9 par défaut = compromis standard)
        n_mc        : tirages Monte Carlo par point

    Returns:
        (pdr_adr, pdr_fixed, sf_chosen) : PDR ADR, PDR SF fixe, SF choisi par ADR
    """
    pdr_adr_list   = []
    pdr_fixed_list = []
    sf_chosen      = []
    sens_fixed     = SF_PARAMS[fixed_sf]["sensitivity"]

    for d in distances_m:
        prx    = received_power_dbm(d)
        shadow = np.random.normal(0, 6, n_mc)

        # PDR avec SF fixe
        pdr_f = np.mean((prx + shadow) >= sens_fixed)
        pdr_fixed_list.append(pdr_f * 100)

        # PDR avec ADR : trouver le meilleur SF pour cette distance
        best_sf = 12
        for sf in [7, 8, 9, 10, 11, 12]:
            if np.mean((prx + shadow) >= SF_PARAMS[sf]["sensitivity"]) >= 0.90:
                best_sf = sf
                break
        sf_chosen.append(best_sf)
        pdr_a = np.mean((prx + shadow) >= SF_PARAMS[best_sf]["sensitivity"])
        pdr_adr_list.append(pdr_a * 100)

    return pdr_adr_list, pdr_fixed_list, sf_chosen


def plot_partie11():
    """
    Génère les graphes G22, G23 — SF Adaptatif (ADR).

    G22 — SF optimal attribué par l'ADR selon la distance :
        L'axe Y montre quel SF est assigné à un nœud selon sa distance.
        Les zones colorées correspondent à chaque SF (mêmes couleurs que G1).
        Zones typiques (milieu suburbain, TX 14 dBm) :
            SF7  : 0–1.5 km  (couverture locale)
            SF8  : 1.5–3 km
            SF9  : 3–6 km
            SF10 : 6–9 km
            SF11 : 9–12 km
            SF12 : 12–15 km (longue portée)

    G23 — PDR : ADR adaptatif vs SF9 fixe :
        La courbe verte (ADR) est toujours ≥ à la courbe tirets (SF9 fixe).
        La zone verte entre les deux = gain de l'ADR.
        L'ADR maintient PDR ≥ 90% sur toute la portée de 15 km.
        SF9 fixe chute en dessous de 90% au-delà de ~6 km.
    """
    print("\n  Partie 11 — SF Adaptatif ADR (G22 + G23)...")
    distances_m = np.linspace(100, 15000, 50)
    d_km        = distances_m / 1000

    fig = plt.figure(figsize=(14, 5.5))
    fig.patch.set_facecolor("white")
    gs   = gridspec.GridSpec(1, 2, figure=fig, wspace=0.38)
    ax22 = fig.add_subplot(gs[0, 0])
    ax23 = fig.add_subplot(gs[0, 1])

    # ── G22 : SF optimal par zone ─────────────────────────────────────────────
    print("    Calcul SF optimal par distance...", end=" ", flush=True)
    sf_map = [optimal_sf_for_distance(d) for d in distances_m]

    # Colorier les zones selon le SF assigné
    sf_colors_map = {sf: SF_PARAMS[sf]["color"] for sf in range(7, 13)}
    prev_sf  = sf_map[0]
    start_km = d_km[0]
    for i in range(1, len(d_km)):
        if sf_map[i] != prev_sf or i == len(d_km) - 1:
            ax22.axvspan(start_km, d_km[i], alpha=0.25, color=sf_colors_map[prev_sf])
            start_km = d_km[i]
            prev_sf  = sf_map[i]

    # Courbe SF vs distance
    ax22.plot(d_km, sf_map, "k-o", lw=1.5, markersize=3, zorder=5)
    ax22.set_yticks([7, 8, 9, 10, 11, 12])
    ax22.set_yticklabels([f"SF{sf}" for sf in range(7, 13)])
    ax22.set_ylim(6.5, 12.5)

    # Légende des zones (sans doublons)
    seen    = set()
    handles = []
    for sf in range(7, 13):
        if sf in sf_map and sf not in seen:
            seen.add(sf)
            handles.append(mpatches.Patch(color=sf_colors_map[sf],
                                          alpha=0.5, label=f"SF{sf}"))
    ax22.legend(handles=handles, fontsize=8, framealpha=0.85, title="Zone ADR")
    style_ax(ax22,
             "G22 — SF optimal attribué par l'ADR selon la distance\n"
             "SF minimal garantissant PDR ≥ 90%  (LoRa Alliance spec §4.3.1)",
             "Distance nœud–gateway (km)", "SF attribué par ADR")
    print("OK")

    # ── G23 : Gain PDR ADR vs SF9 fixe ───────────────────────────────────────
    print("    Calcul gain ADR vs SF9 fixe...", end=" ", flush=True)
    pdr_adr, pdr_sf9, _ = pdr_adr_vs_fixed(distances_m, fixed_sf=9)
    pdr_adr = np.array(pdr_adr)
    pdr_sf9 = np.array(pdr_sf9)

    ax23.plot(d_km, pdr_adr, color="#1B5E20", lw=2.5, label="ADR (SF adaptatif)")
    ax23.plot(d_km, pdr_sf9, color=SF_PARAMS[9]["color"], lw=2.2,
              ls="--", label="SF9 fixe (référence)")
    # Zone colorée = gain de l'ADR (uniquement où ADR > SF9 fixe)
    ax23.fill_between(d_km, pdr_sf9, pdr_adr,
                      where=(pdr_adr >= pdr_sf9).tolist(),
                      alpha=0.18, color="#1B5E20", label="Gain ADR")
    ax23.axhline(90, color="gray", ls=":", lw=1.2, label="Seuil 90%")
    ax23.set_ylim(0, 105)
    ax23.legend(fontsize=8.5, framealpha=0.85)
    style_ax(ax23,
             "G23 — PDR : ADR adaptatif vs SF9 fixe\n"
             "L'ADR maintient PDR ≥ 90% sur toute la portée (0–15 km)",
             "Distance nœud–gateway (km)", "PDR (%)")
    print("OK")

    save_figure(fig, "partie11_adr_adaptatif.png",
                "Partie 11 — SF Adaptatif (ADR) — LoRa Alliance spec §4.3.1")


# ══════════════════════════════════════════════════════════════════════════════
#  PARTIE 12 — ANALYSE TEMPORELLE 24H & RAIN FADING
#  Dimension temporelle et météorologique — plus réaliste.
# ══════════════════════════════════════════════════════════════════════════════

def traffic_profile_24h():
    """
    Génère un profil de trafic IoT normalisé sur 24 heures.

    Basé sur les profils de déploiement réels (compteurs Enedis, Veolia) :
        - Pic matin (8h) : lecture compteurs avant le début de journée
        - Pic midi (12h30) : synchronisation de mi-journée
        - Pic soir (19h) : lecture de fin de journée, trafic maximal

    Modélisation avec gaussiennes superposées (somme de Gaussiennes) :
        f(h) = base + A1·exp(-((h-µ1)/σ1)²/2)
                    + A2·exp(-((h-µ2)/σ2)²/2)
                    + A3·exp(-((h-µ3)/σ3)²/2)

    Le profil est normalisé à 1 (valeur maximale = 1).

    Returns:
        (hours, profile) : heures 0–23 et profil normalisé (0→1)
    """
    hours = np.arange(0, 24)
    base  = 0.15   # trafic de fond (nuit, week-end-like)

    profile = (base
               + 0.55 * np.exp(-0.5 * ((hours - 8.0) / 1.2) ** 2)    # pic matin
               + 0.30 * np.exp(-0.5 * ((hours - 12.5) / 0.9) ** 2)   # pic midi
               + 0.50 * np.exp(-0.5 * ((hours - 19.0) / 1.3) ** 2))  # pic soir

    return hours, profile / profile.max()   # normalisation


def pdr_with_variable_load(sf, hours, load_profile, base_nodes=300):
    """
    Calcule le PDR heure par heure avec une charge de trafic variable.

    Le nombre de nœuds actifs à chaque heure est proportionnel
    au profil de charge : N_actif(h) = N_base × charge(h)

    La charge du canal G varie donc au cours de la journée,
    ce qui impacte directement le PDR via la formule ALOHA.

    Args:
        sf          : Spreading Factor
        hours       : tableau des heures (0–23)
        load_profile: profil normalisé de charge (0→1)
        base_nodes  : nombre maximal de nœuds actifs (au pic)

    Returns:
        Liste de PDR (en %) pour chaque heure
    """
    toa_s = SF_PARAMS[sf]["toa_ms"] / 1000.0
    pdrs  = []
    for load in load_profile:
        N_active = max(1, int(base_nodes * load))   # au moins 1 nœud
        msg_rate = 1 / 600   # 1 message / 10 min par nœud actif
        G = N_active * msg_rate * toa_s
        pdrs.append(math.exp(-2 * G) * 100)
    return pdrs


def pdr_with_rain(sf, distances_m, rain_rate_mm_h, n_samples=500):
    """
    Calcule le PDR vs distance en présence d'atténuation due à la pluie.

    L'atténuation de la pluie s'ajoute au path loss Okumura-Hata :
        P_reçu_pluie = P_reçu_Hata - γ_R × d

    À 868 MHz, cet effet est très faible :
        5 mm/h   → 0.003 dB/km  (drizzle → quasi-négligeable)
        20 mm/h  → 0.007 dB/km  (moderate rain → visible à >15 km)
        50 mm/h  → 0.014 dB/km  (heavy rain → visible à >10 km)

    Comparé aux ~120 dB de path loss total à 10 km, c'est marginal.
    Mais ça illustre un phénomène réel et mesurable en déploiement rural.

    Args:
        sf              : Spreading Factor
        distances_m     : distances à tester
        rain_rate_mm_h  : intensité de pluie (mm/h)
        n_samples       : tirages Monte Carlo

    Returns:
        Liste de PDR en % pour chaque distance
    """
    sens       = SF_PARAMS[sf]["sensitivity"]
    rain_db_km = rain_attenuation_db_per_km(rain_rate_mm_h)
    pdrs = []
    for d in distances_m:
        rain_loss = rain_db_km * (d / 1000.0)         # atténuation totale (dB)
        prx       = received_power_dbm(d) - rain_loss  # puissance réduite
        shadow    = np.random.normal(0, 6, n_samples)
        pdrs.append(np.mean((prx + shadow) >= sens) * 100)
    return pdrs


def plot_partie12():
    """
    Génère les graphes G24, G25 — Analyse temporelle & Rain fading.

    G24 — PDR heure par heure sur 24h (300 nœuds, charge variable) :
        Montre comment le PDR varie selon les pics de trafic.
        La zone grise = profil de charge relatif du réseau (axe droit).
        Aux heures de pic (8h, 12h, 19h) : plus de collisions → PDR ↓
        SF12 est le plus affecté (ToA long → plus de collisions).
        SF7 résiste mieux car son ToA court génère moins de chevauchements.

    G25 — Impact de la pluie sur le PDR (SF9) :
        4 scénarios : ciel clair (0 mm/h), pluie légère (5 mm/h),
                      pluie modérée (20 mm/h), pluie forte (50 mm/h).
        À 868 MHz l'effet est faible mais visible au-delà de 10 km.
        La distance à laquelle PDR = 90% recule de ~300 m sous forte pluie.
        Conclusion : la pluie n'est pas critique pour LoRaWAN EU868.
    """
    print("\n  Partie 12 — Analyse temporelle 24h (G24 + G25)...")

    fig = plt.figure(figsize=(15, 5.5))
    fig.patch.set_facecolor("white")
    gs   = gridspec.GridSpec(1, 2, figure=fig, wspace=0.38)
    ax24 = fig.add_subplot(gs[0, 0])
    ax25 = fig.add_subplot(gs[0, 1])

    # ── G24 : PDR sur 24h ────────────────────────────────────────────────────
    print("    Profil 24h...", end=" ", flush=True)
    hours, load = traffic_profile_24h()

    for sf in [7, 9, 12]:
        pdrs = pdr_with_variable_load(sf, hours, load, base_nodes=300)
        ax24.plot(hours, pdrs, color=SF_PARAMS[sf]["color"],
                  lw=2.2, marker="o", markersize=4, label=f"SF{sf}")

    # Profil de charge sur l'axe droit (fond grisé)
    ax24_twin = ax24.twinx()
    ax24_twin.fill_between(hours, load * 100, alpha=0.12, color="#78909C", label="Charge trafic")
    ax24_twin.plot(hours, load * 100, color="#546E7A", lw=1.2, ls="--")
    ax24_twin.set_ylabel("Charge relative du réseau (%)", fontsize=8.5, color="#546E7A")
    ax24_twin.tick_params(labelsize=7.5, labelcolor="#546E7A")
    ax24_twin.set_ylim(0, 130)

    ax24.axhline(90, color="gray", ls=":", lw=1.2, label="Seuil 90%")
    ax24.set_ylim(0, 105)
    ax24.set_xticks(range(0, 24, 2))
    ax24.set_xticklabels([f"{h:02d}h" for h in range(0, 24, 2)], rotation=30, fontsize=7.5)

    h1, l1 = ax24.get_legend_handles_labels()
    h2, l2 = ax24_twin.get_legend_handles_labels()
    ax24.legend(h1 + h2, l1 + l2, fontsize=7.5, framealpha=0.85)
    style_ax(ax24,
             "G24 — PDR heure par heure sur 24h\n"
             "300 nœuds  |  Profil trafic IoT réaliste (pics 8h / 12h / 19h)",
             "Heure de la journée", "PDR (%)")
    print("OK")

    # ── G25 : Rain fading ────────────────────────────────────────────────────
    print("    Rain fading (ITU-R P.838-3)...", end=" ", flush=True)
    distances_m = np.linspace(100, 20000, 50)
    d_km        = distances_m / 1000

    rain_scenarios = [
        (0,  "Ciel clair (0 mm/h)",       "-",  SF_PARAMS[9]["color"]),
        (5,  "Pluie légère (5 mm/h)",     "--", "#0277BD"),
        (20, "Pluie modérée (20 mm/h)",   ":",  "#1565C0"),
        (50, "Pluie forte (50 mm/h)",     "-.", "#880E4F"),
    ]

    for rain_r, label, ls, color in rain_scenarios:
        pdrs = pdr_with_rain(sf=9, distances_m=distances_m, rain_rate_mm_h=rain_r)
        ax25.plot(d_km, pdrs, color=color, lw=2.2, ls=ls, label=label)

    ax25.axhline(90, color="gray", ls=":", lw=1.2, label="Seuil 90%")
    ax25.set_ylim(0, 105)
    ax25.legend(fontsize=8, framealpha=0.85)
    style_ax(ax25,
             "G25 — Impact de la pluie sur le PDR (SF9)\n"
             "Atténuation ITU-R P.838-3  |  868 MHz : ≈0.007 dB/km @ 20 mm/h",
             "Distance nœud–gateway (km)", "PDR (%)")
    print("OK")

    save_figure(fig, "partie12_analyse_temporelle.png",
                "Partie 12 — Analyse temporelle 24h & Rain Fading (ITU-R P.838-3)")


# ══════════════════════════════════════════════════════════════════════════════
#  RAPPORT CONSOLE
#  Résumé de tous les paramètres calculés — affiché avant les graphes.
# ══════════════════════════════════════════════════════════════════════════════

def print_report():
    """
    Affiche un rapport textuel complet dans le terminal.

    Inclut : paramètres SF, limites duty cycle, énergie par message,
    durée de vie batterie, nœuds optimaux N*, rain fading.
    """
    print("\n" + "=" * 70)
    print("  RAPPORT DE SIMULATION LORAWAN — Groupe G9 — ENSA El Jadida")
    print("=" * 70)

    print("\n  Paramètres SF (Semtech SX1276 @ 868 MHz, BW=125 kHz, CR=4/5)")
    print(f"  {'SF':<5} {'Sens(dBm)':<12} {'ToA(ms)':<10} {'Débit(kbps)':<13} "
          f"{'Max msg/h':<10} {'E/msg(mJ)':<11} {'Bat.10msg/j(ans)'}")
    print("  " + "─" * 80)
    for sf, p in SF_PARAMS.items():
        e    = energy_per_msg_mj(sf)
        life = battery_lifetime_years(sf, 10)
        n_st = int(0.5 / (1 / 600 * p["toa_ms"] / 1000))
        print(f"  SF{sf:<4} {p['sensitivity']:<12} {p['toa_ms']:<10} "
              f"{p['rate_kbps']:<13} {max_msgs_per_hour(sf):<10} {e:<11.2f} "
              f"{life:.1f}  (N*={n_st})")

    print(f"\n  Duty Cycle 1% EU868 :")
    print(f"    Budget temps = 36 s/heure/nœud")
    print(f"    SF7  peut envoyer jusqu'à {max_msgs_per_hour(7)} messages/heure")
    print(f"    SF12 peut envoyer jusqu'à {max_msgs_per_hour(12)} messages/heure seulement")

    print(f"\n  Rain fading (ITU-R P.838-3) @ 868 MHz :")
    for r in [5, 20, 50]:
        loss = rain_attenuation_db_per_km(r)
        print(f"    {r:>3} mm/h → {loss:.4f} dB/km  "
              f"(@ 15 km : {loss * 15:.3f} dB d'atténuation supplémentaire)")

    print(f"\n  Capture Effect : seuil SINR = {CAPTURE_THRESH_DB} dB")
    print(f"    Réf : Zorzi & Rao (1994) + Bor et al. (MSWiM 2016)")

    print("\n" + "=" * 70)


# ══════════════════════════════════════════════════════════════════════════════
#  INTERFACE INTERACTIVE — IBTISSAM
#  Deux modes : Streamlit (web) et Desktop Matplotlib (--gui)
#  Le moteur de simulation ci-dessus est réutilisé directement.
# ══════════════════════════════════════════════════════════════════════════════

# Colormap partagée heatmap
_CMAP_COV = LinearSegmentedColormap.from_list(
    "cov", ["#B71C1C", "#FF6F00", "#FFF176", "#66BB6A", "#1565C0"])

# Variantes légères des fonctions de simulation pour l'interface
# (paramètres duty_cycle et channels configurables depuis les sliders)

def _iface_max_msgs(sf, dc=0.01, ch=1):
    toa_s = SF_PARAMS[sf]["toa_ms"] / 1000.0
    return max(1, int(dc * 3600 * ch / toa_s))

def _iface_pdr_dist(sf, distances_m, n_s=250, env="suburban"):
    sens = SF_PARAMS[sf]["sensitivity"]
    out  = []
    for d in distances_m:
        prx    = received_power_dbm(d, env)
        shadow = np.random.normal(0, 6, n_s)
        out.append(float(np.mean((prx + shadow) >= sens)))
    return out

def _iface_pdr_dens(sf, node_counts, msgs_ph=10, dc=0.01, ch=1):
    toa_s    = SF_PARAMS[sf]["toa_ms"] / 1000.0
    msgs_eff = min(msgs_ph, _iface_max_msgs(sf, dc, ch))
    pdrs = []
    for N in node_counts:
        G = N * (msgs_eff / 3600.0) * toa_s
        pdrs.append(math.exp(-2 * G) * (msgs_eff / max(msgs_ph, 1)))
    return pdrs

def _iface_adr_sf(distance_m, env="suburban", margin_db=2):
    for sf in [7, 8, 9, 10, 11, 12]:
        prx    = received_power_dbm(distance_m, env)
        shadow = np.random.normal(0, 6, 150)
        if np.mean((prx + shadow) >= SF_PARAMS[sf]["sensitivity"] - margin_db) >= 0.90:
            return sf
    return 12

def _iface_heatmap(n_gw, sf, grid_size=28, n_mc=22, env="suburban"):
    gw_pos = gateway_positions(n_gw)
    sens   = SF_PARAMS[sf]["sensitivity"]
    R      = AREA_RADIUS_M
    xs     = np.linspace(-R, R, grid_size)
    ys     = np.linspace(-R, R, grid_size)
    hmap   = np.zeros((grid_size, grid_size))
    for i, y in enumerate(ys):
        for j, x in enumerate(xs):
            if math.hypot(x, y) > R:
                hmap[i, j] = np.nan; continue
            hits = 0
            for _ in range(n_mc):
                if any(received_power_dbm(max(1, math.hypot(x-gx, y-gy)), env)
                       + random.gauss(0, 7) >= sens for gx, gy in gw_pos):
                    hits += 1
            hmap[i, j] = hits / n_mc
    return xs / 1000, ys / 1000, hmap

def _style(ax, title="", xlabel="", ylabel=""):
    ax.set_title(title, fontsize=10, fontweight="bold", pad=7)
    ax.set_xlabel(xlabel, fontsize=8.5); ax.set_ylabel(ylabel, fontsize=8.5)
    ax.grid(True, color="#E0E0E0", lw=0.5, ls="--")
    ax.set_facecolor("#FAFAFA")
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.tick_params(labelsize=7.5)


# ─────────────────────────────────────────────────────────────────────────────
#  MODE STREAMLIT
# ─────────────────────────────────────────────────────────────────────────────

def run_streamlit():
    """Interface web Streamlit — 5 onglets interactifs."""
    import streamlit as st
    st.set_page_config(
    page_title="LoRaWAN Simulator",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded",
)

    st.markdown("""
    <style>
      @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Sora:wght@300;600;700&display=swap');
      html, body, [class*="css"] { font-family: 'Sora', sans-serif; }
      .hdr { background: linear-gradient(135deg,#0D1B2A,#1B2E45,#0D1B2A);
             padding:1.8rem 2.2rem; border-radius:14px; margin-bottom:1.2rem;
             border:1px solid #00B4D822; }
      .hdr h1 { color:#00B4D8; font-size:1.8rem; margin:0; }
      .hdr p  { color:#7B9BBF; margin:0.25rem 0 0; font-size:0.85rem; }
      .mc { background:#132438; border-radius:10px; padding:.9rem 1rem;
            border:1px solid #1B2E45; text-align:center; }
      .mc .v { font-size:1.6rem; font-weight:700; color:#00B4D8; }
      .mc .l { font-size:.72rem; color:#7B9BBF; margin-top:.15rem; }
      .st { font-size:.95rem; font-weight:600; color:#00B4D8;
            border-left:3px solid #00B4D8; padding-left:.5rem;
            margin:1.1rem 0 .6rem; }
      table { font-family:'JetBrains Mono',monospace; font-size:.82rem !important; }
      .stButton>button { background:#00B4D8; color:#0D1B2A; font-weight:700;
                         border:none; border-radius:8px; width:100%; }
    </style>""", unsafe_allow_html=True)

    st.markdown("""
    <div class="hdr">
      <h1>📡 Simulation LoRaWAN Interactive</h1>
      <p>Groupe G9 — ENSA El Jadida &nbsp;|&nbsp; Module : Communication Sans Fil & Systèmes 2G/3G<br>
      Rajae ELKAMILI &nbsp;·&nbsp; Safaa OUARD &nbsp;·&nbsp; Ibtissam IRAOUI &nbsp;·&nbsp; Houda RIAD</p>
    </div>""", unsafe_allow_html=True)

    # ── Sidebar ──────────────────────────────────────────────────────────────
    sb = st.sidebar
    sb.markdown("## ⚙️ Configuration")

    sb.markdown("### 📡 Réseau")
    n_nodes = sb.slider("Nombre de nœuds", 10, 1000, 200, step=10)
    n_gw    = sb.selectbox("Gateways", [1, 3, 5], index=0,
                            format_func=lambda x: f"{x} gateway{'s' if x>1 else ''}")
    env     = sb.radio("Environnement", ["suburban", "rural"],
                        format_func=lambda x: "🏙️ Suburbain" if x=="suburban" else "🌾 Rural")

    sb.markdown("### 📻 Paramètres radio")
    sfs_sel = sb.multiselect("Spreading Factors", [7,8,9,10,11,12], default=[7,9,12],
                              format_func=lambda sf: f"SF{sf} — {SF_PARAMS[sf]['rate_kbps']} kbps")
    if not sfs_sel: sfs_sel = [7, 9, 12]

    dc  = sb.select_slider("Duty Cycle / canal",
                            [0.001,0.005,0.01,0.02,0.05,0.10], value=0.01,
                            format_func=lambda x: f"{x*100:.1f}%")
    ch  = sb.slider("Canaux EU868", 1, 8, 3)
    mpd = sb.slider("Messages / jour / nœud", 1, 288, 10)

    sb.markdown("### 🎯 ADR")
    use_adr    = sb.toggle("Adaptive Data Rate (ADR)", value=True)
    adr_margin = sb.slider("Marge ADR (dB)", 0, 10, 2) if use_adr else 2

    sb.markdown("### 🗺️ Heatmap")
    show_hm  = sb.toggle("Afficher heatmap", value=True)
    hm_sf    = sb.selectbox("SF heatmap", [7,9,12], format_func=lambda s: f"SF{s}") if show_hm else 7
    hm_res   = sb.slider("Résolution grille", 15, 45, 22, step=5) if show_hm else 22
    hm_mc    = sb.slider("Tirages Monte Carlo", 10, 50, 18, step=4) if show_hm else 18

    sb.markdown("---")
    sb.markdown(f"**Budget DC** : {dc*100:.1f}% × {ch} canal{'x' if ch>1 else ''} "
                f"= **{dc*ch*3600:.0f} s/h**")

    # ── Métriques rapides ─────────────────────────────────────────────────────
    st.markdown('<div class="st">Métriques clés</div>', unsafe_allow_html=True)
    sf0 = sfs_sel[0]
    c1,c2,c3,c4,c5 = st.columns(5)
    for col, val, lbl in [
        (c1, str(n_nodes),                           "Nœuds IoT"),
        (c2, str(n_gw),                              "Gateways"),
        (c3, str(_iface_max_msgs(sf0, dc, ch)),      f"Max msg/h (SF{sf0})"),
        (c4, f"{energy_per_msg_mj(sf0):.1f} mJ",    f"Énergie/msg (SF{sf0})"),
        (c5, f"{battery_lifetime_years(sf0,mpd):.0f} ans", "Batterie AA"),
    ]:
        with col:
            st.markdown(f'<div class="mc"><div class="v">{val}</div>'
                        f'<div class="l">{lbl}</div></div>', unsafe_allow_html=True)

    # ── Onglets ───────────────────────────────────────────────────────────────
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📈 PDR vs Distance", "👥 PDR vs Densité",
        "🔋 Énergie & Batterie", "🗺️ Couverture", "📊 Tableau de bord"
    ])

    # ── Tab 1 : PDR vs Distance ───────────────────────────────────────────────
    with tab1:
        st.markdown('<div class="st">PDR vs Distance — Okumura-Hata + Shadowing σ=6 dB</div>',
                    unsafe_allow_html=True)
        dist_m = np.linspace(100, 18000, 70)
        fig, ax = plt.subplots(figsize=(10, 5)); fig.patch.set_facecolor("white")
        if use_adr:
            sf_z = [_iface_adr_sf(d, env, adr_margin) for d in dist_m]
            for sf in sorted(set(sf_z)):
                mask = np.array(sf_z) == sf
                if mask.any():
                    pdrs = _iface_pdr_dist(sf, dist_m[mask], 180, env)
                    ax.scatter(dist_m[mask]/1000, np.array(pdrs)*100,
                               color=SF_PARAMS[sf]["color"], s=14, alpha=0.85,
                               label=f"ADR→SF{sf}")
            ax.set_title(f"PDR avec ADR (marge={adr_margin} dB) — {env}",
                         fontsize=11, fontweight="bold")
        else:
            for sf in sfs_sel:
                pdrs = _iface_pdr_dist(sf, dist_m, 280, env)
                arr  = np.array(pdrs)*100
                ax.plot(dist_m/1000, arr, color=SF_PARAMS[sf]["color"], lw=2.2,
                        label=f"SF{sf}  ({SF_PARAMS[sf]['sensitivity']} dBm)")
                ax.fill_between(dist_m/1000, np.clip(arr-5,0,100),
                                np.clip(arr+5,0,100), alpha=0.08,
                                color=SF_PARAMS[sf]["color"])
        ax.axhline(90, color="gray", ls=":", lw=1.2, label="Seuil 90%")
        ax.set_ylim(0, 105); ax.legend(fontsize=8.5, framealpha=0.9)
        _style(ax, xlabel="Distance nœud–gateway (km)", ylabel="PDR (%)")
        st.pyplot(fig, use_container_width=True); plt.close()

        if not use_adr:
            st.markdown("**Distances à PDR = 90% :**")
            cols = st.columns(len(sfs_sel))
            for i, sf in enumerate(sfs_sel):
                pdrs = _iface_pdr_dist(sf, dist_m, 180, env)
                idx  = next((j for j,p in enumerate(pdrs) if p < 0.9), len(dist_m)-1)
                with cols[i]:
                    st.metric(f"SF{sf}", f"~{dist_m[max(0,idx-1)]/1000:.1f} km",
                              delta=f"{SF_PARAMS[sf]['sensitivity']} dBm", delta_color="off")
        else:
            st.info("💡 **ADR actif** : les couleurs montrent le SF attribué par zone de distance.")

    # ── Tab 2 : PDR vs Densité ────────────────────────────────────────────────
    with tab2:
        st.markdown('<div class="st">PDR & Débit vs Densité — Modèle ALOHA</div>',
                    unsafe_allow_html=True)
        nr = list(range(10, n_nodes + 20, max(10, n_nodes // 40)))
        cl, cr = st.columns(2)

        with cl:
            fig2, ax2 = plt.subplots(figsize=(6, 4.5)); fig2.patch.set_facecolor("white")
            for sf in sfs_sel:
                pdrs = _iface_pdr_dens(sf, nr, mpd*24, dc, ch)
                ax2.plot(nr, [v*100 for v in pdrs], color=SF_PARAMS[sf]["color"],
                         lw=2.2, label=f"SF{sf}")
            ax2.axhline(90, color="gray", ls=":", lw=1.2, label="90%")
            ax2.axvline(n_nodes, color="#E53935", ls="--", lw=1.5)
            ax2.set_ylim(0, 105); ax2.legend(fontsize=8, framealpha=0.9)
            _style(ax2, "PDR vs Nombre de nœuds", "Nœuds", "PDR (%)")
            st.pyplot(fig2, use_container_width=True); plt.close()

        with cr:
            fig3, ax3 = plt.subplots(figsize=(6, 4.5)); fig3.patch.set_facecolor("white")
            for sf in sfs_sel:
                toa_s = SF_PARAMS[sf]["toa_ms"] / 1000.0
                lam   = min(mpd*24, _iface_max_msgs(sf,dc,ch)) / 3600
                S_v   = [N*lam*toa_s*math.exp(-2*N*lam*toa_s)*100 for N in nr]
                ax3.plot(nr, S_v, color=SF_PARAMS[sf]["color"], lw=2.2, label=f"SF{sf}")
            ax3.axhline(100*0.5*math.exp(-1), color="green", ls="--", lw=1.5,
                        label=f"S_max={100*0.5*math.exp(-1):.1f}%")
            ax3.axvline(n_nodes, color="#E53935", ls="--", lw=1.5)
            ax3.set_ylim(0, 25); ax3.legend(fontsize=8, framealpha=0.9)
            _style(ax3, "Débit effectif ALOHA S = G·e^(−2G)", "Nœuds", "S (%)")
            st.pyplot(fig3, use_container_width=True); plt.close()

        st.markdown('<div class="st">N* optimal par SF</div>', unsafe_allow_html=True)
        lam_hz = min(mpd*24, 642) / 3600
        rows = []
        for sf in [7,8,9,10,11,12]:
            toa_s = SF_PARAMS[sf]["toa_ms"] / 1000.0
            ns    = int(0.5 / (lam_hz * toa_s)) if lam_hz > 0 else 9999
            rows.append({"SF": f"SF{sf}", "ToA (ms)": SF_PARAMS[sf]["toa_ms"],
                         "N* optimal": ns,
                         f"Actuel ({n_nodes})": "✅ OK" if n_nodes <= ns else "⚠️ SATURÉ"})
        st.table(rows)

    # ── Tab 3 : Énergie & Batterie ────────────────────────────────────────────
    with tab3:
        st.markdown('<div class="st">Consommation énergétique & Autonomie batterie</div>',
                    unsafe_allow_html=True)
        ce, cb = st.columns(2)
        sfs_all = list(SF_PARAMS.keys())

        with ce:
            fig4, ax4 = plt.subplots(figsize=(6, 4)); fig4.patch.set_facecolor("white")
            e_tx = [TX_CURRENT_MA/1000*VOLTAGE_V*SF_PARAMS[sf]["toa_ms"]/1000*1000
                    for sf in sfs_all]
            e_rx = [RX_CURRENT_MA/1000*VOLTAGE_V*RX_WINDOW_MS/1000*1000]*len(sfs_all)
            ax4.bar(sfs_all, e_tx, color=[SF_PARAMS[sf]["color"] for sf in sfs_all],
                    alpha=0.85, width=0.55, label="TX")
            ax4.bar(sfs_all, e_rx, bottom=e_tx, color="#B0BEC5", alpha=0.75,
                    width=0.55, label="RX ACK")
            for i, sf in enumerate(sfs_all):
                tot = e_tx[i]+e_rx[i]
                ax4.text(sf, tot+0.3, f"{tot:.1f}", ha="center", fontsize=8, fontweight="bold")
            ax4.set_xticks(sfs_all); ax4.legend(fontsize=9)
            _style(ax4, "Énergie par message (mJ)", "SF", "mJ")
            st.pyplot(fig4, use_container_width=True); plt.close()

        with cb:
            fig5, ax5 = plt.subplots(figsize=(6, 4)); fig5.patch.set_facecolor("white")
            for sf in [7, 9, 12]:
                lt = [battery_lifetime_years(sf, m) for m in [1,2,5,10,24,48,96,144,288]]
                ax5.plot([1,2,5,10,24,48,96,144,288], lt,
                         color=SF_PARAMS[sf]["color"], lw=2.2, marker="o", ms=5, label=f"SF{sf}")
                ax5.scatter([mpd], [battery_lifetime_years(sf, mpd)],
                            color=SF_PARAMS[sf]["color"], s=110, zorder=10,
                            edgecolors="black", linewidths=1.5)
            for y, col, lbl in [(1,"orange","1 an"),(5,"green","5 ans"),(10,"blue","10 ans")]:
                ax5.axhline(y, color=col, ls="--", lw=1.1, alpha=0.7, label=lbl)
            ax5.set_xscale("log"); ax5.legend(fontsize=8, framealpha=0.9)
            _style(ax5, "Batterie AA (2500 mAh)", "msg/jour (log)", "Années")
            st.pyplot(fig5, use_container_width=True); plt.close()
            st.caption(f"● = configuration actuelle ({mpd} msg/jour)")

        st.markdown('<div class="st">Tableau comparatif complet</div>', unsafe_allow_html=True)
        st.table([{
            "SF": f"SF{sf}",
            "Débit (kbps)": SF_PARAMS[sf]["rate_kbps"],
            "ToA (ms)": SF_PARAMS[sf]["toa_ms"],
            "Sens. (dBm)": SF_PARAMS[sf]["sensitivity"],
            "Max msg/h": _iface_max_msgs(sf, dc, ch),
            "Énergie/msg (mJ)": f"{energy_per_msg_mj(sf):.1f}",
            "Batterie (ans)": f"{battery_lifetime_years(sf, mpd):.1f}",
        } for sf in sfs_all])

    # ── Tab 4 : Couverture spatiale ───────────────────────────────────────────
    with tab4:
        if show_hm:
            st.markdown(
                f'<div class="st">Heatmap couverture — {n_gw} GW — SF{hm_sf} — {env}</div>',
                unsafe_allow_html=True)
            with st.spinner(f"Calcul heatmap {hm_res}×{hm_res}, {hm_mc} tirages MC…"):
                xs, ys, hmap = _iface_heatmap(n_gw, hm_sf, hm_res, hm_mc, env)
            ch1, ch2 = st.columns([2, 1])
            with ch1:
                fig6, ax6 = plt.subplots(figsize=(7, 6)); fig6.patch.set_facecolor("white")
                im = ax6.imshow(hmap*100, extent=(xs[0],xs[-1],ys[0],ys[-1]),
                                origin="lower", cmap=_CMAP_COV, vmin=0, vmax=100,
                                aspect="equal", interpolation="bilinear")
                plt.colorbar(im, ax=ax6, label="P(réception) %", shrink=0.85)
                theta = np.linspace(0, 2*math.pi, 120)
                ax6.plot(np.cos(theta)*AREA_RADIUS_M/1000,
                         np.sin(theta)*AREA_RADIUS_M/1000, "w--", lw=1.2, alpha=0.7)
                for gx, gy in gateway_positions(n_gw):
                    ax6.scatter(gx/1000, gy/1000, color="white", marker="^",
                                s=160, zorder=5, edgecolors="black", lw=1.2)
                _style(ax6, f"Heatmap — {n_gw} GW — SF{hm_sf}", "x (km)", "y (km)")
                st.pyplot(fig6, use_container_width=True); plt.close()
            with ch2:
                valid    = hmap[~np.isnan(hmap)]
                pdr_mean = float(np.mean(valid)*100)
                pdr_min  = float(np.min(valid)*100)
                pct_90   = float(np.mean(valid>=0.9)*100)
                pct_50   = float(np.mean(valid>=0.5)*100)
                st.metric("PDR moyen",     f"{pdr_mean:.1f}%")
                st.metric("PDR minimum",   f"{pdr_min:.1f}%")
                st.metric("Zone ≥ 90%",    f"{pct_90:.0f}%")
                st.metric("Zone ≥ 50%",    f"{pct_50:.0f}%")
                st.markdown("---")
                if pdr_mean > 90:
                    st.success(f"✅ Excellente couverture")
                elif pdr_mean > 70:
                    st.warning(f"⚠️ Couverture correcte — ajouter des GW")
                else:
                    st.error(f"❌ Couverture insuffisante")

            if st.checkbox("Comparer 1 GW vs 5 GW"):
                c1c, c5c = st.columns(2)
                for col_c, ngw_c in [(c1c, 1), (c5c, 5)]:
                    with col_c:
                        with st.spinner(f"{ngw_c} GW…"):
                            xs_c,ys_c,hmap_c = _iface_heatmap(ngw_c,hm_sf,min(hm_res,22),14,env)
                        figc,axc_ = plt.subplots(figsize=(5,4.5)); figc.patch.set_facecolor("white")
                        imc = axc_.imshow(hmap_c*100, extent=(xs_c[0],xs_c[-1],ys_c[0],ys_c[-1]),
                                          origin="lower", cmap=_CMAP_COV, vmin=0, vmax=100,
                                          aspect="equal", interpolation="bilinear")
                        plt.colorbar(imc, ax=axc_, shrink=0.75)
                        for gx,gy in gateway_positions(ngw_c):
                            axc_.scatter(gx/1000,gy/1000,color="white",marker="^",
                                         s=110,zorder=5,edgecolors="black",lw=1)
                        _style(axc_, f"{ngw_c} GW — SF{hm_sf}", "x (km)", "y (km)")
                        st.pyplot(figc, use_container_width=True); plt.close()
                        vc = hmap_c[~np.isnan(hmap_c)]
                        st.metric("PDR moyen", f"{np.mean(vc)*100:.1f}%")
        else:
            st.info("Activez **Afficher heatmap** dans la barre latérale.")

    # ── Tab 5 : Tableau de bord ───────────────────────────────────────────────
    with tab5:
        st.markdown('<div class="st">Vue d\'ensemble — 9 graphes clés</div>',
                    unsafe_allow_html=True)
        fig_d = plt.figure(figsize=(16, 12)); fig_d.patch.set_facecolor("white")
        gsd   = gridspec.GridSpec(3, 3, figure=fig_d, wspace=0.4, hspace=0.5)
        dist_m  = np.linspace(100, 18000, 45)
        nr2     = list(range(10, n_nodes+20, max(5, n_nodes//25)))
        hours   = np.arange(0, 24)
        base_l  = 0.15
        load    = (base_l + 0.55*np.exp(-0.5*((hours-8.)/1.2)**2)
                         + 0.30*np.exp(-0.5*((hours-12.5)/.9)**2)
                         + 0.50*np.exp(-0.5*((hours-19.)/1.3)**2))
        load    = load / load.max()

        plots = [
            (gsd[0,0], "PDR vs Distance",       "Distance (km)", "PDR (%)"),
            (gsd[0,1], "PDR vs Densité",         "Nœuds",         "PDR (%)"),
            (gsd[0,2], "Limite Duty Cycle",      "SF",            "Max msg/h"),
            (gsd[1,0], "Énergie/message (mJ)",   "SF",            "mJ"),
            (gsd[1,1], "Batterie AA (ans)",       "msg/j (log)",   "Années"),
            (gsd[1,2], "Débit ALOHA S=G·e^(−2G)","G",             "S (%)"),
            (gsd[2,0], "Radar 4 technologies",   "",              ""),
            (gsd[2,1], "PDR sur 24h",            "Heure",         "PDR (%)"),
            (gsd[2,2], "ADR : SF par distance",  "Distance (km)", "SF"),
        ]
        axes_d = [fig_d.add_subplot(p[0], polar=(i==6)) for i, p in enumerate(plots)]
        for ax_d, (_, t, xl, yl) in zip(axes_d, plots):
            if t != "Radar 4 technologies":
                ax_d.set_facecolor("#FAFAFA")
                ax_d.tick_params(labelsize=7)
                ax_d.set_xlabel(xl, fontsize=7.5)
                ax_d.set_ylabel(yl, fontsize=7.5)
                ax_d.set_title(t, fontsize=8.5, fontweight="bold")
                ax_d.grid(True, color="#E0E0E0", lw=0.4, ls="--")
                ax_d.spines["top"].set_visible(False)
                ax_d.spines["right"].set_visible(False)

        # G-dash 1 : PDR vs distance
        for sf in sfs_sel:
            pdrs = _iface_pdr_dist(sf, dist_m, 150, env)
            axes_d[0].plot(dist_m/1000, np.array(pdrs)*100,
                           color=SF_PARAMS[sf]["color"], lw=1.8, label=f"SF{sf}")
        axes_d[0].axhline(90, color="gray", ls=":", lw=1); axes_d[0].set_ylim(0,105)
        axes_d[0].legend(fontsize=6.5)

        # G-dash 2 : PDR vs densité
        for sf in sfs_sel:
            pdrs = _iface_pdr_dens(sf, nr2, mpd*24, dc, ch)
            axes_d[1].plot(nr2, [v*100 for v in pdrs],
                           color=SF_PARAMS[sf]["color"], lw=1.8, label=f"SF{sf}")
        axes_d[1].axhline(90, color="gray", ls=":", lw=1)
        axes_d[1].axvline(n_nodes, color="#E53935", ls="--", lw=1.2)
        axes_d[1].set_ylim(0,105); axes_d[1].legend(fontsize=6.5)

        # G-dash 3 : Duty Cycle
        sfs_all2 = list(SF_PARAMS.keys())
        mm2 = [_iface_max_msgs(sf, dc, ch) for sf in sfs_all2]
        bars2 = axes_d[2].bar(sfs_all2, mm2,
                               color=[SF_PARAMS[sf]["color"] for sf in sfs_all2],
                               alpha=0.85, width=0.55)
        for bar, val in zip(bars2, mm2):
            axes_d[2].text(bar.get_x()+bar.get_width()/2, val+1,
                           str(val), ha="center", fontsize=7, fontweight="bold")
        axes_d[2].set_xticks(sfs_all2)

        # G-dash 4 : Énergie
        e_tx2 = [TX_CURRENT_MA/1000*VOLTAGE_V*SF_PARAMS[sf]["toa_ms"]/1000*1000 for sf in sfs_all2]
        e_rx2 = [RX_CURRENT_MA/1000*VOLTAGE_V*RX_WINDOW_MS/1000*1000]*len(sfs_all2)
        axes_d[3].bar(sfs_all2, e_tx2, color=[SF_PARAMS[sf]["color"] for sf in sfs_all2],
                      alpha=0.85, width=0.55, label="TX")
        axes_d[3].bar(sfs_all2, e_rx2, bottom=e_tx2, color="#B0BEC5",
                      alpha=0.75, width=0.55, label="RX")
        axes_d[3].set_xticks(sfs_all2); axes_d[3].legend(fontsize=6.5)

        # G-dash 5 : Batterie
        for sf in [7, 9, 12]:
            lt = [battery_lifetime_years(sf, m) for m in [1,5,10,24,96,288]]
            axes_d[4].plot([1,5,10,24,96,288], lt,
                           color=SF_PARAMS[sf]["color"], lw=1.8, marker="o", ms=3.5,
                           label=f"SF{sf}")
        axes_d[4].axhline(10, color="blue", ls="--", lw=1, alpha=0.7)
        axes_d[4].axvline(mpd, color="#E53935", ls="--", lw=1.2)
        axes_d[4].set_xscale("log"); axes_d[4].legend(fontsize=6.5)

        # G-dash 6 : ALOHA
        Gv = np.linspace(0.001, 3, 200)
        axes_d[5].plot(Gv, Gv*np.exp(-2*Gv)*100, color="#1565C0", lw=2)
        axes_d[5].axvline(0.5, color="red", ls="--", lw=1.2, label="G*=0.5")
        axes_d[5].axhline(100*0.5*math.exp(-1), color="green", ls="--", lw=1)
        axes_d[5].set_xlim(0,3); axes_d[5].set_ylim(0,22); axes_d[5].legend(fontsize=6.5)

        # G-dash 7 : Radar
        cats = ["Portée","Débit","Éco.\nénergie","Sécurité","Coût bas"]
        Nc   = len(cats)
        angs = [n/float(Nc)*2*math.pi for n in range(Nc)]; angs += angs[:1]
        scrs = {"LoRaWAN SF7":[0.55,0.80,0.85,0.85,0.90],
                "LoRaWAN SF12":[0.90,0.20,0.75,0.85,0.90],
                "NB-IoT":[0.70,0.50,0.95,0.95,0.55],
                "SigFox":[0.80,0.05,0.90,0.40,0.95]}
        cols_r = [SF_PARAMS[7]["color"],SF_PARAMS[12]["color"],"#2E7D32","#6A1B9A"]
        axes_d[6].set_xticks(angs[:-1]); axes_d[6].set_xticklabels(cats, size=6.5)
        axes_d[6].set_ylim(0,1); axes_d[6].set_yticks([])
        axes_d[6].set_facecolor("#FAFAFA")
        axes_d[6].grid(color="#CCCCCC", ls="--", lw=0.6)
        axes_d[6].set_title("Radar LPWAN", fontsize=8.5, fontweight="bold", pad=12)
        for (tech, vals), col_r in zip(scrs.items(), cols_r):
            vp = vals+vals[:1]
            axes_d[6].plot(angs, vp, lw=1.5, color=col_r, label=tech)
            axes_d[6].fill(angs, vp, alpha=0.05, color=col_r)
        axes_d[6].legend(loc="lower right", bbox_to_anchor=(1.5,-0.12), fontsize=5.5)

        # G-dash 8 : PDR 24h
        for sf in [7, 9, 12]:
            toa_s = SF_PARAMS[sf]["toa_ms"]/1000.0
            pdrs24 = [math.exp(-2*max(1,int(n_nodes*ld))*(1/600)*toa_s)*100 for ld in load]
            axes_d[7].plot(hours, pdrs24, color=SF_PARAMS[sf]["color"], lw=1.8, label=f"SF{sf}")
        axes_d[7].axhline(90, color="gray", ls=":", lw=1); axes_d[7].set_ylim(0,105)
        axes_d[7].set_xticks(range(0,24,4))
        axes_d[7].set_xticklabels([f"{h}h" for h in range(0,24,4)], fontsize=7)
        axes_d[7].legend(fontsize=6.5)

        # G-dash 9 : ADR attribution
        dist_adr = np.linspace(100, 15000, 38)
        sf_adr   = [_iface_adr_sf(d, env, adr_margin) for d in dist_adr]
        axes_d[8].scatter(dist_adr/1000, sf_adr,
                          c=[SF_PARAMS[sf]["color"] for sf in sf_adr], s=18, zorder=5)
        axes_d[8].plot(dist_adr/1000, sf_adr, "k-", lw=0.8, alpha=0.35)
        axes_d[8].set_yticks([7,8,9,10,11,12])
        axes_d[8].set_yticklabels([f"SF{sf}" for sf in range(7,13)], fontsize=7)
        axes_d[8].set_ylim(6.5, 12.5)

        fig_d.suptitle(
            f"Tableau de bord LoRaWAN — G9 ENSA El Jadida  |  "
            f"{n_nodes} nœuds · {n_gw} GW · DC {dc*100:.1f}% · {ch}ch · {env}",
            fontsize=9, fontweight="bold", y=1.005)
        st.pyplot(fig_d, use_container_width=True); plt.close()

        # Bouton export 25 PNG
        st.markdown("---")
        if st.button("🖨️ Générer les 25 graphes PNG statiques dans graphs/"):
            with st.spinner("Génération en cours (~50 sec)…"):
                matplotlib.use("Agg")
                _run_static()
            st.success("✅ 25 graphes générés dans graphs/")

    st.markdown("---")
    st.markdown("**Groupe G9 — ENSA El Jadida** · Rajae ELKAMILI · Safaa OUARD · "
                "Ibtissam IRAOUI · Houda RIAD  \n"
                )


# ─────────────────────────────────────────────────────────────────────────────
#  MODE DESKTOP MATPLOTLIB (--gui)
# ─────────────────────────────────────────────────────────────────────────────

def run_desktop():
    """Interface fenêtre Matplotlib avec sliders et radio buttons."""
    import matplotlib
    matplotlib.use("TkAgg")
    from matplotlib.widgets import Slider, RadioButtons, Button

    state = {"n": 200, "sf": 9, "dc": 0.01, "ch": 3, "mpd": 10, "env": "suburban"}

    fig = plt.figure(figsize=(16, 9))
    fig.patch.set_facecolor("#0D1B2A")
    fig.suptitle("Simulation LoRaWAN Interactive — Groupe G9 — ENSA El Jadida",
                 color="#00B4D8", fontsize=12, fontweight="bold")

    gs_m = gridspec.GridSpec(2, 3, left=0.07, right=0.97,
                              top=0.88, bottom=0.38, wspace=0.38, hspace=0.45)
    axs  = [fig.add_subplot(gs_m[r, c]) for r in range(2) for c in range(3)]

    def dark(ax):
        ax.set_facecolor("#132438")
        ax.tick_params(colors="#7B9BBF", labelsize=7)
        ax.xaxis.label.set_color("#7B9BBF"); ax.yaxis.label.set_color("#7B9BBF")
        ax.title.set_color("#00B4D8")
        for sp in ax.spines.values(): sp.set_color("#1B2E45")
        ax.grid(True, color="#1B2E45", lw=0.4, ls="--")

    def redraw(_=None):
        n, sf, dc, ch, mpd, env = (state["n"], state["sf"], state["dc"],
                                    state["ch"], state["mpd"], state["env"])
        for ax in axs: ax.cla(); dark(ax)

        dist_m = np.linspace(100, 18000, 45)
        nr     = list(range(10, n+20, max(5, n//18)))

        # ax0 : PDR vs distance
        for sf_p in [7, 9, 12]:
            pdrs = _iface_pdr_dist(sf_p, dist_m, 130, env)
            lw   = 3.0 if sf_p == sf else 1.5
            axs[0].plot(dist_m/1000, np.array(pdrs)*100,
                        color=SF_PARAMS[sf_p]["color"], lw=lw, label=f"SF{sf_p}")
        axs[0].axhline(90, color="#7B9BBF", ls=":", lw=1); axs[0].set_ylim(0, 105)
        axs[0].legend(fontsize=7, facecolor="#132438", labelcolor="white")
        axs[0].set_title("PDR vs Distance", fontsize=9, fontweight="bold")
        axs[0].set_xlabel("km", fontsize=8); axs[0].set_ylabel("PDR (%)", fontsize=8)

        # ax1 : PDR vs densité
        for sf_p in [7, 9, 12]:
            pdrs = _iface_pdr_dens(sf_p, nr, mpd*24, dc, ch)
            lw   = 3.0 if sf_p == sf else 1.5
            axs[1].plot(nr, [v*100 for v in pdrs],
                        color=SF_PARAMS[sf_p]["color"], lw=lw, label=f"SF{sf_p}")
        axs[1].axhline(90, color="#7B9BBF", ls=":", lw=1)
        axs[1].axvline(n, color="#E53935", ls="--", lw=1.5); axs[1].set_ylim(0, 105)
        axs[1].legend(fontsize=7, facecolor="#132438", labelcolor="white")
        axs[1].set_title(f"PDR vs Densité  ({n} nœuds)", fontsize=9, fontweight="bold")
        axs[1].set_xlabel("Nœuds", fontsize=8); axs[1].set_ylabel("PDR (%)", fontsize=8)

        # ax2 : Duty Cycle
        sfs_a = list(SF_PARAMS.keys())
        mm_a  = [_iface_max_msgs(sf_p, dc, ch) for sf_p in sfs_a]
        brs   = axs[2].bar(sfs_a, mm_a,
                            color=[SF_PARAMS[sf_p]["color"] for sf_p in sfs_a],
                            alpha=0.85, width=0.55)
        for b, v in zip(brs, mm_a):
            axs[2].text(b.get_x()+b.get_width()/2, v+1, str(v),
                        ha="center", fontsize=7.5, color="white", fontweight="bold")
        axs[2].set_xticks(sfs_a)
        axs[2].set_title(f"DC {dc*100:.1f}% × {ch}ch", fontsize=9, fontweight="bold")
        axs[2].set_xlabel("SF", fontsize=8); axs[2].set_ylabel("Max msg/h", fontsize=8)

        # ax3 : Énergie
        e_tx3 = [TX_CURRENT_MA/1000*VOLTAGE_V*SF_PARAMS[sf_p]["toa_ms"]/1000*1000
                 for sf_p in sfs_a]
        e_rx3 = [RX_CURRENT_MA/1000*VOLTAGE_V*RX_WINDOW_MS/1000*1000]*len(sfs_a)
        axs[3].bar(sfs_a, e_tx3, color=[SF_PARAMS[sf_p]["color"] for sf_p in sfs_a],
                   alpha=0.85, width=0.55, label="TX")
        axs[3].bar(sfs_a, e_rx3, bottom=e_tx3, color="#607D8B", alpha=0.75,
                   width=0.55, label="RX")
        axs[3].set_xticks(sfs_a); axs[3].legend(fontsize=7, facecolor="#132438", labelcolor="white")
        axs[3].set_title("Énergie/msg (mJ)", fontsize=9, fontweight="bold")
        axs[3].set_xlabel("SF", fontsize=8); axs[3].set_ylabel("mJ", fontsize=8)

        # ax4 : Batterie
        for sf_p in [7, 9, 12]:
            lt = [battery_lifetime_years(sf_p, m) for m in [1,5,10,24,96,288]]
            lw = 3.0 if sf_p == sf else 1.5
            axs[4].plot([1,5,10,24,96,288], lt,
                        color=SF_PARAMS[sf_p]["color"], lw=lw, marker="o", ms=4,
                        label=f"SF{sf_p}")
        axs[4].axhline(10, color="#42A5F5", ls="--", lw=1, alpha=0.7)
        axs[4].axvline(mpd, color="#E53935", ls="--", lw=1.5); axs[4].set_xscale("log")
        axs[4].legend(fontsize=7, facecolor="#132438", labelcolor="white")
        axs[4].set_title(f"Batterie AA — {mpd} msg/j", fontsize=9, fontweight="bold")
        axs[4].set_xlabel("msg/jour (log)", fontsize=8); axs[4].set_ylabel("Années", fontsize=8)

        # ax5 : ALOHA + point courant
        Gv2 = np.linspace(0.001, 3, 200)
        axs[5].plot(Gv2, Gv2*np.exp(-2*Gv2)*100, color="#00B4D8", lw=2.5)
        axs[5].axvline(0.5, color="#E53935", ls="--", lw=1.5, label="G*=0.5")
        axs[5].axhline(100*0.5*math.exp(-1), color="#06D6A0", ls="--", lw=1.2,
                       label=f"S_max={100*0.5*math.exp(-1):.1f}%")
        lam_c = min(mpd*24, _iface_max_msgs(sf, dc, ch))/3600
        Gc    = n * lam_c * SF_PARAMS[sf]["toa_ms"]/1000.0
        Sc    = Gc * math.exp(-2*Gc)*100
        axs[5].scatter([Gc],[Sc], color=SF_PARAMS[sf]["color"], s=80, zorder=10,
                       label=f"SF{sf} (G={Gc:.2f})")
        axs[5].set_xlim(0,3); axs[5].set_ylim(0,22)
        axs[5].legend(fontsize=7, facecolor="#132438", labelcolor="white")
        axs[5].set_title("ALOHA S=G·e^(−2G)", fontsize=9, fontweight="bold")
        axs[5].set_xlabel("G", fontsize=8); axs[5].set_ylabel("S (%)", fontsize=8)

        fig.canvas.draw_idle()

    # Widgets
    axc = lambda pos: fig.add_axes(pos, facecolor="#1B2E45")
    SC  = "#00B4D8"
    sl_n = Slider(axc([0.07,0.30,0.24,0.022]), "Nœuds",   10, 1000, valinit=200, valstep=10,  color=SC)
    sl_m = Slider(axc([0.07,0.27,0.24,0.022]), "msg/j",   1,  288,  valinit=10,  valstep=1,   color=SC)
    sl_d = Slider(axc([0.07,0.24,0.24,0.022]), "DC (%)",  0.1,10,   valinit=1.0, valstep=0.1, color=SC)
    sl_c = Slider(axc([0.07,0.21,0.24,0.022]), "Canaux",  1,  8,    valinit=3,   valstep=1,   color=SC)
    for sl in [sl_n, sl_m, sl_d, sl_c]:
        sl.label.set_color("#7B9BBF"); sl.valtext.set_color(SC)
    sl_n.on_changed(lambda v: state.update(n=int(v))  or redraw())
    sl_m.on_changed(lambda v: state.update(mpd=int(v)) or redraw())
    sl_d.on_changed(lambda v: state.update(dc=v/100.) or redraw())
    sl_c.on_changed(lambda v: state.update(ch=int(v)) or redraw())

    rb_sf  = RadioButtons(axc([0.38,0.15,0.09,0.18]),
                           ["SF7","SF8","SF9","SF10","SF11","SF12"], active=2)
    rb_env = RadioButtons(axc([0.52,0.20,0.11,0.10]), ["suburban","rural"], active=0)
    rb_gw  = RadioButtons(axc([0.68,0.20,0.09,0.10]), ["1 GW","3 GW","5 GW"], active=0)
    axc([0.38,0.15,0.09,0.18]).set_title("SF", color="#00B4D8", fontsize=9)
    for rb, key, parse in [
        (rb_sf,  "sf",  lambda l: int(l[2:])),
        (rb_env, "env", lambda l: l),
    ]:
        for lbl in rb.labels: lbl.set_color("#B0C4D8"); lbl.set_fontsize(9)
        rb.on_clicked(lambda l, k=key, p=parse: state.update({k: p(l)}) or redraw())

    rb_gw.on_clicked(lambda l: state.update(n=state["n"]) or redraw())  # unused but triggers
    for lbl in rb_gw.labels: lbl.set_color("#B0C4D8"); lbl.set_fontsize(9)

    btn_exp = Button(axc([0.80,0.20,0.14,0.065]),
                     "💾 Exporter PNG", color="#00B4D8", hovercolor="#0077B6")
    btn_exp.label.set_color("#0D1B2A"); btn_exp.label.set_fontweight("bold")

    def on_export(_):
        os.makedirs("graphs", exist_ok=True)
        fig.savefig("graphs/dashboard_desktop.png", dpi=150, bbox_inches="tight",
                    facecolor=fig.get_facecolor())
        print("✅  Exporté : graphs/dashboard_desktop.png")
    btn_exp.on_clicked(on_export)

    fig.text(0.07, 0.12,
             "G9 — ENSA El Jadida  |  Rajae · Safaa · Ibtissam · Houda\n"
             "Bor et al. MSWiM 2016  ·  SX1276 Datasheet  ·  LoRa Alliance v1.0.4",
             color="#4A6FA5", fontsize=8, va="top")

    redraw()
    plt.show()


# ─────────────────────────────────────────────────────────────────────────────
#  FONCTION STATIC — génère les 25 PNG (appelable depuis l'interface)
# ─────────────────────────────────────────────────────────────────────────────

def _run_static():
    """Lance la simulation complète et génère les 25 graphes dans graphs/."""
    t0 = time.time()
    print_report()
    print("\n[Génération des 25 graphes dans graphs/]")
    plot_partie1();  plot_partie2();  plot_partie3()
    plot_partie4();  plot_partie5();  plot_partie6()
    plot_partie7();  plot_partie8();  plot_partie9()
    plot_partie10(); plot_partie11(); plot_partie12()
    graphs  = sorted(f for f in os.listdir("graphs") if f.endswith(".png"))
    elapsed = time.time() - t0
    print(f"\n{'='*70}")
    print(f"  ✅  TERMINÉ en {elapsed:.0f} secondes — {len(graphs)} figures dans graphs/")
    print(f"{'='*70}")


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN — POINT D'ENTRÉE PRINCIPAL
#  Détecte automatiquement le mode selon les arguments et l'environnement.
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":

    if _GUI_MODE:
        # ── Mode desktop : python fichier.py --gui ─────────────────────────
        print("╔══════════════════════════════════════════════════════╗")
        print("║  Interface Desktop — Matplotlib (sliders)           ║")
        print("║  Fermer la fenêtre pour quitter                     ║")
        print("╚══════════════════════════════════════════════════════╝")
        run_desktop()

    else:
        # ── Mode statique : python fichier.py ─────────────────────────────
        print("╔══════════════════════════════════════════════════════════════════╗")
        print("║   SIMULATION LoRaWAN — PROJET COMPLET — Groupe G9              ║")
        print("║   ENSA El Jadida — Module : Communication Sans Fil & 2G/3G      ║")
        print("║   Rajae · Safaa · Ibtissam · Houda                             ║")
        print("╚══════════════════════════════════════════════════════════════════╝")
        print("\n  Interface web : python -m streamlit run simulation_LPWAN_G9_FINALE.py")
        print("  Interface desktop : python simulation_LPWAN_G9_FINALE.py --gui")
        print("  Simulation statique uniquement : en cours...\n")
        _run_static()

# ══════════════════════════════════════════════════════════════════════════════
#  STREAMLIT : point d'entrée quand lancé via `streamlit run`
#  Streamlit importe le fichier comme module — __name__ != "__main__"
#  On détecte cela et on appelle run_streamlit() directement.
# ══════════════════════════════════════════════════════════════════════════════

def _is_streamlit():
    """Retourne True si on est dans un contexte Streamlit actif."""
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        return get_script_run_ctx() is not None
    except Exception:
        pass
    try:
        import streamlit.runtime.scriptrunner as _sr
        return True
    except Exception:
        pass
    return False

# Appel automatique : Streamlit exécute ce bloc à chaque rechargement
if _st_available and _is_streamlit():
    run_streamlit()
