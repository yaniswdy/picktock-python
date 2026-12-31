import fltk
from fltk import *
from alphabet import LETTRES, largeur, nom_image
from config import *

# Boutons de l'écran de jeu (x1, y1, x2, y2), dessinés ici et testés dans game.py
BOUTON_SAUVEGARDER = (816, 30, 976, 72)
BOUTON_MENU = (988, 30, 1076, 72)

INTERLIGNE = 24

# Chiffres tricotés des scores : {style: (largeur, hauteur) d'un point du dessin en pixels}
CHIFFRES = {"grand": (15, 16), "moyen": (10, 8), "clair": (10, 8)}


# --- Outils communs à tous les écrans ---

def afficher_image(x, y, nom, tag=""):
    """
    Affiche une image du dossier images/, fabriquée par outils/generer_images.py.

    :param x, y: coin supérieur gauche
    :param nom: nom du fichier, sans « .png »
    """
    image(x, y, str(DOSSIER_IMAGES / f"{nom}.png"), ancrage="nw", tag=tag)


def nouvelle_page(titre=""):
    """
    Efface la fenêtre et affiche le fond de la page, sur lequel son titre est tricoté.

    :param titre: titre de la page (vide par défaut : le fond seul)
    """
    efface_tout()
    # fltk note chaque image affichée et n'oublie jamais les images effacées
    fltk.__img_stats.clear()
    afficher_image(0, 0, f"page_{nom_image(titre)}" if titre else "page")


def bouton(zone, libelle, principal=False):
    """
    Affiche un bouton, dont l'image a exactement la taille de la zone (seule l'ombre dépasse).

    :param zone: coordonnées (x1, y1, x2, y2), les mêmes que pour tester le clic avec dans()
    :param libelle: texte du bouton
    :param principal: True pour le bouton violet, l'action principale de la page
    """
    x1, y1, x2, _ = zone
    nom = f"bouton_{nom_image(libelle)}_{x2 - x1}"
    afficher_image(x1, y1, nom + "_principal" if principal else nom)


def etiquette(x, y, texte_cousu, tag=""):
    """
    Affiche une étiquette cousue, retrouvée par son texte : « À vous de jouer »...
    """
    afficher_image(x, y, f"etiquette_{nom_image(texte_cousu)}", tag)


def intertitre(x, y, texte_brode):
    """
    Affiche un intertitre au point de croix, retrouvé par son texte.

    :param x, y: coin gauche, en haut des capitales (les accents dépassent de 12 pixels)
    """
    afficher_image(x, y - 12, f"intertitre_{nom_image(texte_brode)}")


def dans(zone, x, y):
    """
    Renvoie True si le point (x, y) est dans la zone (x1, y1, x2, y2), False sinon.
    """
    x1, y1, x2, y2 = zone
    return x1 <= x <= x2 and y1 <= y <= y2


# --- Textes composés lettre par lettre ---

def dans_alphabet(chaine):
    """
    Renvoie True si toutes les lettres du texte sont dans l'alphabet du jeu.
    """
    return all(c == " " or c in LETTRES for c in chaine)


def mesurer(chaine, taille=2):
    """
    Renvoie la largeur en pixels d'un texte tel que ecrire() l'affichera.
    """
    if dans_alphabet(chaine):
        return largeur(chaine) * taille
    return taille_texte(chaine, POLICE, -10*taille)[0]


