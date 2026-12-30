from fltk import *
from affichage import (bouton, dans, dessine_pion, dessine_titre, disque, ecrire, nouvelle_page,
                       panneau, raccourcir, symbole)
from plateau import generer_plateau
from game import attendre_bouton, boucle_jeu
from sauvegarde import charger_partie, lire_joueurs
from config import *

# Boutons du menu : {libellé: zone (x1, y1, x2, y2)}
BOUTONS_MENU = {
    "Solo": (80, 256, 400, 298),
    "Multijoueur": (80, 306, 400, 348),
    "Hard Mode": (80, 356, 400, 398),
    "Charger une partie": (80, 420, 400, 462),
    "Règles du jeu": (80, 470, 400, 512),
    "Classement": (80, 520, 400, 562),
    "Quitter": (80, 570, 400, 612)
}
BOUTON_RETOUR = (30, 30, 150, 72)

# Décor du menu, toujours le même : le tirer au hasard changerait les plateaux
# obtenus avec une graine fixée. Une lettre par jeton (majuscule : capturable),
# un point pour une case noire.
DECOR = [
    ".bJpoVv",
    "bppp.vr",
    "j.ggpbr",
    "rjJJJj.",
    "gbgpj.b",
    "pg.ogjg",
    "jbbjjo.",
    "gog.gjp"
]
LETTRES = {"r": "red", "b": "blue", "v": "green", "j": "yellow",
           "o": "orange", "g": "grey", "p": "purple"}

# Règles du jeu : une liste par page, qui contient des couples (titre, lignes)
REGLES = [
    [
        ("Principe du jeu", [
            "Plateau de 10 × 8 cases avec des cases noires et des jetons de couleur.",
            "Le but : vider le plateau en capturant tous les jetons."]),
        ("Les jetons", [
            "Grand jeton plein, cerclé de blanc : il est capturable.",
            "Petit anneau creux : il n'est pas encore capturable.",
            "Au départ, seuls les jetons de la première ligne sont capturables.",
            "Capturer un jeton rend capturables ses voisins (haut, bas, gauche, droite)."]),
        ("Les couleurs", [
            "Chaque couleur a son symbole, le même sur le plateau et dans le râtelier."])
    ],
    [
        ("Râtelier et points", [
            "Chaque jeton capturé est placé dans le râtelier (5 places).",
            "3 jetons de même couleur forment une triplette : ils disparaissent.",
            "Une triplette rapporte 1 point.",
            "Bonus : 2 points si le 3e jeton de la triplette arrive en 5e place."]),
        ("Fin de partie", [
            "Plateau vidé : victoire.",
            "Râtelier plein (5 jetons) : défaite."]),
        ("Difficultés", [
            "Facile : 20 cases noires, 5 couleurs",
            "Moyen : 23 cases noires, 6 couleurs",
            "Difficile : 26 cases noires, 7 couleurs"])
    ],
    [
        ("Mode Solo", [
            "Capturez les jetons jusqu'à vider le plateau.",
            "Votre meilleur score est enregistré dans le classement."]),
        ("Mode Multijoueur", [
            "Deux joueurs jouent chacun leur tour sur le même plateau.",
            "Une triplette rapporte les points au joueur qui l'a formée.",
            "Le joueur qui remplit le râtelier perd la partie.",
            "Plateau vidé : le joueur avec le plus de points gagne (ou égalité)."]),
        ("Hard Mode", [
            "Mêmes règles qu'en solo, mais seul le dernier jeton capturé est visible",
            "dans le râtelier. À vous de retenir les couleurs déjà placées !"]),
        ("Sauvegarde et classement", [
            "« Sauvegarder » enregistre la partie en cours (un emplacement par mode).",
            "« Classement » affiche les dix meilleurs scores des parties à un joueur."])
    ]
]


