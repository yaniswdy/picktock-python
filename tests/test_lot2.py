"""Lot 2 : écriture atomique, fichiers inaccessibles et non-régression du nettoyage."""
import builtins
import inspect
import io
import json
import os
from pathlib import Path

import pytest

import sauvegarde
from config import LARGEUR
from sauvegarde import mettre_a_jour_classement, profilplayer
from test_partie import (MODES, RETOUR, SAUVEGARDER, clic_case, jeu, jouer_menu,
                         plateau_en_cours, y_menu)
from test_sauvegarde import saisies, sauver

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
    lambda f: profilplayer(f),
    lambda f: mettre_a_jour_classement("joueur_a", 99, f)], ids=["profil", "classement"])
@pytest.mark.parametrize("etape, type_erreur", PANNES)
def test_profils_echec_d_ecriture(tmp_path, monkeypatch, capsys, appel, etape, type_erreur):
    fichier = tmp_path / "player.json"
    fichier.write_bytes(PROFILS)
    saisies(monkeypatch, "Ana")
    saboter(monkeypatch, etape, type_erreur("panne"))
    if type_erreur is KeyboardInterrupt:
        with pytest.raises(KeyboardInterrupt):
            appel(fichier)
    else:  # OSError : message, pas de plantage
        appel(fichier)
        assert capsys.readouterr().out.strip()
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
def test_menu_sauvegarde_inaccessible(monkeypatch, modules_ui, tmp_path, cas):
    fichier = tmp_path / "sauvegarde_solo.json"
    bloquer(monkeypatch, fichier, cas, ANCIEN)
    monkeypatch.setattr(modules_ui[1], "afficher_page_sauvegardes", lambda: "solo")
    appels, ecrans = jouer_menu(monkeypatch, modules_ui, tmp_path, [y_menu(450)],
                                sauvegarde_reelle=True)
    assert appels == []
    assert "Sauvegarde inaccessible." in ecrans[-1]
    rien_de_touche(monkeypatch, fichier, cas, ANCIEN)


def espionner_message(monkeypatch, game):
    journal = []
    monkeypatch.setattr(game, "texte", lambda x, y, t, **k: journal.append(("texte", x, y, t, k)))
    monkeypatch.setattr(game, "attente", lambda d: journal.append(("attente", d)))
    monkeypatch.setattr(game, "efface", lambda tag: journal.append(("efface", tag)), raising=False)
    return journal


def verifier_message(journal, message):
    """Le texte est affiché sous le bouton, pendant attente(1), puis effacé par son tag."""
    assert [e[0] for e in journal] == ["texte", "attente", "efface"]
    _, x, y, t, options = journal[0]
    assert (x, y, t) == (LARGEUR - 130, 165, message)
    assert options["taille"] == 16 and options["ancrage"] == "center"
    assert journal[1] == ("attente", 1)
    assert options["tag"] and journal[2] == ("efface", options["tag"])


def test_message_partie_sauvegardee(jeu, monkeypatch, modules_ui, tmp_path):
    lancer = jeu[0]
    journal = espionner_message(monkeypatch, modules_ui[0])
    lancer(plateau_en_cours(), [SAUVEGARDER, RETOUR], pseudo="Testeur")
    verifier_message(journal, "Partie sauvegardée")


@pytest.mark.parametrize("cas", ["refus", "dossier", "replace"])
def test_sauvegarde_impossible_la_partie_continue(jeu, monkeypatch, modules_ui, tmp_path, cas):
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
    journal = espionner_message(monkeypatch, modules_ui[0])
    p = plateau_en_cours()
    ratelier = []
    lancer(p, [SAUVEGARDER, clic_case(0, 0), RETOUR], ratelier=ratelier, pseudo="Testeur")
    verifier_message(journal, "Sauvegarde impossible")
    assert p[0][0] == [0, None] and ratelier == ["red"]
    assert len(affichages) == 2
    rien_de_touche(monkeypatch, fichier, cas, avant)


def test_apres_un_echec_la_sauvegarde_suivante_reussit(jeu, monkeypatch, modules_ui, tmp_path):
    lancer = jeu[0]
    journal = espionner_message(monkeypatch, modules_ui[0])
    vrai, pannes = os.replace, [PermissionError("refus")]

    def replace(*a):
        if pannes:
            raise pannes.pop()
        vrai(*a)

    monkeypatch.setattr(os, "replace", replace)
    lancer(plateau_en_cours(), [SAUVEGARDER, clic_case(0, 0), SAUVEGARDER, RETOUR], pseudo="Testeur")
    assert [e[3] for e in journal if e[0] == "texte"] == ["Sauvegarde impossible", "Partie sauvegardée"]
    fichier = tmp_path / "sauvegarde_solo.json"
    assert sauvegarde.charger_partie(fichier)[1] == ["red"]
    assert list(tmp_path.iterdir()) == [fichier]


@pytest.mark.parametrize("cas", ["refus", "dossier"])
def test_profil_inaccessible_le_jeu_demarre(tmp_path, monkeypatch, capsys, cas):
    fichier = tmp_path / "player.json"
    bloquer(monkeypatch, fichier, cas, PROFILS)
    saisies(monkeypatch, "Ana")
    assert profilplayer(fichier) == "Ana"
    sortie = capsys.readouterr().out.lower()
    assert "score" in sortie and "enregistr" in sortie
    assert mettre_a_jour_classement("Ana", 9, fichier) is None
    assert capsys.readouterr().out.strip(), "classement : aucun message"
    rien_de_touche(monkeypatch, fichier, cas, PROFILS)


