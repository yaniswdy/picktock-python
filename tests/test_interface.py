"""Difficulté, confirmation de départ, saisie du pseudo et écrans « Détricot »."""
import ast
import json
import random
from collections import deque
from pathlib import Path

import pytest

import config
import sauvegarde
from config import COLONNES, HAUTEUR, LARGEUR, LIGNES, OFFSETX, OFFSETY, TAILLE_CASE
from conftest import QUITTE, Fin, au, clic, frappe
from test_partie import (ABANDONNER, MODES, RETOUR, SAUVEGARDER, clic_case, jeu, jouer_menu,
                         plateau_en_cours)
from test_sauvegarde import CLES, donnees, sauver

SRC = Path(__file__).resolve().parent.parent / "src"
CONTINUER = clic("Continuer la partie")
CONFIRMATION = {"Quitter ?", "Les coups joués depuis la dernière", "sauvegarde seront perdus.",
                "Continuer la partie", "Quitter sans sauvegarder"}
AVERTISSEMENT = "Seule une triplette évite la défaite."


def normalise(chaines):
    """Tout le texte d'un écran sur une ligne, que les phrases soient coupées ou non."""
    return " ".join(" ".join(chaines).split())


# --- constantes --------------------------------------------------------------

def test_fenetre_tient_sur_un_petit_ecran():
    assert (config.LARGEUR, config.HAUTEUR, config.TAILLE_CASE) == (1100, 660, 60)
    assert (config.OFFSETX, config.OFFSETY) == (30, 30)
    assert (config.OFFSETX_RATELIER, config.OFFSETY_RATELIER) == (566, 112)
    assert set(config.TEINTES) == set(config.COULEURS)
    assert config.COULEURS == ["red", "blue", "green", "yellow", "orange", "grey", "purple"]


@pytest.mark.parametrize("x, y, case", [
    (OFFSETX, OFFSETY, (0, 0)), (OFFSETX + 479, OFFSETY + 599, (9, 7)),
    (OFFSETX - 1, OFFSETY - 1, (-1, -1)), (OFFSETX + 480, OFFSETY + 600, (10, 8))])
def test_clic_aux_bords_du_plateau(x, y, case):
    from utils import clic_to_case
    assert clic_to_case(au(x, y)) == case


# --- difficulté enregistrée --------------------------------------------------

@pytest.mark.parametrize("difficulte", ["facile", "moyen", "difficile", None])
def test_difficulte_enregistree_et_relue(tmp_path, difficulte):
    d = donnees()
    fichier = tmp_path / "s.json"
    sauvegarde.sauvegarder_partie(fichier, *(d[c] for c in CLES), difficulte)
    assert json.loads(fichier.read_text()) == {**d, "difficulte": difficulte}
    assert sauvegarde.charger_partie(fichier)[7] == difficulte


@pytest.mark.parametrize("valeur", ["expert", "Facile", "", 1, True, [], {}])
def test_difficulte_inconnue_ne_rend_pas_la_partie_invalide(tmp_path, valeur):
    fichier = tmp_path / "s.json"
    fichier.write_text(json.dumps({**donnees(), "difficulte": valeur}))
    avant = fichier.read_bytes()
    assert sauvegarde.charger_partie(fichier) == (*(donnees()[c] for c in CLES), None)
    assert fichier.read_bytes() == avant


@pytest.mark.parametrize("enregistree, attendue", [("moyen", "moyen"), ("expert", None),
                                                   ("absente", None)])
def test_recharger_puis_resauvegarder_conserve_la_difficulte(
        monkeypatch, modules_ui, ecran, tmp_path, enregistree, attendue):
    game, menu = modules_ui
    d = donnees()
    if enregistree != "absente":
        d["difficulte"] = enregistree
    fichier = tmp_path / "sauvegarde_solo.json"
    fichier.write_text(json.dumps(d))
    monkeypatch.setattr(menu, "afficher_page_sauvegardes", lambda: "solo")
    # vrai menu et vraie boucle_jeu : charger, sauvegarder, revenir, quitter
    ecran.evenements = deque([clic("Charger une partie"), SAUVEGARDER, RETOUR, QUITTE])
    with pytest.raises(Fin):
        menu.boucle_menu("Testeur")
    assert json.loads(fichier.read_text()) == {**d, "difficulte": attendue}


