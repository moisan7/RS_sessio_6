"""Auditoria de traçabilitat: tot el que les tasques acabades declaren té prova.

Llegeix `SPECIFICATIONS.md` i `TASKS.md`. Els requisits i els escenaris que una
tasca `[x]` cita a `Req:` han de tenir test; els de tasques pendents encara no
s'exigeixen, de manera que l'auditoria és vàlida durant tot el desenvolupament.
"""

import re

import pytest

from conftest import ARREL

ESPECIFICACIO = (ARREL / "SPECIFICATIONS.md").read_text(encoding="utf-8")
TASQUES = (ARREL / "TASKS.md").read_text(encoding="utf-8")
CODI_TESTS = "\n".join(
    fitxer.read_text(encoding="utf-8")
    for fitxer in sorted((ARREL / "test").glob("test_*.py"))
    if fitxer.name != "test_tracabilitat.py"
)


def _expandir(text):
    """Identificadors d'un text, desplegant els rangs: `GS-01..GS-03` → 01, 02, 03."""
    ids = set()
    for prefix, inici, final in re.findall(r"\b([A-Z]+)-(\d+)\.\.(?:[A-Z]+-)?(\d+)", text):
        ids.update(f"{prefix}-{n:02d}" for n in range(int(inici), int(final) + 1))
    ids.update(re.findall(r"\b[A-Z]+-\d+\b", text))
    return ids


def _declarats_a_tasques_acabades(prefix):
    """Identificadors `prefix-NN` citats a `Req:` de les tasques marcades `[x]`."""
    ids = set()
    for linia in re.findall(r"^- \[x\] Tasca .*$", TASQUES, re.M):
        req = linia.split("— Req:")[1].split("— Depèn de:")[0]
        ids |= {i for i in _expandir(req) if i.startswith(prefix + "-")}
    return sorted(ids)


def _identificadors(prefix):
    """Identificadors definits a l'especificació, p. ex. `GS-05` (una línia `- GS-05 [v..`)."""
    return sorted(set(re.findall(rf"^- ({prefix}-\d+) \[v", ESPECIFICACIO, re.M)))


def test_l_especificacio_defineix_com_a_minim_els_elements_de_la_v1():
    """Sanitat: la v1.0 té 7 US, 19 RF, 6 RNF i 23 escenaris, i la resta només creix."""
    assert len(_identificadors("US")) >= 7
    assert len(_identificadors("RF")) >= 19
    assert len(_identificadors("RNF")) >= 6
    assert len(_identificadors("GS")) >= 23


@pytest.mark.parametrize("escenari", _declarats_a_tasques_acabades("GS"))
def test_cada_escenari_gherkin_te_un_test_amb_el_seu_identificador(escenari):
    """Cada `GS-NN` té algun test anomenat `test_gs_NN_...`."""
    nom = "test_" + escenari.lower().replace("-", "_") + "_"
    assert nom in CODI_TESTS


@pytest.mark.parametrize(
    "requisit",
    _declarats_a_tasques_acabades("RF") + _declarats_a_tasques_acabades("RNF"),
)
def test_cada_requisit_es_cita_en_algun_test(requisit):
    """Cada `RF-NN` o `RNF-NN` d'una tasca acabada es cita al docstring d'algun test."""
    assert re.search(rf"\b{requisit}\b", CODI_TESTS)


@pytest.mark.parametrize("historia", _identificadors("US"))
def test_cada_historia_d_usuari_apareix_a_la_matriu_de_tracabilitat(historia):
    """Cada `US-NN` té una fila a la matriu amb requisits, escenaris i tasques."""
    fila = re.search(rf"^\| {historia} \|.*$", ESPECIFICACIO, re.M)
    assert fila, f"{historia} no és a la matriu"
    assert len([cel for cel in fila.group(0).split("|") if cel.strip()]) == 4


@pytest.mark.parametrize("escenari", _identificadors("GS"))
def test_cada_escenari_verifica_algun_requisit(escenari):
    """Cada escenari declara `(verifica RF-.. / RNF-..)` a l'especificació."""
    capcalera = re.search(rf"^- {escenari} \[v[^\n]*\(verifica ([^)]*)\)", ESPECIFICACIO, re.M)
    assert capcalera and re.search(r"R?NF?-\d+|RF-\d+", capcalera.group(1))


def test_cada_tasca_declara_requisits_i_dependencies():
    """Cada tasca té `Req:` i `Depèn de:` (format de TASKS.md)."""
    tasques = re.findall(r"^- \[[ /x]\] Tasca [\d.]+:.*$", TASQUES, re.M)
    assert tasques
    for tasca in tasques:
        assert "— Req:" in tasca and "— Depèn de:" in tasca, tasca[:40]
