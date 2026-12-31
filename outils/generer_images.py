"""
Fabrique toutes les images du jeu dans src/images/.

    pip install pillow
    python outils/generer_images.py

Pillow ne sert qu'ici : le jeu se contente de lire les images. Relancer ce script redonne
les mêmes images.
"""
import random

from matiere import *
from alphabet import LETTRES, nom_image
from config import COULEURS, DIFFICULTES, TAILLE_CASE, TEINTES
from plateau import generer_plateau

FRAMBOISE = "#c01f5b"   # laine de l'écharpe : lisible sur le rose comme sur le prune
VIOLET = "#7d3fc0"      # bouton principal
ROUGE = "#d92b2f"
LAINE_ENVERS = "#cdb8b4"
OMBRE_JETON = (42, 4, 24, 100)
VICTOIRE = [TEINTES[c] for c in ("red", "yellow", "green", "blue", "orange", "purple")]

# Étapes du détricotage : rangs de mailles qui restent sur le jeton
RANGS_LIBRE = (12, 8, 4)    # sur 15
RANGS_PENDU = (17, 10, 4)   # sur 24

# (libellé, largeur, hauteur, taille du texte, bouton principal)
BOUTONS = [
    ("Jouer", 160, 56, 4, True),
    ("Solo", 350, 60, 4, True),
    ("Multijoueur", 350, 60, 4, False),
    ("Hard Mode", 350, 60, 4, False),
    ("Charger une partie", 340, 42, 3, False),
    ("Règles du jeu", 340, 42, 3, False),
    ("Classement", 340, 42, 3, False),
    ("Quitter", 340, 42, 3, False),
    ("Facile", 340, 66, 4, False),
    ("Moyen", 340, 66, 4, False),
    ("Difficile", 340, 66, 4, False),
    ("Solo", 380, 56, 4, False),
    ("Multijoueur", 380, 56, 4, False),
    ("Hard Mode", 380, 56, 4, False),
    ("Retour", 136, 44, 3, False),
    ("Précédent", 150, 42, 2, False),
    ("Suivant", 150, 42, 2, False),
    ("Sauvegarder", 160, 42, 2, False),
    ("Menu", 88, 42, 2, False),
    ("Quitter sans sauvegarder", 420, 60, 3, False),
    ("Continuer la partie", 400, 60, 3, True)
]

INTERTITRES = [
    "Votre pseudo", "Une partie gardée", "par mode de jeu.",
    "Tirez sur le bon fil", "Libérez les voisins", "Sept laines, sept symboles",
    "Trois pareils : 1 point", "Le bonus : 2 points", "Fin de partie", "Difficultés",
    "Solo", "Multijoueur", "Hard Mode", "Sauvegarde", "Classement"
]


# --- Jetons ---

def jeton_libre(couleur, rangs=15):
    """
    Jeton capturable : un carré de laine bordé au crochet, avec un brin qui dépasse.
    L'image dépasse la case de 12 pixels de chaque côté.

    :param rangs: moins de 15 pour un jeton qui se défait par le haut
    """
    laine = TEINTES[couleur]
    im = toile(84, 84)
    marge, hauteur = 12, rangs*MAILLE_H
    haut = marge + TAILLE_CASE - hauteur
    rectangle(im, marge + 2, haut + 4, marge + 62, marge + 64, OMBRE_JETON)
    carre = carre_tricote(12, rangs, laine)
    if rangs == 15:
        coller(im, carre, marge, marge)
        crochet(im, marge + 1, marge + 1, 58, 58)
        feutrine(im, couleur, 42, 42, 17)
        brin(im, [(62, 15), (72, 6), (80, 9), (78, 18), (72, 16)], laine, 4.6, False)
        return im
    symbole = toile(TAILLE_CASE, TAILLE_CASE)
    feutrine(symbole, couleur, 30, 30, 17)  # le symbole part avec les mailles
    carre.alpha_composite(symbole.crop((0, symbole.height - carre.height, *symbole.size)))
    coller(im, carre, marge, haut)
    crochet(im, marge + 1, haut, 58, hauteur - 1, bord_haut=False)
    boucles(im, [marge + 4 + i*7.4 for i in range(8)], haut - 6, haut + 4, 3, laine, 1.8, debut=180)
    return im


def jeton_retenu(couleur):
    """Jeton pas encore capturable : un simple contour brodé sur le fond prune."""
    im = carre_tricote(12, 15, PRUNE)
    for sommets in formes(couleur, 30, 30, 12.6):
        couture(im, sommets, melange(TEINTES[couleur], BLANC, 0.22), 0, 5.6, 1.6, 2.8)
    return im


