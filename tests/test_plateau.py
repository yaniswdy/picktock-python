import random
from collections import Counter
from copy import deepcopy

import pytest

import plateau
from config import COLONNES, COULEURS, LIGNES

# difficulté : (cases noires, nombre de couleurs)
DIFFICULTES = {"facile": (20, 5), "moyen": (23, 6), "difficile": (26, 7)}


def mini_plateau(*rangees):
    """Plateau 10x8 entièrement noir, sauf les couleurs données rangée par rangée."""
    p = [[[1, None] for _ in range(COLONNES)] for _ in range(LIGNES)]
    for l, rangee in enumerate(rangees):
        for c, couleur in enumerate(rangee):
            p[l][c] = [2 if l == 0 else 3, couleur]
    return p


def est_connexe(p):
    libres = {(l, c) for l in range(LIGNES) for c in range(COLONNES) if p[l][c][0] != 1}
    pile = [min(libres)]
    vues = set(pile)
    while pile:
        for v in plateau.voisins(*pile.pop()):
            if v in libres and v not in vues:
                vues.add(v)
                pile.append(v)
    return vues == libres


@pytest.mark.parametrize("difficulte", DIFFICULTES)
def test_plateau_genere_respecte_les_regles(difficulte):
    noires, nb_couleurs = DIFFICULTES[difficulte]
    fautes = []
    for graine in range(100):
        random.seed(graine)
        p = plateau.generer_plateau(difficulte)
        assert len(p) == LIGNES and all(len(r) == COLONNES for r in p)
        assert sum(case == [1, None] for r in p for case in r) == noires
        assert all(case[0] == 2 for case in p[0] if case[0] != 1)
        assert all(case[0] == 3 for r in p[1:] for case in r if case[0] != 1)
        assert est_connexe(p), graine
        couleurs = Counter(c for r in p for etat, c in r if etat != 1)
        assert all(n % 3 == 0 for n in couleurs.values()), (graine, couleurs)
        if not set(couleurs) <= set(COULEURS[:nb_couleurs]):
            fautes.append(graine)
    assert not fautes, f"couleur hors catalogue : {len(fautes)} plateaux sur 100"


def test_constantes_du_contrat():
    assert (plateau.SOLUBLE, plateau.INSOLUBLE, plateau.INDETERMINE) == (
        "soluble", "insoluble", "indetermine")
    assert plateau.ETAPES_MAX == 5000
    assert plateau.TENTATIVES_MAX == 100


def test_solution_triviale_et_plateau_non_modifie():
    p = mini_plateau(["red"] * 3)
    avant = deepcopy(p)
    statut, captures = plateau.chercher_solution(p)
    assert statut == plateau.SOLUBLE
    assert sorted(captures) == [(0, 0), (0, 1), (0, 2)]
    assert p == avant


def test_aucune_triplette_possible_est_insoluble():
    # deux jetons de chaque couleur : le râtelier atteint forcément 5
    p = mini_plateau(COULEURS[:5], COULEURS[:5])
    avant = deepcopy(p)
    assert plateau.chercher_solution(p) == (plateau.INSOLUBLE, None)
    assert p == avant


def test_limite_trop_basse_est_indeterminee():
    p = mini_plateau(["red"] * 3)
    avant = deepcopy(p)
    assert plateau.chercher_solution(p, limite=1) == (plateau.INDETERMINE, None)
    assert p == avant


def test_graine_44_difficile_est_prouvee_insoluble():
    random.seed(44)
    p = plateau.tirer_plateau("difficile")
    avant = deepcopy(p)
    assert plateau.chercher_solution(p) == (plateau.INSOLUBLE, None)
    assert p == avant


def test_frontiere_exacte_de_la_limite():
    # aucun jeton capturable : une seule étape suffit à vider la pile, donc c'est une preuve
    bloque = mini_plateau([], ["red"])
    assert plateau.chercher_solution(bloque, limite=1) == (plateau.INSOLUBLE, None)
    assert plateau.chercher_solution(bloque, limite=0) == (plateau.INDETERMINE, None)
    # trois captures : la quatrième étape constate la victoire
    triplette = mini_plateau(["red"] * 3)
    assert plateau.chercher_solution(triplette, limite=4)[0] == plateau.SOLUBLE
    assert plateau.chercher_solution(triplette, limite=3) == (plateau.INDETERMINE, None)


@pytest.mark.parametrize("statut", ["insoluble", "indetermine"])
def test_generation_abandonne_apres_tentatives_max(monkeypatch, statut):
    appels = []

    def jamais(p, *a, **k):
        appels.append(p)
        return statut, None

    monkeypatch.setattr(plateau, "chercher_solution", jamais, raising=False)
    random.seed(1)
    with pytest.raises(RuntimeError) as erreur:
        plateau.generer_plateau("moyen")
    assert len(appels) == plateau.TENTATIVES_MAX == 100
    assert str(erreur.value).strip()


@pytest.mark.parametrize("statut", ["insoluble", "indetermine"])
def test_generation_retire_tant_que_non_soluble(monkeypatch, statut):
    tirages = iter(["premier", "second"])
    monkeypatch.setattr(plateau, "tirer_plateau", lambda d: next(tirages), raising=False)
    monkeypatch.setattr(
        plateau, "chercher_solution",
        lambda p, *a, **k: (statut, None) if p == "premier" else ("soluble", []),
        raising=False)
    assert plateau.generer_plateau("moyen") == "second"


def test_cases_noires_boucle_bornee(monkeypatch):
    appels = []

    def toujours_refuse(cases):
        appels.append(1)
        # garde-fou : sans borne dans le code, le test échoue au lieu de tourner sans fin
        assert len(appels) <= 100_000, "generer_cases_noires n'est pas bornée"
        return False

    monkeypatch.setattr(plateau, "grille_valide_sans_iles", toujours_refuse)
    random.seed(0)
    with pytest.raises(RuntimeError):
        plateau.generer_cases_noires(26)
