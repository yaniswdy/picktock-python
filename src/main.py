import ctypes
import fltk
from fltk import *
from menu import afficher_page_pseudo, boucle_menu
from sauvegarde import profilplayer
from config import LARGEUR, HAUTEUR

if __name__ == "__main__":
    # Sous Windows, on demande un affichage au pixel près : avec un écran réglé à 125 %,
    # la fenêtre serait sinon agrandie et les mailles deviendraient floues.
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass  # Linux, macOS ou vieux Windows : rien à régler

    cree_fenetre(LARGEUR, HAUTEUR)

    # fltk ne permet ni de placer la fenêtre ni de la nommer : on passe par la fenêtre Tk
    # qu'il a créée. Placée en haut, elle ne passe pas sous la barre des tâches.
    fenetre = fltk.__canevas.root
    fenetre.title("PickTok")
    x = max(0, (fenetre.winfo_screenwidth() - LARGEUR) // 2)
    y = max(0, (fenetre.winfo_screenheight() - HAUTEUR) // 8)
    fenetre.geometry(f"+{x}+{y}")
    fltk.__canevas.canvas.focus_force()  # le joueur peut taper son pseudo sans cliquer d'abord

    pseudo = afficher_page_pseudo()
    message = profilplayer(pseudo)
    boucle_menu(pseudo, message)
