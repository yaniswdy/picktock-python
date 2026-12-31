"""Écriture atomique, fichiers inaccessibles et non-régression du nettoyage."""
import builtins
import inspect
import io
import json
import os
from collections import deque
from pathlib import Path

import pytest

import sauvegarde
from config import HAUTEUR, LARGEUR
from conftest import clic
from sauvegarde import mettre_a_jour_classement, profilplayer
from test_partie import (ABANDONNER, MODES, RETOUR, SAUVEGARDER, clic_case, jeu, jouer_menu,
                         plateau_en_cours)
from test_sauvegarde import sauver, verifier_classement_vide

PROFILS = b'[{"pseudo": "joueur_a", "pts": 1}]'
ANCIEN = b'{"ancien": "contenu"}\r\n'


def interdire(monkeypatch, cible):
    """Toute ouverture de la cible lève PermissionError (identique sous Linux et Windows)."""
    vrai = io.open

    def ouvrir(fichier, *a, **k):
        if isinstance(fichier, (str, Path)) and Path(fichier) == cible:
            raise PermissionError(13, "accès refusé", str(cible))
        return vrai(fichier, *a, **k)

    monkeypatch.setattr(builtins, "open", ouvrir)
    monkeypatch.setattr(io, "open", ouvrir)


def saboter(monkeypatch, etape, erreur):
    """Fait échouer json.dump (après une écriture partielle) ou os.replace."""
    def dump(data, f, *a, **k):
        f.write('{"partie')
        f.flush()
        raise erreur

    def replace(*a, **k):
        raise erreur

    if etape == "dump":
        monkeypatch.setattr(json, "dump", dump)
    else:
        monkeypatch.setattr(os, "replace", replace)


def intact(fichier, contenu):
    """Octets inchangés et rien d'autre dans le dossier (ni .tmp ni .bak)."""
    assert fichier.read_bytes() == contenu
    assert list(fichier.parent.iterdir()) == [fichier]


# --- écriture atomique -------------------------------------------------------

PANNES = [("dump", OSError), ("replace", PermissionError),
          ("dump", KeyboardInterrupt), ("replace", KeyboardInterrupt)]


def test_ecrire_json_temporaire_unique_dans_le_meme_dossier(tmp_path, monkeypatch):
    fichier = tmp_path / "s.json"
    vrai, temporaires = os.replace, []

    def espion(source, cible):
        temporaires.append(Path(source))
        vrai(source, cible)

    monkeypatch.setattr(os, "replace", espion)
    sauvegarde.ecrire_json(fichier, {"a": 1})
    sauvegarde.ecrire_json(fichier, {"a": 2})
    assert json.loads(fichier.read_text()) == {"a": 2}
    assert list(tmp_path.iterdir()) == [fichier]
    assert len(set(temporaires)) == 2
    assert all(t.parent == tmp_path and t.suffix == ".tmp" for t in temporaires)


@pytest.mark.parametrize("etape, type_erreur", PANNES)
def test_ecrire_json_echec_ancien_intact(tmp_path, monkeypatch, etape, type_erreur):
    fichier = tmp_path / "s.json"
    fichier.write_bytes(ANCIEN)
    erreur = type_erreur("panne")
    ecrire = sauvegarde.ecrire_json
    saboter(monkeypatch, etape, erreur)
    with pytest.raises(type_erreur) as info:
        ecrire(fichier, {"a": 1})
    assert info.value is erreur
    intact(fichier, ANCIEN)


def test_ecrire_json_echec_sans_ancien_fichier_ne_laisse_rien(tmp_path):
    with pytest.raises(TypeError):
        sauvegarde.ecrire_json(tmp_path / "s.json", {"a": 1, "b": object()})
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("etape, type_erreur", PANNES)
def test_sauvegarder_partie_echec_ancienne_partie_intacte(tmp_path, monkeypatch, etape, type_erreur):
    fichier = tmp_path / "s.json"
    sauver(fichier)
    avant = fichier.read_bytes()
    erreur = type_erreur("panne")
    saboter(monkeypatch, etape, erreur)
    with pytest.raises(type_erreur) as info:
        sauver(fichier)
    assert info.value is erreur
    intact(fichier, avant)


@pytest.mark.parametrize("appel", [
    lambda f: profilplayer("Ana", f),
    lambda f: mettre_a_jour_classement("joueur_a", 99, f)], ids=["profil", "classement"])
@pytest.mark.parametrize("etape, type_erreur", PANNES)
def test_profils_echec_d_ecriture(tmp_path, monkeypatch, appel, etape, type_erreur):
    fichier = tmp_path / "player.json"
    fichier.write_bytes(PROFILS)
    saboter(monkeypatch, etape, type_erreur("panne"))
    if type_erreur is KeyboardInterrupt:
        with pytest.raises(KeyboardInterrupt):
            appel(fichier)
    else:  # OSError : message, pas de plantage
        message = appel(fichier)
        assert "score" in message and "enregistr" in message
    intact(fichier, PROFILS)


