"""
L'alphabet de PickTok : chaque lettre est un petit dessin sur une grille, une maille par « # ».

Une lettre occupe jusqu'à 7 lignes : les capitales commencent à la ligne 0, les minuscules
sans hampe à la ligne 2. Les accents montent au-dessus (lignes négatives), les jambages
descendent en dessous. Ce module ne dessine rien : il sert au jeu (affichage.py) pour
mesurer et composer les textes, et à outils/ pour fabriquer les images des lettres.
"""
import unicodedata

ESPACE = 3  # largeur d'une espace, en mailles

# {lettre: (ligne du haut, [lignes du dessin])}
LETTRES = {}


def ajouter_lettres(haut, dessins):
    """
    Range des lettres dans LETTRES.

    :param haut: ligne où commence le dessin de ces lettres
    :param dessins: texte d'une ligne par lettre : la lettre, une espace, puis les lignes
                    de son dessin séparées par « | »
    """
    for ligne in dessins.strip().split("\n"):
        lettre, dessin = ligne.split(" ")
        LETTRES[lettre] = (haut, dessin.split("|"))


ajouter_lettres(2, """
a .##.|...#|.###|#..#|.###
c .###|#...|#...|#...|.###
e .##.|#..#|####|#...|.###
g .###|#..#|#..#|#..#|.###|...#|.##.
m ####.|#.#.#|#.#.#|#.#.#|#.#.#
n ###.|#..#|#..#|#..#|#..#
o .##.|#..#|#..#|#..#|.##.
p ###.|#..#|#..#|#..#|###.|#...|#...
q .###|#..#|#..#|#..#|.###|...#|...#
r #.#|##.|#..|#..|#..
s .###|#...|.##.|...#|###.
u #..#|#..#|#..#|#..#|.###
v #...#|#...#|#...#|.#.#.|..#..
w #.#.#|#.#.#|#.#.#|#.#.#|.#.#.
x #..#|#..#|.##.|#..#|#..#
y #..#|#..#|#..#|#..#|.###|...#|.##.
z ####|...#|.##.|#...|####
ı #|#|#|#|#
ç .###|#...|#...|#...|.###|..#.|.#..
« ..#.#|.#.#.|#.#..|.#.#.|..#.#
» #.#..|.#.#.|..#.#|.#.#.|#.#..
× #...#|.#.#.|..#..|.#.#.|#...#
+ ..#..|..#..|#####|..#..|..#..
: #|.|.|.|#
""")
ajouter_lettres(0, """
b #...|#...|###.|#..#|#..#|#..#|###.
d ...#|...#|.###|#..#|#..#|#..#|.###
f .##|#..|###|#..|#..|#..|#..
h #...|#...|###.|#..#|#..#|#..#|#..#
i #|.|#|#|#|#|#
j .#|..|.#|.#|.#|.#|.#|.#|#.
k #...|#...|#..#|#.#.|##..|#.#.|#..#
l #|#|#|#|#|#|#
t .#.|.#.|###|.#.|.#.|.#.|.##
A .###.|#...#|#...#|#####|#...#|#...#|#...#
B ####.|#...#|#...#|####.|#...#|#...#|####.
C .###.|#...#|#....|#....|#....|#...#|.###.
D ####.|#...#|#...#|#...#|#...#|#...#|####.
E ####|#...|#...|###.|#...|#...|####
F ####|#...|#...|###.|#...|#...|#...
G .###.|#...#|#....|#.###|#...#|#...#|.###.
H #...#|#...#|#...#|#####|#...#|#...#|#...#
I #|#|#|#|#|#|#
J ...#|...#|...#|...#|...#|#..#|.##.
K #...#|#..#.|#.#..|##...|#.#..|#..#.|#...#
L #...|#...|#...|#...|#...|#...|####
M #...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#
N #...#|##..#|#.#.#|#..##|#...#|#...#|#...#
O .###.|#...#|#...#|#...#|#...#|#...#|.###.
P ####.|#...#|#...#|####.|#....|#....|#....
Q .###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#
R ####.|#...#|#...#|####.|#.#..|#..#.|#...#
S .####|#....|#....|.###.|....#|....#|####.
T #####|..#..|..#..|..#..|..#..|..#..|..#..
U #...#|#...#|#...#|#...#|#...#|#...#|.###.
V #...#|#...#|#...#|#...#|#...#|.#.#.|..#..
W #...#|#...#|#...#|#.#.#|#.#.#|##.##|#...#
X #...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#
Y #...#|#...#|.#.#.|..#..|..#..|..#..|..#..
Z #####|....#|...#.|..#..|.#...|#....|#####
0 .###.|#...#|#...#|#...#|#...#|#...#|.###.
1 .#.|##.|.#.|.#.|.#.|.#.|###
2 .###.|#...#|....#|..##.|.#...|#....|#####
3 .###.|#...#|....#|..##.|....#|#...#|.###.
4 #..#.|#..#.|#..#.|#####|...#.|...#.|...#.
5 #####|#....|####.|....#|....#|#...#|.###.
6 .###.|#....|#....|####.|#...#|#...#|.###.
7 #####|....#|...#.|...#.|..#..|..#..|..#..
8 .###.|#...#|#...#|.###.|#...#|#...#|.###.
9 .###.|#...#|#...#|.####|....#|....#|.###.
! #|#|#|#|#|.|#
? .###.|#...#|....#|..##.|..#..|.....|..#..
' #|#
( .#|#.|#.|#.|#.|#.|.#
) #.|.#|.#|.#|.#|.#|#.
/ ...#|...#|..#.|..#.|.#..|#...|#...
""")
ajouter_lettres(4, "- ###")
ajouter_lettres(6, """
. #
, .#|#.
… #.#.#
""")
ajouter_lettres(7, "_ ####")

