"""Harnais commun : un faux écran fltk, sans fenêtre.

Les événements ont la forme des vrais, (type, objet), ce qui laisse type_ev, abscisse,
ordonnee et touche de fltk inchangés. Les boutons sont repérés par leur libellé dessiné.
"""
import inspect
import sys
from collections import deque
from types import SimpleNamespace

import pytest

sys.dont_write_bytecode = True  # aucun test n'écrit dans src/

FORMES = ("rectangle", "cercle", "ligne", "polygone", "arc", "ovale", "point", "fleche", "image")
QUITTE = ("Quitte", None)  # croix de la fenêtre


class Fin(Exception):
    """Remplace exit()."""


def au(x, y):
    return ("ClicGauche", SimpleNamespace(x=int(x), y=int(y)))


def frappe(keysym, char=""):
    return ("Touche", SimpleNamespace(keysym=keysym, char=char))


def clic(etiquette, partiel=False):
    """Clic sur le libellé, cherché à l'écran au moment où le programme attend l'événement."""
    def viser(ecran):
        trouves = [(x, y) for x, y, t, _ in ecran.textes
                   if t == etiquette or (partiel and etiquette in t)]
        assert trouves, f"bouton « {etiquette} » absent ; à l'écran : {ecran.chaines}"
        return au(*trouves[-1])
    return viser


class Ecran:
    def __init__(self, signature_texte):
        self.signature_texte = signature_texte
        self.textes, self.formes = [], []  # ce qui est à l'écran
        self.journal = []                  # textes temporaires : texte avec tag, attente, efface
        self.vues = []                     # textes à l'écran à chaque attente d'événement
        self.evenements = deque()
        self.fermetures = 0

    @property
    def chaines(self):
        return [t for _, _, t, _ in self.textes]

    def texte(self, *a, **k):
        args = self.signature_texte.bind(*a, **k).arguments
        x, y, t = args.pop("x"), args.pop("y"), str(args.pop("chaine"))
        self.textes.append((x, y, t, args))
        if args.get("tag"):
            self.journal.append(("texte", x, y, t, args, list(self.textes)))

    def efface_tout(self):
        self.textes.clear()
        self.formes.clear()

    def efface(self, tag):
        self.textes = [e for e in self.textes if e[3].get("tag") != tag]
        self.journal.append(("efface", tag))

    def attend_ev(self):
        self.vues.append(self.chaines)
        assert self.evenements, f"le programme attend encore un événement : {self.chaines}"
        ev = self.evenements.popleft()
        return ev(self) if callable(ev) else ev

    def fermer(self):
        self.fermetures += 1


@pytest.fixture
def modules_ui(monkeypatch):
    """game et menu, importés sans saisie ni écriture (l'import sans saisie est testé à part)."""
    import sauvegarde
    with monkeypatch.context() as m:
        m.setattr(sauvegarde, "profilplayer", lambda *a, **k: "pseudo_import")
        import game
        import menu
    return game, menu


@pytest.fixture
def ecran(monkeypatch, modules_ui, tmp_path):
    """Neutralise les primitives fltk et détourne les fichiers du jeu vers tmp_path."""
    import affichage
    import fltk
    import utils
    game, menu = modules_ui
    e = Ecran(inspect.signature(fltk.texte))

    def forme(nom):
        return lambda *a, **k: e.formes.append((nom, a, sorted(k.items())))

    def taille_texte(chaine, police="Helvetica", taille=24):
        return int(len(chaine) * abs(taille) * 0.55), int(abs(taille) * 1.3)

    def sortie(*a):
        raise Fin

    doublures = {
        **{nom: forme(nom) for nom in FORMES},
        "texte": e.texte, "taille_texte": taille_texte,
        "efface_tout": e.efface_tout, "efface": e.efface,
        "attend_ev": e.attend_ev, "ferme_fenetre": e.fermer,
        "attente": lambda d: e.journal.append(("attente", d)),
        "mise_a_jour": lambda: None,
    }
    for nom, doublure in doublures.items():
        original = getattr(fltk, nom)
        for module in (affichage, game, menu, utils):
            # seulement le nom importé de fltk : une fonction du jeu homonyme est laissée en place
            if getattr(module, nom, None) is original:
                monkeypatch.setattr(module, nom, doublure)
        monkeypatch.setattr(fltk, nom, doublure)
    for module in (game, menu):
        monkeypatch.setattr(module, "exit", sortie, raising=False)
        monkeypatch.setattr(module, "chemin_sauvegarde",
                            lambda mode: tmp_path / f"sauvegarde_{mode}.json")
    monkeypatch.setattr(game, "mettre_a_jour_classement", lambda *a: "")
    monkeypatch.setattr(menu, "FICHIER_JOUEURS", tmp_path / "player.json")
    return e
