"""Parties jouées dans la vraie boucle_jeu et le vrai menu, avec des doublures fltk sans fenêtre."""
import inspect
import random
import runpy
import subprocess
import sys
from copy import deepcopy
from functools import lru_cache
from pathlib import Path

import pytest

import plateau
from config import (COLONNES, LARGEUR, LIGNES, OFFSETX, OFFSETY, TAILLE_CASE)

SRC = Path(__file__).resolve().parent.parent / "src"
MODES = {"solo": {}, "multi": {"multijoueur": True}, "hard": {"hard_mode": True}}
RETOUR = ("ClicGauche", LARGEUR - 130, 45)
SAUVEGARDER = ("ClicGauche", LARGEUR - 130, 115)


class Fin(Exception):
    """Remplace exit()."""


def clic_case(l, c):
    return ("ClicGauche",
            OFFSETX + c * TAILLE_CASE + TAILLE_CASE // 2,
            OFFSETY + l * TAILLE_CASE + TAILLE_CASE // 2)


def doubler_fltk(monkeypatch, *modules):
    """Événements = tuples (type, x, y) ; tout le dessin est neutralisé."""
    import utils
    doublures = {
        "type_ev": lambda ev: ev[0],
        "abscisse": lambda ev: ev[1],
        "ordonnee": lambda ev: ev[2],
        **{nom: lambda *a, **k: None for nom in
           ("mise_a_jour", "bouton_relief", "attente", "ferme_fenetre",
            "efface_tout", "efface", "texte")},
    }

    def sortie(*a):
        raise Fin

    for module in (*modules, utils):
        for nom, doublure in doublures.items():
            monkeypatch.setattr(module, nom, doublure, raising=False)
        monkeypatch.setattr(module, "exit", sortie, raising=False)


@pytest.fixture
def jeu(monkeypatch, modules_ui, tmp_path):
    """Lance la vraie boucle_jeu ; renvoie (lancer, affichages, classement)."""
    game, _ = modules_ui
    doubler_fltk(monkeypatch, game)
    signature = inspect.signature(__import__("affichage").afficher_plateau)
    affichages, classement = [], []

    def afficher(*a, **k):
        args = signature.bind(*a, **k)
        args.apply_defaults()
        affichages.append(dict(args.arguments))

    monkeypatch.setattr(game, "afficher_plateau", afficher)
    monkeypatch.setattr(game, "mettre_a_jour_classement",
                        lambda pseudo, score, *a: classement.append((pseudo, score)))
    monkeypatch.setattr(game, "chemin_sauvegarde",
                        lambda mode: tmp_path / f"sauvegarde_{mode}.json")

    def lancer(p, evenements, **options):
        source = iter(evenements)
        monkeypatch.setattr(game, "attend_ev", lambda: next(source))
        game.boucle_jeu(p, **options)

    return lancer, affichages, classement


@lru_cache(maxsize=None)
def plateaux_resolus(difficulte):
    resultats = []
    for graine in range(50):
        random.seed(graine)
        p = plateau.generer_plateau(difficulte)
        statut, captures = plateau.chercher_solution(p)
        assert statut == plateau.SOLUBLE, (difficulte, graine, statut)
        resultats.append((graine, p, captures))
    return resultats


def rejouer(p, captures):
    """Chaque clic doit viser une case capturable et la vider."""
    for l, c in captures:
        assert p[l][c][0] == 2, f"case {(l, c)} non capturable : {p[l][c]}"
        yield clic_case(l, c)
        assert p[l][c] == [0, None], f"case {(l, c)} non capturée"
    yield RETOUR


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("difficulte", ["facile", "moyen", "difficile"])
def test_solutions_rejouees_avec_les_vraies_regles(jeu, difficulte, mode):
    lancer, affichages, classement = jeu
    for graine, original, captures in plateaux_resolus(difficulte):
        affichages.clear()
        classement.clear()
        p = deepcopy(original)
        ratelier = []
        lancer(p, rejouer(p, captures), ratelier=ratelier, pseudo="Testeur", **MODES[mode])

        fin = affichages[-1]
        assert plateau.plateau_vide(p) and fin["victoire"], graine
        assert not any(a["game_over"] for a in affichages), graine
        assert ratelier == [], graine
        score = fin["score_j1"] + fin["score_j2"]
        assert score >= len(captures) // 3
        attendu = [] if mode == "multi" else [("Testeur", score)]
        assert classement == attendu, graine


def plateau_en_cours():
    p = [[[1, None] for _ in range(COLONNES)] for _ in range(LIGNES)]
    p[0][0], p[0][1], p[1][0] = [2, "red"], [2, "red"], [3, "blue"]
    return p


@pytest.mark.parametrize("mode", MODES)
def test_partie_perdue_rechargee_est_figee(jeu, mode):
    lancer, affichages, classement = jeu
    p = plateau_en_cours()
    ratelier = ["red", "blue", "green", "yellow", "orange"]
    lancer(p, [clic_case(0, 0), clic_case(0, 1), RETOUR],
           ratelier=ratelier, score_j1=4, pseudo="Testeur", **MODES[mode])
    assert p == plateau_en_cours()
    assert ratelier == ["red", "blue", "green", "yellow", "orange"]
    assert classement == []
    assert affichages and all(a["game_over"] and not a["victoire"] for a in affichages)


@pytest.mark.parametrize("mode", MODES)
def test_partie_gagnee_rechargee_est_figee(jeu, mode):
    lancer, affichages, classement = jeu
    p = [[[0, None] for _ in range(COLONNES)] for _ in range(LIGNES)]
    lancer(p, [clic_case(0, 0), RETOUR], ratelier=[], score_j1=18,
           pseudo="Testeur", **MODES[mode])
    assert classement == []
    assert affichages and all(a["victoire"] and not a["game_over"] for a in affichages)


@pytest.mark.parametrize("mode", MODES)
def test_partie_en_cours_rechargee_reprend(jeu, mode):
    lancer, affichages, classement = jeu
    p = plateau_en_cours()
    ratelier = ["green", "yellow"]
    lancer(p, [clic_case(0, 0), RETOUR], ratelier=ratelier, pseudo="Testeur", **MODES[mode])
    assert p[0][0] == [0, None] and p[1][0] == [2, "blue"]
    assert ratelier == ["green", "yellow", "red"]
    assert not affichages[0]["game_over"] and not affichages[0]["victoire"]
    assert classement == []


def test_defaite_sauvegardee_puis_rechargee_classement_une_seule_fois(jeu, tmp_path):
    from sauvegarde import charger_partie
    lancer, affichages, classement = jeu
    p = plateau_en_cours()
    lancer(p, [clic_case(0, 0), SAUVEGARDER, RETOUR],
           ratelier=["blue", "green", "yellow", "orange"], score_j1=3, pseudo="Testeur")
    assert classement == [("Testeur", 3)]

    p2, ratelier, hard, multi, actif, s1, s2 = charger_partie(tmp_path / "sauvegarde_solo.json")
    affichages.clear()
    lancer(p2, [clic_case(0, 1), RETOUR], ratelier=ratelier, hard_mode=hard,
           multijoueur=multi, joueur_actif=actif, score_j1=s1, score_j2=s2, pseudo="Testeur")
    assert classement == [("Testeur", 3)]
    assert p2[0][1] == [2, "red"]
    assert affichages[-1]["game_over"]


@pytest.mark.parametrize("mode", MODES)
def test_sauvegardes_en_cours_de_partie_ne_changent_rien(jeu, tmp_path, mode):
    """Sauvegarder, quitter et recharger deux fois donne la même fin qu'une partie d'une traite."""
    from sauvegarde import charger_partie
    lancer, affichages, classement = jeu
    for graine, original, captures in plateaux_resolus("difficile")[:10]:
        affichages.clear()
        classement.clear()
        d_une_traite = deepcopy(original)
        lancer(d_une_traite, [*(clic_case(*c) for c in captures), RETOUR],
               pseudo="Testeur", **MODES[mode])
        attendu = (affichages[-1]["score_j1"], affichages[-1]["score_j2"], list(classement))

        classement.clear()
        etat = dict(p=deepcopy(original), options=dict(MODES[mode]))
        tiers = len(captures) // 3
        for morceau in (captures[:tiers], captures[tiers:2 * tiers], captures[2 * tiers:]):
            affichages.clear()
            lancer(etat["p"], [*(clic_case(*c) for c in morceau), SAUVEGARDER, RETOUR],
                   pseudo="Testeur", **etat["options"])
            p, ratelier, hard, multi, actif, s1, s2 = charger_partie(
                tmp_path / f"sauvegarde_{mode}.json")
            etat = dict(p=p, options=dict(ratelier=ratelier, hard_mode=hard, multijoueur=multi,
                                          joueur_actif=actif, score_j1=s1, score_j2=s2))
        assert plateau.plateau_vide(etat["p"]), graine
        fin = affichages[-1]
        assert (fin["score_j1"], fin["score_j2"], classement) == attendu, graine


# --- menu et démarrage -------------------------------------------------------

def y_menu(y):
    return ("ClicGauche", LARGEUR // 2, y)


def jouer_menu(monkeypatch, modules_ui, tmp_path, evenements, sauvegarde_reelle=False, charge=None):
    """Déroule boucle_menu ; renvoie (appels à boucle_jeu, écrans vus à chaque attente)."""
    game, menu = modules_ui
    import affichage
    doubler_fltk(monkeypatch, menu, affichage)
    signature = inspect.signature(game.boucle_jeu)
    appels, ecrans, ecran = [], [], []
    for module in (menu, affichage):
        monkeypatch.setattr(module, "efface_tout", lambda: ecran.clear())
        monkeypatch.setattr(module, "texte", lambda x, y, t, **k: ecran.append(str(t)))
    source = iter([*evenements, ("Quitte", 0, 0)])

    def attendre():
        ecrans.append(list(ecran))
        return next(source)

    monkeypatch.setattr(menu, "attend_ev", attendre)
    monkeypatch.setattr(menu, "boucle_jeu",
                        lambda *a, **k: appels.append(signature.bind(*a, **k).arguments))
    monkeypatch.setattr(menu, "afficher_page_difficulte", lambda: "facile")
    monkeypatch.setattr(menu, "generer_plateau", lambda d: plateau_en_cours())
    monkeypatch.setattr(menu, "chemin_sauvegarde",
                        lambda mode: tmp_path / f"sauvegarde_{mode}.json")
    if not sauvegarde_reelle:
        monkeypatch.setattr(menu, "afficher_page_sauvegardes", lambda: "solo")
        monkeypatch.setattr(menu, "charger_partie", lambda f: charge)
    with pytest.raises(Fin):
        menu.boucle_menu("Testeur")
    return appels, ecrans


@pytest.mark.parametrize("y, options", [(240, {}), (310, {"multijoueur": True}),
                                        (380, {"hard_mode": True})])
def test_menu_transmet_le_pseudo(monkeypatch, modules_ui, tmp_path, y, options):
    appels, _ = jouer_menu(monkeypatch, modules_ui, tmp_path, [y_menu(y)])
    assert len(appels) == 1
    assert appels[0]["pseudo"] == "Testeur"
    assert {k: v for k, v in appels[0].items() if k in options} == options


def test_menu_transmet_le_pseudo_au_chargement(monkeypatch, modules_ui, tmp_path):
    charge = (plateau_en_cours(), ["red"], False, True, 2, 1, 3)
    appels, _ = jouer_menu(monkeypatch, modules_ui, tmp_path, [y_menu(450)], charge=charge)
    assert len(appels) == 1
    assert appels[0]["pseudo"] == "Testeur"
    assert appels[0]["joueur_actif"] == 2 and appels[0]["ratelier"] == ["red"]


def test_message_different_sauvegarde_absente_ou_illisible(monkeypatch, modules_ui, tmp_path):
    def ecran_apres_chargement():
        with monkeypatch.context() as m:
            m.setattr(modules_ui[1], "afficher_page_sauvegardes", lambda: "solo")
            appels, ecrans = jouer_menu(m, modules_ui, tmp_path, [y_menu(450)],
                                        sauvegarde_reelle=True)
        assert appels == []
        return ecrans[0], ecrans[-1]

    menu_initial, absente = ecran_apres_chargement()
    fichier = tmp_path / "sauvegarde_solo.json"
    fichier.write_bytes(b'{"plateau": [')
    _, illisible = ecran_apres_chargement()

    assert absente != menu_initial, "aucun message pour une sauvegarde absente"
    assert illisible != menu_initial and illisible != absente
    assert "conservé" in " ".join(illisible)
    assert "conservé" not in " ".join(absente)
    assert fichier.read_bytes() == b'{"plateau": ['


def test_import_game_et_menu_sans_saisie():
    code = f"import sys; sys.path.insert(0, {str(SRC)!r}); import game, menu"
    r = subprocess.run([sys.executable, "-B", "-c", code], stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr[-600:]
    assert r.stdout == ""


def test_main_demande_le_pseudo_puis_fenetre_puis_menu(monkeypatch, modules_ui):
    import fltk
    import sauvegarde
    ordre = []
    monkeypatch.setattr(sauvegarde, "profilplayer",
                        lambda *a: ordre.append("pseudo") or "Testeur")
    monkeypatch.setattr(fltk, "cree_fenetre", lambda *a, **k: ordre.append("fenetre"))
    monkeypatch.setattr(fltk, "attend_fermeture", lambda: ordre.append("attend_fermeture"))
    monkeypatch.setattr(modules_ui[1], "boucle_menu", lambda *a: ordre.append(("menu", *a)))
    runpy.run_path(str(SRC / "main.py"), run_name="__main__")
    assert ordre == ["pseudo", "fenetre", ("menu", "Testeur")]
