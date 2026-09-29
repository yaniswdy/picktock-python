import random
from collections import deque
from config import *



def grille_valide_sans_iles(cases_noires):
    """
    Cette fonction permet de vérifier si la répartition des cases noires sur la grille permet une jouabilité optimale.
    Si la grille contient une ou plusieurs îles de cases noires, la fonction retourne False.
    Si la grille est jouable, la fonction renvoie True.

    :param cases_noires: liste des cases noires
    :return: True si la liste de cases noires sur la grille est jouable, False sinon
    """
    # une case jouable pour démarrer
    start = None

    # Parcours uniquement la première ligne
    for x in range(COLONNES):
        if (0, x) not in cases_noires:
            start = (0, x)
            break

    # Si aucune case libre sur la première ligne, on retourne False
    if not start:
        return False


    # BFS
    file = deque([start])  #on utilise un deque pour optimiser le popleft et le append
    visite = {start} #on utilise un set pour optimiser loperation (ny, nx) not in visite (instantannee)
    while file:
        cy, cx = file.popleft()
        for ny, nx in voisins(cy, cx):
            if (ny, nx) not in cases_noires and (ny, nx) not in visite:
                visite.add((ny, nx))
                file.append((ny, nx))

    total_jouables = LIGNES * COLONNES - len(cases_noires)
    return len(visite) == total_jouables


def generer_cases_noires(nb):
    """
    Cette fonction prend en paramètre le nombre de cases noires souhaité.
    Elle créer des cases noires aléatoire tant que le nombre de cases noires dans l'ensemble "cases" est inférieur à celui demandé.
    Et si "grille_valide_sans_iles" retourne True alors :
        - la fonction "generer_cases_noires" retourne l'ensemble "cases" qu'on convertit en liste.
    Sinon, elle continue jusqu'à quand "grille_valide_sans_iles" retourne True pour sortir de la boucle "while True".
    """
    while True:
        cases = set()
        while len(cases) < nb:
            cases.add((random.randint(0, LIGNES-1),
                       random.randint(0, COLONNES-1)))
        if grille_valide_sans_iles(cases):
            return list(cases)

######FINI#############################
def generer_plateau(difficulte="moyen"):
    """
    Cette fonction permet de générer un plateau opérationnel, prêt à être joué,
    en fonction de la difficulté choisie.

    :param difficulte: facile / moyen / difficile ; fait varier le nombre de cases noires
                       et de couleurs de pions
    :return: plateau
    """


    if difficulte == "facile":
        NB_CASES_NOIRES = 20
        COULEURS_UTILISEES = COULEURS[:5]  # 5 couleurs

    elif difficulte == "moyen":
        NB_CASES_NOIRES = 23
        COULEURS_UTILISEES = COULEURS[:6]  # 6 couleurs (par défaut)

    else:  # difficile
        NB_CASES_NOIRES = 26
        COULEURS_UTILISEES = COULEURS[:7]  # 7 couleurs

    cases_noires = generer_cases_noires(NB_CASES_NOIRES)
    cases_jouables = LIGNES * COLONNES - len(cases_noires)
    pions = []
    nb_couleurs = len(COULEURS_UTILISEES)
    multiples = (cases_jouables // 3) // nb_couleurs

    for couleur in COULEURS_UTILISEES:
        pions.extend([couleur] * 3 * multiples)

    couleur_au_hasard = random.choice(COULEURS)
    while len(pions) < cases_jouables:
        pions.append(couleur_au_hasard)

    random.shuffle(pions)

    plateau = []
    index = 0
    for y in range(LIGNES):
        ligne = []
        for x in range(COLONNES):
            if (y, x) in cases_noires:
                ligne.append([1, None])
            else:
                couleur = pions[index]
                index += 1
                if y == 0:
                    ligne.append([2, couleur])
                else:
                    ligne.append([3, couleur])
        plateau.append(ligne)

    return plateau

#####FINI######################
def plateau_vide(plateau):
    """
    Cette fonction vérifie si toutes les cases du plateau ont été vidées.

    :param plateau: le plateau du jeu
    :return: True si le plateau est vide, False sinon
    """

    for ligne in plateau:
        for etat, couleur in ligne:
            if etat in (2, 3):
                return False
    return True


def voisins(l, c):
    """
    Cette fonction prend en paramètres l et c, qui représentent les coordonnées d'une case du plateau, et détermine ses voisins.
    "v" une liste vide qui contiendra les voisins de la case,
    On commence par le voisin de gauche puis par celui de droite,
    Et l'on termine par le voisin du haut puis par celui du bas.
    """
    v = []
    if l > 0: v.append((l-1, c))
    if l < LIGNES-1: v.append((l+1, c))
    if c > 0: v.append((l, c-1))
    if c < COLONNES-1: v.append((l, c+1))
    return v

#1 - case noir
#2 - pions jouable
#3 - pion retournee