from fltk import *
from affichage import (BOUTON_MENU, BOUTON_SAUVEGARDER, afficher_plateau, bouton, dans, ecrire,
                       nouvelle_page)
from plateau import voisins, plateau_vide
from ratelier import verifier_ratelier
from sauvegarde import sauvegarder_partie, mettre_a_jour_classement
from utils import clic_to_case
from config import *


def attendre_bouton(boutons):
    """
    Attend que l'utilisateur clique sur un des boutons de la page.
    Fermer la fenêtre quitte le jeu.

    :param boutons: dictionnaire {libellé: zone (x1, y1, x2, y2)}
    :return: le libellé du bouton cliqué
    """
    while True:
        ev = attend_ev()
        if type_ev(ev) == "Quitte":
            ferme_fenetre()
            exit()
        if type_ev(ev) == "ClicGauche":
            for libelle, zone in boutons.items():
                if dans(zone, abscisse(ev), ordonnee(ev)):
                    return libelle


def confirmer_depart():
    """
    Demande au joueur s'il veut vraiment quitter une partie dont les derniers coups
    ne sont pas sauvegardés.

    :return: True s'il quitte la partie, False s'il la continue
    """
    # « Continuer » n'est pas au-dessus du plateau : le 2e clic d'un double-clic
    # capturerait un jeton au retour dans la partie.
    boutons = {
        "Quitter sans sauvegarder": (285, 350, 540, 400),
        "Continuer la partie": (560, 350, 815, 400)
    }
    nouvelle_page()
    ecrire(LARGEUR//2, 220, "Quitter la partie ?", 34, ancrage="center", police=POLICE_TITRE)
    ecrire(LARGEUR//2, 280, "Les coups joués depuis la dernière sauvegarde seront perdus.", 18,
           TEXTE_SECONDAIRE, ancrage="center")
    for libelle, zone in boutons.items():
        bouton(zone, libelle, principal=(libelle == "Continuer la partie"))
    mise_a_jour()
    return attendre_bouton(boutons) == "Quitter sans sauvegarder"


def boucle_jeu(plateau, hard_mode=False, multijoueur=False,
               joueur_actif=1, score_j1=0, score_j2=0, ratelier=None, callback_retour_menu=None, pseudo="",
               difficulte=None):
    """
    La boucle principale du jeu, celle qui fait tourner tous les modes de jeu selon l’état des paramètres.

    :param plateau: plateau du jeu
    :param hard_mode: booléen ; si True, le râtelier fonctionne comme une pile, sinon le jeu est en mode normal
    :param multijoueur: booléen ; si True, deux joueurs peuvent jouer
    :param joueur_actif: détermine le joueur actif (joueur 1 si valeur == 1, joueur 2 si valeur == 2),
                          permet de gérer l’incrémentation du score ainsi que la sauvegarde
                          (joueur_actif == 1, joueur 1, par défaut)
    :param score_j1: score du joueur 1 (0 par défaut)
    :param score_j2: score du joueur 2 (0 par défaut)
    :param ratelier: râtelier du jeu où seront stockés les pions (None par défaut)
    :param callback_retour_menu: utilisé lors de l’appel de la fonction boucle_jeu
                                 (callback_retour_menu = afficher_menu) pour éviter un problème
                                 de dépendance circulaire ; sinon, les deux modules game.py et menu.py
                                 s’appelleraient mutuellement, ce qui ferait crasher le jeu
    :param pseudo: pseudo du joueur, saisi sur la page afficher_page_pseudo()
    :param difficulte: difficulté de la partie, ou None si elle est inconnue (anciennes sauvegardes)
    :return: ne retourne rien
"""
    if hard_mode:
        mode_sauvegarde = "hard"
    elif multijoueur:
        mode_sauvegarde = "multi"
    else:
        mode_sauvegarde = "solo"

    if ratelier is None :
        ratelier = []
    # Déduit de l'état reçu : une partie terminée puis rechargée reste terminée
    game_over = len(ratelier) >= TAILLE_RATELIER
    victoire = plateau_vide(plateau)

    a_sauvegarder = False   # True si des coups seraient perdus en quittant la partie
    message_score = ""      # problème d'enregistrement du score, affiché à la fin

    def afficher():
        afficher_plateau(plateau, ratelier,
                         game_over, victoire,
                         hard_mode, multijoueur,
                         joueur_actif, score_j1, score_j2,
                         message_score, difficulte)

    afficher()

    while True:
        ev = attend_ev()
        fermeture = type_ev(ev) == "Quitte"
        if not fermeture and type_ev(ev) != "ClicGauche":
            continue

        if fermeture or dans(BOUTON_MENU, abscisse(ev), ordonnee(ev)):
            partie_finie = game_over or victoire
            if a_sauvegarder and not partie_finie and not confirmer_depart():
                afficher()
                continue
            if fermeture:
                ferme_fenetre()
                exit()
            if callback_retour_menu:
                callback_retour_menu()
            return # retourne au menu

        elif dans(BOUTON_SAUVEGARDER, abscisse(ev), ordonnee(ev)):
            # Sauvegarde
            try:
                copie = sauvegarder_partie(
                    chemin_sauvegarde(mode_sauvegarde),
                    plateau,
                    ratelier,
                    hard_mode,
                    multijoueur,
                    joueur_actif,
                    score_j1,
                    score_j2,
                    difficulte
                )
                message = "Partie sauvegardée"
                if copie:
                    message += f"\nAncien fichier conservé : {copie}"
                a_sauvegarder = False
            except OSError:
                message = "Sauvegarde impossible"

            # Afficher le message pendant 1 seconde
            ecrire(BOUTON_MENU[2], 80, message, 15, ancrage="ne", tag="message")
            attente(1)
            efface("message")

        elif not game_over:
            lig, col = clic_to_case(ev)

            if 0 <= lig < LIGNES and 0 <= col < COLONNES:
                etat, couleur = plateau[lig][col]

                if etat == 2:
                    plateau[lig][col] = [0, None]
                    ratelier.append(couleur)
                    a_sauvegarder = True

                    gained = verifier_ratelier(ratelier)

                    if multijoueur and joueur_actif == 2:
                        score_j2 += gained
                    else:
                        score_j1 += gained

                    for vy, vx in voisins(lig, col):
                        vet, vcoul = plateau[vy][vx]
                        if vet == 3:
                            plateau[vy][vx] = [2, vcoul]

                    game_over = len(ratelier) >= TAILLE_RATELIER
                    victoire = plateau_vide(plateau)

                    if game_over or victoire:
                        # Le classement ne concerne que les parties à un joueur
                        if not multijoueur:
                            message_score = mettre_a_jour_classement(pseudo, score_j1)
                    elif multijoueur:
                        joueur_actif = 1 if joueur_actif == 2 else 2

                    afficher()
