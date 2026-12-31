"""
La matière des images de PickTok : mailles, brins de laine, feutrine, étiquettes cousues.

Tout est dessiné ECHELLE fois trop grand puis réduit, ce qui lisse les contours. Les fonctions
reçoivent l'image à compléter et des coordonnées en pixels de l'écran final.
"""
import sys
from functools import lru_cache
from math import atan2, cos, dist, hypot, pi, radians, sin
from pathlib import Path

from PIL import Image, ImageDraw

DOSSIER_SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(DOSSIER_SRC))
from alphabet import largeur, points
from config import DOSSIER_IMAGES, ECRU, PRUNE

ECHELLE = 4
MAILLE_L, MAILLE_H = 5, 4  # taille d'une maille en pixels

ROSE = "#f0aabb"
OMBRE_ROSE = "#c8798d"     # ombre portée sur le tricot rose
OMBRE_FIL = "#c97f92"
SARCELLE = "#1b5a60"
REFLET = "#7cc3bd"
BLANC = "#ffffff"

# Grandes capitales épaisses, réservées aux titres tricotés
CAPITALES = {}
for ligne in """
A ..###..|.#####.|##...##|##...##|#######|#######|##...##|##...##|##...##
C .#####.|#######|##...##|##.....|##.....|##.....|##...##|#######|.#####.
D ######.|#######|##...##|##...##|##...##|##...##|##...##|#######|######.
E ######|######|##....|#####.|#####.|##....|##....|######|######
F ######|######|##....|#####.|#####.|##....|##....|##....|##....
G .#####.|#######|##.....|##.....|##.####|##..###|##...##|#######|.#####.
H ##...##|##...##|##...##|#######|#######|##...##|##...##|##...##|##...##
I ##|##|##|##|##|##|##|##|##
J ....##|....##|....##|....##|....##|....##|##..##|######|.####.
K ##...##|##..###|##.###.|#####..|####...|#####..|##.###.|##..###|##...##
L ##....|##....|##....|##....|##....|##....|##....|######|######
M ##...##|###.###|#######|#######|##.#.##|##...##|##...##|##...##|##...##
N ##...##|###..##|####.##|#######|##.####|##..###|##...##|##...##|##...##
O .#####.|#######|##...##|##...##|##...##|##...##|##...##|#######|.#####.
P ######.|#######|##...##|##...##|#######|######.|##.....|##.....|##.....
Q .#####.|#######|##...##|##...##|##...##|##.#.##|##.####|######.|.###.##
R ######.|#######|##...##|##...##|#######|######.|##.###.|##..###|##...##
S .######|#######|##.....|######.|.######|.....##|.....##|#######|######.
T ########|########|...##...|...##...|...##...|...##...|...##...|...##...|...##...
U ##...##|##...##|##...##|##...##|##...##|##...##|##...##|#######|.#####.
V ##...##|##...##|##...##|##...##|##...##|###.###|.#####.|..###..|...#...
? .#####.|#######|##...##|....###|...###.|...##..|.......|...##..|...##..
""".strip().split("\n"):
    CAPITALES[ligne[0]] = (0, ligne[2:].split("|"))
CAPITALES["É"] = (-3, ["...##.", "..##..", "......"] + CAPITALES["E"][1])
CAPITALES["È"] = (-3, [".##...", "..##..", "......"] + CAPITALES["E"][1])


# --- Outils de dessin ---

def toile(largeur_px, hauteur_px, fond=(0, 0, 0, 0)):
    """Renvoie une image vide, transparente par défaut."""
    return Image.new("RGBA", (round(largeur_px*ECHELLE), round(hauteur_px*ECHELLE)), fond)


def reduire(im, largeur_px, hauteur_px):
    """Renvoie l'image réduite à la taille demandée (toujours à l'échelle de dessin)."""
    return im.resize((round(largeur_px*ECHELLE), round(hauteur_px*ECHELLE)), Image.LANCZOS)


