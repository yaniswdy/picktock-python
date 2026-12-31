"""Le contrat « Détricot » : images, textes en lettres, écharpe, animations."""
import ast
import ctypes
import json
import runpy
import struct
from collections import deque
from copy import deepcopy
from functools import lru_cache
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

import sauvegarde
from config import COULEURS, HAUTEUR, LARGEUR, LIGNES, COLONNES, OFFSETX, OFFSETY, TAILLE_CASE
from conftest import IMAGES, QUITTE, SRC, Fin, au, clic, frappe
from test_partie import (ABANDONNER, MODES, RETOUR, SAUVEGARDER, clic_case, jeu, plateau_en_cours,
                         plateaux_resolus)

VIDE = [[[0, None] for _ in range(COLONNES)] for _ in range(LIGNES)]


@lru_cache(maxsize=None)
def taille_png(nom):
    """(largeur, hauteur) lues dans l'en-tête du PNG."""
    with open(IMAGES / f"{nom}.png", "rb") as f:
        return struct.unpack(">II", f.read(24)[16:24])


def boite(image):
    x, y, nom, _ = image
    largeur, hauteur = taille_png(nom)
    return x, y, x + largeur, y + hauteur


def se_croisent(a, b):
    """Deux rectangles (x1, y1, x2, y2) ont des pixels communs."""
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def dans_la_fenetre(ecran):
    import affichage
    for image in ecran.images:
        x1, y1, x2, y2 = boite(image)
        assert x1 >= 0 and y1 >= 0 and x2 <= LARGEUR and y2 <= HAUTEUR, (image, boite(image))
    for x, _, texte, options in ecran.textes:
        if "taille" in options:  # écrit par ecrire : x dépend de l'ancrage
            large = affichage.mesurer(texte, options["taille"])
            x -= {"nw": 0, "n": large // 2, "ne": large}[options["ancrage"]]
            assert 0 <= x and x + large <= LARGEUR, texte


def poser(*cases):
    """Plateau vide, sauf les cases données : (ligne, colonne, couleur), toutes capturables."""
    p = deepcopy(VIDE)
    for l, c, couleur in cases:
        p[l][c] = [2, couleur]
    return p


# --- animations --------------------------------------------------------------

def triplette(jeu, anime, evenements=(), **options):
    """Partie dont le premier clic forme une triplette ; renvoie (plateau, râtelier)."""
    lancer, _, _ = jeu
    p = poser((0, 0, "red"), (0, 1, "blue"), (0, 2, "green"))
    ratelier = ["red", "red"]
    lancer(p, [clic_case(0, 0), *evenements], ratelier=ratelier, pseudo="Testeur", **options)
    return p, ratelier


def test_coup_entierement_joue_avant_la_premiere_image(jeu, anime):
    lancer, _, classement = jeu
    p, ratelier, vu = poser((0, 0, "red")), ["red", "red"], []

    def noter(e):
        vu.append((deepcopy(p), ratelier[:], classement[:]))

    def cliquer(e):
        e.a_chaque_image = noter
        return clic_case(0, 0)

    lancer(p, [cliquer, RETOUR], ratelier=ratelier, pseudo="Testeur")
    assert anime.animation, "aucune animation"
    assert vu[0] == (VIDE, [], [("Testeur", 1)])


@pytest.mark.parametrize("mode", MODES)
def test_le_jeton_clique_reste_visible_au_premier_rafraichissement(jeu, anime, mode):
    """Pas d'image intermédiaire où le jeton a disparu avant de commencer à se défaire."""
    lancer = jeu[0]
    premier = []

    def cliquer(e):
        e.a_chaque_image = lambda e: premier or premier.append(e.images.copy())
        return clic_case(2, 3)

    lancer(poser((2, 3, "red"), (0, 0, "blue")), [cliquer, RETOUR, ABANDONNER], **MODES[mode])
    place = OFFSETX + 3 * TAILLE_CASE - 12, OFFSETY + 2 * TAILLE_CASE - 12
    assert [n for x, y, n, _ in premier[0] if (x, y) == place] == ["libre_red"]


@pytest.mark.parametrize("image", [3, 25], ids=["pendant_la_capture", "pendant_la_triplette"])
def test_un_clic_arrete_l_animation_et_n_est_traite_qu_une_fois(jeu, anime, image):
    arret = []

    def cliquer_pendant(e):
        if len(e.animation) == image and not arret:
            arret.append(e.instant)
            e.evenements.appendleft(clic_case(0, 1))

    anime.a_chaque_image = cliquer_pendant
    p, ratelier = triplette(jeu, anime, [RETOUR, ABANDONNER])
    assert arret and len(anime.animation) >= image
    # plus aucune image de la première animation : la suivante est celle du clic (bleu)
    suite = anime.animation[image:]
    assert not any("libre_red" in n for etat in suite for _, _, n, _ in etat[0])
    assert p[0][1] == [0, None] and ratelier == ["blue"]


def test_la_croix_arrete_l_animation_et_demande_confirmation_une_fois(jeu, anime):
    def fermer(e):
        if len(e.animation) == 3 and QUITTE not in e.evenements:
            e.evenements.appendleft(QUITTE)

    anime.a_chaque_image = fermer
    with pytest.raises(Fin):
        triplette(jeu, anime, [ABANDONNER])
    assert len(anime.animation) == 3
    assert sum("Quitter ?" in vue for vue in anime.vues) == 1
    assert anime.fermetures == 1, "la fenêtre se ferme une seule fois, après la confirmation"


def test_un_autre_evenement_n_arrete_pas_l_animation(jeu, anime):
    triplette(jeu, anime, [RETOUR, ABANDONNER])
    reference = len(anime.animation)
    anime.animation.clear()
    triplette(jeu, anime, [frappe("a", "a"), ("ClicDroit", au(5, 5)[1]), RETOUR, ABANDONNER])
    assert len(anime.animation) == reference > 20


@pytest.mark.parametrize("pas", [0.01, 0.09], ids=["100_images_par_s", "machine_lente"])
@pytest.mark.parametrize("gain, attendue", [(0, 0.20), (1, 0.50), (2, 0.50)])
def test_duree_en_temps_reel(anime, pas, gain, attendue):
    import animation
    anime.pas = pas
    animation.animer_coup(VIDE, 0, 0, "red", gain, ["red", "red"], 1, 0, 0, False, False, None)
    # au plus une image de retard par animation
    assert attendue <= anime.instant <= attendue + 2 * pas + 1e-9
    assert not [i for i in anime.images if i[3] == "animation"]


def test_clic_deja_en_attente_aucune_animation(anime):
    import animation
    anime.evenements = deque([au(0, 0)])
    animation.animer_coup(VIDE, 0, 0, "red", 1, ["red", "red"], 1, 0, 0, False, False, None)
    assert anime.instant == 0 and not anime.images and len(anime.evenements) == 1


@pytest.mark.parametrize("evenement, attendu", [
    (au(1, 1), True), (QUITTE, True), (frappe("a", "a"), False),
    (("ClicDroit", au(1, 1)[1]), False), (("Deplacement", au(1, 1)[1]), False)])
def test_evenement_en_attente_lit_sans_retirer(anime, evenement, attendu):
    import animation
    anime.evenements = deque([evenement])
    assert animation.evenement_en_attente() == attendu
    assert list(anime.evenements) == [evenement]


@pytest.mark.parametrize("mode", MODES)
def test_ecran_final_identique_avec_sans_ou_apres_interruption(jeu, anime, monkeypatch, mode):
    import affichage
    import animation
    _, affichages, _ = jeu
    finals = []

    def relever(e):
        finals.append(e.etat())
        return RETOUR(e)

    def interrompre(e):  # clic sans effet (case noire du plateau)
        if len(e.animation) == 25 and len(e.evenements) == 2:
            e.evenements.appendleft(clic_case(9, 7))

    for variante in ("sans", "avec", "interrompue"):
        with monkeypatch.context() as m:
            if variante == "sans":
                m.setattr(animation, "evenement_en_attente", lambda: True)
            anime.a_chaque_image = interrompre if variante == "interrompue" else None
            anime.animation.clear()
            triplette(jeu, anime, [relever, ABANDONNER], **MODES[mode])
            assert (len(anime.animation) > 0) == (variante != "sans")
    anime.efface_tout()
    affichage.afficher_plateau(**affichages[-1])
    assert finals == [anime.etat()] * 3


@pytest.mark.parametrize("mode", MODES)
def test_meme_partie_avec_et_sans_animation(jeu, anime, monkeypatch, mode):
    """Une partie difficile entière : les sept couleurs passent par les deux animations."""
    import animation
    lancer, affichages, classement = jeu
    _, original, captures = plateaux_resolus("difficile")[0]
    anime.pas = 0.04
    resultats = []
    for anime_t_on in (True, False):
        with monkeypatch.context() as m:
            if not anime_t_on:
                m.setattr(animation, "evenement_en_attente", lambda: True)
            classement.clear()
            p, ratelier = deepcopy(original), []
            # entre deux coups, le programme attend : le clic suivant n'est pas encore là
            coups = [lambda e, c=c: clic_case(*c) for c in captures]
            lancer(p, [*coups, RETOUR], ratelier=ratelier, pseudo="Testeur", **MODES[mode])
            fin = affichages[-1]
            resultats.append((p, ratelier, fin["score_j1"], fin["score_j2"], fin["joueur_actif"],
                              fin["victoire"], classement[:]))
    assert anime.animation and resultats[0] == resultats[1]
    assert resultats[0][5]


def test_une_panne_de_dessin_pendant_l_animation_ne_change_aucune_donnee(jeu, anime):
    lancer, _, classement = jeu

    def panne(e):
        if len(e.animation) == 3:
            raise RuntimeError("panne de dessin")

    anime.a_chaque_image = panne
    p, ratelier = poser((0, 0, "red")), ["red", "red"]
    with pytest.raises(RuntimeError, match="panne"):
        lancer(p, [clic_case(0, 0)], ratelier=ratelier, pseudo="Testeur")
    assert p == VIDE and ratelier == [] and classement == [("Testeur", 1)]


@pytest.mark.parametrize("cache_b", [["blue", "red", "red"], ["red", "blue", "red"]])
@pytest.mark.parametrize("multijoueur", [False, True])
def test_hard_mode_l_animation_de_triplette_ne_revele_rien(anime, cache_b, multijoueur):
    """Mêmes nombre et dernier jeton, places de la triplette différentes : mêmes images."""
    import animation

    def film(ratelier, hard_mode=True):
        anime.animation.clear()
        anime.instant = 0.0
        animation.animer_coup(VIDE, 0, 0, "red", 2, ratelier, 1, 0, 0, hard_mode, multijoueur, None)
        return anime.animation.copy()

    a, b = ["red", "red", "yellow", "green"], [*cache_b, "green"]
    assert film(a) == film(b) and len(film(a)) > 20
    assert film(a, hard_mode=False) != film(b, hard_mode=False), "garde-fou du test"


def test_partie_rechargee_sans_animation_a_l_ouverture(jeu, anime):
    lancer = jeu[0]
    lancer(plateau_en_cours(), [RETOUR], ratelier=["red", "red"], pseudo="Testeur")
    assert anime.instant <= anime.pas and not anime.animation


@pytest.mark.parametrize("clic_a, duree", [(None, 1.0), (0.1, 0.1)], ids=["sans_clic", "avec_clic"])
def test_message_de_sauvegarde_interruptible(jeu, anime, tmp_path, clic_a, duree):
    lancer = jeu[0]
    debut, fin, clique = [], [], []

    def cliquer(e):
        if clic_a and not clique and e.instant - debut[0] >= clic_a - 1e-9:
            clique.append(e.instant)
            e.evenements.appendleft(clic_case(0, 0))

    def sauver(e):
        debut.append(e.instant)
        e.a_chaque_image = cliquer
        return SAUVEGARDER(e)

    def apres(e):
        fin.append(e.instant)
        assert "Partie sauvegardée" not in e.chaines
        return RETOUR(e)

    ratelier = []
    suite = [apres, ABANDONNER] if clic_a else [apres]
    lancer(plateau_en_cours(), [sauver, *suite], ratelier=ratelier, pseudo="Testeur")
    assert ratelier == (["red"] if clic_a else [])
    if not clic_a:
        assert duree <= fin[0] - debut[0] <= duree + 3 * anime.pas
    else:  # l'attente s'arrête au clic ; suit la capture animée (0,2 s)
        assert fin[0] - debut[0] <= duree + 0.2 + 5 * anime.pas
    assert (tmp_path / "sauvegarde_solo.json").exists()


# --- écharpe et scores -------------------------------------------------------

def nombres(ecran):
    """Les nombres en chiffres tricotés, de haut en bas puis de gauche à droite."""
    lignes = {}
    for x, y, nom, _ in ecran.images:
        if nom.startswith("chiffre_"):
            lignes.setdefault(y, []).append((x, nom[-1]))
    return ["".join(c for _, c in sorted(lignes[y])) for y in sorted(lignes)]


def raies(ecran):
    return sum(nom.startswith("raie_") for nom in ecran.noms)


@pytest.mark.parametrize("score, attendues", [(0, 0), (1, 1), (32, 32), (33, 33), (99999, 49),
                                              (10**60, 49)])
@pytest.mark.parametrize("message", ["", "Profils inaccessibles : votre score n'a pas pu être "
                                         "enregistré."], ids=["sans_message", "message"])
def test_echarpe_solo(ecran, score, attendues, message):
    import affichage
    affichage.afficher_plateau(VIDE, [], victoire=True, score_j1=score, message=message)
    assert raies(ecran) == attendues
    ecrit = "".join(nombres(ecran)) or next(  # trop large : écrit en petit, en lettres
        t for t in ecran.chaines if t.startswith(str(score)[:3]))
    assert ecrit == str(score) if score < 10**60 else str(score).startswith(ecrit.rstrip("…"))
    assert ("points" if score > 1 else "point") in ecran.chaines
    dans_la_fenetre(ecran)
    if message:  # le score et « points » restent à gauche du message
        x, _, texte, _ = next(t for t in ecran.textes if t[2].startswith("point"))
        assert x + affichage.mesurer(texte, 3) <= 840


@pytest.mark.parametrize("score, attendues", [(0, 0), (36, 36), (37, 36), (99999, 36), (10**60, 36)])
def test_echarpes_multijoueur(ecran, score, attendues):
    import affichage
    affichage.afficher_plateau(VIDE, [], multijoueur=True, score_j1=score, score_j2=score)
    assert raies(ecran) == 2 * attendues
    chiffres = nombres(ecran) or [t for t in ecran.chaines if t.startswith(str(score)[:2])]
    assert len(chiffres) == 2
    if score < 10**6:
        assert chiffres == [str(score)] * 2
    dans_la_fenetre(ecran)
    # le nombre ne touche ni l'écharpe ni les frises
    echarpe = [boite(i) for i in ecran.images if i[2].startswith(("raie_", "frange_"))]
    for image in ecran.images:
        if image[2].startswith("chiffre_"):
            assert not any(se_croisent(boite(image), e) for e in echarpe), image


@pytest.mark.parametrize("pts, attendues, ecrit", [
    (-5, 0, "-5 point"), (0, 0, "0 point"), (1, 1, "1 point"), (99999, 40, "99999 points"),
    (10**60, 40, "1000")])
def test_echarpe_du_classement(modules_ui, ecran, tmp_path, pts, attendues, ecrit):
    (tmp_path / "player.json").write_text(json.dumps([{"pseudo": "Ana", "pts": pts}]))
    ecran.evenements = deque([clic("Retour")])
    modules_ui[1].afficher_classement_solo()
    assert raies(ecran) == attendues
    assert any(t.startswith(ecrit) for t in ecran.chaines)
    dans_la_fenetre(ecran)


# --- textes en lettres -------------------------------------------------------

def lettres_affichees(ecran):
    return [(x, nom) for x, _, nom, _ in ecran.images if nom.startswith("lettre_")]


def test_largeur_en_mailles():
    from alphabet import LETTRES, largeur
    assert (largeur(""), largeur("i"), largeur("ii"), largeur("i i")) == (0, 1, 3, 7)
    assert all(largeur(c) == len(LETTRES[c][1][0]) for c in LETTRES)
    assert all(len({len(ligne) for ligne in dessin}) == 1 for _, dessin in LETTRES.values())


@pytest.mark.parametrize("taille, clair", [(2, False), (2, True), (3, False)])
@pytest.mark.parametrize("ancrage", ["nw", "n", "ne"])
def test_mesure_coherente_avec_l_affichage(ecran, taille, clair, ancrage):
    """Chaque lettre de l'alphabet, accents compris, à la place que mesurer() annonce."""
    import affichage
    from alphabet import LETTRES, largeur
    for texte in ("Écharpe déjà rayée, à côté : où ? « Ça »", "".join(LETTRES)):
        ecran.efface_tout()
        affichage.ecrire(550, 100, texte, taille, clair, ancrage)
        large = affichage.mesurer(texte, taille)
        gauche = 550 - {"nw": 0, "n": large // 2, "ne": large}[ancrage]
        posees = lettres_affichees(ecran)
        assert "".join(chr(int(nom.split("_")[-1])) for _, nom in posees) == texte.replace(" ", "")
        assert posees[0][0] == gauche
        x, nom = posees[-1]
        assert x + taille_png(nom)[0] == gauche + large
        assert all(taille_png(n)[0] == largeur(chr(int(n.split("_")[-1]))) * taille
                   for _, n in posees)
    assert not ecran.natifs


@pytest.mark.parametrize("texte", ["Łukasz", "Ana 🧶", "Ανα", "a\tb"])
def test_lettre_inconnue_tout_le_texte_en_police_de_secours(ecran, texte):
    import affichage
    import fltk
    affichage.ecrire(100, 200, texte, 3, ancrage="ne", tag="t")
    assert not ecran.images, "des lettres en images se mêlent à la police"
    (appel,) = ecran.natifs
    assert appel["chaine"] == texte and "?" not in appel["chaine"]
    assert (appel["x"], appel["y"], appel["ancrage"], appel["taille"]) == (100, 210, "e", -30)
    assert affichage.mesurer(texte, 3) == fltk.taille_texte(texte, "Segoe UI", -30)[0]


def test_pseudo_hors_alphabet_classement_et_saisie(modules_ui, ecran, tmp_path):
    import affichage
    pseudo = "Łukasz"
    (tmp_path / "player.json").write_text(json.dumps([{"pseudo": pseudo, "pts": 2}]))
    ecran.evenements = deque([clic("Retour")])
    modules_ui[1].afficher_classement_solo()
    assert [a["chaine"] for a in ecran.natifs] == [pseudo]
    ecran.natifs.clear()
    ecran.evenements = deque([*(frappe(c, c) for c in pseudo), frappe("Return", "\r")])
    assert modules_ui[1].afficher_page_pseudo() == pseudo
    assert ecran.natifs[-1]["chaine"] == pseudo
    # le curseur est mesuré comme le texte affiché
    assert [x for x, _, t, _ in ecran.textes if t == "_"] == [282 + affichage.mesurer(pseudo, 3)]


@pytest.mark.parametrize("fin", [False, True], ids=["coupe_la_fin", "coupe_le_debut"])
def test_raccourcir_a_la_borne(fin):
    import affichage
    texte = "Détricot" * 10
    place = affichage.mesurer(texte, 2)
    assert affichage.raccourcir(texte, place, 2, fin) == texte
    court = affichage.raccourcir(texte, place - 1, 2, fin)
    assert "…" in court and affichage.mesurer(court, 2) <= place - 1


def test_classement_pseudo_avec_retours_a_la_ligne(modules_ui, ecran, tmp_path):
    (tmp_path / "player.json").write_text(json.dumps([{"pseudo": "Ana\nBob\t\r C", "pts": 2}]))
    ecran.evenements = deque([clic("Retour")])
    modules_ui[1].afficher_classement_solo()
    assert "Ana Bob C" in ecran.chaines and not ecran.natifs


@pytest.mark.parametrize("fin", [False, True], ids=["coupe_la_fin", "coupe_le_debut"])
def test_raccourcir_un_texte_geant_sans_tout_remesurer(monkeypatch, fin):
    """Un score de 4000 chiffres : pas une mesure par chiffre en trop."""
    import affichage
    vraie, mesures = affichage.mesurer, []
    monkeypatch.setattr(affichage, "mesurer", lambda *a: mesures.append(len(a[0])) or vraie(*a))
    court = affichage.raccourcir("9" * 3999 + "7", 200, garder_fin=fin)
    assert vraie(court) <= 200 and court.strip("…").endswith("7" if fin else "9")
    assert len(mesures) <= 202 and max(mesures[1:]) <= 201


def test_message_de_sauvegarde_sur_deux_lignes(jeu, ecran, tmp_path):
    """Sous les boutons, au-dessus des jetons pendus, avec le nom de l'ancien fichier."""
    from affichage import BOUTON_MENU
    from config import OFFSETY_RATELIER
    (tmp_path / "sauvegarde_solo.json").write_text("corrompu")
    jeu[0](plateau_en_cours(), [SAUVEGARDER, RETOUR], pseudo="Testeur")
    lignes = [(x, y, t) for _, x, y, t, *_ in (e for e in ecran.journal if e[0] == "texte")]
    assert lignes == [(1076, 80, "Partie sauvegardée"),
                      (1076, 97, "Ancien fichier conservé : sauvegarde_solo.json.bak")]
    assert lignes[0][1] > BOUTON_MENU[3] and lignes[1][1] + 14 <= OFFSETY_RATELIER
    assert not ecran.natifs


def test_double_clic_sur_sauvegarder_garde_le_nom_de_l_ancien_fichier(jeu, ecran, tmp_path):
    (tmp_path / "sauvegarde_solo.json").write_text("corrompu")
    jeu[0](plateau_en_cours(), [SAUVEGARDER, SAUVEGARDER, RETOUR], pseudo="Testeur")
    textes = [e[3] for e in ecran.journal if e[0] == "texte"]
    assert textes == 2 * ["Partie sauvegardée",
                          "Ancien fichier conservé : sauvegarde_solo.json.bak"]
    assert sorted(f.name for f in tmp_path.iterdir()) \
        == ["sauvegarde_solo.json", "sauvegarde_solo.json.bak"]


def test_nom_de_l_ancien_fichier_rappele_si_la_sauvegarde_suivante_echoue(
        jeu, modules_ui, ecran, monkeypatch, tmp_path):
    game = modules_ui[0]
    resultats = iter(["sauvegarde_solo.json.bak", OSError("disque plein")])

    def sauver(*a):
        resultat = next(resultats)
        if isinstance(resultat, OSError):
            raise resultat
        return resultat

    monkeypatch.setattr(game, "sauvegarder_partie", sauver)
    jeu[0](plateau_en_cours(), [SAUVEGARDER, SAUVEGARDER, RETOUR], pseudo="Testeur")
    textes = [e[3] for e in ecran.journal if e[0] == "texte"]
    assert textes[2:] == ["Sauvegarde impossible",
                          "Ancien fichier conservé : sauvegarde_solo.json.bak"]


def test_nom_image():
    from alphabet import nom_image
    assert nom_image("Règles du jeu") == "regles-du-jeu"
    assert nom_image("Trois pareils : 1 point") == "trois-pareils-1-point"
    assert nom_image("Quitter ?") == "quitter"


# --- images ------------------------------------------------------------------

def tous_les_ecrans(menu, game, ecran, tmp_path):
    """Affiche tout ce que le jeu peut montrer ; renvoie les images et les libellés rencontrés."""
    import affichage
    import animation
    from alphabet import LETTRES
    vues, libelles = set(), set()

    def noter(dessin_de_tout=True):
        vues.update(ecran.noms)
        libelles.update(t for _, _, t, options in ecran.textes if "taille" not in options)
        if dessin_de_tout:
            dans_la_fenetre(ecran)

    def page(afficher, *evenements):
        ecran.evenements = deque(evenements or [clic("Retour")])
        for i, ev in enumerate(list(ecran.evenements)):
            ecran.evenements[i] = lambda e, ev=ev: noter() or (ev(e) if callable(ev) else ev)
        return afficher()

    ecran.efface_tout()
    menu.afficher_menu(sauvegarde.profilplayer("Zoé", tmp_path / "player.json"))
    noter()
    page(menu.afficher_page_pseudo, frappe("Return", "\r"), frappe("a", "a"),
         frappe("Return", "\r"))
    page(menu.afficher_page_difficulte)
    page(menu.afficher_page_sauvegardes)
    page(menu.afficher_page_regles, clic("Suivant"), clic("Suivant"), clic("Précédent"),
         clic("Retour"))
    page(menu.afficher_classement_solo)  # un seul joueur
    (tmp_path / "player.json").write_text(json.dumps(
        [{"pseudo": f"J{i}", "pts": i} for i in range(10)]))
    page(menu.afficher_classement_solo)  # podium
    (tmp_path / "player.json").write_text("[]")
    page(menu.afficher_classement_solo)  # vide
    page(game.confirmer_depart, clic("Continuer la partie"))

    # tous les jetons : capturables, retenus, case vidée
    p = deepcopy(VIDE)
    for i, couleur in enumerate(COULEURS):
        p[2][i], p[5][i] = [2, couleur], [3, couleur]
    for mode in MODES.values():
        for difficulte in (None, "facile", "moyen", "difficile"):
            for joueur in (1, 2):
                affichage.afficher_plateau(p, ["red"] * 4, **mode, joueur_actif=joueur,
                                           difficulte=difficulte)
                noter()
    for couleur in COULEURS:
        for hard in (False, True):
            affichage.afficher_plateau(p, [couleur] * 4, hard_mode=hard)
            noter()
            affichage.afficher_plateau(p, [couleur] * 5, game_over=True, hard_mode=hard)
            noter()
    for etat in (dict(victoire=True), dict(game_over=True, multijoueur=True),
                 dict(victoire=True, multijoueur=True)):
        affichage.afficher_plateau(VIDE, [], **etat)
        noter()
    for chiffre in range(10):
        affichage.afficher_plateau(VIDE, [], score_j1=chiffre)  # grands
        noter()
        affichage.afficher_plateau(VIDE, [], score_j1=int(str(chiffre) * 9))  # moyens
        noter()
        affichage.afficher_plateau(VIDE, [], multijoueur=True, score_j1=chiffre, score_j2=chiffre)
        noter()
    for score in (33, 99999):  # écharpe solo à 12 rangs
        affichage.afficher_plateau(VIDE, [], score_j1=score)
        noter()

    # animations : chaque étape de chaque couleur, à l'endroit et à l'envers
    ecran.a_chaque_image = lambda e: (vues.update(e.noms), dans_la_fenetre(e))
    for couleur in COULEURS:
        for hard in (False, True):
            for multi in (False, True):
                animation.animer_coup(VIDE, 9, 7, couleur, 2, [couleur] * 2, 2, 0, 0,
                                      hard, multi, None)
                animation.animer_coup(VIDE, 0, 0, couleur, 0, ["red"] * 4, 1, 0, 0,
                                      hard, multi, None)
    ecran.a_chaque_image = None

    ecran.efface_tout()
    for taille, clair in ((2, False), (2, True), (3, False)):
        affichage.ecrire(0, 0, "".join(LETTRES), taille, clair)
    vues.update(ecran.noms)
    return vues, libelles


def test_tout_tient_dans_la_fenetre_aucune_image_absente_ni_orpheline(modules_ui, anime, tmp_path):
    """Le faux image() refuse un fichier absent ; l'inverse est vérifié à la fin."""
    from alphabet import nom_image
    vues, libelles = tous_les_ecrans(modules_ui[1], modules_ui[0], anime, tmp_path)
    assert not anime.natifs, "un texte du jeu n'est pas dans l'alphabet"
    par_nom = {}
    for libelle in libelles:
        par_nom.setdefault(nom_image(libelle), set()).add(libelle)
    # seul doublon permis : le bouton « Quitter » et le titre « Quitter ? » (bouton_ et page_)
    assert {n: t for n, t in par_nom.items() if len(t) > 1} == {"quitter": {"Quitter", "Quitter ?"}}
    presentes = {f.stem for f in IMAGES.iterdir()}
    assert all(f.suffix == ".png" for f in IMAGES.iterdir())
    assert not presentes - vues, f"images jamais affichées : {sorted(presentes - vues)}"


def test_chaque_bouton_a_la_taille_de_sa_zone(modules_ui, anime, tmp_path, monkeypatch):
    from alphabet import nom_image
    zones = {}  # {nom d'image attendu: zone}

    for module in modules_ui:
        def noter(zone, libelle, principal=False, vrai=module.bouton):
            nom = f"bouton_{nom_image(libelle)}_{zone[2] - zone[0]}"
            zones[nom + "_principal" * principal] = zone
            vrai(zone, libelle, principal)
        monkeypatch.setattr(module, "bouton", noter)

    # les boutons Sauvegarder et Menu sont posés par affichage lui-même
    import affichage
    for zone, libelle in ((affichage.BOUTON_SAUVEGARDER, "Sauvegarder"),
                          (affichage.BOUTON_MENU, "Menu")):
        zones[f"bouton_{nom_image(libelle)}_{zone[2] - zone[0]}"] = zone
    tous_les_ecrans(modules_ui[1], modules_ui[0], anime, tmp_path)
    assert set(zones) == {f.stem for f in IMAGES.glob("bouton_*.png")}
    for nom, (x1, y1, x2, y2) in zones.items():
        large, haut = taille_png(nom)
        # seule l'ombre dépasse : 2 pixels à droite, 4 en bas
        assert (large - (x2 - x1), haut - (y2 - y1)) == (2, 4), nom


def test_aucun_bouton_sous_celui_qui_mene_a_la_page(modules_ui, ecran):
    """Le 2e clic d'un double-clic ne doit rien choisir, ni capturer un jeton."""
    from affichage import BOUTON_MENU
    game, menu = modules_ui

    def zones(afficher, sortie="Retour"):
        ecran.boutons.clear()
        ecran.evenements = deque([clic(sortie)])
        afficher()
        return dict(ecran.boutons)

    menu.afficher_menu()
    accueil = menu.BOUTONS_MENU
    difficulte = zones(menu.afficher_page_difficulte)
    chargement = zones(menu.afficher_page_sauvegardes)
    regles = zones(menu.afficher_page_regles)
    classement = zones(menu.afficher_classement_solo)
    confirmation = zones(game.confirmer_depart, "Continuer la partie")
    ecran.evenements = deque([frappe("a", "a"), frappe("Return", "\r")])
    ecran.boutons.clear()
    menu.afficher_page_pseudo()
    jouer = ecran.boutons["Jouer"]

    enchainements = [
        ([jouer], accueil), ([accueil[m] for m in ("Solo", "Multijoueur", "Hard Mode")], difficulte),
        ([accueil["Charger une partie"]], chargement), ([accueil["Règles du jeu"]], regles),
        ([accueil["Classement"]], classement), ([regles["Retour"]], accueil),
        ([BOUTON_MENU], confirmation), ([BOUTON_MENU], accueil),
        ([confirmation["Quitter sans sauvegarder"]], accueil)]
    for origines, page in enchainements:
        for origine in origines:
            for libelle, zone in page.items():
                assert not se_croisent(origine, zone), (origine, libelle, zone)
    plateau = (OFFSETX - 12, OFFSETY - 12, OFFSETX + COLONNES * TAILLE_CASE + 12,
               OFFSETY + LIGNES * TAILLE_CASE + 12)
    vers_le_plateau = [difficulte[d] for d in ("Facile", "Moyen", "Difficile")]
    vers_le_plateau += [chargement[m] for m in ("Solo", "Multijoueur", "Hard Mode")]
    vers_le_plateau.append(confirmation["Continuer la partie"])
    for origine in vers_le_plateau:
        assert not se_croisent(origine, plateau), origine


def test_fin_reelle_en_multijoueur_aiguille_pleine_et_plateau_vide(jeu, ecran):
    """Le dernier jeton vide le plateau et remplit l'aiguille : le joueur actif perd."""
    lancer = jeu[0]
    lancer(poser((0, 0, "red")), [clic_case(0, 0), RETOUR], multijoueur=True, joueur_actif=2,
           ratelier=["blue", "green", "yellow", "orange"], score_j2=9)
    assert "Joueur 1 gagne. Joueur 2 a rempli l'aiguille." in ecran.vues[-1]


def test_nouvelle_page_oublie_les_images_effacees(monkeypatch, ecran):
    import affichage
    import fltk
    statistiques = {1: {"file": "ancienne.png"}}
    monkeypatch.setitem(fltk.__dict__, "__img_stats", statistiques)
    affichage.nouvelle_page()
    assert statistiques == {}


# --- démarrage et sources ----------------------------------------------------

def shcore_en_erreur(erreur):
    windll = MagicMock()
    windll.shcore.SetProcessDpiAwareness.side_effect = erreur
    return windll


@pytest.mark.parametrize("windll", [None, SimpleNamespace(), shcore_en_erreur(OSError)],
                         ids=["linux", "vieux_windows", "appel_refuse"])
def test_demarrage_sans_reglage_dpi(monkeypatch, modules_ui, windll):
    import fltk
    menu = modules_ui[1]
    ordre = []
    if windll is None:
        monkeypatch.delattr(ctypes, "windll", raising=False)
    else:
        monkeypatch.setattr(ctypes, "windll", windll, raising=False)
    canevas = MagicMock()
    canevas.root.winfo_screenwidth.return_value = 1366
    canevas.root.winfo_screenheight.return_value = 768
    monkeypatch.setitem(fltk.__dict__, "__canevas", canevas)
    monkeypatch.setattr(fltk, "cree_fenetre", lambda *a: ordre.append("fenetre"))
    monkeypatch.setattr(menu, "afficher_page_pseudo", lambda: "Testeur")
    monkeypatch.setattr(sauvegarde, "profilplayer", lambda *a: "")
    monkeypatch.setattr(menu, "boucle_menu", lambda *a: ordre.append("menu"))
    runpy.run_path(str(SRC / "main.py"), run_name="__main__")
    assert ordre == ["fenetre", "menu"]


def test_le_jeu_n_importe_jamais_pillow():
    """Seul fltk.py, inchangé, l'utilise s'il est présent."""
    fautes = []
    for f in SRC.glob("*.py"):
        if f.name == "fltk.py":
            continue
        for noeud in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            noms = ([a.name for a in noeud.names] if isinstance(noeud, ast.Import)
                    else [noeud.module or ""] if isinstance(noeud, ast.ImportFrom) else [])
            fautes += [f"{f.name}:{noeud.lineno}" for n in noms if n.split(".")[0] == "PIL"]
    assert not fautes, fautes
