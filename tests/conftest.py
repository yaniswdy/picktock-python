"""Harnais commun : un faux écran fltk, sans fenêtre.

Les événements ont la forme des vrais, (type, objet), ce qui laisse type_ev, abscisse,
ordonnee et touche de fltk inchangés. Les textes du jeu sont des images : on les note en
espionnant les fonctions d'affichage, et les boutons sont repérés par leur libellé.
Les animations sont coupées (« un événement attend ») sauf avec la fixture « anime ».
"""
import inspect
import sys
from collections import deque
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.dont_write_bytecode = True  # aucun test n'écrit dans src/

FORMES = ("rectangle", "cercle", "ligne", "polygone", "arc", "ovale", "point", "fleche")
QUITTE = ("Quitte", None)  # croix de la fenêtre
SRC = Path(__file__).resolve().parent.parent / "src"
IMAGES = SRC / "images"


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
        self.textes, self.formes, self.images = [], [], []  # ce qui est à l'écran
        self.natifs = []                   # appels au texte() de fltk (police de secours)
        self.boutons = {}                  # {libellé: zone} des boutons dessinés
        self.journal = []                  # message de sauvegarde : texte, attente, efface
        self.vues = []                     # textes à l'écran à chaque attente d'événement
        self.evenements = deque()
        self.fermetures = 0
        # horloge simulée, avancée de « pas » secondes à chaque mise_a_jour
        self.instant, self.pas = 0.0, 0.01
        self.reflexion = 1.0               # temps que met le joueur à cliquer sur une page de règles
        self.a_chaque_image = None         # appelé à chaque mise_a_jour
        self.animation = []                # écrans vus pendant les animations

    @property
    def chaines(self):
        return [t for _, _, t, _ in self.textes]

    @property
    def noms(self):
        return [nom for _, _, nom, _ in self.images]

    @property
    def ev_queue(self):
        """La file de fltk. Un événement encore à calculer n'a pas eu lieu."""
        return [ev for ev in self.evenements if not callable(ev)]

    def etat(self):
        return self.images.copy(), self.textes.copy(), self.formes.copy()

    def noter(self, x, y, chaine, **options):
        chaine = str(chaine)
        if not chaine:
            return
        self.textes.append((x, y, chaine, options))
        if options.get("tag") == "message":
            self.journal.append(("texte", x, y, chaine, options, list(self.textes)))

    def texte(self, *a, **k):
        self.natifs.append(dict(self.signature_texte.bind(*a, **k).arguments))

    def image(self, x, y, fichier, largeur=None, hauteur=None, ancrage="center", tag="", angle=0):
        chemin = Path(fichier)
        assert chemin.parent == IMAGES and chemin.is_file(), f"image absente : {fichier}"
        assert ancrage == "nw"
        self.images.append((x, y, chemin.stem, tag))

    def efface_tout(self):
        self.textes.clear()
        self.formes.clear()
        self.images.clear()

    def efface(self, tag):
        self.textes = [e for e in self.textes if e[3].get("tag") != tag]
        self.images = [e for e in self.images if e[3] != tag]
        self.formes = [f for f in self.formes if dict(f[2]).get("tag") != tag]
        if tag == "message":
            self.journal.append(("efface", tag))

    def mise_a_jour(self):
        self.instant += self.pas
        assert self.instant < 1000, "attente sans fin"
        if any(e[3] == "animation" for e in self.images) or any(
                dict(f[2]).get("tag") == "animation" for f in self.formes):
            self.animation.append(self.etat())
        if self.a_chaque_image:
            self.a_chaque_image(self)

    def attend_ev(self):
        self.vues.append(self.chaines)
        assert self.evenements, f"le programme attend encore un événement : {self.chaines}"
        ev = self.evenements.popleft()
        return ev(self) if callable(ev) else ev

    def fermer(self):
        self.fermetures += 1


