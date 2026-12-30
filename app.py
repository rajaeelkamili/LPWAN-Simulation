"""Le site : streamlit run app.py"""
import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

from lpwan import energy, network, panels, radio


def show(*drawings, width=5.6):
    figure, axes = plt.subplots(1, len(drawings), figsize=(width * len(drawings), 4.6), squeeze=False, layout="constrained")
    for draw, ax in zip(drawings, axes[0]):
        draw(ax)
    st.pyplot(figure)
    plt.close(figure)


@st.cache_data(show_spinner="Simulation d'une heure de réseau…")
def one_hour(**settings) -> tuple[float, float]:
    return network.repeat(8, 7, "delivery", **settings)


st.set_page_config(page_title="Simulation LoRaWAN", layout="wide")
st.title("Simulation LoRaWAN")
st.caption("Groupe G9, ENSA El Jadida : Rajae ELKAMILI · Safaa OUARD · Ibtissam IRAOUI · Houda RIAD")

side = st.sidebar
nodes = side.slider("Nombre d'appareils", 10, 1000, 200, 10)
per_day = side.slider("Messages par jour et par appareil", 1, 1440, 144)
sf = side.select_slider("Facteur d'étalement (SF)", radio.SPREADING_FACTORS, 9)
gateways = side.selectbox("Passerelles", [1, 3, 5])
channels = side.slider("Canaux", 1, 8, network.DEFAULT_CHANNELS, help="Répartir les messages sur plusieurs canaux réduit les collisions. Le temps d'antenne permis, lui, est partagé.")
env = side.radio("Environnement", ["suburban", "rural", "urban"], format_func={"suburban": "Banlieue", "rural": "Campagne", "urban": "Ville"}.get)
margin = side.slider("Marge de sécurité du réglage adapté (dB)", 0, 10, 0)

wanted = per_day / 24
sent = network.allowed_rate(sf, wanted)
arrived, error = one_hour(nodes=nodes, sf=sf, messages_per_hour=sent, gateways=gateways, channels=channels, env=env, capture=True)
heard = float(np.nanmean(network.coverage_map(gateways, sf, env)[1]))
years = energy.battery_years(sf, sent * 24)

for column, label, value, note in zip(st.columns(4), ("Messages reçus", "Appareils entendus", "Appareils pour 90 % sans collision", "Durée de vie, radio seule"),
                                      (f"{100 * arrived:.0f} %", f"{100 * heard:.0f} %", f"{network.max_nodes(sent, sf, .9, channels)}", f"{years:.0f} ans" if years < energy.SHELF_LIFE_YEARS else "10 ans ou plus"),
                                      (f"± {100 * error:.0f} points, portée et collisions", "dans un rayon de 5 km", f"{channels} canaux" if channels > 1 else "1 canal", "deux piles AA")):
    column.metric(label, value)
    column.caption(note)
if sent < wanted:
    st.warning(f"La limite de 1 % du temps d'antenne ne permet que {network.max_messages_per_hour(sf)} messages par heure en SF{sf}. {100 * (1 - sent / wanted):.0f} % des messages voulus ne partiront pas.")

shown = tuple(sorted({7, sf, 12}))
tabs = st.tabs(["Portée", "Collisions", "Énergie", "Réglage adapté", "Technologies"])
with tabs[0]:
    show(lambda ax: panels.coverage(ax, gateways, sf, env), lambda ax: panels.distance(ax, shown, env))
with tabs[1]:
    show(lambda ax: panels.density(ax, sent, shown, channels, 1000, nodes), lambda ax: panels.capacity(ax, sent, channels))
with tabs[2]:
    show(panels.message_energy, lambda ax: panels.battery(ax, sent * 24))
with tabs[3]:
    show(lambda ax: panels.adr_choice(ax, env, margin), lambda ax: panels.adr_delivery(ax, env, margin, sf))
with tabs[4]:
    show(panels.technology_distance, panels.technology_reach)
    st.caption("Pertes maximales : Lauridsen et al., IEEE VTC Spring 2017, tableau I.")
