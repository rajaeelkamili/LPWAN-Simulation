# Simulation LoRaWAN

Combien d'appareils une antenne peut-elle écouter ? Jusqu'où, et pendant combien d'années sur deux piles ? Ce projet simule un réseau de capteurs LoRaWAN en Europe (868 MHz) et le compare à NB-IoT, Sigfox et GPRS.

**[Ouvrir le site](https://rajaeelkamili.github.io/LPWAN-Simulation/)**, sans rien installer.

**Groupe G9 :** Rajae Elkamili · Safaa Ouard · Ibtissam Iraoui · Houda Riad
Module « Communication Sans Fil & Systèmes 2G/3G », ISIC, ENSA El Jadida, 2025/2026

![Le site : des cigognes portent les messages vers deux pigeonniers](docs/site.png)

## Le site
Chaque message est un oiseau, chaque antenne un pigeonnier. L'hirondelle (SF7) va vite mais pas loin ; la cigogne (SF12) porte loin mais prend son temps. Déplacez les pigeonniers, changez d'oiseau, ajoutez des messages : la page dit combien arrivent, et pourquoi les autres se perdent. Un clic sur un pigeonnier montre et fait entendre le signal qu'il reçoit.

Le site fonctionne à la souris, au doigt et au clavier (flèches pour déplacer un pigeonnier, Entrée pour l'écouter). Il ne charge rien d'un autre site et n'enregistre rien ; les réglages tiennent dans l'adresse, pour la partager.

## Lancer
Avec Python 3.12. Le site n'a besoin de rien d'autre :
```bash
python -m lpwan.site          # le site, sur http://127.0.0.1:8000
```
Les graphiques et la fenêtre de bureau :
```bash
pip install --require-hashes -r requirements.txt
python -m lpwan.figures       # les 25 graphiques, en 12 images dans graphs/
python desktop.py             # la fenêtre de bureau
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
| `lpwan/panels.py`, `figures.py` | Un graphique par fonction, partagé par les images et la fenêtre |
| `site/` | Le site, sans bibliothèque. `model.js` refait les calculs en JavaScript |
| `lpwan/reference.py` | Les valeurs de contrôle qui garantissent que Python et JavaScript disent la même chose |

## Tester
```bash
pip install --require-hashes -r requirements-dev.txt
python -m pytest -q
npm test                      # avec Node 24, sans rien installer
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
- Sur le site, les vols sont ralentis et 45 oiseaux au plus sont montrés à la fois. Les pourcentages comptent tous les messages de l'heure simulée.

## Licence des polices
Baloo Bhaijaan 2, licence SIL Open Font 1.1 (`site/fonts/LICENSE`).
