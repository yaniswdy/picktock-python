from fltk import *
from affichage import afficher_plateau, bouton_relief
from plateau import voisins, plateau_vide
from ratelier import verifier_ratelier
from sauvegarde import sauvegarder_partie, charger_partie
from utils import clic_to_case
from config import *
import json
from sauvegarde import profilplayer


def boucle_jeu(plateau,difficulte="moyen", hard_mode=False, multijoueur=False,
               joueur_actif=1, score_j1=0, score_j2=0, ratelier=None, callback_retour_menu=None, pseudo=profilplayer()):
    """
    La boucle principale du jeu, celle qui fait tourner tous les modes de jeu selon l’état des paramètres.

    :param plateau: plateau du jeu
    :param difficulte: détermine le nombre de cases noires et de couleurs de pions (moyen par défaut)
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
    :param pseudo: pseudo du joueur, retourné par la fonction profilplayer()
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
    game_over = False

    afficher_plateau(plateau, ratelier,
                     game_over, False,
                     hard_mode, multijoueur,
                     joueur_actif, score_j1, score_j2)

    # Coordonnées du bouton Retour au menu
    bouton_x1, bouton_y1 = LARGEUR - 230, 20   # coin supérieur gauche
    bouton_x2, bouton_y2 = LARGEUR - 30, 70    # coin inférieur droit

    # Dessiner le bouton Retour au menu
    bouton_relief(bouton_x1, bouton_y1, bouton_x2, bouton_y2, "Retour au menu", 18)
    mise_a_jour()

    # Bouton sauvegarde
    save_x1, save_y1 = LARGEUR - 230, 90
    save_x2, save_y2 = LARGEUR - 30, 140

    bouton_relief(save_x1, save_y1, save_x2, save_y2, "Sauvegarder", 18)
    mise_a_jour()

    while True:
        ev = attend_ev()
        if type_ev(ev) == "Quitte":
            ferme_fenetre()
            exit()

        elif type_ev(ev) == "ClicGauche":
            mx, my = abscisse(ev), ordonnee(ev)
            if bouton_x1 <= mx <= bouton_x2 and bouton_y1 <= my <= bouton_y2:
                if callback_retour_menu:
                    callback_retour_menu()
                return # retourne au menu

            if save_x1 <= mx <= save_x2 and save_y1 <= my <= save_y2:

                # 1) Sauvegarde
                sauvegarder_partie(
                    f"sauvegarde_{mode_sauvegarde}.json",
                    plateau,
                    ratelier,
                    hard_mode,
                    multijoueur,
                    joueur_actif,
                    score_j1,
                    score_j2
                )
                # 5) Attendre 1 secondes
                attente(1)
                continue


            elif not game_over:
                lig, col = clic_to_case(ev)

                if 0 <= lig < LIGNES and 0 <= col < COLONNES:
                    etat, couleur = plateau[lig][col]

                    if etat == 2:
                        plateau[lig][col] = [0, None]
                        ratelier.append(couleur)

                        gained = verifier_ratelier(ratelier)

                        if multijoueur:
                            if joueur_actif == 1:
                                score_j1 += gained
                            else:
                                score_j2 += gained
                        else:
                            score_j1 += gained

                        if len(ratelier) >= TAILLE_RATELIER:
                            game_over = True
                            with open("player.json", "r") as f:
                                players = json.load(f)
                            for joueur in players:
                                if joueur["pseudo"] == pseudo:
                                    if joueur["pts"] < score_j1:
                                        joueur["pts"] = score_j1
                                        with open("player.json", "w") as f:
                                            json.dump(players, f)

                        for vy, vx in voisins(lig, col):
                            vet, vcoul = plateau[vy][vx]
                            if vet == 3:
                                plateau[vy][vx] = [2, vcoul]

                        victoire = plateau_vide(plateau)
                        
                        if victoire :
                            with open("player.json", "r") as f:
                                players = json.load(f)
                            for joueur in players:
                                if joueur["pseudo"] == pseudo:
                                    if joueur["pts"] < score_j1:
                                        joueur["pts"] = score_j1
                                        with open("player.json", "w") as f:
                                            json.dump(players, f)
                            
                            
                        if multijoueur and not game_over and not victoire:
                            joueur_actif = 1 if joueur_actif == 2 else 2

                        afficher_plateau(
                            plateau, ratelier,
                            game_over, victoire,
                            hard_mode, multijoueur,
                            joueur_actif, score_j1, score_j2
                        )
                        bouton_relief(bouton_x1, bouton_y1, bouton_x2, bouton_y2, "Retour au menu", 18)
                        bouton_relief(save_x1, save_y1, save_x2, save_y2, "Sauvegarder", 18)
                        mise_a_jour()

