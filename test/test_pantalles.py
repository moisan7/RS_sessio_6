"""Tests de les pantalles HTML: pàgina d'inici i pantalla de joc (GS-18, RF-18)."""

import re

import pytest


@pytest.fixture
def pagina(client):
    resposta = client.get("/")
    assert resposta.status_code == 200
    return resposta.get_data(as_text=True)


def test_gs_18_la_pagina_d_inici_te_el_boto_nova_partida(pagina):
    """GS-18 (RF-18): la pàgina d'inici ofereix el botó «Nova partida»."""
    assert 'id="btn-nova-partida"' in pagina
    assert "Nova partida" in pagina


def test_gs_18_la_pantalla_de_joc_te_el_reproductor_de_cinc_segments(pagina):
    """GS-18 (RF-18): la línia de temps té els segments d'1, 2, 4, 8 i 16 s."""
    assert 'id="btn-reproduir"' in pagina
    durades = re.findall(r'class="segment[^"]*" data-durada="(\d+)"', pagina)
    assert durades == ["1", "2", "4", "8", "16"]


def test_gs_18_l_indicador_d_intent_comença_a_intent_1_de_5(pagina):
    """GS-18 (RF-18): l'indicador mostra `Intent 1 / 5`."""
    assert re.search(r'id="indicador-intent">\s*Intent 1 / 5\s*<', pagina)


def test_gs_18_la_pantalla_de_joc_te_historial_cerca_i_botons(pagina):
    """GS-18 (RF-18): historial, camp de cerca i botons «Saltar» i «Enviar»."""
    assert 'id="historial"' in pagina
    assert 'id="cerca"' in pagina
    assert 'id="suggeriments"' in pagina
    assert re.search(r'id="btn-saltar".*?Saltar', pagina, re.S)
    assert re.search(r'id="btn-enviar".*?Enviar', pagina, re.S)


def test_la_pagina_mostra_els_punts_de_cada_intent(pagina):
    """RF-13, RF-18: la presentació llista 1 s a 1000 punts fins a 16 s a 200."""
    for durada, punts in [(1, 1000), (2, 800), (4, 600), (8, 400), (16, 200)]:
        assert re.search(rf"{durada} s</span><span[^>]*>{punts}<", pagina)


def test_la_pantalla_de_joc_comença_amagada(pagina):
    """RF-18: la pantalla de joc només es mostra quan es crea la partida."""
    assert re.search(r'<section id="pantalla-joc"[^>]*\bhidden\b', pagina)


@pytest.mark.parametrize("ruta", ["css/estil.css", "js/joc.js", "js/cercador.js"])
def test_els_recursos_estatics_es_serveixen(client, ruta):
    """RF-18: l'estil i el JavaScript de la pantalla de joc estan disponibles."""
    assert client.get(f"/static/{ruta}").status_code == 200


def test_la_pagina_no_depen_de_recursos_externs(pagina, client):
    """RNF-01: l'aplicació funciona sense connexió; no es carrega res d'altres hosts."""
    css = client.get("/static/css/estil.css").get_data(as_text=True)
    js = client.get("/static/js/joc.js").get_data(as_text=True)
    for text in (pagina, css, js):
        assert not re.search(r'(src|href)="https?://', text)
        assert "url(http" not in text


@pytest.mark.parametrize("selector", ["filtre-genere", "filtre-decada", "filtre-artista", "filtre-nivell"])
def test_gs_34_la_pagina_d_inici_te_els_selectors_de_filtre(pagina, selector):
    """GS-34 (RF-27): gènere, dècada, artista i nivell, tots amb l'opció de no filtrar."""
    assert re.search(rf'<select id="{selector}"[^>]*>\s*<option value="">', pagina)


def test_gs_34_els_selectors_van_abans_del_boto_nova_partida(pagina):
    """GS-34 (RF-27): el jugador tria els filtres abans de començar."""
    assert pagina.index('id="filtres"') < pagina.index('id="btn-nova-partida"')
    for selector in ("filtre-genere", "filtre-decada", "filtre-artista", "filtre-nivell"):
        assert pagina.index(f'id="{selector}"') < pagina.index('id="btn-nova-partida"')


def test_gs_34_el_selector_de_nivell_ofereix_els_tres_nivells(pagina):
    """GS-34 (RF-27): Recopilatori, Oient fidel i B-Sides amb el valor 1, 2 i 3."""
    nivells = re.findall(r'<option value="(\d)">([^<]+)</option>', pagina)
    assert nivells == [("1", "Recopilatori"), ("2", "Oient fidel"), ("3", "B-Sides")]


def test_gs_34_hi_ha_una_area_per_a_l_avis_de_filtres_sense_coincidencies(pagina):
    """GS-34 (RF-27): l'avís és un `role="alert"` que comença amagat."""
    assert re.search(r'<p id="avis-filtres"[^>]*role="alert"[^>]*\bhidden\b', pagina)


def test_gs_34_el_javascript_carrega_els_filtres_de_l_api(client):
    """RF-27: joc.js demana `/api/filtres` i envia els filtres en crear la partida."""
    js = client.get("/static/js/joc.js").get_data(as_text=True)

    assert '"/api/filtres"' in js
    assert 'enviarJson("/api/partides", opcions)' in js
    assert "mostrarAvisFiltres(error.message)" in js