def afficher_page_pseudo():
    """
    Affiche la page de saisie du pseudo et attend que le joueur valide,
    avec le bouton « Jouer » ou la touche Entrée. Un pseudo vide est refusé.

    :return: le pseudo, exactement comme il a été saisi
    """
    jouer = (370, 432, 730, 480)
    pseudo = ""
    message = ""

    while True:
        nouvelle_page()
        dessine_titre(323, 130, 100)
        ecrire(370, 316, "Votre pseudo", 17, TEXTE_SECONDAIRE)
        panneau(370, 346, 730, 398)
        visible = raccourcir(pseudo, 316, 20, garder_fin=True)
        ecrire(390, 372, visible, 20, ancrage="w")
        curseur = 392 + taille_texte(visible, POLICE, -20)[0]
        ligne(curseur, 360, curseur, 384, ACCENT, 2)
        bouton(jouer, "Jouer", principal=True)
        ecrire(LARGEUR//2, 510, message, 17, DANGER, ancrage="center")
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

    :param message: ligne d'information affichée sous les boutons (vide par défaut)
    """
    nouvelle_page()
    dessine_titre(80, 90, 80)
    ecrire(80, 200, "Videz le plateau. Ne remplissez jamais le râtelier.", 16, TEXTE_SECONDAIRE)

    for libelle, zone in BOUTONS_MENU.items():
        bouton(zone, libelle, principal=(libelle == "Solo"))
    ecrire(80, 638, raccourcir(message, LARGEUR - 160, 15), 15, ancrage="w")

    for i, rangee in enumerate(DECOR):
        for j, lettre in enumerate(rangee):
            if lettre != ".":
                x, y = 560 + j*74, 70 + i*74
                panneau(x - 31, y - 31, x + 31, y + 31)
                dessine_pion(x, y, LETTRES[lettre.lower()], plein=lettre.isupper())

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
        "Solo": (560, 220, 880, 276),
        "Multijoueur": (560, 296, 880, 352),
        "Hard Mode": (560, 372, 880, 428),
        "Retour": BOUTON_RETOUR
    }
    nouvelle_page("Charger une partie")
    ecrire(190, 324, "Une partie sauvegardée par mode de jeu.", 17, TEXTE_SECONDAIRE, ancrage="w")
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
    La couleur et la taille du texte change en fonction de la position du joueur dans le classement.
    """
    try:
        players = lire_joueurs(FICHIER_JOUEURS) or []
    except OSError:
        players = []

    joueurs_trier = sorted(players, key=lambda x: x["pts"], reverse=True)

    nouvelle_page("Les dix meilleurs scores")
    if not joueurs_trier:
        ecrire(LARGEUR//2, 300, "Aucun score pour le moment.", 19, TEXTE_SECONDAIRE,
               ancrage="center")

    #Podium de couleur
    podium = [TEINTES["yellow"], TEINTES["grey"], TEINTES["orange"]]

    for i, joueur in enumerate(joueurs_trier[:10]):
        y = 104 + i*53
        milieu = y + 23
        points = f"{joueur['pts']} point" + ("s" if joueur["pts"] > 1 else "")
        panneau(250, y, 850, y + 46)
        ecrire(290, milieu, i + 1, 24 if i < 3 else 19, podium[i] if i < 3 else TEXTE_SECONDAIRE,
               ancrage="center", police=POLICE_TITRE)
        ecrire(330, milieu, raccourcir(joueur["pseudo"], 340, 19), 19, ancrage="w")
        ecrire(826, milieu, points, 19, podium[i] if i < 3 else TEXTE,
               ancrage="e", police=POLICE_TITRE)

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


def dessiner_exemples(page):
    """
    Dessine les jetons qui illustrent une page des règles.

    :param page: numéro de la page, de 1 à 3 (la page 3 n'a pas d'exemple)
    """
    if page == 1:
        dessine_pion(860, 236, "blue", True, FOND)
        ecrire(900, 236, "Capturable", 17, ancrage="w")
        dessine_pion(860, 292, "blue", False, FOND)
        ecrire(900, 292, "Non capturable", 17, TEXTE_SECONDAIRE, ancrage="w")

        symboles = ["Triangle", "Carré", "Losange", "Étoile", "Croix", "Barres", "Hexagone"]
        for i, nom in enumerate(symboles):
            x = 160 + i*130
            dessine_pion(x, 500, COULEURS[i], True, FOND)
            ecrire(x, 546, nom, 16, TEXTE_SECONDAIRE, ancrage="center")

    elif page == 2:
        exemples = [
            (104, "Triplette : 1 point", ["yellow", "yellow", "yellow"]),
            (214, "3e jeton en 5e place : 2 points", ["yellow", "blue", "yellow", "green", "yellow"])
        ]
        for y, legende, jetons in exemples:
            ecrire(700, y, legende, 16, TEXTE_SECONDAIRE)
            for i in range(TAILLE_RATELIER):
                x = 700 + i*64
                panneau(x, y + 28, x + 58, y + 86)
                if i < len(jetons):
                    disque(x + 29, y + 57, 22, TEINTES[jetons[i]], PANNEAU)
                    symbole(jetons[i], x + 29, y + 57, 10, FOND)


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
        y = 100
        for titre, lignes in REGLES[page - 1]:
            ecrire(110, y, titre, 20, ACCENT, police=POLICE_TITRE)
            y += 32
            for phrase in lignes:
                ecrire(110, y, phrase, 17)
                y += 26
            y += 18
        dessiner_exemples(page)

        boutons = {"Retour": BOUTON_RETOUR}
        if page > 1:
            boutons["Précédent"] = (30, 594, 170, 636)
        if page < len(REGLES):
            boutons["Suivant"] = (930, 594, 1070, 636)
        for libelle, zone in boutons.items():
            bouton(zone, libelle)
        ecrire(LARGEUR//2, 615, f"Page {page} sur {len(REGLES)}", 17, TEXTE_SECONDAIRE,
               ancrage="center")
        mise_a_jour()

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
        "Facile": (590, 180, 870, 240),
        "Moyen": (590, 300, 870, 360),
        "Difficile": (590, 420, 870, 480),
        "Retour": BOUTON_RETOUR
    }
    nouvelle_page("Choisir la difficulté")
    for libelle, zone in boutons.items():
        bouton(zone, libelle)

    # Boutons à droite du menu et du plateau : un double-clic n'y choisit rien.
    # Rappel des réglages de tirer_plateau, dans plateau.py
    for y, cases_noires, nb_couleurs in ((180, 20, 5), (300, 23, 6), (420, 26, 7)):
        ecrire(230, y, f"{cases_noires} cases noires, {nb_couleurs} couleurs", 17, TEXTE_SECONDAIRE)
        for i in range(nb_couleurs):
            dessine_pion(246 + i*42, y + 45, COULEURS[i], False, FOND)
    mise_a_jour()

    choix = attendre_bouton(boutons)
    return None if choix == "Retour" else choix.lower()
