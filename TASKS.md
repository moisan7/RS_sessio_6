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
- [x] Tasca 1.10: Completar i revisar els tests d'integració GS-01..GS-23 (incloent-hi el catàleg de 100 cançons i el format d'errors) i executar la regressió (`.venv/Scripts/python -m pytest test`). — Req: GS-01..GS-23, RNF-01..RNF-06 — Depèn de: 1.9

## Increment 2: Filtres, nivells de dificultat i pistes

Objectiu: Permetre triar el tipus de cançons de la partida (gènere, dècada, artista i nivell de dificultat) i demanar pistes a canvi de punts, mantenint compatible la base de dades de la v1.0.

### Tasques d'Execució:

- [x] Tasca 2.1: Ampliar l'esquema (`filtre_*` a `partida`, taula `pista_usada`) amb una migració idempotent a `db.inicialitzar`, amb tests que parteixen d'una base de dades de la v1.0. — Req: RNF-07, GS-37 — Depèn de: 1.10
- [x] Tasca 2.2: Ampliar les regles pures de `src/joc.py` (`filtrar_cancons`, validació de filtres, `punts_intent` i `avaluar_intent` amb pistes), amb tests unitaris. — Req: RF-13, RF-20, RF-22, GS-24, GS-25, GS-27, GS-33 — Depèn de: 2.1
- [x] Tasca 2.3: Aplicar els filtres a `POST /api/partides` i guardar-los a la partida, amb errors 409 i 400, i tests. — Req: RF-20, RF-21, RF-22, RNF-03, GS-24, GS-25, GS-26, GS-27 — Depèn de: 2.1, 2.2
- [x] Tasca 2.4: Implementar `GET /api/filtres`, amb tests. — Req: RF-23, GS-28 — Depèn de: 2.1
- [x] Tasca 2.5: Implementar `POST /api/partides/<id>/pistes` (cost, repetició, bloqueig de l'artista), ampliar `GET /api/partides/<id>` amb `filtres`, `pistes` i `pistes_disponibles`, i la puntuació amb pistes, amb tests. — Req: RF-13, RF-14, RF-15, RF-16, RF-24, RF-25, RF-26, RNF-05, GS-29, GS-30, GS-31, GS-32, GS-33 — Depèn de: 2.2, 2.3
- [x] Tasca 2.6: Crear els selectors de filtres a la pàgina d'inici (plantilla, CSS i `joc.js`), amb avís de filtres sense coincidències i tests de plantilla. — Req: RF-27, GS-34 — Depèn de: 2.3, 2.4
- [x] Tasca 2.7: Crear els botons de pista a la pantalla de joc i mostrar les pistes usades a la pantalla de resultat, amb tests de plantilla. — Req: RF-28, RF-19, GS-35, GS-36 — Depèn de: 2.5, 2.6
- [x] Tasca 2.8: Completar els tests d'integració GS-24..GS-37, executar la regressió completa i l'auditoria de traçabilitat. — Req: GS-01..GS-37, RNF-01..RNF-07 — Depèn de: 2.7

## Increment 3: Fragment aleatori i mode Rewind

Objectiu: Afegir dos modes de joc opcionals, el fragment que comença en un punt aleatori de la cançó i el fragment reproduït al revés, sense alterar les regles de durada ni de puntuació.

### Tasques d'Execució:

- [x] Tasca 3.1: Ampliar l'esquema (`fragment_aleatori`, `desplacament` i `rewind` a `partida`) amb la migració des de la v2.0, amb tests que parteixen d'una base de dades de la v2.0. — Req: RNF-07, GS-45 — Depèn de: 2.8
- [x] Tasca 3.2: Ampliar `src/joc.py` amb la validació dels modes i el càlcul del desplaçament aleatori, amb tests unitaris. — Req: RF-29, RF-30, RF-31, GS-38, GS-39, GS-40 — Depèn de: 3.1
- [x] Tasca 3.3: Acceptar els modes a `POST /api/partides`, guardar-los i exposar-los a `GET /api/partides/<id>`, amb tests. — Req: RF-16, RF-29, RF-30, RF-31, RF-32, GS-38, GS-39, GS-40, GS-41, GS-42 — Depèn de: 3.1, 3.2
- [x] Tasca 3.4: Afegir les caselles «Fragment aleatori» i «Rewind» a la pàgina d'inici i enviar-les en crear la partida, amb tests de plantilla. — Req: RF-33, GS-43 — Depèn de: 3.3
- [x] Tasca 3.5: Reproduir el fragment amb el desplaçament i invertit segons el mode (Web Audio) i mostrar les etiquetes de mode a la pantalla de joc, amb tests de plantilla. — Req: RF-06, RF-34, GS-44 — Depèn de: 3.4
- [x] Tasca 3.6: Completar els tests d'integració GS-38..GS-45, executar la regressió completa i l'auditoria de traçabilitat. — Req: GS-01..GS-45, RNF-01..RNF-07 — Depèn de: 3.5

## Increment 4: Catàleg real i gèneres múltiples

Objectiu: Carregar el catàleg real de cançons del grup, en què algunes cançons pertanyen a diversos estils (separats per « / »), i fer que els filtres els tractin com a gèneres individuals.

### Tasques d'Execució:

- [x] Tasca 4.1: Ampliar `src/joc.py` perquè `filtrar_cancons` accepti qualsevol dels gèneres d'una cançó i `opcions_de_filtres` llisti els gèneres individuals, amb tests unitaris i d'API. — Req: RF-20, RF-23, RF-35, GS-46, GS-47 — Depèn de: 3.6
- [x] Tasca 4.2: Crear l'eina `tools/construir_cataleg.py`, que genera `data/cataleg.csv` a partir del full del grup i de les etiquetes dels àudios, amb tests de les regles de conversió. — Req: RF-02, RF-03 — Depèn de: 4.1
- [x] Tasca 4.3: Generar i versionar `data/cataleg.csv` amb el catàleg real, comprovar-ne el format amb un test i executar la regressió completa i l'auditoria de traçabilitat. — Req: RF-02, RF-04, GS-46, GS-47, RNF-01..RNF-07 — Depèn de: 4.2
- [x] Tasca 4.4: Fer que `tools/construir_cataleg.py` prengui l'àlbum i l'any del full del grup quan hi són (columnes `Àlbum` i `Any`), deixant les etiquetes dels àudios i la taula d'anys només per a les cançons que no els portin, i regenerar `data/cataleg.csv`. — Req: RF-02, RF-04 — Depèn de: 4.3
- [ ] Tasca 4.5: Corregir el botó «Nova cançó» perquè la nova partida mantingui els filtres i els modes de l'anterior (`joc.js`), amb tests i una prova a Edge. — Req: RF-19, RF-20, RF-29, GS-48 — Depèn de: 4.4
