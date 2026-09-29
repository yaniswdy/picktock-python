from config import *

def verifier_ratelier(ratelier):
    """
    Cette fonction permet de vérifier les triplets de couleurs présents dans le râtelier.
    Si un triplet est détecté, le râtelier est vidé de ce triplet et la fonction renvoie
    le nombre de points obtenus.

    :param ratelier: râtelier du jeu
    :return: le nombre de points obtenus grâce au râtelier
    """
    points = 0
    for couleur in set(ratelier):
        while ratelier.count(couleur) >= 3:
            indices = [i for i,c in enumerate(ratelier) if c == couleur]
            # Bonus 2 points si troisième pion est à la 5e place
            if indices[2] == 4:
                points += 2
            else:
                points += 1
            for _ in range(3):
                ratelier.remove(couleur)
    return points
