import sys

import pytest

sys.dont_write_bytecode = True  # aucun test n'écrit dans src/


@pytest.fixture
def modules_ui(monkeypatch):
    """game et menu, importés sans saisie ni écriture (l'import sans saisie est testé à part)."""
    import sauvegarde
    with monkeypatch.context() as m:
        m.setattr(sauvegarde, "profilplayer", lambda *a, **k: "pseudo_import")
        import game
        import menu
    return game, menu
