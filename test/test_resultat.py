"""Tests de la pantalla de resultat: GS-19 (RF-19)."""

import pytest

import db


def test_gs_19_resultat_d_una_partida_guanyada(client, nova_partida):
    """GS-19 (RF-19): `Correcte!`, la cançó, 800 punts i el botó «Nova cançó»."""
    partida_id = nova_partida(
        intents=[("resposta", 1), ("resposta", 3)], estat="guanyada", punts=800
    )

    resposta = client.get(f"/resultat/{partida_id}")

    assert resposta.status_code == 200
    pagina = resposta.get_data(as_text=True)
    assert "Correcte!" in pagina
    assert "Stayin&#39; Alive" in pagina
    assert "Bee Gees" in pagina
    assert "Saturday Night Fever · 1977" in pagina
    assert "800 punts" in pagina
    assert 'id="btn-nova-canco"' in pagina
    assert "Nova cançó" in pagina
    assert "Has encertat a l'intent 2 de 5." in pagina


def test_gs_19_resultat_d_una_partida_perduda(client, nova_partida):
    """GS-19 (RF-19): `Partida perduda`, la cançó revelada i 0 punts."""
    partida_id = nova_partida(intents=[("salt", None)] * 5, estat="perduda")

    pagina = client.get(f"/resultat/{partida_id}").get_data(as_text=True)

    assert "Partida perduda" in pagina
    assert "Correcte!" not in pagina
    assert "Stayin&#39; Alive" in pagina
    assert "0 punts" in pagina
    assert "Has esgotat els 5 intents." in pagina


def test_gs_19_el_resultat_permet_escoltar_la_canco_sencera(client, nova_partida):
    """RF-06, RF-19: el reproductor del resultat apunta a l'àudio de la partida."""
    partida_id = nova_partida(estat="guanyada", punts=1000)

    pagina = client.get(f"/resultat/{partida_id}").get_data(as_text=True)

    assert f'src="/api/partides/{partida_id}/audio"' in pagina


def test_gs_19_el_boto_nova_canco_porta_a_l_inici_amb_una_partida_nova(client, nova_partida):
    """RF-19: «Nova cançó» obre l'inici amb el paràmetre que arrenca una partida."""
    partida_id = nova_partida(estat="guanyada", punts=1000)

    pagina = client.get(f"/resultat/{partida_id}").get_data(as_text=True)

    assert 'href="/?nova=1"' in pagina


def test_gs_19_les_dades_de_la_canco_s_escapen_com_a_html(app, client, nova_partida):
    """RF-19: un títol amb HTML es mostra com a text i no s'executa."""
    connexio = db.connectar(app.config["BASE_DADES"])
    with connexio:
        connexio.execute("UPDATE canco SET titol = '<script>alert(1)</script>' WHERE id = 3")
    connexio.close()
    partida_id = nova_partida(estat="guanyada", punts=1000)

    pagina = client.get(f"/resultat/{partida_id}").get_data(as_text=True)

    assert "<script>alert(1)</script>" not in pagina
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in pagina


def test_una_partida_en_curs_no_te_resultat_i_torna_al_joc(client, nova_partida):
    """RF-19, RNF-05: no es pot veure la cançó d'una partida en curs."""
    partida_id = nova_partida()

    resposta = client.get(f"/resultat/{partida_id}")

    assert resposta.status_code == 302
    assert resposta.headers["Location"] == f"/#partida={partida_id}"
    assert "Stayin" not in resposta.get_data(as_text=True)


def test_una_partida_inexistent_porta_a_l_inici(client):
    """RF-15, RF-19: sense partida, la pantalla de resultat redirigeix a l'inici."""
    resposta = client.get("/resultat/99")

    assert resposta.status_code == 302
    assert resposta.headers["Location"] == "/"


def test_gs_36_el_resultat_mostra_les_pistes_usades_i_el_seu_cost(app, client, nova_partida):
    """GS-36 (RF-19): `Pistes usades: 2 (−200 punts)` en una partida guanyada amb 700 punts."""
    partida_id = nova_partida(intents=[("resposta", 3)], estat="guanyada", punts=700)
    connexio = db.connectar(app.config["BASE_DADES"])
    db.desar_pista(connexio, partida_id, "any")
    db.desar_pista(connexio, partida_id, "album")
    connexio.close()

    pagina = client.get(f"/resultat/{partida_id}").get_data(as_text=True)

    assert "Pistes usades: 2 (−200 punts)" in pagina
    assert "700 punts" in pagina


def test_gs_36_sense_pistes_el_resultat_no_en_parla(client, nova_partida):
    """RF-19: la línia de pistes només apareix si se n'ha demanat alguna."""
    partida_id = nova_partida(estat="guanyada", punts=1000)

    pagina = client.get(f"/resultat/{partida_id}").get_data(as_text=True)

    assert "Pistes usades" not in pagina
