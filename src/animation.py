from math import pi, sin
from time import perf_counter
import fltk
from fltk import *
from affichage import (afficher_image, dessine_jetons_pendus, dessine_partie, dessine_scores,
                       mesurer_echarpe, place_ratelier)
from config import *

# Durées en secondes
DUREE_CAPTURE = 0.20
DUREE_TRIPLETTE = 0.30


def evenement_en_attente():
    """
    Renvoie True si un clic gauche ou la fermeture de la fenêtre attend d'être traité.
    L'événement reste dans la file de fltk : c'est la boucle du jeu qui le lira.
    """
    return any(type_ev(ev) in ("ClicGauche", "Quitte") for ev in fltk.__canevas.ev_queue)


def attendre(duree):
    """
    Attend quelques secondes ; un clic ou la fermeture de la fenêtre interrompt l'attente.
    """
    debut = perf_counter()
    while perf_counter() - debut < duree and not evenement_en_attente():
        mise_a_jour()


def adoucir(t):
    """
    Transforme un avancement régulier (de 0 à 1) en mouvement qui démarre et s'arrête doucement.
    Un avancement hors de ces bornes y est ramené.
    """
    t = min(1, max(0, t))
    return t * t * (3 - 2*t)


def dessine_brin(depart, arrivee, debut, fin, laine, phase):
    """
    Dessine un brin de laine qui ondule entre deux points.

    :param depart, arrivee: points (x, y)
    :param debut, fin: partie visible du trajet, entre 0 (départ) et 1 (arrivée)
    :param laine: couleur du brin
    :param phase: décalage de l'ondulation, qui change à chaque image
    """
    trajet = []
    for i in range(25):
        t = debut + (fin - debut) * i / 24
        x = depart[0] + (arrivee[0] - depart[0]) * t
        y = depart[1] + (arrivee[1] - depart[1]) * t
        trajet.append((x, y + (9*sin(13*t + phase) - 46) * sin(pi*t)))
    for couleur_trait, epaisseur in ((PRUNE, 6), (laine, 4)):
        for (ax, ay), (bx, by) in zip(trajet, trajet[1:]):
            ligne(ax, ay, bx, by, couleur_trait, epaisseur, tag="animation")


def etape(nom, numero):
    """
    Renvoie le nom de l'image d'un jeton plus ou moins défait, de 0 (entier) à 3 (presque fini).
    """
    return f"{nom}_{numero}" if numero else nom


def animer_capture(lig, col, couleur, place):
    """
    Le jeton capturé se défait, son brin rejoint l'aiguille et s'y retricote.

    :param lig, col: case du jeton
    :param place: numéro de la place du jeton dans le râtelier
    """
    x, y = OFFSETX + col*TAILLE_CASE, OFFSETY + lig*TAILLE_CASE
    px, py = place_ratelier(place)
    debut = perf_counter()
    t = 0
    while t < 1 and not evenement_en_attente():
        efface("animation")
        if t < 0.72:
            defait = 0 if t < 0.1 else min(3, 1 + int((t - 0.1) / 0.2))
            afficher_image(x - 12, y - 12, etape(f"libre_{couleur}", defait), "animation")
        if t > 0.35:
            defait = 0 if t > 0.9 else 3 - min(2, int((t - 0.35) / 0.19))
            afficher_image(px, py, etape(f"pendu_{couleur}", defait), "animation")
        dessine_brin((x + 30, y + 4 + 44*min(1, t/0.72)), (px + 48, py + 30),
                     adoucir((t - 0.6) / 0.4), adoucir(t / 0.45), TEINTES[couleur], 14*t)
        mise_a_jour()
        t = (perf_counter() - debut) / DUREE_CAPTURE
    efface("animation")


def animer_triplette(jetons, places, couleur, gain, multijoueur, joueur, score_j1, score_j2):
    """
    Les trois jetons de la triplette se défont, leur laine tricote les raies de l'écharpe.

    :param jetons: jetons à dessiner sur l'aiguille (couleurs, ou "envers" en Hard Mode)
    :param places: numéros des trois places de la triplette
    :param couleur: couleur de la triplette
    :param gain: points rapportés
    :param joueur: joueur qui a formé la triplette
    :param score_j1, score_j2: scores avant la triplette
    """
    efface("ratelier")
    efface("avertissement")
    dessine_jetons_pendus([None if i in places else jeton for i, jeton in enumerate(jetons)])
    ajoutes = 0  # points déjà ajoutés à l'écran
    debut = perf_counter()
    t = 0
    while t < 1 and not evenement_en_attente():
        efface("animation")
        # Les points arrivent un par un quand la laine atteint l'écharpe
        if ajoutes < min(gain, int(gain * max(0, t - 0.45) / 0.5 + 0.35)):
            ajoutes += 1
            if joueur == 2:
                score_j2 += 1
            else:
                score_j1 += 1
            efface("score")
            dessine_scores(multijoueur, joueur, score_j1, score_j2, False)

        # Le brin vise l'endroit de l'écharpe où se tricote la prochaine raie
        raies, _, largeur_raie = mesurer_echarpe(score_j2 if joueur == 2 else score_j1, multijoueur)
        if multijoueur:
            but = (576 + raies*largeur_raie, 500 + (joueur - 1)*108)
        else:
            but = (566 + raies*largeur_raie, 566)
        for i in places:
            px, py = place_ratelier(i)
            if t < 0.7:
                defait = 0 if t < 0.08 else min(3, 1 + int((t - 0.08) / 0.21))
                afficher_image(px, py, etape(f"pendu_{jetons[i]}", defait), "animation")
            dessine_brin((px + 48, py + 126 - 90*min(1, t/0.7)), but,
                         adoucir((t - 0.55) / 0.45), adoucir(t / 0.5), TEINTES[couleur], 14*t + i)
        mise_a_jour()
        t = (perf_counter() - debut) / DUREE_TRIPLETTE
    efface("animation")


def animer_coup(plateau, lig, col, couleur, gain, ratelier, joueur_actif, score_j1, score_j2,
                hard_mode, multijoueur, difficulte):
    """
    Anime un coup déjà joué, sans rien modifier de la partie. L'appelant affiche ensuite
    la situation finale. Un clic en attente interrompt l'animation.

    :param plateau: plateau après le coup
    :param lig, col: case du jeton capturé
    :param couleur: couleur du jeton capturé
    :param gain: points rapportés par la triplette, 0 s'il n'y en a pas
    :param ratelier: râtelier avant le coup, comme les paramètres suivants
    """
    if evenement_en_attente():
        return

    # Sans mise_a_jour() ici, sinon le jeton cliqué disparaîtrait pendant une image
    dessine_partie(plateau, ratelier, False, False, hard_mode, multijoueur,
                   joueur_actif, score_j1, score_j2, "", difficulte)
    efface("derniere_place")
    jetons = ratelier[:]
    if hard_mode:  # le jeton capturé devient le seul visible
        jetons = ["envers"] * len(ratelier)
        efface("ratelier")
        dessine_jetons_pendus(jetons)
    animer_capture(lig, col, couleur, len(ratelier))

    if gain:
        places = [i for i, c in enumerate(ratelier + [couleur]) if c == couleur]
        if hard_mode:
            # Montrer les vraies places aiderait la mémoire : on défait toujours les trois dernières
            places = list(range(len(ratelier) - 2, len(ratelier) + 1))
        animer_triplette(jetons + [couleur], places, couleur, gain,
                         multijoueur, joueur_actif, score_j1, score_j2)