def case_videe():
    """Case vidée : on voit la table et quelques brins."""
    im = toile(TAILLE_CASE, TAILLE_CASE, SARCELLE)
    for i in range(3):
        trait(im, vague(13 + i*17, i*2), melange(SARCELLE, ROSE, 0.45), 1.5)
    return im


def jeton_pendu(couleur, rangs=24):
    """
    Jeton du râtelier, suspendu à l'aiguille par ses mailles.

    :param couleur: couleur du jeton, ou "envers" pour un jeton caché du Hard Mode
    :param rangs: moins de 24 pour un jeton qui se défait par le bas
    """
    im = toile(96, 144)
    hauteur = rangs*MAILLE_H
    rectangle(im, 5, 33, 95, 37 + hauteur, (42, 4, 24, 70))
    if couleur == "envers":
        laine = LAINE_ENVERS
        coller(im, tricot_envers(18, rangs, laine), 3, 30)
    else:
        laine = TEINTES[couleur]
        coller(im, carre_tricote(18, rangs, laine), 3, 30)
    if rangs == 24:
        crochet(im, 4, 31, 88, 94, bord_haut=False)
    if couleur != "envers" and rangs > 7:
        symbole = toile(96, 144)
        feutrine(symbole, couleur, 48, 78, 27, fil_couture=laine)
        coller(im, symbole.crop((0, 0, im.width, (30 + hauteur)*ECHELLE)), 0, 0)
    for i in range(8):
        for teinte, epaisseur in ((ombre(laine, 0.42), 3.8), (laine, 2.4)):
            boucles(im, [8.5 + i*11.3], 3, 37, 5, teinte, epaisseur)
    return im


def jeton_qui_glisse(couleur):
    """Le cinquième jeton d'une partie perdue : il penche et glisse de l'aiguille."""
    im = toile(140, 200)
    coller(im, jeton_pendu(couleur), 20, 12)
    im = im.rotate(-11, Image.BICUBIC, center=(30*ECHELLE, 20*ECHELLE))
    brin(im, [(22, 124), (10, 140), (24, 152), (12, 166), (20, 178)], TEINTES[couleur], 4.6, False)
    return im


def petit_jeton_pendu(couleur):
    return reduire(jeton_pendu(couleur), 66, 99)


def dessiner_aiguille(im, x1, x2, y):
    """Dessine l'aiguille à tricoter qui sert de râtelier, de x1 à x2."""
    polygone(im, [(x1, y + 4), (x2 - 28, y + 4), (x2, y + 8), (x2 - 28, y + 12), (x1, y + 12)],
             OMBRE_FIL)
    polygone(im, [(x1, y - 5), (x2 - 30, y - 5), (x2, y), (x2 - 30, y + 5), (x1, y + 5)], SARCELLE)
    polygone(im, [(x1, y - 3.6), (x2 - 30, y - 3.6), (x2 - 16, y - 1.6), (x1, y - 1.4)], REFLET)
    disque(im, x1 - 3, y, 13, SARCELLE)
    disque(im, x1 - 7, y - 4, 4, REFLET)


def generer_jetons():
    for couleur in COULEURS:
        enregistrer(jeton_libre(couleur), f"libre_{couleur}")
        enregistrer(jeton_retenu(couleur), f"retenu_{couleur}")
        enregistrer(jeton_qui_glisse(couleur), f"glisse_{couleur}")
        for i, rangs in enumerate(RANGS_LIBRE):
            enregistrer(jeton_libre(couleur, rangs), f"libre_{couleur}_{i + 1}")
    for couleur in COULEURS + ["envers"]:
        enregistrer(jeton_pendu(couleur), f"pendu_{couleur}")
        for i, rangs in enumerate(RANGS_PENDU):
            enregistrer(jeton_pendu(couleur, rangs), f"pendu_{couleur}_{i + 1}")
    enregistrer(case_videe(), "case_videe")
    im = toile(552, 30)
    dessiner_aiguille(im, 18, 552, 14)
    enregistrer(im, "aiguille")


# --- Écharpe des points ---

