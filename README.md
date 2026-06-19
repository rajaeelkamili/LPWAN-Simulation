# 📡 Simulation LoRaWAN & LPWAN — Groupe G9

> Simulation complète de réseaux LoRaWAN avec interface interactive Streamlit  
> **Module :** Communication Sans Fil & Systèmes 2G/3G — ENSAJ El Jadida  
> **Groupe G9 :** Rajae Elkamili · Safaa Ouard · Ibtissam Iraoui · Houda Riad

![Python](https://img.shields.io/badge/Python-3.8+-3776AB?style=flat&logo=python&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-scientific-013243?style=flat&logo=numpy&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Matplotlib-visualization-11557c?style=flat)
![Streamlit](https://img.shields.io/badge/Streamlit-web_UI-FF4B4B?style=flat&logo=streamlit&logoColor=white)

---

## 📊 Aperçu

Simulation Python de réseaux LoRaWAN couvrant 12 scénarios distincts (25 graphes), avec modèles radio (Okumura-Hata), protocole ALOHA, ADR adaptatif, et comparaison multi-technologies (LoRaWAN vs NB-IoT vs Sigfox). Disponible en 3 modes de lancement.

---

## 🗂️ Scénarios simulés

| Partie | Sujet | Graphes |
|---|---|---|
| 1 | Base LoRaWAN — Okumura-Hata + ALOHA | G1–G2 |
| 2 | Scénario A : Duty Cycle 1% | G3–G5 |
| 3 | Scénario B : Multi-Gateway | G6–G8 |
| 4 | Scénario C : Capture Effect | G9–G11 |
| 5 | Énergie & Durée de vie batterie | G12–G13 |
| 6 | Validation Monte Carlo (LoRaSim) | G14 |
| 7 | Intervalles de confiance 95% | G15 |
| 8 | Débit effectif ALOHA & N* optimal | G16–G17 |
| 9 | Heatmap de couverture spatiale 2D | G18–G19 |
| 10 | Comparaison LoRaWAN vs NB-IoT vs Sigfox | G20–G21 |
| 11 | SF Adaptatif (ADR) | G22–G23 |
| 12 | Analyse temporelle 24h + Rain fading | G24–G25 |

---

## 🚀 Lancement

### Dépendances minimales
```bash
pip install numpy matplotlib
```

### Mode 1 — Générer les 25 graphes PNG statiques
```bash
python simulation_LPWAN_G9_FINALE.py
# → Crée graphs/ avec les 25 figures
```

### Mode 2 — Interface web interactive (Streamlit)
```bash
pip install streamlit
python -m streamlit run simulation_LPWAN_G9_FINALE.py
# → http://localhost:8501 (5 onglets, sliders temps réel)
```

### Mode 3 — Interface desktop (Matplotlib GUI)
```bash
python simulation_LPWAN_G9_FINALE.py --gui
# → Fenêtre Matplotlib avec sliders et radio buttons
```

---

## 📁 Structure

```
Simulation/
├── simulation_LPWAN_G9_FINALE.py   # Script unique tout-en-un
└── graphs/                          # 13 graphes PNG générés
    ├── partie1_base_lorawan.png
    ├── partie2_duty_cycle.png
    ├── ...
    └── partie12_analyse_temporelle.png
```

---

## 🛠️ Stack Technique

- **Python 3.8+** — NumPy, Matplotlib
- **Streamlit** (optionnel) — interface web interactive avec onglets et sliders
- **Modèles radio** — Okumura-Hata, ALOHA slotté/non-slotté, Monte Carlo
- **Un seul fichier** — pas de dépendances complexes

---

## 👩‍💻 Auteures

**Rajae Elkamili · Safaa Ouard · Ibtissam Iraoui · Houda Riad**  
ISIC — ENSAJ El Jadida · 2025/2026