def ecrire(x, y, chaine, taille=2, clair=False, ancrage="nw", tag=""):
    """
    Écrit un texte avec l'alphabet du jeu, une image par lettre. S'il contient une lettre
    inconnue (« Łukasz »), tout le texte est écrit avec la police POLICE, à la même hauteur.

    :param y: haut des capitales
    :param taille: taille d'un point des lettres en pixels, 2 ou 3 (capitales de 14 ou 21 pixels)
    :param clair: True pour écrire en écru sur une bande prune (en taille 2 seulement)
    :param ancrage: "nw", "n" ou "ne" : x est la gauche, le milieu ou la droite du texte
    """
    chaine = str(chaine)
    if not dans_alphabet(chaine):
        # Pour Tk, une taille négative est en pixels : le texte ne grossit pas avec les réglages
        # de l'écran. On l'aligne par son milieu, la hauteur des accents dépendant de la police.
        texte(x, y + 7*taille//2, chaine, couleur=ECRU if clair else PRUNE, police=POLICE,
              taille=-10*taille, ancrage={"nw": "w", "n": "center", "ne": "e"}[ancrage], tag=tag)
        return

    if ancrage == "n":
        x -= mesurer(chaine, taille) // 2
    elif ancrage == "ne":
        x -= mesurer(chaine, taille)
    encre = "ecru" if clair else "prune"
    for c in chaine:
        if c != " ":
            # l'image d'une lettre commence 3 points au-dessus des capitales, pour les accents
            afficher_image(x, y - 3*taille, f"lettre_{taille}_{encre}_{ord(c)}", tag)
        x += (largeur(c) + 1) * taille


def raccourcir(chaine, place, taille=2, garder_fin=False):
    """
    Raccourcit un texte trop long pour la place disponible, en marquant la coupure par « … ».

    :param chaine: texte à afficher
    :param place: place disponible en pixels
    :param taille: taille du texte, comme pour ecrire()
    :param garder_fin: True pour couper le début du texte au lieu de la fin
    :return: le texte entier s'il tient, sinon le texte raccourci
    """
    if mesurer(chaine, taille) <= place:
        return chaine
    # Une lettre occupe plus d'un pixel : inutile d'essayer plus de `place` lettres
    chaine = chaine[-place:] if garder_fin else chaine[:place]
    while chaine and mesurer(chaine + "…", taille) > place:
        chaine = chaine[1:] if garder_fin else chaine[:-1]
    return "…" + chaine if garder_fin else chaine + "…"


def ecrire_lignes(x, y, chaine, place, nb_lignes):
    """
    Écrit un message sur plusieurs lignes, sans couper les mots. Un mot trop long pour une ligne,
    ou ce qui reste à la dernière ligne, est raccourci.

    :param place: largeur d'une ligne en pixels
    :param nb_lignes: nombre maximum de lignes
    """
    lignes = [""]
    for mot in chaine.split():
        if lignes[-1] and mesurer(lignes[-1] + " " + mot) > place:
            lignes.append(mot)
        else:
            lignes[-1] = (lignes[-1] + " " + mot).strip()
    lignes[nb_lignes - 1:] = [" ".join(lignes[nb_lignes - 1:])]
    for i, ligne_texte in enumerate(lignes):
        ecrire(x, y + i*INTERLIGNE, raccourcir(ligne_texte, place))


# --- Écharpe des points ---

def mesurer_echarpe(score, multijoueur):
    """
    Choisit l'écharpe d'un joueur : une raie par point, tant qu'elle tient à l'écran.

    :return: (nombre de raies, hauteur en rangs de mailles, largeur d'une raie en pixels)
    """
    if multijoueur:
        return min(score, 36), 7, 10
    if score <= 32:
        return score, 16, 15
    return min(score, 49), 12, 10


def dessine_echarpe(x, y, nb_raies, rangs, laine="framboise"):
    """
    Dessine une écharpe : une frange, des raies alternées, une frange.

    :param x, y: coin supérieur gauche
    :param rangs: hauteur en rangs de mailles (16, 12 ou 7)
    :param laine: couleur des raies impaires, les autres sont écrues
    """
    largeur_raie = 15 if rangs == 16 else 10
    afficher_image(x, y, f"frange_{rangs}_gauche", "score")
    x += 16
    for i in range(nb_raies):
        afficher_image(x, y, f"raie_{rangs}_{'ecru' if i % 2 else laine}", "score")
        x += largeur_raie
    afficher_image(x, y, f"frange_{rangs}_droite", "score")


# --- Écran de jeu ---

