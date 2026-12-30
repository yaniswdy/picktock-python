from fltk import *
from menu import boucle_menu
from sauvegarde import profilplayer
from config import LARGEUR, HAUTEUR

if __name__ == "__main__":
    pseudo = profilplayer()
    cree_fenetre(LARGEUR, HAUTEUR)
    boucle_menu(pseudo)
    attend_fermeture()
