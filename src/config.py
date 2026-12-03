from pathlib import Path

# Dossier où se trouvent les fichiers du jeu : les profils et les sauvegardes
# y sont toujours créés, quel que soit le dossier depuis lequel on lance le jeu.
DOSSIER_JEU = Path(__file__).resolve().parent
FICHIER_JOUEURS = DOSSIER_JEU / "player.json"


def chemin_sauvegarde(mode):
    """
    Renvoie le chemin du fichier de sauvegarde associé à un mode de jeu.

    :param mode: "solo", "multi" ou "hard"
    :return: chemin du fichier (objet Path)
    """
    return DOSSIER_JEU / f"sauvegarde_{mode}.json"


LARGEUR = 1200
HAUTEUR = 1000

LIGNES = 10
COLONNES = 8
TAILLE_CASE = 80
OFFSETX = 5
OFFSETY = 50
DELTA = 2

TAILLE_RATELIER = 5
TAILLE_CASE_RATELIER = 90
OFFSETX_RATELIER = OFFSETX + COLONNES * TAILLE_CASE + 50
OFFSETY_RATELIER = OFFSETY + 175
COULEURS = ["red", "blue", "green", "yellow", "orange", "grey", "purple"]