# --- fichiers inaccessibles --------------------------------------------------

def test_lire_json_laisse_remonter_les_erreurs_d_acces(tmp_path, monkeypatch):
    fichier = tmp_path / "s.json"
    assert sauvegarde.lire_json(fichier) is None
    fichier.write_bytes(ANCIEN)
    interdire(monkeypatch, fichier)
    with pytest.raises(PermissionError):
        sauvegarde.lire_json(fichier)


def bloquer(monkeypatch, fichier, cas, contenu):
    """Rend la cible inaccessible : droits refusés, ou dossier portant son nom."""
    if cas == "dossier":
        fichier.mkdir()
    else:
        fichier.write_bytes(contenu)
        interdire(monkeypatch, fichier)


def rien_de_touche(monkeypatch, fichier, cas, contenu):
    monkeypatch.undo()
    assert list(fichier.parent.iterdir()) == [fichier]
    assert fichier.is_dir() if cas == "dossier" else fichier.read_bytes() == contenu


@pytest.mark.parametrize("cas", ["refus", "dossier"])
def test_menu_sauvegarde_inaccessible(monkeypatch, modules_ui, ecran, tmp_path, cas):
    fichier = tmp_path / "sauvegarde_solo.json"
    bloquer(monkeypatch, fichier, cas, ANCIEN)
    monkeypatch.setattr(modules_ui[1], "afficher_page_sauvegardes", lambda: "solo")
    appels, ecrans = jouer_menu(monkeypatch, modules_ui, ecran, [clic("Charger une partie")],
                                sauvegarde_reelle=True)
    assert appels == []
    assert "Sauvegarde inaccessible." in ecrans[-1]
    rien_de_touche(monkeypatch, fichier, cas, ANCIEN)


def verifier_message(ecran, message):
    """Texte avec tag, sous les boutons, pendant attente(1), puis effacé par ce tag."""
    assert [e[0] for e in ecran.journal] == ["texte", "attente", "efface"]
    _, x, y, t, options, a_l_ecran = ecran.journal[0]
    assert t == message
    bas_bouton = next(y for _, y, t, _ in a_l_ecran if t == "Sauvegarder")
    assert LARGEUR // 2 < x <= LARGEUR and bas_bouton + 20 < y < HAUTEUR
    assert ecran.journal[1] == ("attente", 1)
    assert options["tag"] and ecran.journal[2] == ("efface", options["tag"])


def test_message_partie_sauvegardee(jeu, ecran):
    lancer = jeu[0]
    lancer(plateau_en_cours(), [SAUVEGARDER, RETOUR], pseudo="Testeur")
    verifier_message(ecran, "Partie sauvegardée")


@pytest.mark.parametrize("cas", ["refus", "dossier", "replace"])
def test_sauvegarde_impossible_la_partie_continue(jeu, ecran, monkeypatch, tmp_path, cas):
    lancer, affichages, _ = jeu
    fichier = tmp_path / "sauvegarde_solo.json"
    sauver(fichier)
    avant = fichier.read_bytes()
    if cas == "dossier":
        fichier.unlink()
    if cas == "replace":
        saboter(monkeypatch, "replace", PermissionError("refus"))
    else:
        bloquer(monkeypatch, fichier, cas, avant)
    p = plateau_en_cours()
    ratelier = []
    lancer(p, [SAUVEGARDER, clic_case(0, 0), RETOUR, ABANDONNER], ratelier=ratelier,
           pseudo="Testeur")
    verifier_message(ecran, "Sauvegarde impossible")
    assert p[0][0] == [0, None] and ratelier == ["red"]
    assert len(affichages) == 2
    rien_de_touche(monkeypatch, fichier, cas, avant)


def test_apres_un_echec_la_sauvegarde_suivante_reussit(jeu, ecran, monkeypatch, tmp_path):
    lancer = jeu[0]
    vrai, pannes = os.replace, [PermissionError("refus")]

    def replace(*a):
        if pannes:
            raise pannes.pop()
        vrai(*a)

    monkeypatch.setattr(os, "replace", replace)
    lancer(plateau_en_cours(), [SAUVEGARDER, clic_case(0, 0), SAUVEGARDER, RETOUR], pseudo="Testeur")
    assert [e[3] for e in ecran.journal if e[0] == "texte"] == ["Sauvegarde impossible", "Partie sauvegardée"]
    fichier = tmp_path / "sauvegarde_solo.json"
    assert sauvegarde.charger_partie(fichier)[1] == ["red"]
    assert list(tmp_path.iterdir()) == [fichier]


@pytest.mark.parametrize("cas", ["refus", "dossier"])
def test_profil_inaccessible_le_jeu_demarre(tmp_path, monkeypatch, capsys, cas):
    fichier = tmp_path / "player.json"
    bloquer(monkeypatch, fichier, cas, PROFILS)
    for message in (profilplayer("Ana", fichier), mettre_a_jour_classement("Ana", 9, fichier)):
        assert "score" in message and "enregistr" in message
    assert capsys.readouterr().out == ""
    rien_de_touche(monkeypatch, fichier, cas, PROFILS)


