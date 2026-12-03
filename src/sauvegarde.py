import json
from config import FICHIER_JOUEURS



def sauvegarder_partie(nom_fichier, plateau, ratelier, hard_mode, multijoueur, joueur_actif, score_j1, score_j2):
    """
    Cette fonction permet d’ouvrir un fichier en écriture et d’y sauvegarder
    tous les paramètres passés à la fonction.

    :param nom_fichier: nom du fichier de sauvegarde
    :param plateau: plateau du jeu
    :param ratelier: râtelier du jeu
    :param hard_mode: booléen indiquant si le mode hard est actif
    :param multijoueur: booléen indiquant si le mode multijoueur est actif
    :param joueur_actif: joueur actuellement actif
    :param score_j1: score du joueur 1
    :param score_j2: score du joueur 2
    :return: ne retourne rien
    """

    data = {
        "plateau": plateau,
        "ratelier": ratelier,
        "hard_mode": hard_mode,
        "multijoueur": multijoueur,
        "joueur_actif": joueur_actif,
        "score_j1": score_j1,
        "score_j2": score_j2
    }

    with open(nom_fichier, "w") as f:
        json.dump(data, f)


def charger_partie(nom_fichier):
    """
    Cette fonction permet d’ouvrir un fichier en lecture à partir de son nom passé en paramètre,
    d’en stocker le contenu dans une variable, puis de retourner toutes les informations qu’il contient.
    La fonction gère les cas suivants : fichier vide, fichier corrompu, fichier non trouvé.

    :param nom_fichier: nom du fichier
    :return: toutes les informations présentes dans le fichier
    """
    try:
        with open(nom_fichier, "r") as f:
            contenu = f.read().strip()

            # FICHIER VIDE → on ne plante pas
            if contenu == "":
                return None

            data = json.loads(contenu)

        return (
            data["plateau"],
            data["ratelier"],
            data["hard_mode"],
            data["multijoueur"],
            data["joueur_actif"],
            data["score_j1"],
            data["score_j2"]
        )
    # fichier non trouve
    except FileNotFoundError:
        return None

    except json.JSONDecodeError:
        # fichier corrompu ou mal formé
        return None


def profilplayer(nom_fichier=FICHIER_JOUEURS):
    """
    Demande le pseudo du joueur qui sera stocké dans la variable "pseudo" puis fait plusieurs choses :
    - Vérifie si le fichier où doivent être stocké les profils des joueurs existe ("player.json"), si oui :
        - Vérifie si le profil du joueur existe en parcourant la liste "players", si oui :
            - Change "joueur_existant" en True puis affiche f"Bon retour parmi nous {pseudo} !".
        - Sinon :
            - Affiche "Bienvenue {pseudo} !" et ajoute le profil du joueur dans la liste "players" avec les points par défaut c'est-à-dire 0.
        - Et met à jour tous les changements qu'il y a eu dans le fichier "player.json"
    - Sinon :
        - Créer une liste vide "players" pour y ajouter le profil du joueur.
        - Et par la suite sera créé le fichier "player.json" où sera mis à jour la liste "players" avec les données récentes.
        """

    pseudo = input("Quel est votre pseudo : ")
    try:
        with open(nom_fichier, "r") as f:
            players = json.load(f)
    except FileNotFoundError:
        players = []

    joueur_existant = False

    for joueur in players:
        if joueur["pseudo"] == pseudo:
            joueur_existant = True

    if joueur_existant:
        print(f"Bon retour parmi nous {pseudo} !")
    else:
        print(f"Bienvenue {pseudo} !")
        players.append({"pseudo": pseudo, "pts": 0})

        with open(nom_fichier, "w") as f:
            json.dump(players, f)

    return pseudo



def mettre_a_jour_classement(pseudo, score, nom_fichier=FICHIER_JOUEURS):
    """
    Enregistre le score du joueur dans le classement s'il bat son meilleur score.

    :param pseudo: pseudo du joueur
    :param score: score obtenu à la fin de la partie
    :param nom_fichier: fichier des profils joueurs
    :return: ne retourne rien
    """
    try:
        with open(nom_fichier, "r") as f:
            players = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return

    for joueur in players:
        if joueur["pseudo"] == pseudo and joueur["pts"] < score:
            joueur["pts"] = score
            with open(nom_fichier, "w") as f:
                json.dump(players, f)