def dessine_nombre(x, bas, nombre, place, styles, ancrage="nw"):
    """
    Dessine un score en chiffres tricotés, dans le premier style qui tient dans la place
    disponible. S'il est vraiment trop grand, il est écrit en petit.

    :param bas: ordonnée du bas des chiffres
    :param styles: styles de CHIFFRES à essayer, du plus grand au plus petit
    :param ancrage: "nw" ou "ne" : x est la gauche ou la droite du nombre
    :return: la largeur occupée en pixels
    """
    chiffres = str(nombre)
    for style in styles:
        point_l, point_h = CHIFFRES[style]
        total = largeur(chiffres) * point_l
        if total <= place:
            if ancrage == "ne":
                x -= total
            for c in chiffres:
                afficher_image(x, bas - 7*point_h, f"chiffre_{style}_{c}", "score")
                x += (largeur(c) + 1) * point_l
            return total
    chiffres = raccourcir(chiffres, place)
    ecrire(x, bas - 14, chiffres, clair=("clair" in styles), ancrage=ancrage, tag="score")
    return mesurer(chiffres)


def dessine_scores(multijoueur, joueur_actif, score_j1, score_j2, fini, message=""):
    """
    Dessine le score et son écharpe, ou ceux des deux joueurs en multijoueur. Le joueur dont
    c'est le tour est sur une bande prune, sauf si la partie est finie.

    :param message: problème d'enregistrement du score, écrit à droite du score (vide sinon)
    """
    if not multijoueur:
        bas = 542 if fini else 484
        occupe = dessine_nombre(560, bas, score_j1, 170 if message else 420, ("grand", "moyen"))
        ecrire(576 + occupe, bas - 27, "points" if score_j1 > 1 else "point", 3, tag="score")
        raies, rangs, _ = mesurer_echarpe(score_j1, False)
        dessine_echarpe(550, 566 if fini else 534, raies, rangs)
        ecrire_lignes(840, 436, message, 240, 4)
        return

    for joueur, score in ((1, score_j1), (2, score_j2)):
        y = 436 + (joueur - 1) * 108
        if joueur == joueur_actif and not fini:
            afficher_image(544, y - 6, "bande_joueur", "score")
            etiquette(566, y + 12, f"Joueur {joueur}", "score")
            etiquette(716, y + 4, "À vous de jouer", "score")
            style = "clair"
        else:
            ecrire(566, y + 12, f"Joueur {joueur}", 3, tag="score")
            style = "moyen"
        raies, rangs, _ = mesurer_echarpe(score, True)
        dessine_echarpe(560, y + 50, raies, rangs)
        dessine_nombre(1070, y + 74, score, 110, (style,), "ne")


def place_ratelier(i):
    """
    Renvoie le coin supérieur gauche (x, y) du jeton numéro i sur l'aiguille.
    """
    return OFFSETX_RATELIER + i * ECART_RATELIER, OFFSETY_RATELIER


def dessine_jetons_pendus(jetons):
    """
    Dessine les jetons suspendus à l'aiguille.

    :param jetons: liste de couleurs, "envers" pour un jeton caché, None pour une place vide
    """
    for i, couleur in enumerate(jetons):
        if couleur:
            afficher_image(*place_ratelier(i), f"pendu_{couleur}", "ratelier")


def dessine_ratelier(ratelier, hard_mode, fini):
    """
    Dessine les jetons du râtelier. En Hard Mode, seul le dernier jeton est à l'endroit : les
    autres montrent tous le même envers. Le cinquième jeton glisse de l'aiguille : c'est perdu.
    Quand il ne reste qu'une place, une étiquette rouge prévient le joueur.
    """
    jetons = ratelier[:]
    if hard_mode:
        jetons[:-1] = ["envers"] * len(jetons[:-1])
    dessine_jetons_pendus(jetons[:TAILLE_RATELIER - 1])

    if len(ratelier) >= TAILLE_RATELIER:
        x, y = place_ratelier(TAILLE_RATELIER - 1)
        afficher_image(x - 20, y - 6, f"glisse_{jetons[TAILLE_RATELIER - 1]}", "ratelier")
    elif len(ratelier) == TAILLE_RATELIER - 1 and not fini:
        x, y = place_ratelier(TAILLE_RATELIER - 1)
        etiquette(x - 1, y + 28, "Dernière place", "derniere_place")
        etiquette(550, 272, "Seule une triplette évite la défaite.", "avertissement")


