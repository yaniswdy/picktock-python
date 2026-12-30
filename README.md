# PickTok 🎯

Jeu de réflexion en Python, développé avec la bibliothèque graphique **fltk** (surcouche de Tkinter).
Le but : vider un plateau de jetons de couleur en formant des triplettes dans un râtelier de 5 places, sans jamais le remplir.

> Projet universitaire de L1 réalisé en solo (Université Gustave Eiffel).

![Partie complète jusqu'à la victoire](docs/captures/partie.gif)

## Fonctionnalités

- **3 modes de jeu** : Solo, Multijoueur (2 joueurs en local, au tour par tour) et Hard Mode
- **3 niveaux de difficulté** qui font varier le nombre de cases noires et de couleurs
- **Plateau généré aléatoirement**, avec deux vérifications :
  - **connexité** : aucune zone isolée par les cases noires (parcours en largeur, BFS)
  - **solvabilité** : au moins un ordre de captures vide le plateau (recherche en profondeur, DFS). Cela ne garantit pas de gagner : on peut se bloquer soi-même et, en multijoueur, être bloqué par l'adversaire
- **Sauvegarde et chargement** d'une partie (un emplacement par mode, au format JSON)
- **Profils joueurs et classement** des meilleurs scores (parties à un joueur)
- **Règles intégrées** au jeu, sur trois pages

| Menu principal | Règles du jeu |
|---|---|
| ![Menu](docs/captures/menu.png) | ![Règles](docs/captures/regles.png) |

## Règles du jeu

- Le plateau fait 10 × 8 cases, avec des cases noires et des jetons de couleur.
- Un grand jeton **plein**, cerclé de blanc, est capturable ; un petit **anneau creux** ne l'est pas encore. Chaque couleur a aussi son symbole.
  Au départ, seule la première ligne est capturable.
- Capturer un jeton rend capturables ses voisins (haut, bas, gauche, droite).
- Chaque jeton capturé va dans le **râtelier** (5 places). Trois jetons de la même couleur forment une triplette, qui disparaît et rapporte **1 point**, ou **2 points** si le 3e jeton arrive en 5e place.
- **Victoire** : le plateau est vidé. **Défaite** : le râtelier est plein.

**Multijoueur** : les joueurs jouent chacun leur tour. Celui qui remplit le râtelier perd. Si le plateau est vidé, le joueur qui a le plus de points gagne (ou égalité).

**Hard Mode** : le râtelier fonctionne comme une pile. Seul le dernier jeton capturé est visible, il faut donc retenir les couleurs déjà placées.

| Difficulté | Cases noires | Couleurs |
|---|---|---|
| Facile | 20 | 5 |
| Moyen | 23 | 6 |
| Difficile | 26 | 7 |

## Installation et lancement

**Prérequis** : Python 3.12 ou plus récent, avec Tkinter (inclus par défaut sous Windows et macOS ; sous Linux : `sudo apt install python3-tk`).
Aucune autre dépendance : la bibliothèque `fltk.py` est fournie dans le dépôt.

```bash
git clone https://github.com/yaniswdy/picktock-python.git
cd picktock-python
python src/main.py
```

Au lancement, la fenêtre de jeu s'ouvre et demande votre **pseudo**, puis affiche le menu.

Les profils (`player.json`) et les sauvegardes sont créés dans le dossier `src/`, quel que soit le dossier depuis lequel le jeu est lancé.

**Taille d'écran** : la fenêtre a une taille fixe, prévue pour un écran d'au moins 1366 × 768 avec un affichage à 100 %. Si Windows agrandit l'affichage, il agrandit aussi la fenêtre : à 125 % sur un écran 1366 × 768, ou à 150 % sur un écran 1920 × 1080, le bas de la fenêtre dépasse de l'écran. Dans ce cas, réduisez la valeur dans *Paramètres > Système > Affichage > Mise à l'échelle*.

## Tests

```bash
pip install pytest
python -m pytest
```

## Structure du projet

```
src/
├── main.py        # Point d'entrée : crée la fenêtre, demande le pseudo et lance le menu
├── menu.py        # Saisie du pseudo, menu principal, choix de la difficulté, règles, classement, sauvegardes
├── game.py        # Boucle de jeu (clics, captures, scores, fin de partie, confirmation de départ)
├── plateau.py     # Génération du plateau, cases noires, voisins, plateau vide
├── ratelier.py    # Détection des triplettes et calcul des points
├── affichage.py   # Outils de dessin (boutons, jetons, titre) et écran de jeu
├── sauvegarde.py  # Sauvegarde / chargement JSON et profils joueurs
├── utils.py       # Conversion d'un clic en case de la grille
├── config.py      # Constantes (fenêtre, plateau, couleurs) et chemins des fichiers
└── fltk.py        # Bibliothèque graphique fournie par l'université
```

## Ce que ce projet m'a permis de travailler

- Découper un programme en **modules** aux responsabilités claires
- Écrire une **boucle d'événements** pour une interface graphique (clics, rafraîchissement)
- Utiliser un **parcours en largeur (BFS)** pour vérifier que le plateau est connexe, et une **recherche en profondeur (DFS)** pour ne garder que des plateaux ayant une solution
- **Persister des données** en JSON (sauvegardes, profils, classement), avec validation à la lecture : un fichier absent ou invalide ne fait pas planter le jeu, et un fichier invalide est renommé en `.bak` au lieu d'être écrasé
- Gérer plusieurs **modes de jeu** avec une seule boucle paramétrée

## Auteur

**Yanis** – [@yaniswdy](https://github.com/yaniswdy)

La bibliothèque `fltk.py` a été fournie dans le cadre du cours ; elle n'est pas de moi.
