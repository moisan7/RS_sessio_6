# AGENTS.md — Directives per a l'agent de programació

## Entorn i Stack Tècnic
- Llenguatge: Python 3.11+ (biblioteca estàndard, `flask` per al servidor i `pytest` per als tests).
- Backend: Flask amb Blueprint i fàbrica `create_app(config)`.
- Persistència: base de dades SQLite3 (`data/song.db`) amb el mòdul `sqlite3` de l'estàndard.
- Frontend: HTML5, CSS3 i JavaScript (Vanilla) servits per Flask; l'àudio es tracta amb la Web Audio API.
- Estructura: `src/` (codi), `test/` (tests), `tools/` (eina que genera el catàleg), `data/` (dades), `media/cancons/` (àudio MP3 o M4A, fora de Git), `docs/img/` (imatges del README).

## Comandes de Desenvolupament
- Entorn virtual (Windows): `uv venv .venv && uv pip install --python .venv/Scripts/python.exe -r requirements.txt` (alternativa: `python -m venv .venv`)
- Carregar el catàleg: `.venv/Scripts/python src/cataleg.py carregar`
- Executar aplicació: `.venv/Scripts/python src/app.py` (URL: `http://127.0.0.1:5000`)
- Executar tots els tests: `.venv/Scripts/python -m pytest test`
- Executar test únic: `.venv/Scripts/python -m pytest test/test_joc.py`

## Convencions de Codi
- Estil: PEP8, línies de 88 caràcters com a màxim.
- Idioma del codi, comentaris i missatges: Català (mantenir consistència en noms de variables).
- Capes: `joc.py` conté les regles pures (sense Flask ni disc); `rutes.py` només tradueix HTTP; `db.py` és l'únic mòdul que escriu SQL.
- Cada funció pública porta un docstring breu que cita el requisit (`RF-xx`) que implementa.
- Els tests no han de tocar mai el `data/song.db` real: usen una base de dades temporal i àudios WAV generats.
- Cada test porta l'ID de l'escenari a `SPECIFICATIONS.md`, per exemple `test_gs_05_...`, i cita el requisit al docstring.
- L'aleatorietat és injectable (`random.Random` a la configuració) perquè els tests siguin deterministes.

## Regles de Gestió de Tasques (`TASKS.md`)
1. Llegeix `TASKS.md` i identifica la següent tasca amb estat `[ ]`.
2. Canvia l'estat de la tasca actual a `[/]` abans d'iniciar la codificació.
3. Executa ÚNICAMENT una sola tasca per torn.
4. Verifica que el codi compleixi els requisits i escenaris Gherkin de `SPECIFICATIONS.md`.
5. Quan estigui completada i verificada, canvia l'estat a `[x]`.
6. Atura't i demana confirmació a l'usuari abans de fer el commit i de passar a la següent tasca.

## Regles de Git
- Un commit per cada tasca finalitzada, amb el canvi a `[x]` de `TASKS.md` inclòs.
- Format del missatge: `feat(T1.4): descripció breu (RF-05)`; també `test(...)`, `docs(...)`.
- Els canvis a `SPECIFICATIONS.md` i a `AGENTS.md` van en commits propis, abans del codi que els implementa.
- Al tancar un sprint: `git commit -m 'feat: Iteracio inicial completada'`, `'feat: Iteracio 2 completada'` o `'feat: Iteracio 3 completada'`.
- Mai facis `git push` sense la confirmació de l'usuari.

## Restriccions de Desenvolupament
- No instal·lis llibreries externes no autoritzades (només `flask` i `pytest`).
- Només es pot modificar `src/`, `test/`, `tools/`, `data/cataleg.csv`, `data/font_cataleg.csv`, `data/anys_originals.csv`, `docs/img/` i els fitxers `AGENTS.md`, `SPECIFICATIONS.md`, `TASKS.md`, `README.md`, `repositori.txt` i `instruccions.txt`.
- Mai modifiquis `requirements.txt` ni el contingut de `media/cancons/`.
- Mai ometis, esborris ni desactivis un test que falla per fer-lo passar: corregeix el codi.
- Mai enviïs al client el títol, l'artista, l'àlbum, l'any ni el fitxer de la cançó secreta mentre la partida és en curs.
- Mai facis commit de fitxers d'àudio, de `data/song.db`, de `.venv/` ni de fitxers generats (`__pycache__/`, `.pytest_cache/`).
