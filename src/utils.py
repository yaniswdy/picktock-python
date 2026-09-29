from config import *
from fltk import *

def clic_to_case(ev):
    """
        Sert a convertir les coordonnées du clic de la sourie en case de la grille
        Avec le parametre ev ( evenement souris ) qui contient les coordonnées du clic du pixels
        retour ( ligne , colonne ) , tuple qui correspond a une case cliquée
        """
    return (
        (ordonnee(ev) - OFFSETY) // TAILLE_CASE,
        (abscisse(ev) - OFFSETX) // TAILLE_CASE
    )
