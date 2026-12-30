import json
from fnmatch import fnmatch
from pathlib import Path

import pytest

from sauvegarde import (charger_partie, mettre_a_jour_classement, profilplayer,
                        sauvegarder_partie)

RACINE = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"
CLES = ["plateau", "ratelier", "hard_mode", "multijoueur", "joueur_actif",
        "score_j1", "score_j2"]


def donnees(mode="solo"):
    return json.loads((FIXTURES / f"sauvegarde_{mode}.json").read_text())


def avec(cle, valeur):
    return json.dumps({**donnees(), cle: valeur}).encode()


def avec_case(case):
    d = donnees()
    d["plateau"][4][4] = case
    return json.dumps(d).encode()


def sauver(chemin):
    d = donnees()
    sauvegarder_partie(chemin, *(d[c] for c in CLES))


SAUVEGARDES_INVALIDES = {
    "vide": b"",
    "blancs": b"  \n",
    "tronquee": (FIXTURES / "sauvegarde_solo.json").read_bytes()[:200],
    "binaire": b"\xff\xfe\x00\x81",
    "imbrication": b"[" * 100_000,
    "liste": b"[1, 2]",
    "null": b"null",
    "nombre": b"42",
    **{f"sans_{c}": json.dumps({k: v for k, v in donnees().items() if k != c}).encode()
       for c in CLES},
    "plateau_texte": avec("plateau", "abc"),
    "plateau_9_lignes": avec("plateau", donnees()["plateau"][:9]),
    "plateau_7_colonnes": avec("plateau", [r[:7] for r in donnees()["plateau"]]),
    "plateau_ligne_non_liste": avec("plateau", [1] * 10),
    "case_non_liste": avec_case(0),
    "case_courte": avec_case([0]),
    "case_etat_4": avec_case([4, None]),
    "case_vide_coloree": avec_case([0, "red"]),
    "case_noire_coloree": avec_case([1, "red"]),
    "case_sans_couleur": avec_case([2, None]),
    "case_couleur_inconnue": avec_case([3, "pink"]),
    "ratelier_texte": avec("ratelier", "red"),
    "ratelier_6": avec("ratelier", ["red", "blue", "green", "yellow", "orange", "grey"]),
    "ratelier_inconnu": avec("ratelier", ["pink"]),
    "ratelier_nul": avec("ratelier", [None]),
    "hard_mode_texte": avec("hard_mode", "oui"),
    "multijoueur_entier": avec("multijoueur", 0),
    "joueur_0": avec("joueur_actif", 0),
    "joueur_3": avec("joueur_actif", 3),
    "joueur_texte": avec("joueur_actif", "1"),
    "joueur_booleen": avec("joueur_actif", True),
    "joueur_decimal": avec("joueur_actif", 1.0),
    "score_negatif": avec("score_j1", -1),
    "score_decimal": avec("score_j2", 1.5),
    "score_texte": avec("score_j1", "3"),
    "score_booleen": avec("score_j1", True),
}


@pytest.mark.parametrize("mode", ["solo", "multi", "hard"])
def test_anciennes_sauvegardes_se_chargent_sans_etre_modifiees(tmp_path, mode):
    fichier = tmp_path / "s.json"
    fichier.write_bytes((FIXTURES / f"sauvegarde_{mode}.json").read_bytes())
    avant = fichier.read_bytes()
    assert charger_partie(fichier) == tuple(donnees(mode)[c] for c in CLES)
    assert fichier.read_bytes() == avant


@pytest.mark.parametrize("cle, valeur", [
    ("ratelier", ["red", "blue", "green", "yellow", "orange"]),  # partie perdue
    ("ratelier", []), ("joueur_actif", 2), ("score_j1", 0)])
def test_valeurs_limites_valides(tmp_path, cle, valeur):
    fichier = tmp_path / "s.json"
    fichier.write_bytes(avec(cle, valeur))
    resultat = charger_partie(fichier)
    assert resultat is not None and resultat[CLES.index(cle)] == valeur


def test_sauvegarde_absente(tmp_path):
    assert charger_partie(tmp_path / "rien.json") is None
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("contenu", SAUVEGARDES_INVALIDES.values(), ids=SAUVEGARDES_INVALIDES)
def test_sauvegarde_invalide_renvoie_none_sans_modifier(tmp_path, contenu):
    fichier = tmp_path / "s.json"
    fichier.write_bytes(contenu)
    assert charger_partie(fichier) is None
    assert fichier.read_bytes() == contenu
    assert list(tmp_path.iterdir()) == [fichier]


def test_format_inchange_et_pas_de_bak_inutile(tmp_path):
    fichier = tmp_path / "s.json"
    sauver(fichier)  # absent
    sauver(fichier)  # valide
    assert json.loads(fichier.read_text()) == donnees()
    assert list(tmp_path.iterdir()) == [fichier]


def test_fichiers_corrompus_mis_de_cote_sans_ecraser(tmp_path, capsys):
    fichier = tmp_path / "s.json"
    contenus = [b'{"pla\xff\r\n', avec("score_j1", -1), b"pas du json"]
    for numero, contenu in enumerate(contenus, 1):
        fichier.write_bytes(contenu)
        sauver(fichier)
        assert charger_partie(fichier) is not None
        assert capsys.readouterr().out.strip(), "aucun message dans le terminal"
        noms = ["s.json.bak", "s.json.bak2", "s.json.bak3"][:numero]
        assert [(tmp_path / n).read_bytes() for n in noms] == contenus[:numero]


