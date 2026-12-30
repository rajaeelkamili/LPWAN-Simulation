# Simulation LoRaWAN

Combien d'appareils une antenne peut-elle écouter ? Jusqu'où, et pendant combien d'années sur deux piles ? Ce projet simule un réseau de capteurs LoRaWAN en Europe (868 MHz) et le compare à NB-IoT, Sigfox et GPRS.

**Groupe G9 :** Rajae Elkamili · Safaa Ouard · Ibtissam Iraoui · Houda Riad
Module « Communication Sans Fil & Systèmes 2G/3G », ISIC, ENSA El Jadida, 2025/2026

## Lancer
Avec Python 3.12 :
```bash
pip install --require-hashes -r requirements.txt
streamlit run app.py          # le site
python desktop.py             # la fenêtre de bureau
python -m lpwan.figures       # les 25 graphiques, en 12 images dans graphs/
```

## Ce que montre la simulation
En banlieue, avec une passerelle au centre d'une zone de 5 km de rayon et des messages de 20 octets :

| Réglage | Durée d'un message | 9 messages sur 10 entendus jusqu'à | Zone couverte | Appareils pour 90 % sans collision* |
|:--|--:|--:|--:|--:|
| SF7 | 57 ms | 2,4 km | 63 % | 558 |
| SF9 | 185 ms | 3,5 km | 87 % | 170 |
| SF12 | 1 319 ms | 5,5 km | 98 % | 23 |

\* 6 messages par heure et par appareil, un seul canal. Trois canaux triplent ce nombre.

- **Porter loin coûte cher.** SF12 couvre presque toute la zone, mais chaque message occupe l'antenne 23 fois plus longtemps qu'en SF7.
- **Le débit maximal n'est pas un objectif.** Un canal ALOHA débite le plus quand 63 % des messages se perdent.
- **La pluie ne compte presque pas** à cette fréquence : moins de 0,05 dB sur 20 km.

## Le code
| Fichier | Rôle |
|:--|:--|
| `lpwan/radio.py` | Durée d'un message, affaiblissement (Okumura-Hata), chance d'être entendu |
| `lpwan/network.py` | Appareils, passerelles, collisions, simulation d'une heure de réseau |
| `lpwan/adr.py`, `energy.py`, `technologies.py` | Réglage adapté, piles, comparaison |
| `lpwan/panels.py`, `figures.py` | Un graphique par fonction, partagé par les images, le site et la fenêtre |

## Tester
```bash
pip install --require-hashes -r requirements-dev.txt
python -m pytest -q
```
Les tests comparent les valeurs aux sources, la simulation à la formule e^(−2G), et la simulation rapide à une version naïve qui compare chaque message à tous les autres.

## Sources
- Puce radio : fiche technique Semtech SX1276, révision 7 (durée d'émission, sensibilités, courants).
- Pertes maximales des technologies : Lauridsen et al., « Coverage comparison of GPRS, NB-IoT, LoRa, and SigFox in a 7800 km² area », IEEE VTC Spring 2017.
- Pluie : recommandation UIT-R P.838-3.

## Limites
- C'est un modèle, pas une mesure de terrain. L'accord entre la formule et la simulation vérifie le calcul, pas la réalité : les deux partent des mêmes hypothèses.
- La passerelle est supposée aussi sensible que la puce SX1276. Une vraie passerelle entend souvent mieux.
- Un message dure autant pour tous, et deux réglages différents ne se gênent jamais. En réalité, ils se gênent un peu.
- Okumura-Hata est établi entre 1 et 20 km. En dessous de 1 km, c'est une extrapolation.
- Le réglage adapté est idéal : il connaît la distance. Le vrai ADR apprend des messages déjà reçus.
- Les piles n'alimentent ici que la radio, sans capteur ni calcul. Le courant à 14 dBm, la durée d'écoute et l'usure de la pile sont des hypothèses, notées dans `energy.py`.
- L'activité sur 24 heures est un profil supposé.