@pytest.mark.parametrize("cas", ["refus", "dossier"])
def test_classement_inaccessible_affiche_vide(tmp_path, monkeypatch, modules_ui, cas):
    menu = modules_ui[1]
    fichier = tmp_path / "player.json"
    bloquer(monkeypatch, fichier, cas, PROFILS)
    textes = []
    monkeypatch.setattr(menu, "FICHIER_JOUEURS", fichier)
    for nom in ("efface_tout", "bouton_relief", "mise_a_jour"):
        monkeypatch.setattr(menu, nom, lambda *a, **k: None)
    monkeypatch.setattr(menu, "texte", lambda x, y, t, **k: textes.append(t))
    monkeypatch.setattr(menu, "attend_ev", lambda: ("ClicGauche", 100, 50))
    for nom, i in (("type_ev", 0), ("abscisse", 1), ("ordonnee", 2)):
        monkeypatch.setattr(menu, nom, lambda ev, i=i: ev[i])
    menu.afficher_classement_solo()
    assert textes == ["Classement SOLO"]
    rien_de_touche(monkeypatch, fichier, cas, PROFILS)


# --- nettoyage : rien ne change ----------------------------------------------

def test_boucle_jeu_sans_parametre_difficulte(modules_ui):
    assert "difficulte" not in inspect.signature(modules_ui[0].boucle_jeu).parameters


@pytest.mark.parametrize("y, mode", [(240, "solo"), (310, "multi"), (380, "hard")])
def test_menu_boutons_de_partie_difficulte_et_mode(monkeypatch, modules_ui, tmp_path, y, mode):
    menu = modules_ui[1]
    difficultes = []
    # jouer_menu remplace ces deux fonctions : on les re-remplace juste avant le clic
    vrai_menu = menu.boucle_menu

    def boucle(pseudo):
        monkeypatch.setattr(menu, "afficher_page_difficulte", lambda: "difficile")
        monkeypatch.setattr(menu, "generer_plateau",
                            lambda d: difficultes.append(d) or plateau_en_cours())
        vrai_menu(pseudo)

    monkeypatch.setattr(menu, "boucle_menu", boucle)
    appels, _ = jouer_menu(monkeypatch, modules_ui, tmp_path, [y_menu(y)])
    assert difficultes == ["difficile"]
    attendu = MODES[mode]
    for option in ("hard_mode", "multijoueur"):
        assert appels[0].get(option, False) == attendu.get(option, False)


@pytest.mark.parametrize("mode", MODES)
def test_menu_charge_le_fichier_de_l_emplacement_choisi(monkeypatch, modules_ui, tmp_path, mode):
    menu = modules_ui[1]
    for score, nom in enumerate(MODES, 1):
        d = json.loads((Path(__file__).parent / "fixtures" / "sauvegarde_solo.json").read_text())
        (tmp_path / f"sauvegarde_{nom}.json").write_text(json.dumps({**d, "score_j1": score}))
    monkeypatch.setattr(menu, "afficher_page_sauvegardes", lambda: mode)
    appels, _ = jouer_menu(monkeypatch, modules_ui, tmp_path, [y_menu(450)],
                           sauvegarde_reelle=True)
    assert [a["score_j1"] for a in appels] == [list(MODES).index(mode) + 1]


@pytest.mark.parametrize("etat, texte, couleur", [
    (dict(victoire=True), "YOU WIN", "green"),
    (dict(game_over=True), "GAME OVER", "red"),
    (dict(game_over=True, multijoueur=True, joueur_actif=1, score_j1=9), "VICTOIRE DU \nJoueur 2", "green"),
    (dict(game_over=True, victoire=True, multijoueur=True, joueur_actif=2), "VICTOIRE DU \nJoueur 1", "green"),
    (dict(victoire=True, multijoueur=True, score_j1=2, score_j2=1), "VICTOIRE DU \nJoueur 1", "green"),
    (dict(victoire=True, multijoueur=True, score_j1=1, score_j2=2), "VICTOIRE DU \nJoueur 2", "green"),
    (dict(victoire=True, multijoueur=True, score_j1=3, score_j2=3), "EGALITE", "yellow")])
def test_texte_de_fin_inchange(monkeypatch, etat, texte, couleur):
    import affichage
    appels = []
    for nom in ("efface_tout", "rectangle", "cercle", "ligne", "mise_a_jour"):
        monkeypatch.setattr(affichage, nom, lambda *a, **k: None, raising=False)
    monkeypatch.setattr(affichage, "texte", lambda x, y, t, **k: appels.append((x, y, t, k)))
    affichage.afficher_plateau(plateau_en_cours(), [], **etat)
    style = dict(taille=125, ancrage="center")
    ombres = [(600 + dx, 400 + dy, texte, dict(style, couleur="black"))
              for dx, dy in [(-2, -2), (-2, 2), (2, -2), (2, 2)]]
    # les cinq derniers textes, par-dessus le reste, et aucun autre texte de fin
    assert appels[-5:] == [*ombres, (600, 400, texte, dict(style, couleur=couleur))]
    assert sum(k["taille"] == 125 for *_, k in appels) == 5
