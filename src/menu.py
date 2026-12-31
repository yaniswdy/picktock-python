from time import perf_counter
from fltk import *
from affichage import (afficher_image, bouton, dans, dessine_echarpe, ecrire, ecrire_lignes,
                       intertitre, mesurer, nouvelle_page, raccourcir)
from plateau import generer_plateau
from game import attendre_bouton, boucle_jeu
from sauvegarde import charger_partie, lire_joueurs
from config import *

# Boutons du menu : {libellé: zone (x1, y1, x2, y2)}
BOUTONS_MENU = {
    "Solo": (60, 338, 410, 398),
    "Multijoueur": (60, 416, 410, 476),
    "Hard Mode": (60, 494, 410, 554),
    "Charger une partie": (580, 408, 920, 450),
    "Règles du jeu": (580, 460, 920, 502),
    "Classement": (580, 512, 920, 554),
    "Quitter": (580, 564, 920, 606)
}
BOUTON_RETOUR = (26, 32, 162, 76)

# Durée maximale d'un double-clic, en secondes
DOUBLE_CLIC = 0.4

SYMBOLES = ["Triangle", "Carré", "Losange", "Étoile", "Croix", "Barres", "Hexagone"]

# Règles du jeu : une liste par page, qui contient des triplets (intertitre, sa position,
# lignes de texte). Chaque ligne a sa position (x, y), car elle entoure une illustration.
REGLES = [
    [
        ("Tirez sur le bon fil", (60, 146), [
            (142, 210, "En couleur, un brin qui dépasse :"),
            (142, 234, "le jeton est capturable. Cliquez dessus."),
            (142, 290, "Simple contour brodé :"),
            (142, 314, "le jeton est encore retenu."),
            (60, 362, "Au départ, seule la première ligne est libre.")]),
        ("Libérez les voisins", (620, 146), [
            (620, 382, "Un jeton capturé libère ses voisins"),
            (620, 406, "du haut, du bas, de gauche et de droite.")]),
        ("Sept laines, sept symboles", (60, 446), [])
    ],
    [
        ("Trois pareils : 1 point", (60, 146), [
            (60, 316, "Trois jetons de même couleur se défont."),
            (60, 340, "Leur laine tricote une raie de votre écharpe.")]),
        ("Le bonus : 2 points", (590, 146), [
            (590, 316, "Le troisième jeton arrive à la 5e place :"),
            (590, 340, "la triplette tricote deux raies.")]),
        ("Fin de partie", (60, 396), [
            (60, 440, "Plateau vidé : victoire."),
            (60, 466, "Aiguille pleine, 5 jetons : défaite.")]),
        ("Difficultés", (590, 396), [
            (590, 440, "Facile"), (700, 440, "20 cases sans jeton, 5 couleurs"),
            (590, 466, "Moyen"), (700, 466, "23 cases sans jeton, 6 couleurs"),
            (590, 492, "Difficile"), (700, 492, "26 cases sans jeton, 7 couleurs")])
    ],
    [
        ("Solo", (60, 146), [
            (60, 188, "Videz le plateau. Votre meilleur"),
            (60, 212, "score entre au classement.")]),
        ("Multijoueur", (590, 146), [
            (590, 188, "Chacun son tour, même plateau et même aiguille."),
            (590, 212, "Plateau vidé : la plus longue écharpe gagne."),
            (590, 236, "Celui qui remplit l'aiguille perd.")]),
        ("Hard Mode", (60, 356), [
            (60, 398, "Seul le dernier jeton reste à l'endroit."),
            (60, 422, "Retenez les couleurs des autres !")]),
        ("Sauvegarde", (590, 356), [
            (590, 398, "« Sauvegarder » garde une partie par mode."),
            (590, 422, "« Charger une partie » la reprend.")]),
        ("Classement", (590, 470), [
            (590, 512, "Les dix meilleurs scores des parties"),
            (590, 536, "à un joueur.")])
    ]
]


def afficher_page_pseudo():
    """
    Affiche la page de saisie du pseudo et attend que le joueur valide,
    avec le bouton « Jouer » ou la touche Entrée. Un pseudo vide est refusé.

    :return: le pseudo, exactement comme il a été saisi
    """
    # Entre les deux colonnes de boutons du menu : le 2e clic d'un double-clic n'y choisit rien.
    jouer = (415, 510, 575, 566)
    pseudo = ""
    message = ""

    while True:
        nouvelle_page("Pseudo")
        intertitre(380, 346, "Votre pseudo")
        visible = raccourcir(pseudo, 415, 3, garder_fin=True)
        ecrire(279, 426, visible, 3)
        ecrire(282 + mesurer(visible, 3), 426, "_", 3)  # curseur
        bouton(jouer, "Jouer", principal=True)
        ecrire(495, 592, message, 3, ancrage="n")
        mise_a_jour()

        ev = attend_ev()
        valider = False
        if type_ev(ev) == "Quitte":
            ferme_fenetre()
            exit()
        elif type_ev(ev) == "ClicGauche":
            valider = dans(jouer, abscisse(ev), ordonnee(ev))
        elif type_ev(ev) == "Touche":
            message = ""
            # On lit directement l'événement Tk, ev[1] : il contient le caractère tapé (accents
            # compris), et touche(ev) plante sur les touches que Tk ne sait pas nommer.
            if ev[1].keysym in ("Return", "KP_Enter"):
                valider = True
            elif ev[1].keysym == "BackSpace":
                pseudo = pseudo[:-1]
            elif ev[1].char.isprintable():
                pseudo += ev[1].char

        if valider:
            if pseudo.strip():
                return pseudo
            message = "Entrez un pseudo pour jouer."