@pytest.mark.parametrize("cas", ["refus", "dossier"])
def test_classement_inaccessible_affiche_vide(tmp_path, monkeypatch, modules_ui, ecran, cas):
    fichier = tmp_path / "player.json"
    bloquer(monkeypatch, fichier, cas, PROFILS)
    verifier_classement_vide(modules_ui[1], ecran)
    rien_de_touche(monkeypatch, fichier, cas, PROFILS)


# --- nettoyage : rien ne change ----------------------------------------------

def test_difficulte_dernier_parametre_facultatif(modules_ui):
    import affichage
    for fonction in (modules_ui[0].boucle_jeu, affichage.dessine_partie,
                     sauvegarde.sauvegarder_partie):
        nom, parametre = list(inspect.signature(fonction).parameters.items())[-1]
        assert (nom, parametre.default) == ("difficulte", None), fonction.__name__


@pytest.mark.parametrize("bouton, mode", [("Solo", "solo"), ("Multijoueur", "multi"),
                                          ("Hard Mode", "hard")])
def test_menu_boutons_de_partie_difficulte_et_mode(monkeypatch, modules_ui, ecran, bouton, mode):
    menu = modules_ui[1]
    difficultes = []
    # jouer_menu remplace ces deux fonctions : on les re-remplace juste avant le clic
    vrai_menu = menu.boucle_menu

    def boucle(*a):
        monkeypatch.setattr(menu, "afficher_page_difficulte", lambda: "difficile")
        monkeypatch.setattr(menu, "generer_plateau",
                            lambda d: difficultes.append(d) or plateau_en_cours())
        vrai_menu(*a)

    monkeypatch.setattr(menu, "boucle_menu", boucle)
    appels, _ = jouer_menu(monkeypatch, modules_ui, ecran, [clic(bouton)])
    assert difficultes == ["difficile"]
    assert appels[0]["difficulte"] == "difficile"
    attendu = MODES[mode]
    for option in ("hard_mode", "multijoueur"):
        assert appels[0].get(option, False) == attendu.get(option, False)


@pytest.mark.parametrize("mode", MODES)
def test_menu_charge_le_fichier_de_l_emplacement_choisi(monkeypatch, modules_ui, ecran, tmp_path,
                                                       mode):
    menu = modules_ui[1]
    for score, nom in enumerate(MODES, 1):
        d = json.loads((Path(__file__).parent / "fixtures" / "sauvegarde_solo.json").read_text())
        (tmp_path / f"sauvegarde_{nom}.json").write_text(json.dumps({**d, "score_j1": score}))
    monkeypatch.setattr(menu, "afficher_page_sauvegardes", lambda: mode)
    appels, _ = jouer_menu(monkeypatch, modules_ui, ecran, [clic("Charger une partie")],
                           sauvegarde_reelle=True)
    assert [a["score_j1"] for a in appels] == [list(MODES).index(mode) + 1]


VIDE, PLEIN = "Plateau vidé.", "Aiguille pleine."


def rempli(gagnant, perdant):
    return f"Joueur {gagnant} gagne. Joueur {perdant} a rempli l'aiguille."


def plus_longue(gagnant):
    return f"Plateau vidé. Joueur {gagnant} a la plus longue écharpe."


@pytest.mark.parametrize("etat, bande, sous_titre", [
    (dict(victoire=True), "victoire", VIDE),
    (dict(game_over=True), "defaite", PLEIN),
    (dict(game_over=True, victoire=True), "victoire", VIDE),
    (dict(game_over=True, multijoueur=True, joueur_actif=1, score_j1=9), "victoire", rempli(2, 1)),
    (dict(game_over=True, victoire=True, multijoueur=True, joueur_actif=2), "victoire", rempli(1, 2)),
    (dict(victoire=True, multijoueur=True, score_j1=2, score_j2=1), "victoire", plus_longue(1)),
    (dict(victoire=True, multijoueur=True, score_j1=1, score_j2=2), "victoire", plus_longue(2)),
    (dict(victoire=True, multijoueur=True, score_j1=3, score_j2=3), "egalite",
     "Plateau vidé. Deux écharpes de même longueur.")])
def test_panneau_de_fin(ecran, etat, bande, sous_titre):
    import affichage
    affichage.afficher_plateau(plateau_en_cours(), [], **etat)
    assert [n for n in ecran.noms if n in ("bande_victoire", "bande_defaite", "bande_egalite")] \
        == [f"bande_{bande}"]
    assert [t for t in ecran.chaines if "Plateau" in t or "aiguille" in t.lower()] == [sous_titre]
    # la bande laisse voir l'aiguille ; plus de tour à jouer
    assert "aiguille" in ecran.noms and "bande_joueur" not in ecran.noms
    assert "À vous de jouer" not in ecran.chaines