@pytest.mark.parametrize("tipus, etiqueta", [("any", "Any"), ("album", "Àlbum"), ("artista", "Artista")])
def test_gs_35_la_pantalla_de_joc_te_un_boto_per_pista_amb_el_seu_cost(pagina, tipus, etiqueta):
    """GS-35 (RF-28): «Any», «Àlbum» i «Artista», cadascun amb −100."""
    assert re.search(
        rf'id="btn-pista-{tipus}"[^>]*data-tipus="{tipus}">\s*{etiqueta}\s*<span[^>]*>−100</span>', pagina
    )


def test_gs_35_hi_ha_una_area_per_a_les_pistes_demanades(pagina):
    """GS-35 (RF-28): una llista que s'actualitza (`aria-live`) amb els valors revelats."""
    assert re.search(r'<ul id="pistes-demanades"[^>]*aria-live="polite"', pagina)


def test_gs_35_les_pistes_no_porten_cap_valor_de_la_solucio_a_la_pagina(pagina):
    """RNF-05: la pàgina és estàtica; els valors venen de l'API només si es demanen."""
    assert "Stayin" not in pagina and "1977" not in pagina


def test_gs_35_el_javascript_demana_la_pista_i_pinta_l_estat(client):
    """RF-28: joc.js envia el tipus a `/pistes` i deshabilita els botons no disponibles."""
    js = client.get("/static/js/joc.js").get_data(as_text=True)

    assert "/pistes`, { tipus }" in js
    assert "pistes_disponibles.includes" in js
    assert "boto.disabled = !disponible" in js


@pytest.mark.parametrize(
    "identificador, nom, text",
    [("mode-aleatori", "fragment_aleatori", "Fragment aleatori"), ("mode-rewind", "rewind", "Rewind")],
)
def test_gs_43_la_pagina_d_inici_te_les_caselles_de_mode_desmarcades(pagina, identificador, nom, text):
    """GS-43 (RF-33): «Fragment aleatori» i «Rewind», sense cap atribut `checked`."""
    casella = re.search(rf'<input type="checkbox" id="{identificador}" name="{nom}"([^>]*)>', pagina)

    assert casella is not None
    assert "checked" not in casella.group(1)
    assert text in pagina


def test_gs_43_les_caselles_van_abans_del_boto_nova_partida(pagina):
    """GS-43 (RF-33): el jugador tria els modes abans de començar."""
    inici = pagina.index('id="btn-nova-partida"')
    assert pagina.index('id="mode-aleatori"') < inici
    assert pagina.index('id="mode-rewind"') < inici


def test_gs_43_el_javascript_envia_els_modes_marcats(client):
    """RF-33: joc.js afegeix `fragment_aleatori` i `rewind` al cos de creació només si estan marcats."""
    js = client.get("/static/js/joc.js").get_data(as_text=True)

    assert '"mode-aleatori": "fragment_aleatori"' in js
    assert '"mode-rewind": "rewind"' in js
    assert "if ($(casella).checked) cos[mode] = true;" in js


def test_gs_44_hi_ha_una_etiqueta_per_a_cada_mode_amagada_per_defecte(pagina):
    """GS-44 (RF-34): «Fragment aleatori» i «Rewind» existeixen però es mostren només si el mode és actiu."""
    assert re.search(r'<li id="etiqueta-aleatori"[^>]*\bhidden\b[^>]*>Fragment aleatori</li>', pagina)
    assert re.search(r'<li id="etiqueta-rewind"[^>]*\bhidden\b[^>]*>Rewind</li>', pagina)


def test_gs_44_el_reproductor_calcula_l_inici_i_inverteix_el_fragment(client):
    """GS-44 (RF-34, RF-06): inici = desplaçament · màx(0, durada − 16) i còpia invertida amb Rewind."""
    js = client.get("/static/js/joc.js").get_data(as_text=True)

    assert "partida.desplacament * Math.max(0, buffer.duration - DURADA_MAXIMA)" in js
    assert "font.start(0, inici, estat.durada)" in js
    assert "fragmentInvertit(estat.context, estat.buffer, inici, estat.durada)" in js
    assert ".reverse()" in js
    assert 'hidden = !partida.fragment_aleatori' in js
    assert 'hidden = !partida.rewind' in js


def test_gs_44_el_mode_normal_continua_tallant_el_fragment_amb_start(client):
    """RF-06: sense Rewind el tall exacte segueix fent-se amb `start(0, inici, durada)`."""
    js = client.get("/static/js/joc.js").get_data(as_text=True)

    assert js.count("font.start(") == 2  # amb Rewind sense arguments; sense Rewind amb inici i durada


def test_gs_48_nova_canco_reutilitza_els_filtres_i_els_modes_de_l_ultima_partida(client):
    """GS-48 (RF-19, RF-20, RF-29): joc.js desa les opcions en crear i les reenvia des de «Nova cançó»."""
    js = client.get("/static/js/joc.js").get_data(as_text=True)

    assert 'sessionStorage.setItem(CLAU_OPCIONS, JSON.stringify(opcions))' in js
    assert "novaPartida({ reproduirAlInici: false, opcions: ultimesOpcions() })" in js
    assert "JSON.parse(sessionStorage.getItem(CLAU_OPCIONS))" in js


def test_gs_48_el_boto_nova_canco_apunta_a_l_inici_amb_nova(client, nova_partida):
    """GS-48 (RF-19): el botó duu a `/?nova=1`, on joc.js recupera les opcions."""
    identificador = nova_partida(canco_id=3, estat="guanyada", punts=1000)

    pagina = client.get(f"/resultat/{identificador}").get_data(as_text=True)

    assert 'id="btn-nova-canco" href="/?nova=1"' in pagina
