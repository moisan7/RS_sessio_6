# TASKS.md - Song in a Second

Estats: `[ ]` pendent · `[/]` en procés · `[x]` completada.
Format: `Tasca X.Y: <entregable únic> — Req: <IDs> — Depèn de: <tasques>`.

## Increment 1: MVP - Nucli jugable

Objectiu: Tenir una versió web jugable de punta a punta: càrrega del catàleg, partida amb fragments creixents, cercador, intents, puntuació i pantalla de resultat.

### Tasques d'Execució:

- [x] Tasca 1.0: Crear el `README.md` inicial (presentació, regles del joc, instal·lació i flux SDD). — Req: lliurament de l'enunciat — Depèn de: cap
- [x] Tasca 1.1: Crear l'esquema SQLite (`src/esquema.sql`) i el mòdul `src/db.py` (connexió, creació de `data/song.db` si no existeix), amb tests. — Req: RF-01, RNF-02 — Depèn de: 1.0
- [x] Tasca 1.2: Implementar els models (`src/models.py`) i el carregador de catàleg `src/cataleg.py` (comandament `carregar`, validació del CSV), amb tests. — Req: RF-02, RF-03, RF-04, RNF-04, GS-16, GS-17, GS-20 — Depèn de: 1.1
- [x] Tasca 1.3: Implementar les regles pures a `src/joc.py` (`durada_fragment`, `punts_intent`, `avaluar_intent`), amb tests unitaris. — Req: RF-07, RF-09, RF-10, RF-12, RF-13, GS-02, GS-06 — Depèn de: 1.1
- [x] Tasca 1.4: Implementar la fàbrica `create_app` (`src/app.py`) i les rutes `POST /api/partides` i `GET /api/partides/<id>`, amb errors JSON, i tests. — Req: RF-05, RF-15, RF-16, RNF-03, RNF-05, GS-01, GS-11, GS-12, GS-13, GS-23 — Depèn de: 1.2, 1.3
- [x] Tasca 1.5: Implementar `GET /api/partides/<id>/audio` amb tests (WAV generat). — Req: RF-06, GS-15 — Depèn de: 1.4
- [x] Tasca 1.6: Implementar `POST /api/partides/<id>/intents` i `POST /api/partides/<id>/salts` (encert, error, salt, partida perduda i partida acabada), amb tests. — Req: RF-09, RF-10, RF-11, RF-12, RF-13, RF-14, RF-17, GS-05, GS-07, GS-08, GS-09, GS-10, GS-14 — Depèn de: 1.4
- [x] Tasca 1.7: Implementar `GET /api/cancons?q=` (cerca sense majúscules ni accents, màxim 8 resultats), amb tests. — Req: RF-08, GS-03, GS-04 — Depèn de: 1.2
- [x] Tasca 1.8: Crear la pàgina d'inici i la pantalla de joc (plantilles, `estil.css`, `joc.js` amb Web Audio i `cercador.js`), amb tests de plantilla. — Req: RF-18, RF-06, RF-07, RF-08, GS-18 — Depèn de: 1.5, 1.6, 1.7
- [x] Tasca 1.9: Crear la pantalla de resultat (`resultat.html`) i el seu flux de «Nova cançó», amb tests. — Req: RF-19, GS-19 — Depèn de: 1.8
- [ ] Tasca 1.10: Completar i revisar els tests d'integració GS-01..GS-23 (incloent-hi el catàleg de 100 cançons i el format d'errors) i executar la regressió (`.venv/Scripts/python -m pytest test`). — Req: GS-01..GS-23, RNF-01..RNF-06 — Depèn de: 1.9
