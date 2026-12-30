from math import cos, radians, sin
from fltk import *
from config import *

# Boutons de l'écran de jeu (x1, y1, x2, y2), dessinés ici et testés dans game.py
BOUTON_SAUVEGARDER = (850, 30, 976, 72)
BOUTON_MENU = (986, 30, 1070, 72)


# --- Outils de dessin communs à tous les écrans ---

def nouvelle_page(titre=""):
    """
    Efface la fenêtre, peint le fond et écrit le titre de la page en haut, au centre.

    :param titre: titre de la page (vide par défaut)
    """
    efface_tout()
    rectangle(0, 0, LARGEUR, HAUTEUR, couleur=FOND, remplissage=FOND)
    if titre:
        ecrire(LARGEUR//2, 30, titre, 34, ancrage="n", police=POLICE_TITRE)


def ecrire(x, y, chaine, taille, couleur=TEXTE, ancrage="nw", police=POLICE, tag=""):
    """
    Écrit un texte avec la police du jeu.
    La taille est donnée en pixels : pour Tk, c'est le sens d'une taille négative. Une taille
    positive est en points, et le texte grossirait avec les réglages de l'écran.
    """
    texte(x, y, chaine, couleur=couleur, taille=-taille, ancrage=ancrage, police=police, tag=tag)


def raccourcir(chaine, largeur, taille, garder_fin=False):
    """
    Raccourcit un texte trop long pour la place disponible, en marquant la coupure par « … ».

    :param chaine: texte à afficher
    :param largeur: place disponible en pixels
    :param taille: taille du texte en pixels
    :param garder_fin: True pour couper le début du texte au lieu de la fin
    :return: le texte entier s'il tient, sinon le texte raccourci
    """
    if taille_texte(chaine, POLICE, -taille)[0] <= largeur:
        return chaine
    while chaine and taille_texte(chaine + "…", POLICE, -taille)[0] > largeur:
        chaine = chaine[1:] if garder_fin else chaine[:-1]
    return "…" + chaine if garder_fin else chaine + "…"


def melange(couleur1, couleur2, part):
    """
    Renvoie une couleur située entre deux autres, écrites "#rrggbb".

    :param part: part de couleur2 dans le mélange, entre 0 et 1
    """
    resultat = "#"
    for i in (1, 3, 5):
        a, b = int(couleur1[i:i+2], 16), int(couleur2[i:i+2], 16)
        resultat += f"{round(a + (b - a) * part):02x}"
    return resultat


def disque(x, y, rayon, couleur, fond):
    """
    Dessine un disque. Tk ne lisse pas les contours : deux liserés, de couleurs intermédiaires
    entre le disque et le fond, rendent l'escalier des pixels moins visible.
    """
    lisere = melange(couleur, fond, 0.7)
    cercle(x, y, rayon + 0.5, couleur=lisere, remplissage=lisere, epaisseur=0)
    cercle(x, y, rayon, couleur=melange(couleur, fond, 0.35), remplissage=couleur)


def panneau(x1, y1, x2, y2, couleur=PANNEAU, fond=FOND, rayon=10):
    """
    Dessine un rectangle aux coins arrondis : quatre disques et deux rectangles en croix.
    """
    for x in (x1 + rayon, x2 - rayon):
        for y in (y1 + rayon, y2 - rayon):
            disque(x, y, rayon, couleur, fond)
    rectangle(x1 + rayon, y1, x2 - rayon, y2, couleur=couleur, remplissage=couleur)
    rectangle(x1, y1 + rayon, x2, y2 - rayon, couleur=couleur, remplissage=couleur)


def panneau_encadre(x1, y1, x2, y2, couleur_cadre):
    """
    Dessine un panneau entouré d'un cadre épais : un panneau dans un autre, un peu plus grand.
    """
    panneau(x1, y1, x2, y2, couleur_cadre)
    panneau(x1 + 4, y1 + 4, x2 - 4, y2 - 4, fond=couleur_cadre, rayon=7)


def bouton(zone, libelle, principal=False):
    """
    Dessine un bouton.

    :param zone: coordonnées (x1, y1, x2, y2), les mêmes que pour tester le clic avec dans()
    :param libelle: texte du bouton
    :param principal: True pour le bouton jaune, l'action principale de la page
    """
    x1, y1, x2, y2 = zone
    panneau(x1, y1, x2, y2, ACCENT if principal else PANNEAU)
    ecrire((x1 + x2)//2, (y1 + y2)//2, libelle, 17, FOND if principal else TEXTE,
           ancrage="center", police=POLICE_TITRE)


def dans(zone, x, y):
    """
    Renvoie True si le point (x, y) est dans la zone (x1, y1, x2, y2), False sinon.
    """
    x1, y1, x2, y2 = zone
    return x1 <= x <= x2 and y1 <= y <= y2


# --- Jetons et titre ---

def points_cercle(x, y, rayon, debut, fin, nb):
    """
    Renvoie nb points (x, y) régulièrement espacés sur un arc de cercle.
    Les angles sont en degrés : 0 à droite, 90 en bas (l'axe des y descend).
    """
    angles = [radians(debut + (fin - debut) * i / (nb - 1)) for i in range(nb)]
    return [(x + rayon * cos(a), y + rayon * sin(a)) for a in angles]


def symbole(couleur, x, y, r, teinte):
    """
    Dessine le symbole associé à une couleur de jeton : on reconnaît ainsi un jeton
    sans avoir à distinguer sa couleur.

    :param couleur: nom de la couleur du jeton ("red", "blue"...)
    :param x, y: centre du symbole
    :param r: rayon du symbole
    :param teinte: couleur du dessin
    """
    if couleur == "red":  # triangle
        polygone(points_cercle(x, y, r*1.15, -90, 270, 4), teinte, teinte)
    elif couleur == "blue":  # carré
        rectangle(x - r*0.78, y - r*0.78, x + r*0.78, y + r*0.78, teinte, teinte)
    elif couleur == "green":  # losange
        polygone(points_cercle(x, y, r*1.12, -90, 270, 5), teinte, teinte)
    elif couleur == "yellow":  # étoile : on alterne pointes et creux
        pointes = points_cercle(x, y, r*1.2, -90, 270, 6)
        creux = points_cercle(x, y, r*0.52, -54, 306, 6)
        polygone([p for paire in zip(pointes, creux) for p in paire], teinte, teinte)
    elif couleur == "orange":  # croix
        ligne(x - r, y, x + r, y, teinte, r*0.64)
        ligne(x, y - r, x, y + r, teinte, r*0.64)
    elif couleur == "grey":  # deux barres
        ligne(x - r, y - r*0.46, x + r, y - r*0.46, teinte, r*0.52)
        ligne(x - r, y + r*0.46, x + r, y + r*0.46, teinte, r*0.52)
    elif couleur == "purple":  # hexagone
        polygone(points_cercle(x, y, r*1.05, 0, 360, 7), teinte, teinte)


def dessine_pion(x, y, couleur, plein, fond=PANNEAU):
    """
    Dessine un pion du plateau.

    :param x, y: centre du pion
    :param couleur: nom de la couleur du pion
    :param plein: True pour un pion capturable (grand disque cerclé de blanc),
                  False pour un pion non capturable (petit anneau creux)
    :param fond: couleur sur laquelle le pion est posé
    """
    teinte = TEINTES[couleur]
    if plein:
        disque(x, y, 26, TEXTE, fond)
        disque(x, y, 23, teinte, TEXTE)
        symbole(couleur, x, y, 10.5, FOND)
    else:
        cercle(x, y, 15, couleur=melange(teinte, fond, 0.4), remplissage=fond, epaisseur=2)
        symbole(couleur, x, y, 8.5, teinte)


def dessine_titre(x, y, h):
    """
    Dessine le nom du jeu avec des traits à bouts ronds ; le « o » est un jeton jaune.
    Toutes les mesures sont proportionnelles à h : la largeur totale est d'environ 4,5 h.

    :param x, y: coin supérieur gauche
    :param h: hauteur des grandes lettres
    """
    epaisseur = h * 0.17
    r = h * 0.29        # rayon des petites lettres rondes
    x += epaisseur / 2
    bas = y + h
    centre = bas - r    # hauteur du centre des petites lettres

    def lettre_k(kx):
        return [[(kx, y), (kx, bas)],
                [(kx + h*0.4, bas - 2*r), (kx, bas - h*0.2)],
                [(kx + h*0.16, bas - h*0.33), (kx + h*0.42, bas)]]

    # Chaque trait est une liste de points à relier
    traits = [
        [(x, bas), (x, y), *points_cercle(x + h*0.2, y + h*0.28, h*0.28, -90, 90, 25),
         (x, y + h*0.56)],                                              # P
        [(x + h*0.79, bas - 2*r), (x + h*0.79, bas)],                   # i, sans son point
        points_cercle(x + h*1.34, centre, r, -48, -312, 25),            # c
        *lettre_k(x + h*1.83),
        [(x + h*2.45, y), (x + h*3.07, y)],                             # T
        [(x + h*2.76, y), (x + h*2.76, bas)],
        *lettre_k(x + h*3.94)
    ]

    # Deux passages : un liseré un peu plus épais, puis les lettres
    for largeur, teinte in ((epaisseur + 2, melange(TEXTE, FOND, 0.55)), (epaisseur, TEXTE)):
        for trait in traits:
            for (ax, ay), (bx, by) in zip(trait, trait[1:]):
                ligne(ax, ay, bx, by, teinte, largeur)
            for px, py in trait:  # un disque sur chaque point arrondit les bouts et les angles
                cercle(px, py, largeur / 2, teinte, teinte, 0)

    disque(x + h*0.79, y + h*0.1, epaisseur*0.62, ACCENT, FOND)
    rayon = r + epaisseur / 2
    disque(x + h*3.41, centre, rayon, ACCENT, FOND)
    symbole("yellow", x + h*3.41, centre, rayon / 2, FOND)


# --- Écran de jeu ---

def dessine_scores(multijoueur, joueur_actif, score_j1, score_j2, fini):
    """
    Dessine le score, ou les scores des deux joueurs en multijoueur. Le joueur dont
    c'est le tour est encadré, sauf si la partie est finie.
    """
    if not multijoueur:
        ecrire(OFFSETX_RATELIER, 118, "Score", 17, TEXTE_SECONDAIRE)
        ecrire(OFFSETX_RATELIER, 134, score_j1, 84, ACCENT, police=POLICE_TITRE)
        return

    for joueur, score in ((1, score_j1), (2, score_j2)):
        x = OFFSETX_RATELIER + (joueur - 1) * 265
        if joueur == joueur_actif and not fini:
            panneau_encadre(x, 130, x + 255, 246, ACCENT)
            ecrire(x + 20, 212, "À vous de jouer", 16, ACCENT)
        else:
            panneau(x, 130, x + 255, 246)
        ecrire(x + 20, 144, f"Joueur {joueur}", 17, TEXTE_SECONDAIRE)
        ecrire(x + 235, 180, score, 56, ACCENT, ancrage="e", police=POLICE_TITRE)


def dessine_ratelier(ratelier, hard_mode, fini):
    """
    Dessine le râtelier. En Hard Mode, seul le dernier jeton est identifiable : les autres
    sont des disques tous identiques. Quand il ne reste qu'une place, elle est encadrée
    en rouge pour prévenir le joueur.
    """
    droite = OFFSETX_RATELIER + (TAILLE_RATELIER - 1) * ECART_RATELIER + TAILLE_CASE_RATELIER
    bas = OFFSETY_RATELIER + TAILLE_CASE_RATELIER
    derniere_place = len(ratelier) == TAILLE_RATELIER - 1 and not fini

    ecrire(OFFSETX_RATELIER, 262, "Râtelier", 17, TEXTE_SECONDAIRE)
    ecrire(droite, 262, f"{len(ratelier)} sur {TAILLE_RATELIER}", 17,
           ancrage="ne", police=POLICE_TITRE)

    for i in range(TAILLE_RATELIER):
        x = OFFSETX_RATELIER + i * ECART_RATELIER
        cx, cy = x + TAILLE_CASE_RATELIER//2, OFFSETY_RATELIER + TAILLE_CASE_RATELIER//2
        zone = (x, OFFSETY_RATELIER, x + TAILLE_CASE_RATELIER, bas)

        if i == len(ratelier) and derniere_place:
            panneau_encadre(*zone, DANGER)
            ecrire(cx, cy - 11, "Dernière", 17, DANGER, ancrage="center", police=POLICE_TITRE)
            ecrire(cx, cy + 11, "place", 17, DANGER, ancrage="center", police=POLICE_TITRE)
            continue

        panneau(*zone)
        if i < len(ratelier):
            if hard_mode and i < len(ratelier) - 1:
                disque(cx, cy, 35, TRAIT, PANNEAU)
            else:
                disque(cx, cy, 35, TEINTES[ratelier[i]], PANNEAU)
                symbole(ratelier[i], cx, cy, 16, FOND)

    if derniere_place:
        ecrire(OFFSETX_RATELIER, bas + 12,
               "Dernière place : seule une triplette évite la défaite.", 16, DANGER)


def dessine_legende():
    """
    Dessine la légende des deux sortes de jetons.
    """
    ligne(OFFSETX_RATELIER, 446, 1070, 446, couleur=TRAIT)
    dessine_pion(OFFSETX_RATELIER + 28, 492, "blue", True, FOND)
    ecrire(OFFSETX_RATELIER + 72, 492, "Capturable", 17, ancrage="w")
    dessine_pion(OFFSETX_RATELIER + 28, 552, "blue", False, FOND)
    ecrire(OFFSETX_RATELIER + 72, 552, "Non capturable", 17, TEXTE_SECONDAIRE, ancrage="w")


def dessine_fin(game_over, victoire, multijoueur, joueur_actif, score_j1, score_j2, message):
    """
    Dessine le panneau de fin de partie, à la place de la légende.

    :param message: problème d'enregistrement du score à signaler (vide sinon)
    """
    if not multijoueur:
        titre = "Victoire !" if victoire else "Défaite"
        ratelier_plein = not victoire
    else:
        ratelier_plein = game_over
        if game_over:
            # Le joueur actif vient de remplir le râtelier : il perd,
            # l'autre joueur gagne (quel que soit le score).
            titre = "Victoire du Joueur 2" if joueur_actif == 1 else "Victoire du Joueur 1"
        elif score_j1 > score_j2:
            titre = "Victoire du Joueur 1"
        elif score_j2 > score_j1:
            titre = "Victoire du Joueur 2"
        else:
            titre = "Égalité"  # plateau vidé avec des scores égaux

    panneau(OFFSETX_RATELIER, 430, 1070, 590)
    ecrire(OFFSETX_RATELIER + 24, 446, titre, 34, DANGER if titre == "Défaite" else ACCENT,
           police=POLICE_TITRE)
    ecrire(OFFSETX_RATELIER + 24, 502, "Râtelier plein." if ratelier_plein else "Plateau vidé.", 18)
    ecrire(OFFSETX_RATELIER + 24, 546, message, 14, TEXTE_SECONDAIRE)


def afficher_plateau(plateau, ratelier,
                     game_over=False, victoire=False,
                     hard_mode=False, multijoueur=False,
                     joueur_actif=1, score_j1=0, score_j2=0,
                     message="", difficulte=None):
    """
    Sert a afficher l’ensemble de l’interface du jeu : plateau, pions, boutons, râtelier et score.

    Paramètres :
        plateau : liste de listes représentant l’état du plateau de jeu
                  (chaque case contient son état et sa couleur)
        ratelier : liste des pions disponibles du joueur
        game_over : booléen indiquant une fin de partie par défaite
        victoire : booléen indiquant une fin de partie par victoire
        hard_mode : booléen activant l’affichage du mode difficile
        multijoueur : booléen indiquant si la partie est en mode multijoueur
        joueur_actif : entier indiquant le joueur dont c’est le tour (1 ou 2)
        score_j1 : score du joueur 1
        score_j2 : score du joueur 2
        message : problème à signaler dans le panneau de fin de partie
        difficulte : "facile", "moyen", "difficile", ou None si elle est inconnue
                     (anciennes sauvegardes)

    Ne retourne rien
    """
    nouvelle_page()

    for y in range(LIGNES):
        for x in range(COLONNES):
            etat, couleur = plateau[y][x]
            if etat == 1:
                continue  # case noire : on laisse voir le fond

            cx = x*TAILLE_CASE + TAILLE_CASE//2 + OFFSETX
            cy = y*TAILLE_CASE + TAILLE_CASE//2 + OFFSETY
            demi = TAILLE_CASE//2 - DELTA
            panneau(cx - demi, cy - demi, cx + demi, cy + demi,
                    PANNEAU if couleur else CASE_VIDEE, rayon=7)
            if couleur:
                dessine_pion(cx, cy, couleur, plein=(etat == 2))

    if hard_mode:
        en_tete = "Hard Mode"
    elif multijoueur:
        en_tete = "Multijoueur"
    else:
        en_tete = "Solo"
    if difficulte:
        en_tete += f" · {difficulte.capitalize()}"
    ecrire(OFFSETX_RATELIER, 51, en_tete, 24, ancrage="w", police=POLICE_TITRE)
    bouton(BOUTON_SAUVEGARDER, "Sauvegarder")
    bouton(BOUTON_MENU, "Menu")

    fini = game_over or victoire
    dessine_scores(multijoueur, joueur_actif, score_j1, score_j2, fini)
    dessine_ratelier(ratelier, hard_mode, fini)
    if fini:
        dessine_fin(game_over, victoire, multijoueur, joueur_actif, score_j1, score_j2, message)
    else:
        dessine_legende()

    mise_a_jour()