def afficher_menu(message=""):
    """
    Sert a afficher le menu du jeu a l'écran et ne renvoie rien

    :param message: information affichée sous les boutons, sur trois lignes au plus
                    (vide par défaut)
    """
    nouvelle_page("PickTok")
    for libelle, zone in BOUTONS_MENU.items():
        bouton(zone, libelle, principal=(libelle == "Solo"))
    ecrire_lignes(60, 584, message, 390, 3)
    mise_a_jour()


def afficher_page_sauvegardes():
    """
    sert a afficher la page de sélection des sauvegardes et attend un clic utilisateur.

    La fonction bloque l’exécution jusqu’à ce que l’utilisateur
    clique sur l’une des sauvegardes ou sur le bouton "Retour".

    Retour :
        "solo"   : si l’utilisateur choisit la sauvegarde SOLO
        "multi"  : si l’utilisateur choisit la sauvegarde MULTI
        "hard"   : si l’utilisateur choisit la sauvegarde HARD MODE
        "retour" : si l’utilisateur clique sur le bouton Retour
    """
    # Boutons à droite du plateau : le 2e clic d'un double-clic capturerait un jeton
    # de la partie chargée.
    boutons = {
        "Solo": (560, 190, 940, 246),
        "Multijoueur": (560, 264, 940, 320),
        "Hard Mode": (560, 338, 940, 394),
        "Retour": BOUTON_RETOUR
    }
    nouvelle_page("Charger")
    intertitre(80, 206, "Une partie gardée")
    intertitre(80, 250, "par mode de jeu.")
    for libelle, zone in boutons.items():
        bouton(zone, libelle)
    mise_a_jour()

    choix = {"Solo": "solo", "Multijoueur": "multi", "Hard Mode": "hard", "Retour": "retour"}
    return choix[attendre_bouton(boutons)]