# Lettres accentuées : (lettre obtenue, lettre de base, accent)
ACCENTS = {
    "aigu": ["..#", ".#."],
    "grave": ["#..", ".#."],
    "circonflexe": [".#.", "#.#"],
    "tréma": ["#.#"]
}
ACCENTUEES = [
    ("é", "e", "aigu"), ("è", "e", "grave"), ("ê", "e", "circonflexe"), ("ë", "e", "tréma"),
    ("à", "a", "grave"), ("â", "a", "circonflexe"), ("ù", "u", "grave"), ("û", "u", "circonflexe"),
    ("î", "ı", "circonflexe"), ("ï", "ı", "tréma"), ("ô", "o", "circonflexe"),
    ("É", "E", "aigu"), ("È", "E", "grave"), ("Ê", "E", "circonflexe"),
    ("À", "A", "grave"), ("Â", "A", "circonflexe"), ("Ô", "O", "circonflexe")
]


def accentuer(base, accent):
    """
    Pose un accent sur une lettre de LETTRES.

    :param base: lettre sans accent
    :param accent: nom de l'accent, dans ACCENTS
    :return: (ligne du haut, [lignes du dessin])
    """
    haut, dessin = LETTRES[base]
    dessus = ACCENTS[accent]
    if haut == 2:  # une ligne vide sépare l'accent des minuscules
        dessus = dessus + ["..."]
    cote = max(len(dessin[0]), 3)  # une lettre étroite (î) s'élargit à la taille de son accent
    return haut - len(dessus), [ligne.center(cote, ".") for ligne in dessus + dessin]


for lettre, base, accent in ACCENTUEES:
    LETTRES[lettre] = accentuer(base, accent)
LETTRES["Ç"] = (0, LETTRES["C"][1] + ["..#..", ".#..."])


def largeur(texte, lettres=LETTRES):
    """
    Renvoie la largeur d'un texte en mailles, avec une maille vide entre deux lettres.
    Toutes ses lettres doivent être dans l'alphabet.
    """
    mailles = sum(ESPACE if c == " " else len(lettres[c][1][0]) for c in texte)
    return mailles + max(0, len(texte) - 1)


def points(texte, lettres=LETTRES):
    """
    Renvoie la liste des mailles (colonne, ligne) à colorer pour écrire un texte.
    """
    mailles = []
    colonne = 0
    for c in texte:
        if c != " ":
            haut, dessin = lettres[c]
            for i, ligne in enumerate(dessin):
                for j, maille in enumerate(ligne):
                    if maille == "#":
                        mailles.append((colonne + j, haut + i))
        colonne += largeur(c, lettres) + 1
    return mailles


def nom_image(texte):
    """
    Renvoie le nom de fichier associé à un texte : minuscules, sans accents, avec des tirets.
    Exemple : « Règles du jeu » donne « regles-du-jeu ».
    """
    nom = ""
    for c in unicodedata.normalize("NFD", texte.lower()):  # NFD sépare l'accent de sa lettre
        if c.isascii():
            nom += c if c.isalnum() else " "
    return "-".join(nom.split())