# --- en-tête de l'écran de jeu -----------------------------------------------

@pytest.mark.parametrize("mode, nom", [("solo", "Solo"), ("multi", "Multijoueur"),
                                       ("hard", "Hard Mode")])
@pytest.mark.parametrize("difficulte", ["facile", "moyen", "difficile", None])
def test_en_tete_mode_et_difficulte(ecran, mode, nom, difficulte):
    import affichage
    affichage.afficher_plateau(plateau_en_cours(), [], **MODES[mode], difficulte=difficulte)
    attendu = f"{nom}, {difficulte}" if difficulte else nom
    assert [t for t in ecran.chaines if t.split(",")[0] in NOMS.values()] == [attendu]
    assert ("À vous de jouer" in ecran.chaines) == (mode == "multi")


# --- confirmation avant de quitter -------------------------------------------

@pytest.fixture
def partie(jeu):
    """Partie solo ; renvoie (jouer, plateau, retours au menu)."""
    lancer, _, classement = jeu
    p, retours = plateau_en_cours(), []

    def jouer(*evenements, **options):
        lancer(p, evenements, callback_retour_menu=lambda: retours.append(1),
               pseudo="Testeur", **options)
        assert classement == [] or options, "partie abandonnée inscrite au classement"

    return jouer, p, retours


def confirmations(ecran):
    return sum("Quitter ?" in vue for vue in ecran.vues)


@pytest.mark.parametrize("mode", MODES)
def test_partie_non_modifiee_quittee_sans_question(partie, ecran, mode):
    jouer, p, retours = partie
    # clics sans effet (case noire, jeton non capturable) et râtelier rechargé : rien à perdre
    jouer(clic_case(5, 5), clic_case(1, 0), RETOUR, ratelier=["green"], **MODES[mode])
    assert confirmations(ecran) == 0 and retours == [1]


@pytest.mark.parametrize("mode", MODES)
def test_apres_capture_on_confirme_et_continuer_rend_la_partie(partie, ecran, mode):
    jouer, p, retours = partie
    ratelier = []

    def verifier_confirmation(e):
        assert CONFIRMATION <= set(e.chaines), e.chaines
        assert "Sauvegarder" not in e.chaines
        return clic_case(0, 1)  # le plateau est inactif derrière la confirmation

    def verifier_reprise(e):
        assert "Sauvegarder" in e.chaines and "Quitter ?" not in e.chaines
        assert p[0][0] == [0, None] and p[0][1] == [2, "red"] and ratelier == ["red"]
        return clic_case(0, 1)

    jouer(clic_case(0, 0), RETOUR, verifier_confirmation, CONTINUER, verifier_reprise,
          RETOUR, ABANDONNER, ratelier=ratelier, **MODES[mode])
    assert ratelier == ["red", "red"] and retours == [1]
    assert confirmations(ecran) >= 2


def test_apres_sauvegarde_reussie_plus_de_question(partie, ecran):
    jouer, _, retours = partie
    jouer(clic_case(0, 0), SAUVEGARDER, RETOUR)
    assert confirmations(ecran) == 0 and retours == [1]


def test_capture_apres_sauvegarde_redemande_confirmation(partie, ecran):
    jouer, _, retours = partie
    jouer(clic_case(0, 0), SAUVEGARDER, clic_case(0, 1), RETOUR, ABANDONNER)
    assert confirmations(ecran) == 1 and retours == [1]


def test_sauvegarde_echouee_ne_compte_pas(partie, ecran, tmp_path):
    jouer, _, retours = partie
    (tmp_path / "sauvegarde_solo.json").mkdir()
    jouer(clic_case(0, 0), SAUVEGARDER, RETOUR, ABANDONNER)
    assert confirmations(ecran) == 1 and retours == [1]


@pytest.mark.parametrize("sortie", [RETOUR, QUITTE], ids=["menu", "croix"])
def test_partie_finie_quittee_sans_question(partie, ecran, sortie):
    jouer, _, _ = partie
    scenario = (clic_case(0, 0), sortie)
    options = dict(ratelier=["blue", "green", "yellow", "orange"])  # la capture fait perdre
    if sortie is QUITTE:
        with pytest.raises(Fin):
            jouer(*scenario, **options)
    else:
        jouer(*scenario, **options)
    assert confirmations(ecran) == 0 and not ecran.evenements