def afficher_classement_solo():
    """
    Lit les profils du fichier "player.json" avec lire_joueurs() ; s'il est absent, invalide ou inaccessible, le classement est vide.
    On utilise la fonction sorted() pour trier la liste contenue dans la variable "players" :
        - en fonction des points,
        - et dans l'ordre décroissant.
    Puis on utilise une boucle "for" pour afficher les dix premiers.
    Chaque joueur a son écharpe, une raie par point ; celles du podium ont leur propre laine.
    """
    try:
        players = lire_joueurs(FICHIER_JOUEURS) or []
    except OSError:
        players = []

    joueurs_trier = sorted(players, key=lambda x: x["pts"], reverse=True)

    nouvelle_page("Classement")
    if not joueurs_trier:
        ecrire(LARGEUR//2, 300, "Aucun score pour le moment.", 3, ancrage="n")

    #Podium de couleur
    podium = ["yellow", "grey", "orange"]

    for i, joueur in enumerate(joueurs_trier[:10]):
        y = 146 + i*50
        ecrire(100, y + 4, i + 1, 3, ancrage="ne")
        # split() : un fichier modifié peut contenir des retours à la ligne ou des tabulations
        pseudo = " ".join(joueur["pseudo"].split())
        ecrire(130, y + 4, raccourcir(pseudo, 250, 3), 3)
        # 40 raies tiennent entre le pseudo et les points ; un fichier modifié peut contenir
        # un score négatif : range() ne dessine alors aucune raie
        dessine_echarpe(400, y, min(joueur["pts"], 40), 7, podium[i] if i < 3 else "framboise")
        points = f"{joueur['pts']} point" + ("s" if joueur["pts"] > 1 else "")
        taille = 3 if mesurer(points, 3) <= 200 else 2
        ecrire(1040, y + 4, raccourcir(points, 200, taille), taille, ancrage="ne")

    bouton(BOUTON_RETOUR, "Retour")
    mise_a_jour()
    attendre_bouton({"Retour": BOUTON_RETOUR})


def boucle_menu(pseudo, message=""):
    """
    Cette fonction permet de choisir un bouton dans le menu et de l’exécuter.

    :param pseudo: pseudo du joueur, transmis à chaque partie
    :param message: message affiché au premier menu (accueil du joueur)
    :return: ne retourne rien
    """
    afficher_menu(message)

    while True:
        choix = attendre_bouton(BOUTONS_MENU)

        if choix in ("Solo", "Multijoueur", "Hard Mode"):
            difficulte = afficher_page_difficulte()
            if difficulte is None:
                afficher_menu()
                continue

            plateau = generer_plateau(difficulte)
            boucle_jeu(plateau, hard_mode=(choix == "Hard Mode"), multijoueur=(choix == "Multijoueur"),
                       callback_retour_menu=afficher_menu, pseudo=pseudo, difficulte=difficulte)

        elif choix == "Charger une partie":
            emplacement = afficher_page_sauvegardes()
            if emplacement == "retour":
                afficher_menu()
                continue

            fichier = chemin_sauvegarde(emplacement)
            try:
                sauvegarde = charger_partie(fichier)
            except OSError:
                afficher_menu("Sauvegarde inaccessible.")
                continue

            if sauvegarde is not None:
                (plateau, ratelier, hard_mode, multijoueur,
                 joueur_actif, score_j1, score_j2, difficulte) = sauvegarde

                boucle_jeu(
                    plateau,
                    callback_retour_menu=afficher_menu,
                    hard_mode=hard_mode,
                    multijoueur=multijoueur,
                    joueur_actif=joueur_actif,
                    score_j1=score_j1,
                    score_j2=score_j2,
                    ratelier=ratelier,
                    pseudo=pseudo,
                    difficulte=difficulte
                )
            elif fichier.exists():
                afficher_menu("Sauvegarde illisible (fichier conservé).")
            else:
                afficher_menu("Aucune sauvegarde pour ce mode.")

        elif choix == "Règles du jeu":
            afficher_page_regles()
            afficher_menu()

        elif choix == "Classement":
            afficher_classement_solo()
            afficher_menu()

        else:  # Quitter
            ferme_fenetre()
            exit()


def afficher_page_regles():
    """
    Sert a afficher les règles du jeu PICKTOK (REGLES), réparties sur trois pages.

    Les boutons « Suivant » et « Précédent » permettent de passer d'une page
    à l'autre. La fonction bloque l'exécution jusqu'à ce que l'utilisateur
    clique sur « Retour » ou ferme la fenêtre.

    Retour :
        Aucun (retour au menu après un clic sur « Retour »).
    """
    page = 1

    while True:
        nouvelle_page("Règles du jeu")
        afficher_image(0, 0, f"regles_{page}")  # les illustrations
        for titre, position, lignes in REGLES[page - 1]:
            intertitre(*position, titre)
            for x, y, phrase in lignes:
                ecrire(x, y, phrase)
        if page == 1:
            for i, symbole in enumerate(SYMBOLES):
                ecrire(130 + i*140, 570, symbole, ancrage="n")

        boutons = {"Retour": BOUTON_RETOUR}
        if page > 1:
            boutons["Précédent"] = (30, 604, 180, 646)
        if page < len(REGLES):
            boutons["Suivant"] = (920, 604, 1070, 646)
        for libelle, zone in boutons.items():
            bouton(zone, libelle)
        ecrire(LARGEUR//2, 618, f"Page {page} sur {len(REGLES)}", ancrage="n")
        mise_a_jour()

        affichee = perf_counter()
        choix = attendre_bouton(boutons)
        # Les boutons restent au même endroit : le 2e clic d'un double-clic sauterait une page
        while choix != "Retour" and perf_counter() - affichee < DOUBLE_CLIC:
            choix = attendre_bouton(boutons)
        if choix == "Retour":
            return
        page += 1 if choix == "Suivant" else -1


def afficher_page_difficulte():
    """ Sert a afficher la page de difficulté contenant les boutons Facile , moyens , difficiles et retours
        Attend un clic de l'utilisateur et n'a pas de parametre
        retour "facile" , "moyen" ou "difficile" selon le bouton cliqué
        et None si l'utilisateur clique sur Retour """
    boutons = {
        "Facile": (640, 180, 980, 246),
        "Moyen": (640, 346, 980, 412),
        "Difficile": (640, 512, 980, 578),
        "Retour": BOUTON_RETOUR
    }
    nouvelle_page("Difficulté")
    for libelle, zone in boutons.items():
        bouton(zone, libelle)

    # Boutons à l'écart de ceux du menu et du plateau : un double-clic n'y choisit rien.
    # Rappel des réglages de tirer_plateau, dans plateau.py
    for y, cases_noires, nb_couleurs in ((178, 20, 5), (344, 23, 6), (510, 26, 7)):
        ecrire(214, y, f"{cases_noires} cases sans jeton")
        ecrire(214, y + 28, f"{nb_couleurs} couleurs")
    mise_a_jour()

    choix = attendre_bouton(boutons)
    return None if choix == "Retour" else choix.lower()
