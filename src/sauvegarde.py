import json
import os
from pathlib import Path
from uuid import uuid4
from config import COLONNES, COULEURS, FICHIER_JOUEURS, LIGNES, TAILLE_RATELIER


def lire_json(nom_fichier):
    """
    Lit un fichier JSON sans jamais le modifier.

    :param nom_fichier: nom du fichier
    :return: le contenu du fichier, ou None s'il est absent, vide ou illisible
             (un fichier inaccessible n'est pas illisible : l'erreur OSError remonte)
    """
    try:
        with open(nom_fichier, "r") as f:
            return json.load(f)
    # ValueError : JSON mal formé ou mauvais encodage ; RecursionError : trop de listes imbriquées
    except (FileNotFoundError, ValueError, RecursionError):
        return None


def ecrire_json(nom_fichier, data):
    """
    Écrit un fichier JSON en deux temps : d'abord dans un fichier temporaire du même dossier,
    qui remplace ensuite l'ancien fichier d'un seul coup.
    Si l'écriture échoue, l'ancien fichier est intact et l'erreur remonte.

    :param nom_fichier: nom du fichier
    :param data: données à écrire
    :return: ne retourne rien
    """
    # Nom unique fait à la main : sous Windows avec Python 3.12, le module tempfile
    # se bloque si le dossier est protégé en écriture.
    temporaire = f"{nom_fichier}.{uuid4().hex}.tmp"
    try:
        with open(temporaire, "x") as f:
            json.dump(data, f)
        os.replace(temporaire, nom_fichier)
    except BaseException:  # KeyboardInterrupt (Ctrl+C) n'est pas une Exception
        try:
            os.remove(temporaire)
        except OSError:
            pass  # l'erreur d'origine est plus utile que celle-ci
        raise


def mettre_de_cote(nom_fichier):
    """
    Renomme un fichier invalide en .bak (puis .bak2, .bak3...) pour ne pas l'écraser.

    :param nom_fichier: nom du fichier invalide
    :return: ne retourne rien
    """
    copie = Path(f"{nom_fichier}.bak")
    numero = 1
    while copie.exists():
        numero += 1
        copie = Path(f"{nom_fichier}.bak{numero}")
    Path(nom_fichier).rename(copie)
    print(f"Fichier invalide conservé sous le nom {copie.name}")


def case_valide(case):
    """
    Vérifie qu'une case lue dans une sauvegarde est de la forme [etat, couleur].

    :param case: case à vérifier
    :return: True si la case est valide, False sinon
    """
    if not isinstance(case, list) or len(case) != 2:
        return False
    etat, couleur = case
    if etat in (0, 1):
        return couleur is None
    return etat in (2, 3) and couleur in COULEURS


def partie_valide(data):
    """
    Vérifie que les données lues dans une sauvegarde décrivent bien une partie.

    :param data: données lues dans le fichier
    :return: True si la partie peut être chargée, False sinon
    """
    if not isinstance(data, dict):
        return False
    plateau = data.get("plateau")
    ratelier = data.get("ratelier")
    return (
        isinstance(plateau, list) and len(plateau) == LIGNES
        and all(isinstance(ligne, list) and len(ligne) == COLONNES for ligne in plateau)
        and all(case_valide(case) for ligne in plateau for case in ligne)
        and isinstance(ratelier, list) and len(ratelier) <= TAILLE_RATELIER
        and all(couleur in COULEURS for couleur in ratelier)
        and isinstance(data.get("hard_mode"), bool)
        and isinstance(data.get("multijoueur"), bool)
        # type() et non isinstance() : en Python, True est aussi un int
        and type(data.get("joueur_actif")) is int and data["joueur_actif"] in (1, 2)
        and all(type(data.get(cle)) is int and data[cle] >= 0 for cle in ("score_j1", "score_j2"))
    )


def sauvegarder_partie(nom_fichier, plateau, ratelier, hard_mode, multijoueur, joueur_actif, score_j1, score_j2):
    """
    Cette fonction permet d’ouvrir un fichier en écriture et d’y sauvegarder
    tous les paramètres passés à la fonction.
    Si le fichier existant est invalide, il est d'abord mis de côté.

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

    if Path(nom_fichier).exists() and charger_partie(nom_fichier) is None:
        mettre_de_cote(nom_fichier)

    ecrire_json(nom_fichier, data)


def charger_partie(nom_fichier):
    """
    Cette fonction permet d’ouvrir un fichier en lecture à partir de son nom passé en paramètre,
    d’en stocker le contenu dans une variable, puis de retourner toutes les informations qu’il contient.
    La fonction gère les cas suivants : fichier vide, fichier corrompu, fichier non trouvé, données invalides.

    :param nom_fichier: nom du fichier
    :return: toutes les informations présentes dans le fichier, ou None si la partie ne peut pas être chargée
    """
    data = lire_json(nom_fichier)
    if not partie_valide(data):
        return None

    return (
        data["plateau"],
        data["ratelier"],
        data["hard_mode"],
        data["multijoueur"],
        data["joueur_actif"],
        data["score_j1"],
        data["score_j2"]
    )


def lire_joueurs(nom_fichier):
    """
    Lit la liste des profils joueurs sans jamais modifier le fichier.

    :param nom_fichier: fichier des profils joueurs
    :return: liste des profils, vide si le fichier n'existe pas, None si son contenu est invalide
    """
    if not Path(nom_fichier).exists():
        return []
    players = lire_json(nom_fichier)
    if isinstance(players, list) and all(
            isinstance(joueur, dict) and isinstance(joueur.get("pseudo"), str)
            and type(joueur.get("pts")) is int for joueur in players):
        return players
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
    Un pseudo vide est redemandé, et un fichier invalide est mis de côté avant d'en créer un nouveau.
    Si le fichier est inaccessible, un message prévient le joueur et le jeu démarre quand même.
        """

    pseudo = ""
    while not pseudo.strip():
        pseudo = input("Quel est votre pseudo : ")

    try:
        players = lire_joueurs(nom_fichier)
        if players is None:
            mettre_de_cote(nom_fichier)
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
            ecrire_json(nom_fichier, players)
    except OSError:
        print("Profils inaccessibles : votre score risque de ne pas être enregistré.")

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
        players = lire_joueurs(nom_fichier)
        if players is None:
            return

        for joueur in players:
            if joueur["pseudo"] == pseudo and joueur["pts"] < score:
                joueur["pts"] = score
                ecrire_json(nom_fichier, players)
    except OSError:
        print("Profils inaccessibles : votre score n'a pas pu être enregistré.")