def test_croix_sur_partie_non_modifiee_ferme_le_jeu(partie, ecran):
    jouer, _, _ = partie
    with pytest.raises(Fin):
        jouer(QUITTE)
    assert confirmations(ecran) == 0 and ecran.fermetures == 1


def test_croix_apres_capture_confirme_puis_seconde_croix_ferme(partie, ecran):
    jouer, _, retours = partie
    with pytest.raises(Fin):
        jouer(clic_case(0, 0), QUITTE, QUITTE)
    assert confirmations(ecran) == 1 and ecran.fermetures == 1 and retours == []


def test_croix_puis_continuer_reprend_la_partie(partie, ecran):
    jouer, p, retours = partie
    jouer(clic_case(0, 0), QUITTE, CONTINUER, clic_case(0, 1), RETOUR, ABANDONNER)
    assert p[0][1] == [0, None] and ecran.fermetures == 0 and retours == [1]


# --- dernière place et Hard Mode ---------------------------------------------

def jetons_sur_l_aiguille(ecran):
    return [nom for nom in ecran.noms if nom.startswith(("pendu_", "glisse_"))]


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("n, fini, attendu", [
    (3, False, False), (4, False, True), (5, True, False), (4, True, False)])
def test_avertissement_derniere_place(ecran, mode, n, fini, attendu):
    import affichage
    ratelier = ["blue", "blue", "green", "green", "grey"][:n]
    affichage.afficher_plateau(plateau_en_cours(), ratelier, game_over=fini, **MODES[mode])
    assert len(jetons_sur_l_aiguille(ecran)) == n
    assert (AVERTISSEMENT in ecran.chaines) == attendu
    assert ("Dernière place" in ecran.chaines) == attendu
    assert ("etiquette_derniere-place" in ecran.noms) == attendu
    # le 5e jeton glisse : c'est lui, et lui seul, qui montre la défaite
    assert [nom for nom in ecran.noms if nom.startswith("glisse_")] == (["glisse_grey"] if n == 5 else [])


def dessin(ecran, ratelier, **options):
    import affichage
    ecran.efface_tout()
    affichage.afficher_plateau(plateau_en_cours(), list(ratelier), **options)
    return ecran.etat()


@pytest.mark.parametrize("n", [2, 4, 5])
def test_hard_mode_ne_revele_que_le_nombre_et_le_dernier_jeton(ecran, n):
    """Deux râteliers ne différant que par les jetons cachés donnent le même dessin."""
    fini = dict(hard_mode=True, game_over=n == 5)
    caches_a, caches_b = ["blue", "green", "grey", "purple"], ["yellow", "orange", "red", "red"]
    a = [*caches_a[:n - 1], "blue"]
    b = [*caches_b[:n - 1], "blue"]
    assert dessin(ecran, a, **fini) == dessin(ecran, b, **fini)
    assert dessin(ecran, a, **fini) != dessin(ecran, [*a[:-1], "yellow"], **fini), "dernier jeton"
    # garde-fou du test : hors Hard Mode, ces râteliers se distinguent
    assert dessin(ecran, a) != dessin(ecran, b)


# --- classement --------------------------------------------------------------

def test_dix_premiers_et_egalites(modules_ui, ecran, tmp_path):
    points = [5, 9, 9, 1, 7, 9, 3, 0, 7, 2, 8, 4]
    profils = [{"pseudo": f"J{i:02}", "pts": p} for i, p in enumerate(points)]
    (tmp_path / "player.json").write_text(json.dumps(profils))
    ecran.evenements = deque([clic("Retour")])
    modules_ui[1].afficher_classement_solo()
    noms = {j["pseudo"] for j in profils}
    lignes = [t for _, _, t, _ in sorted(ecran.textes, key=lambda e: e[1]) if t in noms]
    # ordre du fichier à égalité ; J07 (0 point) et J03 (1 point) sont 12e et 11e
    assert lignes == ["J01", "J02", "J05", "J10", "J04", "J08", "J00", "J11", "J06", "J09"]
    assert "9 points" in ecran.chaines and "0 points" not in ecran.chaines
    assert "Classement" in ecran.chaines


