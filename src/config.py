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


# 660 px de haut : avec la barre de titre, la fenêtre tient au-dessus
# de la barre des tâches d'un écran 1366 x 768.
LARGEUR = 1100
HAUTEUR = 660

LIGNES = 10
COLONNES = 8
TAILLE_CASE = 60
OFFSETX = 30
OFFSETY = 30
DELTA = 2

TAILLE_RATELIER = 5
TAILLE_CASE_RATELIER = 96
ECART_RATELIER = 106  # distance entre les bords gauches de deux emplacements
OFFSETX_RATELIER = 550
OFFSETY_RATELIER = 294

# Noms enregistrés dans les sauvegardes : ne pas les modifier.
COULEURS = ["red", "blue", "green", "yellow", "orange", "grey", "purple"]
DIFFICULTES = ["facile", "moyen", "difficile"]

# Couleurs affichées
FOND = "#1c1329"
PANNEAU = "#33254a"
CASE_VIDEE = "#261b38"
TRAIT = "#4a3868"
TEXTE = "#fbf7ff"
TEXTE_SECONDAIRE = "#b9abd1"
ACCENT = "#ffd84d"
DANGER = "#ff6f61"
TEINTES = {
    "red": "#ff6f61",
    "blue": "#5cb3ff",
    "green": "#4fd18b",
    "yellow": "#ffd84d",
    "orange": "#ff9f45",
    "grey": "#cfcbd8",
    "purple": "#c99bff"
}

# Si ces polices n'existent pas (Linux, macOS), Tk les remplace tout seul.
POLICE = "Segoe UI"
POLICE_TITRE = "Segoe UI Semibold"
