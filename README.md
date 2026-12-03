# PickTok 🎯

Jeu de réflexion en Python, développé avec la bibliothèque graphique **fltk** (surcouche de Tkinter).
Le but : vider un plateau de jetons de couleur en formant des triplettes dans un râtelier de 5 places, sans jamais le remplir.

> Projet universitaire de L1 réalisé en solo (Université Gustave Eiffel).

![Partie complète jusqu'à la victoire](docs/captures/partie.gif)

## Fonctionnalités

- **3 modes de jeu** : Solo, Multijoueur (2 joueurs en local, au tour par tour) et Hard Mode
- **3 niveaux de difficulté** qui font varier le nombre de cases noires et de couleurs
- **Plateau généré aléatoirement**, avec vérification qu'il reste jouable (parcours en largeur, pas de zone isolée)
- **Sauvegarde et chargement** d'une partie (un emplacement par mode, au format JSON)
- **Profils joueurs et classement** des meilleurs scores (parties à un joueur)
- **Règles intégrées** au jeu, sur deux pages

| Menu principal | Règles du jeu |
|---|---|
| ![Menu](docs/captures/menu.png) | ![Règles](docs/captures/regles.png) |

## Règles du jeu

- Le plateau fait 10 × 8 cases, avec des cases noires et des jetons de couleur.
- Un jeton **plein** est capturable ; un jeton **creux** (cercle blanc) ne l'est pas encore.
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

**Prérequis** : Python 3.8 ou plus récent, avec Tkinter (inclus par défaut sous Windows et macOS ; sous Linux : `sudo apt install python3-tk`).
Aucune autre dépendance : la bibliothèque `fltk.py` est fournie dans le dépôt.

```bash
git clone https://github.com/yaniswdy/picktock-python.git
cd picktock-python
python src/main.py
```

Au lancement, le jeu demande votre **pseudo dans le terminal**, puis ouvre la fenêtre de jeu.

Les profils (`player.json`) et les sauvegardes sont créés dans le dossier `src/`, quel que soit le dossier depuis lequel le jeu est lancé.

## Structure du projet

```
src/
├── main.py        # Point d'entrée : crée la fenêtre et lance le menu
├── menu.py        # Menu principal, choix de la difficulté, règles, classement, sauvegardes
├── game.py        # Boucle de jeu (clics, captures, scores, fin de partie)
├── plateau.py     # Génération du plateau, cases noires, voisins, plateau vide
├── ratelier.py    # Détection des triplettes et calcul des points
├── affichage.py   # Dessin du plateau, des jetons, du râtelier et du score
├── sauvegarde.py  # Sauvegarde / chargement JSON et profils joueurs
├── utils.py       # Conversion d'un clic en case de la grille
├── config.py      # Constantes (fenêtre, plateau, couleurs) et chemins des fichiers
└── fltk.py        # Bibliothèque graphique fournie par l'université
```

## Ce que ce projet m'a permis de travailler

- Découper un programme en **modules** aux responsabilités claires
- Écrire une **boucle d'événements** pour une interface graphique (clics, rafraîchissement)
- Utiliser un **algorithme de parcours en largeur (BFS)** pour garantir qu'un plateau aléatoire reste jouable
- **Persister des données** en JSON (sauvegardes, profils, classement), avec gestion des fichiers absents ou corrompus
- Gérer plusieurs **modes de jeu** avec une seule boucle paramétrée

## Auteur

**Yanis** – [@yaniswdy](https://github.com/yaniswdy)

La bibliothèque `fltk.py` a été fournie dans le cadre du cours ; elle n'est pas de moi.