def frange(cote, rangs):
    """Un bout d'écharpe : des brins qui partent vers la gauche ou vers la droite."""
    im = toile(16, rangs*MAILLE_H + 4)
    debut, fin = (16, 3) if cote == "gauche" else (0, 13)
    for i in range(rangs//2):
        y = 4 + i*8
        sommets = [(debut, y), ((debut + fin)/2, y + 1.5), (fin, y + (2.5 if i % 2 else -1))]
        trait(im, sommets, ombre(FRAMBOISE, 0.4), 4)
        trait(im, sommets, FRAMBOISE, 2.8)
    return im


def dessiner_echarpe(im, x, y, nb, rangs):
    """Dessine une écharpe de nb raies, pour illustrer les règles."""
    coller(im, frange("gauche", rangs), x, y)
    for i in range(nb):
        coller(im, carre_tricote(2, rangs, ECRU if i % 2 else FRAMBOISE), x + 16 + i*10, y)
    coller(im, frange("droite", rangs), x + 16 + nb*10, y)


def generer_echarpes():
    """Trois tailles d'écharpe, nommées par leur hauteur en rangs de mailles."""
    for rangs, colonnes in ((16, 3), (12, 2), (7, 2)):
        for cote in ("gauche", "droite"):
            enregistrer(frange(cote, rangs), f"frange_{rangs}_{cote}")
        enregistrer(carre_tricote(colonnes, rangs, FRAMBOISE), f"raie_{rangs}_framboise")
        enregistrer(carre_tricote(colonnes, rangs, ECRU), f"raie_{rangs}_ecru")
    for couleur in ("yellow", "grey", "orange"):  # podium du classement
        enregistrer(carre_tricote(2, 7, TEINTES[couleur]), f"raie_7_{couleur}")


# --- Lettres, étiquettes et boutons ---

def generer_lettres():
    """Une image par lettre, 3 mailles au-dessus des capitales et 2 en dessous."""
    for nom, taille, couleur, fond in (("2_prune", 2, PRUNE, ROSE), ("2_ecru", 2, ECRU, PRUNE),
                                       ("3_prune", 3, PRUNE, ROSE)):
        for lettre in LETTRES:
            im = toile(largeur(lettre)*taille, 12*taille)
            broder(im, 0, 3*taille, lettre, taille, couleur, fond)
            enregistrer(im, f"lettre_{nom}_{ord(lettre)}")  # « A » et « a » : même nom sous Windows


def generer_chiffres():
    """Les chiffres tricotés des scores."""
    for nom, repete_x, repete_y, couleur in (("grand", 3, 4, PRUNE), ("moyen", 2, 2, PRUNE),
                                             ("clair", 2, 2, ECRU)):
        for chiffre in "0123456789":
            grille = grille_unie(largeur(chiffre)*repete_x, 7*repete_y, None)
            colorer_mailles(grille, points(chiffre), 0, 0, repete_x, repete_y, couleur)
            enregistrer(tricot(grille), f"chiffre_{nom}_{chiffre}")


def generer_boutons():
    for libelle, l, h, taille, principal in BOUTONS:
        im = toile(l + 2, h + 4)
        nom = f"bouton_{nom_image(libelle)}_{l}"
        if principal:
            etiquette_cousue(im, 0, 0, l, h, [libelle], taille, VIOLET, BLANC)
            nom += "_principal"
        else:
            etiquette_cousue(im, 0, 0, l, h, [libelle], taille)
        enregistrer(im, nom)


def generer_etiquettes():
    for mode in ("Solo", "Multijoueur", "Hard Mode"):
        for texte in [mode] + [f"{mode}, {difficulte}" for difficulte in DIFFICULTES]:
            l = largeur(texte)*2 + 44
            im = toile(l + 2, 46)
            etiquette_cousue(im, 0, 0, l, 42, [texte], 2, PRUNE, ECRU)
            enregistrer(im, f"etiquette_{nom_image(texte)}")

    for texte, l, h, fond, encre in (
            ("Seule une triplette évite la défaite.", 520, 40, PRUNE, ECRU),
            ("À vous de jouer", 200, 32, TEINTES["yellow"], PRUNE)):
        im = toile(l + 2, h + 4)
        etiquette_cousue(im, 0, 0, l, h, [texte], 2, fond, encre)
        enregistrer(im, f"etiquette_{nom_image(texte)}")

    im = toile(114, 82)  # accrochée à l'aiguille par un fil
    brin(im, [(56, 0), (53, 8), (57, 18)], ROUGE, 3.4, False)
    etiquette_cousue(im, 0, 16, 112, 62, ["Dernière", "place"], 2, ROUGE, BLANC)
    enregistrer(im, f"etiquette_{nom_image('Dernière place')}")

    for texte in ("Joueur 1", "Joueur 2"):  # sur la bande prune du joueur dont c'est le tour
        im = toile(largeur(texte)*3, 7*3)
        broder(im, 0, 0, texte, 3, ECRU, PRUNE)
        enregistrer(im, f"etiquette_{nom_image(texte)}")

    for texte in INTERTITRES:
        im = toile(largeur(texte)*4, 12*4)
        broder(im, 0, 3*4, texte, 4, PRUNE, ROSE)
        enregistrer(im, f"intertitre_{nom_image(texte)}")


# --- Pages ---

def page(titre=""):
    """Le fond d'une page : tricot rose, avec son titre sur une bande prune."""
    grille = grille_unie(220, 165, ROSE)
    if titre:
        bande_prune(grille, 0, 27)
        # le titre est centré, sans recouvrir le bouton « Retour »
        colonne = max((220 - largeur(titre, CAPITALES)*2)//2, 36)
        tricoter_titre(grille, titre, colonne, 7, [ECRU])
    return tricot(grille)


def page_picktok():
    """Le nom du jeu en grand ; la dernière lettre commence à se détricoter."""
    grille = grille_unie(220, 165, ROSE)
    bande_prune(grille, 8, 72)
    laines = ("red", "yellow", "green", "blue", "orange", "grey", "purple")
    colonne = 11
    for i, lettre in enumerate("PICKTOK"):
        mailles = points(lettre, CAPITALES)
        if i == 6:
            mailles = [(x, y) for x, y in mailles if x < 3 or y < 6]
        colorer_mailles(grille, mailles, colonne, 17, 4, 5, TEINTES[laines[i]])
        colonne += (largeur(lettre, CAPITALES) + 1)*4 + (1 if i == 3 else 0)
    im = tricot(grille)
    boucles(im, [1002 + i*7.6 for i in range(8)], 182, 194, 3.2, TEINTES["purple"], 2, fin=180)
    return im


def generer_accueil():
    """L'écran-titre, où le fil mène à « Solo », et la saisie du pseudo, où il est enfilé."""
    im = page_picktok()
    brin(im, [(1034, 190), (1056, 214), (1068, 280), (1040, 346), (966, 366), (930, 330),
              (985, 316), (1000, 400), (984, 520), (930, 606), (700, 636), (490, 622),
              (458, 520), (470, 400), (440, 370), (404, 368)], TEINTES["purple"], 8)
    enregistrer(im, "page_picktok")

    im = page_picktok()
    brin(im, [(1034, 190), (1056, 214), (1068, 290), (1040, 380), (885, 420), (825, 437)],
         TEINTES["purple"], 8)
    etiquette_cousue(im, 245, 396, 500, 82, [], 4)
    polygone(im, [(737, 433), (825, 428), (833, 433), (833, 441), (825, 446), (737, 439)], SARCELLE)
    polygone(im, [(817, 435), (829, 434), (829, 440), (817, 439)], ROSE)
    enregistrer(im, "page_pseudo")


def patron(difficulte, graine):
    """Un vrai plateau du jeu en miniature : 3 x 3 mailles par jeton."""
    random.seed(graine)
    grille = grille_unie(24, 30, None)
    for l, rang in enumerate(generer_plateau(difficulte)):
        for c, (_, couleur) in enumerate(rang):
            if couleur:
                colorer_mailles(grille, [(c, l)], 0, 0, 3, 3, TEINTES[couleur])
    return tricot(grille)


def generer_pages():
    enregistrer(page(), "page")
    enregistrer(page("CLASSEMENT"), "page_classement")
    enregistrer(page("RÈGLES DU JEU"), "page_regles-du-jeu")
    generer_accueil()

    im = page("DIFFICULTÉ")
    for i, difficulte in enumerate(DIFFICULTES):
        coller(im, patron(difficulte, 40 + i), 60, 156 + i*166)
        for j, couleur in enumerate(COULEURS[:5 + i]):
            coller(im, reduire(jeton_libre(couleur), 44, 44), 206 + j*42, 226 + i*166)
    enregistrer(im, "page_difficulte")

    im = page("CHARGER")
    for couleur, etapes in (
            ("blue", [(-10, 470), (90, 440), (180, 480), (300, 440), (240, 400), (230, 470),
                      (420, 430), (500, 250), (560, 218)]),
            ("yellow", [(-10, 500), (120, 510), (260, 500), (440, 470), (510, 320), (560, 292)]),
            ("red", [(-10, 530), (120, 545), (330, 540), (470, 500), (520, 390), (560, 366)])):
        brin(im, etapes, TEINTES[couleur], 8)
    enregistrer(im, "page_charger")

    im = page("QUITTER ?")
    brin(im, [(850, 106), (880, 170), (1010, 200), (1050, 260), (1010, 296), (978, 300)],
         TEINTES["purple"], 8)
    brin(im, [(120, 300), (80, 304), (52, 340), (84, 366), (100, 340), (70, 324), (40, 390),
              (60, 430)], "#e9d9cf", 8)
    enregistrer(im, "page_quitter")


def generer_partie():
    """Les bandes de la colonne de droite : fin de partie et joueur dont c'est le tour."""
    for titre, couleurs in (("VICTOIRE", VICTOIRE), ("DÉFAITE", [ECRU]), ("ÉGALITÉ", VICTOIRE)):
        grille = grille_unie(112, 40, ROSE)
        bande_prune(grille, 2, 34)
        tricoter_titre(grille, titre, (112 - largeur(titre, CAPITALES)*2)//2, 9, couleurs)
        enregistrer(tricot(grille), f"bande_{nom_image(titre)}")

    im = toile(552, 108)
    rectangle(im, 8, 10, 548, 106, OMBRE_ROSE)
    coller(im, carre_tricote(108, 24, PRUNE), 6, 6)
    crochet(im, 7, 7, 538, 94)
    enregistrer(im, "bande_joueur")


# --- Illustrations des règles ---

def dessiner_carre(im, x, y, etats):
    """
    Dessine un carré de 3 x 3 cases.

    :param etats: une lettre par case : « l » jeton libre, « r » jeton retenu, « v » case vidée
    """
    couleurs = ["blue", "green", "red", "yellow", "purple", "orange", "grey", "red", "blue"]
    cases = [(couleurs[i], etat, x + (i % 3)*TAILLE_CASE, y + (i // 3)*TAILLE_CASE)
             for i, etat in enumerate(etats)]
    for couleur, etat, cx, cy in cases:
        coller(im, case_videe() if etat == "v" else jeton_retenu(couleur), cx, cy)
    for couleur, etat, cx, cy in cases:  # les jetons libres dépassent de leur case
        if etat == "l":
            coller(im, jeton_libre(couleur), cx - 12, cy - 12)


def generer_illustrations():
    """Une image transparente par page de règles, posée sur le fond."""
    im = toile(1100, 660)
    coller(im, jeton_libre("orange"), 48, 186)
    coller(im, jeton_retenu("orange"), 60, 278)
    dessiner_carre(im, 620, 186, "rrrrlrrrr")
    dessiner_carre(im, 850, 186, "rlrlvlrlr")
    brin(im, [(808, 276), (822, 268), (832, 282), (842, 276)], TEINTES["purple"], 5)
    for i, couleur in enumerate(COULEURS):
        coller(im, jeton_libre(couleur), 88 + i*140, 478)
    enregistrer(im, "regles_1")

    im = toile(1100, 660)
    for x, jetons in ((60, ["yellow"]*3), (590, ["yellow", "blue", "yellow", "green", "yellow"])):
        dessiner_aiguille(im, x + 6, x + 96 + len(jetons)*70, 210)
        for i, couleur in enumerate(jetons):
            coller(im, petit_jeton_pendu(couleur), x + 22 + i*70, 196)
    enregistrer(im, "regles_2")

    im = toile(1100, 660)
    dessiner_echarpe(im, 60, 246, 14, 9)
    dessiner_echarpe(im, 590, 262, 11, 5)
    dessiner_echarpe(im, 590, 290, 8, 5)
    dessiner_aiguille(im, 66, 380, 474)
    for i, couleur in enumerate(["envers", "envers", "envers", "red"]):
        coller(im, petit_jeton_pendu(couleur), 82 + i*70, 460)
    enregistrer(im, "regles_3")


if __name__ == "__main__":
    DOSSIER_IMAGES.mkdir(exist_ok=True)
    for ancienne in DOSSIER_IMAGES.glob("*.png"):
        ancienne.unlink()  # ne garder que les images encore utilisées
    generer_jetons()
    generer_echarpes()
    generer_lettres()
    generer_chiffres()
    generer_boutons()
    generer_etiquettes()
    generer_pages()
    generer_partie()
    generer_illustrations()
