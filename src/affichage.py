from fltk import *
from config import *

def bouton_relief(x1, y1, x2, y2, texte_bouton,taille_texte=22):
    """
    Cette fonction prend en paramètre :
    - des coordonnées pour créer un rectangle qui sert de bouton pour accéder aux autres fenêtres du jeu,
    - un texte et sa taille
    le premiere rectangle créer un effet d'ombre,
    le deuxième est le rectangle principal, celui sur lequel texte sera affiché.
    """
    # ombre
    rectangle(x1 + 4, y1 + 4, x2 + 4, y2 + 4,
              remplissage="#b0b0b0", couleur="#b0b0b0")
    # face
    rectangle(x1, y1, x2, y2,
              remplissage="#e8e8e8", couleur="#3a3a3a", epaisseur=2)
    # texte
    texte((x1+x2)//2, (y1+y2)//2, texte_bouton,
          couleur="#2c2c2c", taille=taille_texte, ancrage="center")


def remplissage_case_noir(y, x):
    """
    Sert à calculer les coordonnées du coin supérieur gauche et inférieur droite de la case afin de la remplacer par une case noire.
    TAILLE_CASE, OFFSETX, DELTA sont définis dans la page "config".
    """
    ax = x * TAILLE_CASE + OFFSETX + DELTA
    ay = y * TAILLE_CASE + OFFSETY + DELTA
    bx = ax + TAILLE_CASE - 2*DELTA
    by = ay + TAILLE_CASE - 2*DELTA
    rectangle(ax, ay, bx, by, remplissage="black")


def creer_grille(ligne, colonne, taille, ox, oy):
    """
    Fonction qui trace une grille et qui prend en paramètres:
    - ligne, pour le nombre de ligne que l'on veut dans cette grille.
    - colonne, pour le nombre de colonne que l'on veut dans cette grille.
    - taille, pour la taille de la case que l'on veut en pixel.
    - ox, pour créer un espace entre le bord gauche de la fenêtre et le plateau de jeu.
    - oy, pour créer un espace entre le bord supérieur de la fenêtre et le plateau de jeu.
    """
    for y in range(ligne):
        for x in range(colonne):
            rectangle(
                x*taille + ox + DELTA,
                y*taille + oy + DELTA,
                x*taille + taille + ox - DELTA,
                y*taille + taille + oy - DELTA
            )


def dessine_pion(y, x, taille, ox, oy, rayon, couleur, plein=False):
    """
    Fonction qui dessine un pion qui prend comme arguments :
        - y qui est pour le nombre de ligne que l'on veut dans cette grille.
        - x qui est pour le nombre de colonne que l'on veut dans cette grille.
        - taille qui est pour la taille de la case que l'on veut en pixel.
        - ox qui est pour créer un espace entre le bord gauche de la fenêtre et le plateau de jeu.
        - oy qui est pour créer un espace entre le bord supérieur de la fenêtre et le plateau de jeu.
        - rayon qui determine la taille du pion ( rayon du pion en pixels ) .
        - couleur du pion
        - (plein = False) sert a determiner si le pion doit etre dessiner plein ou non ,
        le False est par defaut pour dessiner un pion vide avec un petit cercle coloré
        mais si il est True le pion sera dessiner plein

    """
    cx = x * taille + taille//2 + ox
    cy = y * taille + taille//2 + oy
    petit_rayon = rayon // 2
    if plein:
        cercle(cx, cy, rayon, remplissage=couleur, couleur="black")
    else:
        cercle(cx, cy, rayon, remplissage="white", couleur="black")
        cercle(cx, cy, petit_rayon, remplissage=couleur, couleur="black")


