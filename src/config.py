from pathlib import Path

# Dossier où se trouvent les fichiers du jeu : les profils et les sauvegardes
# y sont toujours créés, quel que soit le dossier depuis lequel on lance le jeu.
DOSSIER_JEU = Path(__file__).resolve().parent
FICHIER_JOUEURS = DOSSIER_JEU / "player.json"
DOSSIER_IMAGES = DOSSIER_JEU / "images"  # fabriquées par outils/generer_images.py


def chemin_sauvegarde(mode):
    """
    Renvoie le chemin du fichier de sauvegarde associé à un mode de jeu.

    :param mode: "solo", "multi" ou "hard"
    :return: chemin du fichier (objet Path)
    """
    return DOSSIER_JEU / f"sauvegarde_{mode}.json"


# 660 px de haut : avec la barre de titre, la fenêtre tient au-dessus
# de la barre des tâches d'un écran 1366 x 768.
LARGEUR = 1100
HAUTEUR = 660

LIGNES = 10
COLONNES = 8
TAILLE_CASE = 60
OFFSETX = 30
OFFSETY = 30

TAILLE_RATELIER = 5
ECART_RATELIER = 99  # distance entre les bords gauches de deux jetons sur l'aiguille
OFFSETX_RATELIER = 566
OFFSETY_RATELIER = 112

# Noms enregistrés dans les sauvegardes : ne pas les modifier.
COULEURS = ["red", "blue", "green", "yellow", "orange", "grey", "purple"]
DIFFICULTES = ["facile", "moyen", "difficile"]

# Couleurs affichées
PRUNE = "#54132f"
ECRU = "#fff1e4"
TEINTES = {
    "red": "#ff5d4d",
    "blue": "#4ba6f2",
    "green": "#36bb70",
    "yellow": "#fcce24",
    "orange": "#ff8f2c",
    "grey": "#b9c1ca",
    "purple": "#b482f2"
}

# Police des textes que l'alphabet du jeu ne sait pas écrire (pseudo en japonais...).
# Si elle n'existe pas (Linux, macOS), Tk la remplace tout seul.
POLICE = "Segoe UI"
