from fltk import *
from affichage import bouton_relief
from plateau import generer_plateau
from game import boucle_jeu
from sauvegarde import charger_partie, lire_joueurs
from config import *
from config import LARGEUR, HAUTEUR

def afficher_menu(message=""):
    """
    Sert a afficher le menu du jeu a l'écran et ne renvoie rien

    :param message: ligne d'information affichée sous les boutons (vide par défaut)
    """
    efface_tout()

    # Titre + ombre
    texte(LARGEUR//2 + 3, 83, "PICKTOK !",
          taille=65, couleur="#1b1b1b", ancrage="center")
    texte(LARGEUR//2, 80, "PICKTOK !",
          taille=65, couleur="#d4b88c", ancrage="center")

    texte(LARGEUR//2, 150, "Menu Principal",
          taille=32, couleur="#3a3a3a", ancrage="center")

    boutons = [
        ("Solo", 240),
        ("Multijoueur", 310),
        ("Hard Mode", 380),
        ("Charger sauvegarde", 450),
        ("Règles du jeu", 520),
        ("Classement", 590),
        ("Quitter", 660)
    ]

    for label, y in boutons:
        bouton_relief(LARGEUR//2 - 160, y - 30,
                      LARGEUR//2 + 160, y + 30, label)

    texte(LARGEUR//2, 740, message,
          taille=18, couleur="#3a3a3a", ancrage="center")

    mise_a_jour()

def afficher_page_sauvegardes():
    """
    sert a afficher la page de sélection des sauvegardes et attend un clic utilisateur.

    La fonction bloque l’exécution jusqu’à ce que l’utilisateur
    clique sur l’une des sauvegardes ou sur le bouton "Retour au menu".

    Retour :
        "solo"   : si l’utilisateur choisit la sauvegarde SOLO
        "multi"  : si l’utilisateur choisit la sauvegarde MULTI
        "hard"   : si l’utilisateur choisit la sauvegarde HARD MODE
        "retour" : si l’utilisateur clique sur le bouton Retour
    """
    efface_tout()

    texte(LARGEUR//2, 120, "Charger une sauvegarde",
          taille=40, couleur="black", ancrage="center")

    # Boutons des trois slots
    bouton_relief(300, 250, 900, 310, "Sauvegarde SOLO")
    bouton_relief(300, 330, 900, 390, "Sauvegarde MULTI")
    bouton_relief(300, 410, 900, 470, "Sauvegarde HARD MODE")

    # Bouton retour
    bouton_relief(300, 520, 900, 580, "Retour au menu")

    mise_a_jour()

    while True:
        ev = attend_ev()

        if type_ev(ev) == "Quitte":
            ferme_fenetre()
            exit()

        if type_ev(ev) == "ClicGauche":
            x, y = abscisse(ev), ordonnee(ev)

            # SOLO
            if 250 <= y <= 310 and 300 <= x <= 900:
                return "solo"

            # MULTI
            if 330 <= y <= 390 and 300 <= x <= 900:
                return "multi"

            # HARD
            if 410 <= y <= 470 and 300 <= x <= 900:
                return "hard"

            # RETOUR
            if 520 <= y <= 580 and 300 <= x <= 900:
                return "retour"


def afficher_classement_solo():
    """
    Lit les profils du fichier "player.json" avec lire_joueurs() ; s'il est absent ou invalide, le classement est vide.
    On utilise la fonction sorted() pour trier la liste contenue dans la variable "players" :
        - en fonction des points,
        - et dans l'ordre décroissant.
    Puis on utilise une boucle "for" pour créer le classement.
    La couleur et la taille du texte change en fonction de la position du joueur dans le classement.
    """
    players = lire_joueurs(FICHIER_JOUEURS) or []

    efface_tout()  
    joueurs_trier = sorted(players, key=lambda x: x["pts"], reverse=True)
    
    #Titre de la page
    texte(LARGEUR//2, 90, "Classement SOLO", taille=40, couleur="black", ancrage="center")
    
    #Podium de couleur 
    couleurs = ["gold", "grey", "brown"] 
    tailles = [35, 30, 25]

    for i, players in enumerate(joueurs_trier):
        couleur = couleurs[i] if i < 3 else "black"
        taille = tailles[i] if i < 3 else 20
        y = 180 + 60 * i if i < 3 else 360 + 50 * (i - 3)
        texte(LARGEUR//2, y, f"{i+1}. {players['pseudo']} {players['pts']} pts",
              taille=taille, couleur=couleur, ancrage="center")
    
    bouton_relief(30, 30, 200, 80, "Retour")
    
    mise_a_jour()

    while True:
        ev = attend_ev()
        if type_ev(ev) == "Quitte":
            ferme_fenetre()
            exit()
        if type_ev(ev) == "ClicGauche":
            x, y = abscisse(ev), ordonnee(ev)
            if 30 <= x <= 30 + 200 and 30 <= y <= 30 + 80:
                return    
            

def boucle_menu(pseudo):
    """
    Cette fonction permet de choisir un bouton dans le menu et de l’exécuter.

    :param pseudo: pseudo du joueur, transmis à chaque partie
    :return: ne retourne rien
    """
    afficher_menu()

    while True:
        ev = attend_ev()

        if type_ev(ev) == "Quitte":
            ferme_fenetre()
            exit()

        if type_ev(ev) == "ClicGauche":
            x, y = abscisse(ev), ordonnee(ev)

            # SOLO
            if 240-30 <= y <= 240+30 and LARGEUR//2 - 160 <= x <= LARGEUR//2 + 160:
                choix = afficher_page_difficulte()
                if choix is None :
                    afficher_menu()
                    continue

                plateau = generer_plateau(choix)
                boucle_jeu(plateau, difficulte=choix, callback_retour_menu=afficher_menu, pseudo=pseudo)
                continue

            # MULTI
            elif 310-30 <= y <= 310+30 and LARGEUR//2 - 160 <= x <= LARGEUR//2 + 160:
                choix = afficher_page_difficulte()
                if choix is None :
                    afficher_menu()
                    continue

                plateau = generer_plateau(choix)
                boucle_jeu(plateau, difficulte=choix, multijoueur=True, callback_retour_menu=afficher_menu, pseudo=pseudo)
                continue

            # HARD MODE
            elif 380-30 <= y <= 380+30 and LARGEUR//2 - 160 <= x <= LARGEUR//2 + 160:
                choix = afficher_page_difficulte()
                if choix is None :
                    afficher_menu()
                    continue

                plateau = generer_plateau(choix)
                boucle_jeu(plateau, difficulte=choix, hard_mode=True, callback_retour_menu=afficher_menu, pseudo=pseudo)
                continue
            # CHARGER SAUVEGARDE
            elif 450-30 <= y <= 450+30 and LARGEUR//2 - 160 <= x <= LARGEUR//2 + 160:
                choix = afficher_page_sauvegardes()

                if choix == "solo":
                    fichier = chemin_sauvegarde("solo")
                elif choix == "multi":
                    fichier = chemin_sauvegarde("multi")
                elif choix == "hard":
                    fichier = chemin_sauvegarde("hard")
                else:
                    afficher_menu()
                    continue

                sauvegarde = charger_partie(fichier)
                message = ""

                if sauvegarde is not None:
                    (plateau, ratelier, hard_mode, multijoueur,
                     joueur_actif, score_j1, score_j2) = sauvegarde

                    boucle_jeu(
                        plateau,
                        callback_retour_menu=afficher_menu,
                        difficulte=choix,
                        hard_mode=hard_mode,
                        multijoueur=multijoueur,
                        joueur_actif=joueur_actif,
                        score_j1=score_j1,
                        score_j2=score_j2,
                        ratelier=ratelier,
                        pseudo=pseudo
                    )
                elif fichier.exists():
                    message = "Sauvegarde illisible (fichier conservé)."
                else:
                    message = "Aucune sauvegarde pour ce mode."

                afficher_menu(message)


            # REGLES
            elif 520-30 <= y <= 520+30 and LARGEUR//2 - 160 <= x <= LARGEUR//2 + 160:
                afficher_page_regles()
                afficher_menu()
                
            #CLASSEMENT
            elif 590-30 <= y <= 590+30 and LARGEUR//2 - 160 <= x <= LARGEUR//2 + 160:
                afficher_classement_solo()
                afficher_menu()

            # QUITTER
            elif 660-30 <= y <= 660+30 and LARGEUR//2 - 160 <= x <= LARGEUR//2 + 160:
                ferme_fenetre()
                exit()


def afficher_page_regles():
    """
    Sert a afficher les règles du jeu PICKTOK, réparties sur deux pages.

    Page 1 : principe du jeu, jetons, râtelier et points, fin de partie.
    Page 2 : modes de jeu, difficultés, sauvegarde et classement.

    Les boutons « Suivant » et « Précédent » permettent de passer d'une page
    à l'autre. La fonction bloque l'exécution jusqu'à ce que l'utilisateur
    clique sur « Retour » ou ferme la fenêtre.

    Retour :
        Aucun (retour au menu après un clic sur « Retour »).
    """
    page = 1

    # Coordonnées des boutons (x1, y1, x2, y2)
    retour = (30, 30, 200, 80)
    suivant = (LARGEUR - 230, HAUTEUR - 100, LARGEUR - 30, HAUTEUR - 40)
    precedent = (30, HAUTEUR - 100, 230, HAUTEUR - 40)

    def dans(bouton, x, y):
        x1, y1, x2, y2 = bouton
        return x1 <= x <= x2 and y1 <= y <= y2

    def dessiner_page():
        efface_tout()

        texte(LARGEUR//2, 70, "Règles du jeu – PICKTOK",
              taille=38, couleur="black", ancrage="center")

        y = 150
        inter = 30

        def L(txt, t=20, col="black"):
            nonlocal y
            texte(LARGEUR//2, y, txt, taille=t, couleur=col, ancrage="center")
            y += inter

        def titre(txt):
            nonlocal y
            y += 15
            L(txt, 26, "red")

        if page == 1:
            titre("PRINCIPE DU JEU")
            L("Plateau de 10 × 8 cases avec des cases noires et des jetons de couleur.")
            L("Le but : vider le plateau en capturant tous les jetons.")

            titre("LES JETONS")
            L("Chaque jeton a 2 faces :")
            L("• Face pleine : le jeton est capturable")
            L("• Face creuse (cercle blanc) : le jeton n'est pas encore capturable")
            L("Au départ, seuls les jetons de la première ligne sont capturables.")
            L("Capturer un jeton rend capturables ses voisins (haut, bas, gauche, droite).")

            titre("RÂTELIER & POINTS")
            L("Chaque jeton capturé est placé dans le râtelier (5 places).")
            L("3 jetons de même couleur forment une triplette : ils disparaissent.")
            L("Une triplette rapporte 1 point.")
            L("Bonus : 2 points si le 3e jeton de la triplette arrive en 5e place.")

            titre("FIN DE PARTIE")
            L("• Plateau vidé = victoire.")
            L("• Râtelier plein (5 jetons) = défaite.")

            bouton_relief(*suivant, "Suivant >", 20)
            texte(LARGEUR//2, HAUTEUR - 70, "Page 1 / 2",
                  taille=18, couleur="#3a3a3a", ancrage="center")

        else:
            titre("MODE SOLO")
            L("Capturez les jetons jusqu'à vider le plateau.")
            L("Votre meilleur score est enregistré dans le classement.")

            titre("MODE MULTIJOUEUR")
            L("Deux joueurs jouent chacun leur tour sur le même plateau.")
            L("Une triplette rapporte les points au joueur qui l'a formée.")
            L("Le joueur qui remplit le râtelier perd la partie.")
            L("Plateau vidé : le joueur avec le plus de points gagne (ou égalité).")

            titre("HARD MODE")
            L("Mêmes règles qu'en solo, mais le râtelier est une pile :")
            L("seul le dernier jeton capturé est visible, avec le nombre de jetons.")
            L("À vous de retenir les couleurs déjà placées !")

            titre("DIFFICULTÉS")
            L("Facile : 20 cases noires, 5 couleurs")
            L("Moyen : 23 cases noires, 6 couleurs")
            L("Difficile : 26 cases noires, 7 couleurs")

            titre("SAUVEGARDE & CLASSEMENT")
            L("Le bouton « Sauvegarder » enregistre la partie en cours (un emplacement par mode).")
            L("Le menu « Classement » affiche les meilleurs scores en solo.")

            bouton_relief(*precedent, "< Précédent", 20)
            texte(LARGEUR//2, HAUTEUR - 70, "Page 2 / 2",
                  taille=18, couleur="#3a3a3a", ancrage="center")

        bouton_relief(*retour, "Retour")
        mise_a_jour()

    dessiner_page()

    # Boucle d'attente clic
    while True:
        ev = attend_ev()
        if type_ev(ev) == "Quitte":
            ferme_fenetre()
            exit()
        if type_ev(ev) == "ClicGauche":
            x, y = abscisse(ev), ordonnee(ev)
            if dans(retour, x, y):
                return
            if page == 1 and dans(suivant, x, y):
                page = 2
                dessiner_page()
            elif page == 2 and dans(precedent, x, y):
                page = 1
                dessiner_page()

def afficher_page_difficulte():
    """ Sert a afficher la page de difficulté contenant les boutons Facile , moyens , difficiles et retours
        Attend un clic de l'utilisateur et n'a pas de parametre
        retour "facile" , "moyen" ou "difficile" selon le bouton cliqué
        et None si l'utilisateur clique sur Retour """
    efface_tout()

    texte(LARGEUR//2, 120, "Choisir la difficulté",
          taille=40, couleur="black", ancrage="center")

    # Boutons
    bouton_relief(LARGEUR//2 - 200, 250, LARGEUR//2 + 200, 320, "Facile")
    bouton_relief(LARGEUR//2 - 200, 350, LARGEUR//2 + 200, 420, "Moyen")
    bouton_relief(LARGEUR//2 - 200, 450, LARGEUR//2 + 200, 520, "Difficile")

    # Bouton retour
    bouton_relief(30, 30, 200, 80, "Retour")

    mise_a_jour()

    while True:
        ev = attend_ev()

        if type_ev(ev) == "Quitte":
            ferme_fenetre()
            exit()

        if type_ev(ev) == "ClicGauche":
            x, y = abscisse(ev), ordonnee(ev)

            # FACILE
            if 250 <= y <= 320 and LARGEUR//2 - 200 <= x <= LARGEUR//2 + 200:
                return "facile"

            # MOYEN
            if 350 <= y <= 420 and LARGEUR//2 - 200 <= x <= LARGEUR//2 + 200:
                return "moyen"

            # DIFFICILE
            if 450 <= y <= 520 and LARGEUR//2 - 200 <= x <= LARGEUR//2 + 200:
                return "difficile"

            # RETOUR
            if 30 <= x <= 200 and 30 <= y <= 80:
                return None