def afficher_plateau(plateau, ratelier,
                     game_over=False, victoire=False,
                     hard_mode=False, multijoueur=False,
                     joueur_actif=1, score_j1=0, score_j2=0):
    """
    Sert a afficher l’ensemble de l’interface du jeu : plateau, pions, râtelier et score.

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

    Ne retourne rien
    """


    efface_tout()

    rectangle(0, 0, LARGEUR, HAUTEUR, remplissage="#f0ece3")

    # cadre plateau
    couleur_bois = "#d7b899"
    couleur_bord = "#8b5a2b"

    rectangle(OFFSETX-5, OFFSETY-5,
              OFFSETX + COLONNES*TAILLE_CASE + 5,
              OFFSETY + LIGNES*TAILLE_CASE + 5,
              remplissage=couleur_bois, couleur=couleur_bord, epaisseur=3)

    creer_grille(LIGNES, COLONNES, TAILLE_CASE, OFFSETX, OFFSETY)

    for y in range(LIGNES):
        for x in range(COLONNES):
            etat, couleur = plateau[y][x]
            rayon = TAILLE_CASE//2 - 5
            cx = x*TAILLE_CASE + TAILLE_CASE//2 + OFFSETX
            cy = y*TAILLE_CASE + TAILLE_CASE//2 + OFFSETY

            if etat == 1:
                remplissage_case_noir(y, x)
            elif etat == 2:
                cercle(cx+3, cy+3, rayon, remplissage="#aaaaaa", couleur="#aaaaaa")
                dessine_pion(y, x, TAILLE_CASE, OFFSETX, OFFSETY, rayon, couleur, plein=True)
            elif etat == 3:
                dessine_pion(y, x, TAILLE_CASE, OFFSETX, OFFSETY, rayon, couleur, plein=False)

    # SCORE BOX
    score_w = 220
    score_h = 180
    sx1 = OFFSETX_RATELIER + 210 - score_w//2
    sy1 = OFFSETY_RATELIER + TAILLE_CASE_RATELIER + 40
    sx2 = sx1 + score_w
    sy2 = sy1 + score_h

    rectangle(sx1, sy1, sx2, sy2, remplissage="#111",
              couleur="white", epaisseur=3)

    texte((sx1+sx2)//2, sy1+25, "- SCORE -",
          taille=22, couleur="red", ancrage="center")

    if multijoueur:
        texte((sx1+sx2)//2, sy1+70,
              f"Joueur 1 : {score_j1}", taille=20, couleur="white", ancrage="center")
        texte((sx1+sx2)//2, sy1+105,
              f"Joueur 2 : {score_j2}", taille=20, couleur="white", ancrage="center")
        texte((sx1+sx2)//2, sy1+145,
              f"Tour : Joueur {joueur_actif}", taille=20, couleur="yellow", ancrage="center")
    else:
        texte((sx1+sx2)//2, sy1+95,
              f"{score_j1}", taille=40, couleur="white", ancrage="center")

    # râtelier
    texte(OFFSETX_RATELIER + 210, OFFSETY_RATELIER - 20,
          "- Râtelier -", taille=18, couleur="red", ancrage="center")

    rectangle(OFFSETX_RATELIER-5, OFFSETY_RATELIER-5,
              OFFSETX_RATELIER + TAILLE_RATELIER*TAILLE_CASE_RATELIER + 5,
              OFFSETY_RATELIER + TAILLE_CASE_RATELIER + 5,
              remplissage=couleur_bois, couleur=couleur_bord, epaisseur=3)

    # mode pile ?

    if not hard_mode:
        # mode normal
        creer_grille(1, TAILLE_RATELIER, TAILLE_CASE_RATELIER,
                     OFFSETX_RATELIER, OFFSETY_RATELIER)

        for i, couleur in enumerate(ratelier):
            cx = OFFSETX_RATELIER + i*TAILLE_CASE_RATELIER + TAILLE_CASE_RATELIER//2
            cy = OFFSETY_RATELIER + TAILLE_CASE_RATELIER//2
            rayon = TAILLE_CASE_RATELIER//2 - 5
            cercle(cx+3, cy+3, rayon, remplissage="#aaa", couleur="#aaa")
            cercle(cx, cy, rayon, remplissage=couleur, couleur="black")
    else:
        # HARD MODE: un seul pion visible + compteur
        if ratelier:
            dernier = ratelier[-1]
            cx = OFFSETX_RATELIER + TAILLE_CASE_RATELIER//2 + 2
            cy = OFFSETY_RATELIER + TAILLE_CASE_RATELIER//2 + 2
            rayon = TAILLE_CASE_RATELIER//2 - 10
            cercle(cx, cy, rayon, remplissage="#aaa", couleur="#aaa")
            cercle(cx-2, cy-2, rayon, remplissage=dernier, couleur="black")
            # compteur
            texte(cx, cy + TAILLE_CASE_RATELIER//2 + 15,
                  f"Jetons : {len(ratelier)}", taille=18, couleur="black", ancrage="center")

    # fin partie
    if game_over or victoire:
        x, y = 600, 400
        taille = 125
        if multijoueur :
            if game_over:
                # Le joueur actif vient de remplir le râtelier : il perd,
                # l'autre joueur gagne (quel que soit le score).
                Joueur_gagnant = "Joueur 2" if joueur_actif == 1 else "Joueur 1"
            elif score_j1 > score_j2 :
                Joueur_gagnant = "Joueur 1"
            elif score_j2 > score_j1 :
                Joueur_gagnant = "Joueur 2"
            else :
                Joueur_gagnant = None  # plateau vidé avec des scores égaux

            txt = "VICTOIRE DU \n" + Joueur_gagnant if Joueur_gagnant else "EGALITE"
            col = "green" if Joueur_gagnant else "yellow"
            for dx, dy in [(-2,-2),(-2,2),(2,-2),(2,2)]:
                texte(x+dx, y+dy, txt, taille=taille, couleur="black", ancrage="center")
            texte(x, y, txt, taille=taille, couleur=col, ancrage="center")
        else :
            txt = "YOU WIN" if victoire else "GAME OVER"
            col = "green" if victoire else "red"

            for dx, dy in [(-2,-2),(-2,2),(2,-2),(2,2)]:
                texte(x+dx, y+dy, txt, taille=taille, couleur="black", ancrage="center")
            texte(x, y, txt, taille=taille, couleur=col, ancrage="center")

    mise_a_jour()



