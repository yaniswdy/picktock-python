# PickTok

**Un jeu de réflexion en Python : videz le plateau en formant des triplettes, sans jamais remplir le râtelier.**

![Partie complète, du menu à la victoire](docs/captures/partie.gif)

3 modes de jeu · 3 niveaux de difficulté · plateaux toujours solubles · 271 tests automatisés · aucune dépendance à installer

> Projet universitaire développé en L1 à l'Université Gustave Eiffel, puis amélioré, testé et modernisé.

## Aperçu

| Menu | Multijoueur |
|---|---|
| ![Menu principal](docs/captures/menu.png) | ![Partie à deux joueurs](docs/captures/multijoueur.png) |
| **Règles intégrées** | **Classement** |
| ![Règles du jeu](docs/captures/regles.png) | ![Dix meilleurs scores](docs/captures/classement.png) |

## Installation

Il faut Python 3.12 ou plus récent, avec Tkinter. Il est inclus dans l'installateur Python de Windows ; sous Ubuntu ou Debian : `sudo apt install python3-tk`.

```bash
git clone https://github.com/yaniswdy/picktock-python.git
cd picktock-python
python src/main.py
```

Sous Linux, la commande peut être `python3`. Les profils et les sauvegardes sont créés dans le dossier `src/`. Au lancement, un message peut signaler l'absence de Pillow : il est sans conséquence, le jeu ne l'utilise pas.

**Écran** : la fenêtre a une taille fixe et tient sur un écran 1366 × 768 affiché à 100 %. Si Windows agrandit l'affichage (125 % sur cet écran, ou 150 % en 1920 × 1080), le bas de la fenêtre dépasse. Réduisez alors la valeur dans *Paramètres > Système > Affichage > Mise à l'échelle*.

## Règles du jeu

1. Cliquez sur un jeton **capturable** (grand, plein, cerclé de blanc) : il rejoint le râtelier et rend ses voisins capturables. Au départ, seule la première ligne l'est.
2. Trois jetons de la même couleur forment une **triplette** : elle disparaît et rapporte 1 point, ou 2 si le troisième jeton occupe la cinquième place.
3. Plateau vidé : **victoire**. Cinq jetons dans le râtelier : **défaite**.

| Mode | Particularité |
|---|---|
| Solo | Un joueur, râtelier entièrement visible |
| Multijoueur | Deux joueurs, chacun son tour, sur le même plateau. Celui qui remplit le râtelier perd ; si le plateau est vidé, le plus grand score gagne |
| Hard Mode | Un joueur, seul le dernier jeton capturé est visible dans le râtelier |

Le classement garde le meilleur score de chaque joueur, en Solo et en Hard Mode.

| Difficulté | Cases noires | Couleurs |
|---|---|---|
| Facile | 20 | 5 |
| Moyen | 23 | 6 |
| Difficile | 26 | 7 |

## Choix techniques

### Des plateaux toujours solubles

Un plateau tiré au hasard peut être impossible à terminer. Chaque tirage passe donc deux contrôles ([plateau.py](src/plateau.py)) :

1. **Parcours en largeur (BFS)** : en partant de la première ligne, toutes les cases jouables doivent être atteignables. Sinon, des cases noires isolent une zone et le tirage est refusé.
2. **Recherche en profondeur (DFS)** : le programme joue des captures avec les vraies règles et revient en arrière quand le râtelier se remplit, jusqu'à trouver un ordre qui vide le plateau.

Deux idées gardent la recherche rapide :

- **Ne pas étudier deux fois la même situation** : elle est identifiée par l'ensemble des cases capturées. L'ordre des captures ne change pas le contenu du râtelier, qui garde de chaque couleur le nombre de jetons capturés modulo 3.
- **Essayer d'abord la couleur la plus présente dans le râtelier**, pour former vite des triplettes.

La recherche s'arrête après 5 000 étapes. Un plateau « indéterminé » n'est pas déclaré insoluble : il est simplement remplacé par un autre tirage.

Une solution existe toujours au départ, mais le joueur peut se bloquer lui-même, ou être bloqué par son adversaire.

### Des sauvegardes jamais écrites à moitié

Écrire directement dans la sauvegarde risque de la détruire si le programme s'arrête au milieu. Le jeu écrit donc dans un **fichier temporaire** du même dossier, puis le met en place d'un seul coup avec `os.replace` ([sauvegarde.py](src/sauvegarde.py)). Si l'écriture échoue, l'ancienne partie reste intacte.

À la lecture, le contenu est vérifié. Un fichier abîmé n'est jamais écrasé : il est renommé en `.bak` avant la sauvegarde suivante.

### Une interface lisible sans les couleurs

Chaque couleur a son symbole, et un jeton capturable se distingue par sa taille et son contour. Le jeu reste donc jouable pour une personne daltonienne.

## Tests

```bash
python -m pip install pytest
python -m pytest
```

Les tests couvrent les règles, les trois modes, la génération des plateaux, les sauvegardes abîmées ou inaccessibles et l'interface (clics, saisie et textes affichés, avec un écran simulé). Ils rejouent notamment 150 solutions trouvées par le DFS dans la vraie boucle de jeu, pour chacun des modes.

## Structure

```
src/
├── main.py         Point d'entrée
├── menu.py         Pseudo, menu, difficulté, règles, classement
├── game.py         Boucle de jeu
├── plateau.py      Génération des plateaux (BFS et DFS)
├── ratelier.py     Triplettes et points
├── affichage.py    Dessin des écrans et des jetons
├── sauvegarde.py   Parties et profils au format JSON
├── utils.py        Conversion d'un clic en case
├── config.py       Dimensions, couleurs et chemins
└── fltk.py         Bibliothèque graphique EiffelTk
tests/              Tests pytest
```

## Licence

Mon code est distribué sous [licence MIT](LICENSE).

`src/fltk.py` est la bibliothèque [EiffelTk](https://pypi.org/project/eiffeltk/2025.1/) 2025.1 de l'Université Gustave Eiffel, une surcouche de Tkinter fournie pendant le cours. Elle est distribuée sous sa [propre licence MIT](src/LICENSE-fltk.txt).

## Auteur

**Yanis** · [@yaniswdy](https://github.com/yaniswdy)
