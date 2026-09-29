from fltk import *
from menu import boucle_menu
from config import LARGEUR, HAUTEUR

if __name__ == "__main__":
    cree_fenetre(LARGEUR, HAUTEUR)
    boucle_menu()
    attend_fermeture()