def dessine_fin(game_over, victoire, multijoueur, joueur_actif, score_j1, score_j2):
    """
    Dessine la bande de fin de partie : le résultat et sa raison.
    """
    titre = "Victoire"
    if not multijoueur:
        if victoire:
            raison = "Plateau vidé."
        else:
            titre, raison = "Défaite", "Aiguille pleine."
    elif game_over:
        # Le joueur actif vient de remplir le râtelier : il perd,
        # l'autre joueur gagne (quel que soit le score).
        gagnant = 2 if joueur_actif == 1 else 1
        raison = f"Joueur {gagnant} gagne. Joueur {joueur_actif} a rempli l'aiguille."
    elif score_j1 != score_j2:
        gagnant = 1 if score_j1 > score_j2 else 2
        raison = f"Plateau vidé. Joueur {gagnant} a la plus longue écharpe."
    else:
        titre, raison = "Égalité", "Plateau vidé. Deux écharpes de même longueur."

    afficher_image(540, 264, f"bande_{nom_image(titre)}")
    ecrire(820, 381, raison, clair=True, ancrage="n")


def dessine_cases(plateau):
    """
    Dessine les cases du plateau. Une case noire laisse voir le fond.
    """
    libres = []
    for l in range(LIGNES):
        for c in range(COLONNES):
            etat, couleur = plateau[l][c]
            x, y = OFFSETX + c*TAILLE_CASE, OFFSETY + l*TAILLE_CASE
            if etat == 3:
                afficher_image(x, y, f"retenu_{couleur}")
            elif etat != 1:
                afficher_image(x, y, "case_videe")
            if etat == 2:
                libres.append((x, y, couleur))
    # Les jetons capturables dépassent de 12 pixels sur les cases voisines : on les pose à la fin
    for x, y, couleur in libres:
        afficher_image(x - 12, y - 12, f"libre_{couleur}")


def dessine_partie(plateau, ratelier,
                   game_over=False, victoire=False,
                   hard_mode=False, multijoueur=False,
                   joueur_actif=1, score_j1=0, score_j2=0,
                   message="", difficulte=None):
    """
    Dessine l’ensemble de l’interface du jeu : plateau, pions, boutons, râtelier et score.
    Rien n'apparaît à l'écran avant l'appel à mise_a_jour().

    Paramètres :
        plateau : liste de listes représentant l’état du plateau de jeu
                  (chaque case contient son état et sa couleur)
        ratelier : liste des couleurs des jetons capturés
        game_over : booléen indiquant une fin de partie par défaite
        victoire : booléen indiquant une fin de partie par victoire
        hard_mode : booléen activant l’affichage du Hard Mode
        multijoueur : booléen indiquant si la partie est en mode multijoueur
        joueur_actif : entier indiquant le joueur dont c’est le tour (1 ou 2)
        score_j1 : score du joueur 1
        score_j2 : score du joueur 2
        message : problème d'enregistrement du score à signaler à la fin de la partie
        difficulte : "facile", "moyen", "difficile", ou None si elle est inconnue
                     (anciennes sauvegardes)

    Ne retourne rien
    """
    nouvelle_page()
    dessine_cases(plateau)

    if hard_mode:
        mode = "Hard Mode"
    elif multijoueur:
        mode = "Multijoueur"
    else:
        mode = "Solo"
    etiquette(550, 30, f"{mode}, {difficulte}" if difficulte else mode)
    bouton(BOUTON_SAUVEGARDER, "Sauvegarder")
    bouton(BOUTON_MENU, "Menu")

    fini = game_over or victoire
    afficher_image(538, 128, "aiguille")
    dessine_ratelier(ratelier, hard_mode, fini)
    dessine_scores(multijoueur, joueur_actif, score_j1, score_j2, fini, message)
    if fini:
        dessine_fin(game_over, victoire, multijoueur, joueur_actif, score_j1, score_j2)


def afficher_plateau(*partie, **options):
    """
    Sert a afficher l'écran de jeu, avec les mêmes paramètres que dessine_partie().
    """
    dessine_partie(*partie, **options)
    mise_a_jour()