def test_pseudo_trop_long_raccourci(modules_ui, ecran, tmp_path):
    long = "Zoé" + "m" * 200
    (tmp_path / "player.json").write_text(json.dumps([{"pseudo": long, "pts": 2}]))
    ecran.evenements = deque([clic("Retour")])
    modules_ui[1].afficher_classement_solo()
    courts = [t for t in ecran.chaines if t.startswith("Zoé")]
    assert len(courts) == 1 and courts[0].endswith("…") and len(courts[0]) < 80


# --- saisie du pseudo --------------------------------------------------------

def tape(texte):
    speciaux = {" ": "space", "é": "eacute", "ï": "idiaeresis", "ç": "ccedilla"}
    return [frappe(speciaux.get(c, c), c) for c in texte]


ENTREE = frappe("Return", "\r")
EFFACER = frappe("BackSpace", "\x08")


def saisir(modules_ui, ecran, *evenements):
    ecran.evenements = deque(evenements)
    pseudo = modules_ui[1].afficher_page_pseudo()
    assert not ecran.evenements, "pseudo accepté trop tôt"
    return pseudo


@pytest.mark.parametrize("valider", [ENTREE, clic("Jouer")], ids=["entree", "bouton"])
def test_saisie_accents_espaces_et_retour_arriere(modules_ui, ecran, valider):
    touches_muettes = [frappe("Shift_L"), frappe("Tab", "\t"), frappe("Escape", "\x1b"),
                       frappe("Delete", "\x7f"), frappe("Left"),
                       frappe("a", "\x01"), frappe("v", "\x16"), frappe("c", "\x03")]
    pseudo = saisir(modules_ui, ecran, EFFACER, *tape(" Zoé ïçx"), EFFACER, *touches_muettes,
                    *tape(" "), valider)
    assert pseudo == " Zoé ïç "


@pytest.mark.parametrize("vide", ["", "   "], ids=["vide", "espaces"])
def test_pseudo_vide_refuse_avec_un_message(modules_ui, ecran, vide):
    assert saisir(modules_ui, ecran, *tape(vide), ENTREE, clic("Jouer"), *tape("A"), ENTREE) \
        == vide + "A"
    avant, apres = ecran.vues[len(vide)], ecran.vues[len(vide) + 1]
    assert set(apres) - set(avant), "refus sans message"


def test_pseudo_long_entier_et_fin_visible(modules_ui, ecran):
    long = "a" * 300 + "FIN"
    assert saisir(modules_ui, ecran, *tape(long), ENTREE) == long
    champ = [t for t in ecran.vues[-1] if "FIN" in t]
    assert champ and all(len(t) < 100 for t in champ), ecran.vues[-1]


def test_croix_sur_la_page_pseudo(modules_ui, ecran):
    with pytest.raises(Fin):
        saisir(modules_ui, ecran, *tape("A"), QUITTE)
    assert ecran.fermetures == 1


# --- règles, menu, messages --------------------------------------------------

def test_trois_pages_de_regles(modules_ui, ecran):
    suivant, precedent = clic("Suivant", partiel=True), clic("Précédent", partiel=True)
    ecran.evenements = deque([suivant, suivant, precedent, precedent, clic("Retour")])
    modules_ui[1].afficher_page_regles()
    assert not ecran.evenements
    pages = [next((f"{n}" for n in (1, 2, 3) if f"Page {n} sur 3" in vue), None)
             for vue in ecran.vues]
    assert pages == ["1", "2", "3", "2", "1"]
    regles = normalise(t for vue in ecran.vues[:3] for t in vue)
    for notion in ("symbole", "triplette", "20 cases sans jeton", "26 cases sans jeton", "Sauvegarder"):
        assert notion in regles, notion
    assert not any("Suivant" in t for t in ecran.vues[2])
    assert not any("Précédent" in t for t in ecran.vues[0])


