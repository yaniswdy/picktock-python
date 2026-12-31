"""Parties jouées dans la vraie boucle_jeu et le vrai menu, avec des doublures fltk sans fenêtre."""
import inspect
import random
import runpy
import subprocess
import sys
from collections import deque
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from unittest.mock import MagicMock

import pytest

import plateau
from conftest import QUITTE, Fin, au, clic
from config import COLONNES, LIGNES, OFFSETX, OFFSETY, TAILLE_CASE

SRC = Path(__file__).resolve().parent.parent / "src"
MODES = {"solo": {}, "multi": {"multijoueur": True}, "hard": {"hard_mode": True}}
RETOUR = clic("Menu")
SAUVEGARDER = clic("Sauvegarder")
ABANDONNER = clic("Quitter sans sauvegarder")  # confirmation : coups non sauvegardés


def clic_case(l, c):
    return au(OFFSETX + c * TAILLE_CASE + TAILLE_CASE // 2,
              OFFSETY + l * TAILLE_CASE + TAILLE_CASE // 2)


def preparer_jeu(monkeypatch, game, ecran, vrai):
    """Vraie boucle_jeu, dessin confié à « vrai » ; renvoie (lancer, affichages, classement)."""
    import affichage
    signature = inspect.signature(affichage.dessine_partie)  # les paramètres d'afficher_plateau
    affichages, classement = [], []

    def afficher(*a, **k):
        args = signature.bind(*a, **k)
        args.apply_defaults()
        affichages.append(dict(args.arguments))
        vrai(**args.arguments)

    monkeypatch.setattr(game, "afficher_plateau", afficher)
    monkeypatch.setattr(game, "mettre_a_jour_classement",
                        lambda pseudo, score, *a: classement.append((pseudo, score)) or "")

    def lancer(p, evenements, **options):
        ecran.evenements = deque(evenements)
        game.boucle_jeu(p, **options)
        assert not ecran.evenements, "boucle_jeu est revenue avant la fin du scénario"

    return lancer, affichages, classement


@pytest.fixture
def jeu(monkeypatch, modules_ui, ecran):
    game = modules_ui[0]
    return preparer_jeu(monkeypatch, game, ecran, game.afficher_plateau)


@pytest.fixture
def jeu_sans_dessin(monkeypatch, modules_ui, ecran):
    """
    Pour les tests de règles sur des centaines de parties : redessiner le plateau à chaque coup
    prend l'essentiel du temps. Seuls les libellés des deux boutons sont posés, au centre des
    zones que boucle_jeu teste. Le vrai dessin est couvert par les autres tests.
    """
    game = modules_ui[0]

    def boutons_seuls(**arguments):
        ecran.efface_tout()
        for libelle, (x1, y1, x2, y2) in (("Sauvegarder", game.BOUTON_SAUVEGARDER),
                                          ("Menu", game.BOUTON_MENU)):
            ecran.noter((x1 + x2) // 2, (y1 + y2) // 2, libelle)

    return preparer_jeu(monkeypatch, game, ecran, boutons_seuls)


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
    """Chaque clic doit viser une case capturable et la vider, puis retour au menu."""
    def action(precedente, case):
        def jouer_coup(ecran):
            if precedente:
                l, c = precedente
                assert p[l][c] == [0, None], f"case {precedente} non capturée"
            if case is None:
                return RETOUR(ecran)
            l, c = case
            assert p[l][c][0] == 2, f"case {case} non capturable : {p[l][c]}"
            return clic_case(l, c)
        return jouer_coup

    return [action(*paire) for paire in zip([None, *captures], [*captures, None])]


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("difficulte", ["facile", "moyen", "difficile"])
def test_solutions_rejouees_avec_les_vraies_regles(jeu_sans_dessin, difficulte, mode):
    lancer, affichages, classement = jeu_sans_dessin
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
    lancer(p, [clic_case(0, 0), RETOUR, ABANDONNER], ratelier=ratelier, pseudo="Testeur", **MODES[mode])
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

    p2, ratelier, hard, multi, actif, s1, s2, difficulte = charger_partie(
        tmp_path / "sauvegarde_solo.json")
    assert difficulte is None
    affichages.clear()
    lancer(p2, [clic_case(0, 1), RETOUR], ratelier=ratelier, hard_mode=hard,
           multijoueur=multi, joueur_actif=actif, score_j1=s1, score_j2=s2, pseudo="Testeur")
    assert classement == [("Testeur", 3)]
    assert p2[0][1] == [2, "red"]
    assert affichages[-1]["game_over"]


@pytest.mark.parametrize("mode", MODES)
def test_sauvegardes_en_cours_de_partie_ne_changent_rien(jeu_sans_dessin, tmp_path, mode):
    """Sauvegarder, quitter et recharger deux fois donne la même fin qu'une partie d'une traite."""
    from sauvegarde import charger_partie
    lancer, affichages, classement = jeu_sans_dessin
    for graine, original, captures in plateaux_resolus("difficile")[:10]:
        affichages.clear()
        classement.clear()
        d_une_traite = deepcopy(original)
        lancer(d_une_traite, [*(clic_case(*c) for c in captures), RETOUR],
               pseudo="Testeur", **MODES[mode])
        attendu = (affichages[-1]["score_j1"], affichages[-1]["score_j2"], list(classement))

        classement.clear()
        etat = dict(p=deepcopy(original), options=dict(MODES[mode], difficulte="difficile"))
        tiers = len(captures) // 3
        for morceau in (captures[:tiers], captures[tiers:2 * tiers], captures[2 * tiers:]):
            affichages.clear()
            lancer(etat["p"], [*(clic_case(*c) for c in morceau), SAUVEGARDER, RETOUR],
                   pseudo="Testeur", **etat["options"])
            p, ratelier, hard, multi, actif, s1, s2, difficulte = charger_partie(
                tmp_path / f"sauvegarde_{mode}.json")
            assert difficulte == "difficile", graine
            etat = dict(p=p, options=dict(ratelier=ratelier, hard_mode=hard, multijoueur=multi,
                                          joueur_actif=actif, score_j1=s1, score_j2=s2,
                                          difficulte=difficulte))
        assert plateau.plateau_vide(etat["p"]), graine
        fin = affichages[-1]
        assert (fin["score_j1"], fin["score_j2"], classement) == attendu, graine


# --- menu et démarrage -------------------------------------------------------

def jouer_menu(monkeypatch, modules_ui, ecran, evenements, sauvegarde_reelle=False, charge=None,
               message=None):
    """Déroule boucle_menu ; renvoie (appels à boucle_jeu, écrans vus à chaque attente)."""
    game, menu = modules_ui
    signature = inspect.signature(game.boucle_jeu)
    appels = []
    ecran.evenements = deque([*evenements, QUITTE])
    ecran.vues.clear()
    monkeypatch.setattr(menu, "boucle_jeu",
                        lambda *a, **k: appels.append(signature.bind(*a, **k).arguments))
    monkeypatch.setattr(menu, "afficher_page_difficulte", lambda: "facile")
    monkeypatch.setattr(menu, "generer_plateau", lambda d: plateau_en_cours())
    if not sauvegarde_reelle:
        monkeypatch.setattr(menu, "afficher_page_sauvegardes", lambda: "solo")
        monkeypatch.setattr(menu, "charger_partie", lambda f: charge)
    with pytest.raises(Fin):
        menu.boucle_menu(*("Testeur",) if message is None else ("Testeur", message))
    return appels, list(ecran.vues)


@pytest.mark.parametrize("bouton, options", [
    ("Solo", {}), ("Multijoueur", {"multijoueur": True}), ("Hard Mode", {"hard_mode": True})])
def test_menu_transmet_le_pseudo(monkeypatch, modules_ui, ecran, bouton, options):
    appels, _ = jouer_menu(monkeypatch, modules_ui, ecran, [clic(bouton)])
    assert len(appels) == 1
    assert appels[0]["pseudo"] == "Testeur"
    assert {k: v for k, v in appels[0].items() if k in options} == options


def test_menu_transmet_le_pseudo_au_chargement(monkeypatch, modules_ui, ecran):
    charge = (plateau_en_cours(), ["red"], False, True, 2, 1, 3, "moyen")
    appels, _ = jouer_menu(monkeypatch, modules_ui, ecran, [clic("Charger une partie")],
                           charge=charge)
    assert len(appels) == 1
    assert appels[0]["pseudo"] == "Testeur"
    assert appels[0]["joueur_actif"] == 2 and appels[0]["ratelier"] == ["red"]
    assert appels[0]["difficulte"] == "moyen"


def test_message_different_sauvegarde_absente_ou_illisible(monkeypatch, modules_ui, ecran, tmp_path):
    def ecran_apres_chargement():
        with monkeypatch.context() as m:
            m.setattr(modules_ui[1], "afficher_page_sauvegardes", lambda: "solo")
            appels, ecrans = jouer_menu(m, modules_ui, ecran, [clic("Charger une partie")],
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


def test_main_fenetre_placee_puis_pseudo_profil_et_menu(monkeypatch, modules_ui):
    import ctypes
    import fltk
    import sauvegarde
    menu = modules_ui[1]
    ordre = []
    windll = MagicMock()  # ne pas changer le réglage d'affichage du processus de test
    windll.shcore.SetProcessDpiAwareness.side_effect = lambda n: ordre.append(("dpi", n))
    monkeypatch.setattr(ctypes, "windll", windll, raising=False)
    canevas = MagicMock()  # main.py place la fenêtre par les objets Tk internes de fltk
    for objet in (canevas.root, canevas.canvas):
        objet.winfo_screenwidth.return_value = 1366
        objet.winfo_screenheight.return_value = 768
    canevas.canvas.winfo_toplevel.return_value = canevas.root
    monkeypatch.setitem(fltk.__dict__, "__canevas", canevas)
    monkeypatch.setattr(fltk, "cree_fenetre", lambda *a, **k: ordre.append(("fenetre", *a)))
    monkeypatch.setattr(fltk, "attend_fermeture", lambda: None)
    monkeypatch.setattr(menu, "afficher_page_pseudo",
                        lambda: ordre.append("saisie") or "Testeur", raising=False)
    monkeypatch.setattr(sauvegarde, "profilplayer",
                        lambda pseudo, *a: ordre.append(("profil", pseudo)) or "Bienvenue Testeur !")
    monkeypatch.setattr(menu, "boucle_menu", lambda *a: ordre.append(("menu", *a)))
    runpy.run_path(str(SRC / "main.py"), run_name="__main__")
    assert ordre == [("dpi", 1), ("fenetre", 1100, 660), "saisie", ("profil", "Testeur"),
                     ("menu", "Testeur", "Bienvenue Testeur !")]
    # 1366 x 768 : centrée en largeur, (768 - 660) // 8 = 13 en hauteur
    positions = [a[0] for a, _ in canevas.root.geometry.call_args_list if a]
    assert positions and positions[-1].endswith("+133+13"), positions
    canevas.root.title.assert_called_with("PickTok")


def test_les_joueurs_alternent(jeu):
    lancer, affichages, _ = jeu
    lancer(plateau_en_cours(), [clic_case(0, 0), RETOUR, ABANDONNER], multijoueur=True)
    assert [a["joueur_actif"] for a in affichages] == [1, 2]
