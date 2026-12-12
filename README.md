<div align="center">

# 🎵 Song in a Second

**Endevina la cançó escoltant-ne només 1 segon. Cada error, el fragment es duplica.**

![Python](https://img.shields.io/badge/Python-3.11%2B-3B2F8F?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-backend-0FA3A3?logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite3-dades-F5A623?logo=sqlite&logoColor=white)
![pytest](https://img.shields.io/badge/tests-pytest-F25C54?logo=pytest&logoColor=white)
![SDD](https://img.shields.io/badge/m%C3%A8tode-Spec--Driven%20Development-1F1B3A)

Pràctica de **Requisits del Software** · Sessió 6 · UAB · Grup `SSD_422_1`

</div>

---

## 🎮 Com es juga

Hi ha una cançó secreta i **5 intents**. Comences escoltant-ne només **1 segon**; cada error o torn saltat **duplica** el fragment. Com abans l'endevinis, més punts.

| Intent | 1 | 2 | 3 | 4 | 5 |
|:------:|:-:|:-:|:-:|:-:|:-:|
| ⏱️ Fragment | 1 s | 2 s | 4 s | 8 s | 16 s |
| ⭐ Punts si encertes | 1 000 | 800 | 600 | 400 | 200 |

- 🔍 Escrius part del títol o de l'artista i el cercador et suggereix cançons.
- ⏭️ **Saltar** consumeix un intent sense respondre, però t'allarga el fragment.
- ❌ Si falles el cinquè intent, la partida es perd i es revela la cançó.

### 🎛️ Filtres, nivells, pistes i modes

- 🎚️ Abans de començar pots filtrar per **gènere**, **dècada** i **artista**.
- 🏅 Tria el **nivell**: *Recopilatori* (els èxits), *Oient fidel* (afegeix cançons menys conegudes) o *B-Sides* (tot el catàleg).
- 🎲 **Fragment aleatori**: el fragment no comença al principi de la cançó, sinó en un punt triat a l'atzar.
- ⏪ **Rewind**: el fragment se sent **al revés**.
- 💡 Una **pista** (any, àlbum o artista) et costa **100 punts**; amb el filtre d'artista no es pot demanar la de l'artista.

## 🚀 Posada en marxa

```bash
# 1. Entorn virtual i dependències
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 2. Afegeix els fitxers d'àudio (MP3 o M4A) a media/cancons/ i descriu-los a data/cataleg.csv
.venv/bin/python src/cataleg.py carregar

# 3. Arrenca l'aplicació i obre http://127.0.0.1:5000
.venv/bin/python src/app.py
```

> 🪟 A Windows, substitueix `.venv/bin/` per `.venv/Scripts/` (i `.venv/Scripts/python` per `.venv/Scripts/python.exe` si cal).

### 🎶 Afegir cançons

Els fitxers `.mp3` i `.m4a` van a `media/cancons/` (la carpeta és fora de Git). Cada cançó es descriu en una fila de `data/cataleg.csv`:

```csv
titol,artista,album,any,genere,dificultat,fitxer
Bohemian Rhapsody,Queen,A Night at the Opera,1975,Rock,1,bohemian_rhapsody.mp3
```

`dificultat` va d'1 (fàcil) a 3 (difícil). Si falta un fitxer o una dada és invàlida, la càrrega es rebutja i la base de dades no canvia.

## 🧪 Tests

```bash
.venv/bin/python -m pytest test
```

Cada test porta l'ID de l'escenari Gherkin que verifica (`test_gs_05_...`) i els tests mai toquen la base de dades real.

## 🗂️ Estructura del projecte

```text
src/
├── app.py          fàbrica Flask i punt d'entrada
├── rutes.py        pàgines i API JSON
├── joc.py          regles pures: fragments, puntuació, avaluació d'un intent
├── db.py           accés a SQLite
├── esquema.sql     taules del model de dades
├── cataleg.py      càrrega del catàleg des del CSV
├── models.py       dataclasses i errors del domini
├── templates/      pantalles HTML
└── static/         CSS i JavaScript (Web Audio, cercador)
test/               tests pytest, un per escenari Gherkin
data/cataleg.csv    catàleg de cançons
media/cancons/      àudio MP3 o M4A (no es versionen)
```

## 📐 Com s'ha construït: Spec-Driven Development

L'especificació és la font de veritat; el codi el genera un agent d'IA, una tasca cada cop.

```mermaid
flowchart LR
    A[AGENTS.md<br/>regles] --> G((Agent d'IA))
    S[SPECIFICATIONS.md<br/>què] --> G
    T[TASKS.md<br/>com] --> G
    G --> C[Codi + tests]
    C --> P{pytest}
    P -- verd --> K[Commit per tasca]
    P -- vermell --> G
    K --> T
```

| Fitxer | Resposta |
|--------|----------|
| [`AGENTS.md`](AGENTS.md) | En quin entorn i amb quines regles treballem? |
| [`SPECIFICATIONS.md`](SPECIFICATIONS.md) | Què ha de fer el sistema i quan és correcte? |
| [`TASKS.md`](TASKS.md) | Quines tasques concretes cal executar ara? |

| Versió | Iteració | Contingut | Estat |
|:------:|----------|-----------|:-----:|
| v1.0 | 1 · MVP | Catàleg, partida, fragments, cercador, intents, puntuació, resultat | ✅ |
| v2.0 | 2 | Filtres, nivells de dificultat i pistes amb penalització | ✅ |
| v3.0 | 3 | Fragment aleatori i mode Rewind | ✅ |

## 👥 Autors

- López Sergi — 1748724
- Sánchez Moisés — 1603611

Departament de Ciències de la Computació · Universitat Autònoma de Barcelona · Curs 2026-2027