def test_double_clic_ne_saute_pas_de_page_de_regles(modules_ui, ecran):
    """Clics toutes les 0,25 s : le 1er après un changement de page est ignoré, sauf « Retour »."""
    ecran.reflexion = 0.25
    suivant, precedent = clic("Suivant"), clic("Précédent")
    ecran.evenements = deque(4*[suivant] + 4*[precedent] + [clic("Retour")])
    modules_ui[1].afficher_page_regles()
    assert not ecran.evenements
    pages = [n for vue in ecran.vues for n in (1, 2, 3) if f"Page {n} sur 3" in vue]
    assert pages == [1, 1, 2, 2, 3, 3, 2, 2, 1]


def test_menu_libelles_et_decor_sans_hasard_global(modules_ui, ecran):
    menu = modules_ui[1]
    random.seed(12)
    etat = random.getstate()
    menu.afficher_menu()
    premier = ecran.etat()
    assert {"Solo", "Multijoueur", "Hard Mode", "Charger une partie", "Règles du jeu",
            "Classement", "Quitter"} <= set(ecran.chaines)
    menu.afficher_menu()
    assert random.getstate() == etat
    assert ecran.etat() == premier, "décor différent d'un affichage à l'autre"
    assert all(0 <= x <= LARGEUR and 0 <= y <= HAUTEUR for x, y, _, _ in ecran.textes + ecran.images)


def test_message_de_profil_au_premier_menu_seulement(monkeypatch, modules_ui, ecran):
    menu = modules_ui[1]
    monkeypatch.setattr(menu, "afficher_page_regles", lambda: None)
    _, vues = jouer_menu(monkeypatch, modules_ui, ecran, [clic("Règles du jeu")],
                         message="Bienvenue Testeur !")
    assert "Bienvenue Testeur !" in vues[0] and "Bienvenue Testeur !" not in vues[-1]


@pytest.mark.parametrize("ratelier, fin", [
    (["blue", "green", "yellow", "orange"], "bande_defaite"), ([], "bande_victoire")])
def test_echec_du_classement_affiche_a_la_fin(monkeypatch, modules_ui, ecran, ratelier, fin):
    game = modules_ui[0]
    message = "Profils inaccessibles : votre score n'a pas pu être enregistré."
    monkeypatch.setattr(game, "mettre_a_jour_classement", lambda *a: message)
    p = [[[1, None] for _ in range(COLONNES)] for _ in range(LIGNES)]
    p[0][0] = [2, "red"]
    if fin == "bande_defaite":
        p[0][1] = [2, "red"]

    def verifier(e):
        assert fin in e.noms
        assert message in normalise(e.chaines)
        return RETOUR(e)

    ecran.evenements = deque([clic_case(0, 0), verifier])
    game.boucle_jeu(p, ratelier=ratelier, pseudo="Testeur")
    assert not ecran.evenements


def test_aucun_print_ni_input_dans_src():
    fautes = [f"{f.name}:{n.lineno} {n.func.id}" for f in SRC.glob("*.py") if f.name != "fltk.py"
              for n in ast.walk(ast.parse(f.read_text(encoding="utf-8")))
              if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
              and n.func.id in ("print", "input")]
    assert not fautes, fautes


def test_mettre_de_cote_renvoie_le_nom_de_la_copie(tmp_path, capsys):
    fichier = tmp_path / "s.json"
    for attendu in ("s.json.bak", "s.json.bak2"):
        fichier.write_bytes(b"corrompu")
        assert sauvegarde.mettre_de_cote(fichier) == attendu
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("char, ajoute", [("é", "é"), ("", "")], ids=["avec_char", "sans_char"])
def test_touche_que_tk_ne_sait_pas_nommer(modules_ui, ecran, char, ajoute):
    """Tk donne « ?? » comme nom : le vrai fltk.touche (non remplacé ici) échoue dessus."""
    import fltk
    with pytest.raises(AssertionError):
        fltk.touche(frappe("??", char))
    assert saisir(modules_ui, ecran, *tape("a"), frappe("??", char), ENTREE) == "a" + ajoute


# --- zones cliquables --------------------------------------------------------