def enregistrer(im, nom):
    """Réduit l'image à sa taille finale et l'écrit dans src/images/."""
    im = im.resize((im.width // ECHELLE, im.height // ECHELLE), Image.LANCZOS)
    if im.getextrema()[3][0] == 255:  # aucun pixel transparent
        im = im.convert("RGB")
    im.save(DOSSIER_IMAGES / f"{nom}.png", optimize=True)


def melange(couleur1, couleur2, part):
    """Renvoie la couleur "#rrggbb" située entre deux autres (part de couleur2, de 0 à 1)."""
    resultat = "#"
    for i in (1, 3, 5):
        a, b = int(couleur1[i:i+2], 16), int(couleur2[i:i+2], 16)
        resultat += f"{round(a + (b - a) * part):02x}"
    return resultat


def ombre(couleur, part):
    """Renvoie la couleur assombrie vers un prune très foncé."""
    return melange(couleur, "#2a0418", part)


def coller(im, motif, x, y):
    im.alpha_composite(motif, (round(x*ECHELLE), round(y*ECHELLE)))


def rectangle(im, x1, y1, x2, y2, couleur):
    ImageDraw.Draw(im).rectangle(
        [x1*ECHELLE, y1*ECHELLE, x2*ECHELLE - 1, y2*ECHELLE - 1], fill=couleur)


def polygone(im, sommets, couleur):
    ImageDraw.Draw(im).polygon([(x*ECHELLE, y*ECHELLE) for x, y in sommets], fill=couleur)


def disque(im, x, y, rayon, couleur):
    ImageDraw.Draw(im).ellipse([(x - rayon)*ECHELLE, (y - rayon)*ECHELLE,
                                (x + rayon)*ECHELLE, (y + rayon)*ECHELLE], fill=couleur)


def trait(im, sommets, couleur, epaisseur):
    ImageDraw.Draw(im).line([(x*ECHELLE, y*ECHELLE) for x, y in sommets], fill=couleur,
                            width=max(1, round(epaisseur*ECHELLE)), joint="curve")


def trait_rond(im, sommets, couleur, epaisseur):
    """Trace un trait dont les deux bouts sont arrondis."""
    trait(im, sommets, couleur, epaisseur)
    for x, y in (sommets[0], sommets[-1]):
        disque(im, x, y, epaisseur/2, couleur)


def points_cercle(x, y, rayon, debut, fin, nb):
    """
    Renvoie nb + 1 points régulièrement espacés sur un arc de cercle.
    Les angles sont en degrés : 0 à droite, 90 en bas (l'axe des y descend).
    """
    angles = [radians(debut + (fin - debut) * i / nb) for i in range(nb + 1)]
    return [(x + rayon * cos(a), y + rayon * sin(a)) for a in angles]


# --- Tricot ---

def relief(couleur):
    """Le fond est peu contrasté pour rester discret ; les laines le sont davantage."""
    return {ROSE: 0.36, PRUNE: 0.6}.get(couleur, 0.8)


@lru_cache(maxsize=None)
def maille(couleur):
    """Dessine une maille : deux petites jambes de laine, en V."""
    im = toile(MAILLE_L, MAILLE_H + 3)
    force = relief(couleur)
    for sens in (1, -1):
        def jambe(ecart1, y1, ecart2, y2):
            return [(2.5 + sens*ecart1, y1), (2.5 + sens*ecart2, y2)]
        trait_rond(im, jambe(-1.65, 0.9, -0.6, 5.5), ombre(couleur, 0.26*force), 2.3)
        trait_rond(im, jambe(-1.6, 0.95, -0.7, 5.1), couleur, 1.6)
        trait(im, jambe(-1.85, 1.2, -1.1, 4.2), melange(couleur, BLANC, 0.28*force), 0.5)
    return im


def grille_unie(colonnes, rangs, couleur):
    """Renvoie un modèle de tricot : une liste de rangs, une couleur (ou None) par maille."""
    return [[couleur]*colonnes for _ in range(rangs)]


def tricot(grille):
    """Tricote un modèle et renvoie son image."""
    colonnes, rangs = len(grille[0]), len(grille)
    im = toile(colonnes*MAILLE_L, rangs*MAILLE_H + 3)  # chaque maille déborde sur la suivante
    for y, rang in enumerate(grille):
        for x, couleur in enumerate(rang):
            if couleur:
                rectangle(im, x*MAILLE_L, y*MAILLE_H, (x + 1)*MAILLE_L, (y + 1)*MAILLE_H + 1,
                          ombre(couleur, 0.4*relief(couleur)))
    for y, rang in enumerate(grille):
        for x, couleur in enumerate(rang):
            if couleur:
                coller(im, maille(couleur), x*MAILLE_L, y*MAILLE_H)
    return im.crop((0, 0, im.width, rangs*MAILLE_H*ECHELLE))


def carre_tricote(colonnes, rangs, couleur):
    return tricot(grille_unie(colonnes, rangs, couleur))


def tricot_envers(colonnes, rangs, couleur):
    """L'envers du tricot : de petites vagues horizontales, sans motif."""
    im = toile(colonnes*MAILLE_L, rangs*MAILLE_H, ombre(couleur, 0.22))
    for ligne in range(rangs*MAILLE_H//5 + 1):
        for colonne in range(-1, colonnes + 1):
            x = colonne*MAILLE_L + (ligne % 2)*2.5
            trait(im, points_cercle(x + 2.5, ligne*5 + 1.5, 2.4, 200, 340, 6), couleur, 1.9)
    return im


def colorer_mailles(grille, mailles, colonne, rang, repete_x, repete_y, couleur):
    """Colore des mailles (x, y) du modèle, chacune répétée en largeur et en hauteur."""
    for x, y in mailles:
        for i in range(repete_y):
            for j in range(repete_x):
                grille[rang + y*repete_y + i][colonne + x*repete_x + j] = couleur


def tricoter_titre(grille, titre, colonne, rang, couleurs):
    """Écrit un titre en grandes capitales, chaque lettre prenant la couleur suivante."""
    for i, lettre in enumerate(titre):
        colorer_mailles(grille, points(lettre, CAPITALES), colonne, rang, 2, 2,
                        couleurs[i % len(couleurs)])
        colonne += (largeur(lettre, CAPITALES) + 1)*2


def bande_prune(grille, debut, fin):
    """Ajoute la bande prune qui porte les titres, son liseré écru et ses pointillés."""
    colonnes = len(grille[0])
    pointille = [PRUNE if x % 6 < 3 else ROSE for x in range(colonnes)]
    for y in range(debut, fin):
        grille[y] = [PRUNE]*colonnes
    for lisere, rangs_pointille in ((debut - 2, (debut - 6, debut - 5)), (fin, (fin + 4, fin + 5))):
        for i in range(2):
            if lisere + i >= 0:
                grille[lisere + i] = [ECRU]*colonnes
            if rangs_pointille[i] >= 0:
                grille[rangs_pointille[i]] = pointille[:]


# --- Broderie et couture ---

def broder(im, x, y, texte, taille, couleur, fond=None, centre=False):
    """
    Écrit un texte : mailles pleines à 2 pixels, points de croix au-dessus.

    :param x, y: coin gauche du texte (ou son milieu si centre est vrai), haut des capitales
    :param taille: taille d'un point en pixels
    :param fond: couleur du tissu, visible entre les fils des points de croix
    """
    if centre:
        x -= largeur(texte)*taille/2
    x, y = round(x), round(y)
    for colonne, ligne in points(texte):
        gauche, haut = x + colonne*taille, y + ligne*taille
        if taille == 2:
            rectangle(im, gauche, haut, gauche + 2, haut + 2, couleur)
            continue
        rectangle(im, gauche, haut, gauche + taille, haut + taille, melange(fond, couleur, 0.55))
        a, b = taille*0.16, taille*0.84
        trait_rond(im, [(gauche + a, haut + a), (gauche + b, haut + b)], couleur, taille*0.4)
        trait_rond(im, [(gauche + b, haut + a), (gauche + a, haut + b)], couleur, taille*0.4)


def etiquette_cousue(im, x, y, l, h, lignes, taille, fond=ECRU, encre=PRUNE):
    """
    Dessine une étiquette de vêtement, cousue à ses deux bouts.

    :param lignes: liste des lignes de texte, centrées
    """
    rectangle(im, x + 1, y + 3, x + l + 1, y + h + 3, OMBRE_ROSE)
    rectangle(im, x, y, x + l, y + h, fond)
    for i in range(1, int(h/2)):
        trait(im, [(x, y + i*2), (x + l, y + i*2)], melange(fond, encre, 0.05), 0.5)
    for bord in (y + 2.5, y + h - 2.5):
        trait(im, [(x + 1, bord), (x + l - 1, bord)], melange(fond, encre, 0.3), 0.8)
    nb_points = int((h - 8)//7)
    for couture_x in (x + 7, x + l - 7):
        for i in range(nb_points):
            milieu = y + h/2 + (i - (nb_points - 1)/2)*7
            trait(im, [(couture_x - 2.5, milieu - 1.5), (couture_x + 2.5, milieu + 1.5)], encre, 1.7)
    for i, texte in enumerate(lignes):
        haut = y + h/2 - 3.5*taille + (i - (len(lignes) - 1)/2)*taille*10.5
        broder(im, x + l/2, haut, texte, taille, encre, fond, centre=True)


def crochet(im, x, y, l, h, bord_haut=True):
    """Borde un rectangle de petites arcades au crochet."""
    nb_x, nb_y = round(l/6), round(h/6)
    arcades = []
    for i in range(nb_x + 1):
        if bord_haut:
            arcades.append((x + i*l/nb_x, y))
        arcades.append((x + i*l/nb_x, y + h))
    for i in range(nb_y + 1):
        arcades += [(x, y + i*h/nb_y), (x + l, y + i*h/nb_y)]
    for a, b in arcades:
        disque(im, a, b, 3.4, ombre(ECRU, 0.45))
    for a, b in arcades:
        disque(im, a, b, 2.7, ECRU)


def formes(couleur, x, y, r):
    """
    Renvoie le symbole associé à une couleur de jeton : on reconnaît ainsi un jeton
    sans avoir à distinguer sa couleur.

    :param couleur: nom de la couleur du jeton ("red", "blue"...)
    :param x, y: centre du symbole
    :param r: taille du symbole
    :return: liste de polygones (deux pour les barres, un pour les autres)
    """
    if couleur == "red":  # triangle
        return [points_cercle(x, y + r*0.18, r*1.22, -90, 270, 3)[:3]]
    if couleur == "blue":  # carré
        c = r*0.86
        return [[(x - c, y - c), (x + c, y - c), (x + c, y + c), (x - c, y + c)]]
    if couleur == "green":  # losange
        c = r*1.2
        return [[(x, y - c), (x + c*0.86, y), (x, y + c), (x - c*0.86, y)]]
    if couleur == "yellow":  # étoile : on alterne pointes et creux
        pointes = points_cercle(x, y + r*0.06, r*1.24, -90, 270, 5)[:5]
        creux = points_cercle(x, y + r*0.06, r*0.54, -54, 306, 5)[:5]
        return [[p for paire in zip(pointes, creux) for p in paire]]
    if couleur == "orange":  # croix
        a, c = r*0.36, r*1.05
        return [[(x - a, y - c), (x + a, y - c), (x + a, y - a), (x + c, y - a),
                 (x + c, y + a), (x + a, y + a), (x + a, y + c), (x - a, y + c),
                 (x - a, y + a), (x - c, y + a), (x - c, y - a), (x - a, y - a)]]
    if couleur == "grey":  # deux barres
        return [[(x - r, y + haut), (x + r, y + haut), (x + r, y + haut + r*0.58),
                 (x - r, y + haut + r*0.58)] for haut in (-r*0.78, r*0.2)]
    return [points_cercle(x, y, r*1.1, 0, 360, 6)[:6]]  # hexagone


def contour_interieur(sommets, retrait):
    """
    Renvoie le même polygone, ses bords rentrés de « retrait » pixels.
    Les sommets doivent tourner dans le sens des aiguilles d'une montre.
    """
    resultat = []
    for i, (x, y) in enumerate(sommets):
        avant, apres = sommets[i - 1], sommets[(i + 1) % len(sommets)]
        # Vecteurs perpendiculaires aux deux bords qui se rejoignent ici, de longueur 1
        l1, l2 = dist(avant, (x, y)), dist((x, y), apres)
        n1 = ((avant[1] - y)/l1, (x - avant[0])/l1)
        n2 = ((y - apres[1])/l2, (apres[0] - x)/l2)
        # 0.35 limite l'allongement des angles très pointus
        k = retrait / max(0.35, 1 + n1[0]*n2[0] + n1[1]*n2[1])
        resultat.append((x + (n1[0] + n2[0])*k, y + (n1[1] + n2[1])*k))
    return resultat


def couture(im, sommets, couleur, retrait, tiret, vide, epaisseur):
    """Coud des tirets le long d'un polygone ; chaque bord commence et finit par un tiret."""
    bords = contour_interieur(sommets, retrait)
    for (x1, y1), (x2, y2) in zip(bords, bords[1:] + bords[:1]):
        longueur = hypot(x2 - x1, y2 - y1)
        nb = max(1, round((longueur + vide)/(tiret + vide)))
        pas = (longueur + vide)/nb
        for i in range(nb):
            debut, fin = i*pas/longueur, min(1, ((i + 1)*pas - vide)/longueur)
            trait_rond(im, [(x1 + (x2 - x1)*t, y1 + (y2 - y1)*t) for t in (debut, fin)],
                       couleur, epaisseur)


def feutrine(im, symbole, x, y, r, fil_couture=None):
    """Pose un symbole découpé dans la feutrine prune, cousu si fil_couture est une couleur."""
    for sommets in formes(symbole, x, y, r):
        if fil_couture:
            polygone(im, [(a + 0.8, b + 1.6) for a, b in sommets], ombre(PRUNE, 0.5))
        polygone(im, sommets, PRUNE)
        trait(im, sommets + sommets[:2], PRUNE, 1.6)  # adoucit les coins
        if fil_couture:
            couture(im, sommets, fil_couture, 3.4, 4.6, 3.6, 1.3)


# --- Brins de laine ---

def courbe(etapes):
    """Renvoie les points d'une courbe lisse (spline de Catmull-Rom) passant par les étapes."""
    nb = 40  # points entre deux étapes
    resultat = []
    for i in range(len(etapes) - 1):
        p0, p1 = etapes[max(0, i - 1)], etapes[i]
        p2, p3 = etapes[i + 1], etapes[min(len(etapes) - 1, i + 2)]
        for j in range(nb):
            t = j/nb
            resultat.append(tuple(
                0.5*(2*p1[a] + (p2[a] - p0[a])*t + (2*p0[a] - 5*p1[a] + 4*p2[a] - p3[a])*t**2
                     + (3*p1[a] - p0[a] - 3*p2[a] + p3[a])*t**3) for a in (0, 1)))
    return resultat + [etapes[-1]]


def brin(im, etapes, couleur, epaisseur, ombre_portee=True):
    """Dessine un brin de laine torsadé qui passe par les étapes."""
    sommets = courbe(etapes)
    if ombre_portee:
        trait_rond(im, [(x, y + epaisseur*0.36) for x, y in sommets], OMBRE_FIL, epaisseur)
    trait_rond(im, sommets, ombre(couleur, 0.42), epaisseur)
    trait_rond(im, sommets, couleur, epaisseur*0.72)
    parcouru = 0
    for a, b in zip(sommets, sommets[1:]):
        parcouru += dist(a, b)
        if parcouru > epaisseur*0.75:  # une petite rayure oblique : la torsion du fil
            parcouru = 0
            angle = atan2(b[1] - a[1], b[0] - a[0]) + 0.9
            dx, dy = epaisseur*0.34*cos(angle), epaisseur*0.34*sin(angle)
            trait(im, [(b[0] - dx, b[1] - dy), (b[0] + dx, b[1] + dy)],
                  ombre(couleur, 0.3), epaisseur*0.13)


def vague(y, phase):
    """Renvoie les points d'une vague horizontale de 60 pixels de large."""
    return [(x, y + 2.4*sin(x/60*4*pi + phase)) for x in range(0, 61, 2)]


def boucles(im, xs, haut, bas, demi_largeur, couleur, epaisseur, debut=0, fin=360):
    """Dessine une rangée de mailles ouvertes, en arcs d'ellipse, à chaque abscisse de xs."""
    for x in xs:
        ImageDraw.Draw(im).arc(
            [(x - demi_largeur)*ECHELLE, haut*ECHELLE, (x + demi_largeur)*ECHELLE, bas*ECHELLE],
            debut, fin, fill=couleur, width=round(epaisseur*ECHELLE))