def test_bak_existant_jamais_ecrase(tmp_path):
    (tmp_path / "s.json.bak").write_bytes(b"ancien")
    (tmp_path / "s.json").write_bytes(b"corrompu")
    sauver(tmp_path / "s.json")
    assert (tmp_path / "s.json.bak").read_bytes() == b"ancien"
    assert (tmp_path / "s.json.bak2").read_bytes() == b"corrompu"


# --- profils joueurs ---------------------------------------------------------

PROFILS_INVALIDES = {
    "tronque": b'[{"pseudo": "joueur_a", "pt',
    "binaire": b"\xff\xfe\x00\x81",
    "imbrication": b"[" * 100_000,
    "dictionnaire": b'{"pseudo": "joueur_a", "pts": 1}',
    "null": b"null",
    "liste_de_nombres": b"[1, 2]",
    "sans_pseudo": b'[{"pts": 1}]',
    "sans_pts": b'[{"pseudo": "joueur_a"}]',
    "pseudo_entier": b'[{"pseudo": 3, "pts": 1}]',
    "pts_texte": b'[{"pseudo": "joueur_a", "pts": "1"}]',
}


def saisies(monkeypatch, *reponses):
    source = iter(reponses)
    monkeypatch.setattr("builtins.input", lambda *a: next(source))


@pytest.mark.parametrize("contenu", PROFILS_INVALIDES.values(), ids=PROFILS_INVALIDES)
def test_profil_corrompu_mis_de_cote(tmp_path, monkeypatch, capsys, contenu):
    fichier = tmp_path / "player.json"
    fichier.write_bytes(contenu)
    (tmp_path / "player.json.bak").write_bytes(b"ancien")
    saisies(monkeypatch, "Ana")
    assert profilplayer(fichier) == "Ana"
    assert (tmp_path / "player.json.bak").read_bytes() == b"ancien"
    assert (tmp_path / "player.json.bak2").read_bytes() == contenu
    assert json.loads(fichier.read_text()) == [{"pseudo": "Ana", "pts": 0}]
    assert "bak2" in capsys.readouterr().out


@pytest.mark.parametrize("contenu", PROFILS_INVALIDES.values(), ids=PROFILS_INVALIDES)
def test_classement_n_ecrase_pas_un_profil_invalide(tmp_path, contenu):
    fichier = tmp_path / "player.json"
    fichier.write_bytes(contenu)
    mettre_a_jour_classement("joueur_a", 99, fichier)
    assert fichier.read_bytes() == contenu
    assert list(tmp_path.iterdir()) == [fichier]


# la lecture est partagée et déjà couverte ci-dessus : trois cas suffisent pour l'affichage
@pytest.mark.parametrize("contenu", [PROFILS_INVALIDES[n] for n in ("tronque", "dictionnaire", "pts_texte")],
                         ids=["tronque", "dictionnaire", "pts_texte"])
def test_classement_affiche_vide_si_profil_invalide(tmp_path, monkeypatch, modules_ui, contenu):
    import sauvegarde
    _, menu = modules_ui
    fichier = tmp_path / "player.json"
    fichier.write_bytes(contenu)
    textes = []
    for module in (menu, sauvegarde):
        monkeypatch.setattr(module, "FICHIER_JOUEURS", fichier, raising=False)
    for nom in ("efface_tout", "bouton_relief", "mise_a_jour"):
        monkeypatch.setattr(menu, nom, lambda *a, **k: None)
    monkeypatch.setattr(menu, "texte", lambda x, y, t, **k: textes.append(t))
    monkeypatch.setattr(menu, "attend_ev", lambda: "clic")
    monkeypatch.setattr(menu, "type_ev", lambda ev: "ClicGauche")
    monkeypatch.setattr(menu, "abscisse", lambda ev: 100)
    monkeypatch.setattr(menu, "ordonnee", lambda ev: 50)
    menu.afficher_classement_solo()
    assert textes == ["Classement SOLO"]
    assert fichier.read_bytes() == contenu


def test_ancien_player_json_reste_valide(tmp_path, monkeypatch):
    fichier = tmp_path / "player.json"
    fichier.write_bytes((FIXTURES / "player.json").read_bytes())
    saisies(monkeypatch, "joueur_a")
    profilplayer(fichier)
    assert fichier.read_bytes() == (FIXTURES / "player.json").read_bytes()
    mettre_a_jour_classement("joueur_a", 7, fichier)
    mettre_a_jour_classement("joueur_a", 3, fichier)
    assert json.loads(fichier.read_text()) == [
        {"pseudo": "joueur_a", "pts": 7}, {"pseudo": "joueur_b", "pts": 0}]
    assert list(tmp_path.iterdir()) == [fichier]


def test_pseudo_vide_redemande_et_saisie_conservee(tmp_path, monkeypatch):
    fichier = tmp_path / "player.json"
    saisies(monkeypatch, "", "   ", "\t", " Ana ")
    assert profilplayer(fichier) == " Ana "
    assert json.loads(fichier.read_text()) == [{"pseudo": " Ana ", "pts": 0}]


def ignore(nom):
    """Motifs de .gitignore comparés au nom, sans avoir besoin de Git."""
    lignes = (RACINE / ".gitignore").read_text(encoding="utf-8").splitlines()
    return any(fnmatch(nom, motif) for motif in lignes if motif and not motif.startswith("#"))


@pytest.mark.parametrize("nom", ["src/player.json", "src/sauvegarde_fictive.json",
                                 "src/player.json.bak", "src/player.json.bak2",
                                 "src/sauvegarde_fictive.json.bak12",
                                 "src/tmpfictif.tmp"])
def test_donnees_locales_ignorees(nom):
    assert ignore(nom), f"{nom} n'est pas ignoré"


def test_code_et_fixtures_non_ignores():
    assert not ignore("src/sauvegarde.py")
    assert not ignore("tests/fixtures/sauvegarde_solo.json")