@pytest.fixture
def zones(monkeypatch, modules_ui):
    """{libellé: zone} des boutons dessinés par game et menu."""
    notees = {}
    for module in modules_ui:
        def noter(zone, libelle, principal=False, vrai=module.bouton):
            notees[libelle] = zone
            vrai(zone, libelle, principal)
        monkeypatch.setattr(module, "bouton", noter)
    return notees


def coins(zone):
    x1, y1, x2, y2 = zone
    return [(x1, y1), (x2, y1), (x1, y2), (x2, y2)]


def recouvre(a, b):
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def autour(zone):
    """Un pixel dehors, sur chacun des quatre côtés."""
    x1, y1, x2, y2 = zone
    x, y = (x1 + x2) // 2, (y1 + y2) // 2
    return [(x1 - 1, y), (x2 + 1, y), (x, y1 - 1), (x, y2 + 1)]


def test_continuer_hors_du_plateau_un_double_clic_ne_capture_rien(partie, ecran, zones):
    from utils import clic_to_case
    jouer, p, retours = partie
    jouer(clic_case(0, 0), RETOUR, CONTINUER, RETOUR, ABANDONNER)
    zone = zones["Continuer la partie"]
    centre = au((zone[0] + zone[2]) // 2, (zone[1] + zone[3]) // 2)
    for x, y in coins(zone):
        ligne, colonne = clic_to_case(au(x, y))
        assert not (0 <= ligne < LIGNES and 0 <= colonne < COLONNES), (x, y)
    # tout le plateau capturable : un second clic au même endroit ne doit rien prendre
    p[:] = [[[2, "red"] for _ in range(COLONNES)] for _ in range(LIGNES)]
    avant, ratelier = [[case[:] for case in rang] for rang in p], []
    p[0][0] = [2, "blue"]
    avant[0][0] = [0, None]
    jouer(clic_case(0, 0), RETOUR, centre, centre, RETOUR, ABANDONNER, ratelier=ratelier)
    assert p == avant and ratelier == ["blue"]


def test_boutons_de_difficulte_hors_du_menu_et_du_plateau(modules_ui, ecran, zones):
    """Un double-clic ne doit ni choisir une difficulté depuis le menu, ni capturer un jeton."""
    menu = modules_ui[1]
    ecran.evenements = deque([clic("Retour")])
    menu.afficher_page_difficulte()
    plateau = (OFFSETX, OFFSETY, OFFSETX + COLONNES * TAILLE_CASE, OFFSETY + LIGNES * TAILLE_CASE)
    for libelle in ("Facile", "Moyen", "Difficile"):
        for origine in ("Solo", "Multijoueur", "Hard Mode"):
            assert not recouvre(zones[libelle], menu.BOUTONS_MENU[origine]), (libelle, origine)
        assert not recouvre(zones[libelle], plateau), libelle


PAGES = {
    "difficulte": ("afficher_page_difficulte",
                   {"Facile": "facile", "Moyen": "moyen", "Difficile": "difficile",
                    "Retour": None}),
    "chargement": ("afficher_page_sauvegardes",
                   {"Solo": "solo", "Multijoueur": "multi", "Hard Mode": "hard",
                    "Retour": "retour"}),
}


@pytest.mark.parametrize("page", PAGES)
def test_chaque_bouton_renvoie_sa_valeur_bornes_comprises(modules_ui, ecran, zones, page):
    nom, valeurs = PAGES[page]
    afficher = getattr(modules_ui[1], nom)
    ecran.evenements = deque([clic("Retour")])
    afficher()
    assert set(zones) == set(valeurs)
    for libelle, attendue in valeurs.items():
        for x, y in coins(zones[libelle]):
            ecran.evenements = deque([au(x, y)])
            assert afficher() == attendue, (libelle, x, y)
        # juste dehors : sans effet, seul le clic suivant compte
        dehors = [au(x, y) for x, y in autour(zones[libelle])]
        ecran.evenements = deque([*dehors, clic("Retour")])
        assert afficher() == valeurs["Retour"] and not ecran.evenements, libelle


@pytest.mark.parametrize("mode", MODES)
def test_clic_droit_et_touches_sans_effet_en_jeu(partie, ecran, mode):
    jouer, p, retours = partie
    droit = ("ClicDroit", clic_case(0, 0)[1])
    ratelier = []
    jouer(droit, frappe("Return", "\r"), frappe("Escape", "\x1b"), frappe("??"), RETOUR,
          ratelier=ratelier, **MODES[mode])
    assert p == plateau_en_cours() and ratelier == [] and retours == [1]


# --- rechargement et anciens fichiers ----------------------------------------

NOMS = {"solo": "Solo", "multi": "Multijoueur", "hard": "Hard Mode"}


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("difficulte", ["facile", "moyen", "difficile"])
def test_nouvelle_partie_sauvegardee_puis_rechargee(modules_ui, ecran, tmp_path, mode, difficulte):
    """Vraies pages du menu, vrai plateau, vraie boucle_jeu."""
    random.seed(7)
    nom, en_tete = NOMS[mode], f"{NOMS[mode]}, {difficulte}"
    fichier = tmp_path / f"sauvegarde_{mode}.json"
    ecrits = []

    def noter_puis(etiquette):
        def action(e):
            assert en_tete in e.chaines, e.chaines
            ecrits.append(json.loads(fichier.read_text()))
            return clic(etiquette)(e)
        return action

    ecran.evenements = deque([
        clic(nom), clic(difficulte.capitalize()), SAUVEGARDER, noter_puis("Menu"),
        clic("Charger une partie"), clic(nom), SAUVEGARDER, noter_puis("Menu"), QUITTE])
    with pytest.raises(Fin):
        modules_ui[1].boucle_menu("Testeur")
    assert not ecran.evenements
    assert ecrits[0]["difficulte"] == difficulte and ecrits[1] == ecrits[0]


@pytest.mark.parametrize("mode", MODES)
def test_sauvegarde_du_depot_rechargee_par_le_menu(modules_ui, ecran, tmp_path, mode):
    fichier = tmp_path / f"sauvegarde_{mode}.json"
    fichier.write_text(json.dumps(donnees(mode)))
    ecran.evenements = deque([clic("Charger une partie"), clic(NOMS[mode]), SAUVEGARDER,
                              RETOUR, QUITTE])
    with pytest.raises(Fin):
        modules_ui[1].boucle_menu("Testeur")
    assert NOMS[mode] in ecran.vues[2] and not any(t.startswith(NOMS[mode] + ",") for t in ecran.vues[2])
    assert json.loads(fichier.read_text()) == {**donnees(mode), "difficulte": None}


def test_ancien_profil_au_pseudo_tres_long(modules_ui, ecran, tmp_path):
    long = "Zoé" + "m" * 500
    fichier = tmp_path / "player.json"
    fichier.write_text(json.dumps([{"pseudo": long, "pts": 4}]))
    avant = fichier.read_bytes()
    message = sauvegarde.profilplayer(long, fichier)
    assert message == f"Bon retour parmi nous {long} !" and fichier.read_bytes() == avant
    modules_ui[1].afficher_menu(message)
    affiches = [t for x, y, t, _ in ecran.textes if x == 60 and y >= 584]
    assert affiches[0].startswith("Bon retour") and len(affiches) <= 3
    assert any(t.endswith("…") for t in affiches) and len(" ".join(affiches)) < 130


def test_score_signale_si_le_profil_a_disparu(tmp_path):
    from sauvegarde import mettre_a_jour_classement
    fichier = tmp_path / "player.json"
    assert "enregistré" in mettre_a_jour_classement("Ana", 5, fichier)
    fichier.write_text('[{"pseudo": "Bob", "pts": 1}]')
    assert "enregistré" in mettre_a_jour_classement("Ana", 5, fichier)
    assert fichier.read_text() == '[{"pseudo": "Bob", "pts": 1}]'
    assert mettre_a_jour_classement("Bob", 0, fichier) == ""


def test_boutons_de_chargement_hors_du_plateau(modules_ui, ecran):
    """Un double-clic ne doit pas capturer un jeton de la partie qui vient d'être chargée."""
    ecran.evenements = deque([clic("Retour")])
    modules_ui[1].afficher_page_sauvegardes()
    for mode in ("Solo", "Multijoueur", "Hard Mode"):
        assert ecran.boutons[mode][0] > OFFSETX + COLONNES * TAILLE_CASE