@pytest.fixture(scope="session", autouse=True)
def src_intact():
    """Aucun test n'écrit, ne crée ni ne supprime de fichier dans src/."""
    def releve():
        return {f: (f.stat().st_size, f.stat().st_mtime_ns) for f in SRC.rglob("*")
                if f.is_file() and "__pycache__" not in f.parts}

    avant = releve()
    yield
    apres = releve()
    assert apres == avant, sorted(str(f) for f in set(avant.items()) ^ set(apres.items()))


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
    import animation
    import fltk
    import utils
    game, menu = modules_ui
    e = Ecran(inspect.signature(fltk.texte))
    modules = (affichage, game, menu, utils, animation)

    def forme(nom):
        return lambda *a, **k: e.formes.append((nom, a, sorted(k.items())))

    def taille_texte(chaine, police="Helvetica", taille=24):
        return int(len(chaine) * abs(taille) * 0.55), int(abs(taille) * 1.3)

    def sortie(*a):
        raise Fin

    def remplacer(source, nom, doublure):
        original = getattr(source, nom)
        for module in modules:
            # seulement le nom importé : une fonction du jeu homonyme est laissée en place
            if getattr(module, nom, None) is original:
                monkeypatch.setattr(module, nom, doublure)
        monkeypatch.setattr(source, nom, doublure)

    doublures = {
        **{nom: forme(nom) for nom in FORMES},
        "image": e.image, "texte": e.texte, "taille_texte": taille_texte,
        "efface_tout": e.efface_tout, "efface": e.efface,
        "attend_ev": e.attend_ev, "ferme_fenetre": e.fermer,
        "attente": lambda d: None, "mise_a_jour": e.mise_a_jour,
    }
    for nom, doublure in doublures.items():
        remplacer(fltk, nom, doublure)

    # --- textes : notés au passage dans les fonctions d'affichage ---
    def espion(nom, noter):
        vrai, signature = getattr(affichage, nom), inspect.signature(getattr(affichage, nom))

        def appel(*a, **k):
            vrai(*a, **k)
            args = signature.bind(*a, **k)
            args.apply_defaults()
            noter(**args.arguments)

        remplacer(affichage, nom, appel)

    def noter_bouton(zone, libelle, principal):
        x1, y1, x2, y2 = zone
        e.boutons[libelle] = zone
        e.noter((x1 + x2) // 2, (y1 + y2) // 2, libelle)

    espion("bouton", noter_bouton)
    espion("ecrire", lambda x, y, chaine, taille, clair, ancrage, tag: e.noter(
        x, y, chaine, taille=taille, clair=clair, ancrage=ancrage, tag=tag))
    espion("etiquette", lambda x, y, texte_cousu, tag: e.noter(x, y, texte_cousu, tag=tag))
    espion("intertitre", lambda x, y, texte_brode: e.noter(x, y, texte_brode))
    espion("nouvelle_page", lambda titre: e.noter(550, 40, titre))

    # --- animations : coupées par défaut, horloge simulée ---
    e.vrais = {"evenement_en_attente": animation.evenement_en_attente, "attendre": game.attendre}
    monkeypatch.setattr(animation, "evenement_en_attente", lambda: True)
    monkeypatch.setattr(animation, "perf_counter", lambda: e.instant)

    def attendre_bouton(boutons, vrai=menu.attendre_bouton):
        choix = vrai(boutons)
        e.instant += e.reflexion
        return choix

    monkeypatch.setattr(menu, "attendre_bouton", attendre_bouton)
    monkeypatch.setattr(menu, "perf_counter", lambda: e.instant)
    monkeypatch.setattr(game, "attendre", lambda d: e.journal.append(("attente", d)))
    monkeypatch.setitem(fltk.__dict__, "__canevas", e)

    for module in (game, menu):
        monkeypatch.setattr(module, "exit", sortie, raising=False)
        monkeypatch.setattr(module, "chemin_sauvegarde",
                            lambda mode: tmp_path / f"sauvegarde_{mode}.json")
    monkeypatch.setattr(game, "mettre_a_jour_classement", lambda *a: "")
    monkeypatch.setattr(menu, "FICHIER_JOUEURS", tmp_path / "player.json")
    return e


@pytest.fixture
def anime(monkeypatch, ecran, modules_ui):
    """Les vraies animations et la vraie attente interruptible, au rythme de l'horloge simulée."""
    import animation
    monkeypatch.setattr(animation, "evenement_en_attente", ecran.vrais["evenement_en_attente"])
    monkeypatch.setattr(modules_ui[0], "attendre", ecran.vrais["attendre"])
    return ecran
