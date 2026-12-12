<div align="center">

# 🎵 Song in a Second

**Endevina la cançó escoltant-ne només 1 segon. Cada error, el fragment es duplica.**

![Python](https://img.shields.io/badge/Python-3.11%2B-3B2F8F?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-backend-0FA3A3?logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite3-dades-F5A623?logo=sqlite&logoColor=white)
![pytest](https://img.shields.io/badge/tests-490%20pytest-F25C54?logo=pytest&logoColor=white)
![SDD](https://img.shields.io/badge/m%C3%A8tode-Spec--Driven%20Development-1F1B3A)

Pràctica de **Requisits del Software** · Sessió 6 · UAB · Grup `SSD_422_1`

<img src="docs/img/05_joc_mig.png" alt="Pantalla de joc a l'intent 3, amb pistes i historial" width="520">

</div>

---

## 🎮 Com es juga

Hi ha una cançó secreta i **5 intents**. Comences escoltant-ne només **1 segon**; cada error o torn saltat **duplica** el fragment. Com abans l'endevinis, més punts.

| Intent | 1 | 2 | 3 | 4 | 5 |
|:------:|:-:|:-:|:-:|:-:|:-:|
| ⏱️ Fragment | 1 s | 2 s | 4 s | 8 s | 16 s |
| ⭐ Punts si encertes | 1 000 | 800 | 600 | 400 | 200 |

- 🔍 Escrius part del títol o de l'artista i el cercador et suggereix cançons (amb o sense accents).
- ⏭️ **Saltar** consumeix un intent sense respondre, però t'allarga el fragment.
- ❌ Si falles el cinquè intent, la partida es perd (0 punts) i es revela la cançó.
- 🔒 La solució **mai** surt del servidor mentre jugues: ni el títol, ni el nom del fitxer d'àudio.

### 🎛️ Filtres, nivells, pistes i modes

| | Què fa |
|---|---|
| 🎚️ **Filtres** | Tria gènere, dècada i artista abans de començar. Es poden combinar. |
| 🏅 **Nivell** | *Recopilatori* (els èxits), *Oient fidel* (afegeix cançons menys conegudes) o *B-Sides* (tot el catàleg). |
| 💡 **Pistes** | Any, àlbum o artista, a **−100 punts** cadascuna. Amb el filtre d'artista no es pot demanar la de l'artista. |
| 🎲 **Fragment aleatori** | El fragment no comença al principi, sinó en un punt triat a l'atzar. |
| ⏪ **Rewind** | El fragment se sent **al revés**. |

## 📸 Captures

<table>
  <tr>
    <td align="center"><img src="docs/img/01_inici.png" width="260"><br><sub>Inici amb filtres</sub></td>
    <td align="center"><img src="docs/img/04_cerca.png" width="260"><br><sub>Cercador amb suggeriments</sub></td>
    <td align="center"><img src="docs/img/07_resultat_guanyada.png" width="260"><br><sub>Resultat d'una partida guanyada</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/08_inici_modes.png" width="260"><br><sub>Modes de joc</sub></td>
    <td align="center"><img src="docs/img/09_joc_modes.png" width="260"><br><sub>Partida amb Rewind i fragment aleatori</sub></td>
    <td align="center"><img src="docs/img/06_joc_mobil.png" width="130"><br><sub>Adaptada al mòbil</sub></td>
  </tr>
</table>

## 🚀 Posada en marxa

Cal Python 3.11 o superior. La biblioteca estàndard, Flask i pytest són les úniques dependències.

**Windows (PowerShell o Git Bash)**

```bash
uv venv .venv                      # o: python -m venv .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt
.venv/Scripts/python src/cataleg.py carregar     # carrega data/cataleg.csv
.venv/Scripts/python src/app.py                  # http://127.0.0.1:5000
```

**Linux / macOS**

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python src/cataleg.py carregar
.venv/bin/python src/app.py
```

Els fitxers d'àudio han d'estar a `media/cancons/` abans de carregar el catàleg.

### 🎶 Afegir cançons

Els fitxers `.mp3` i `.m4a` van a `media/cancons/` (la carpeta és fora de Git). Cada cançó es descriu en una fila de `data/cataleg.csv`:

```csv
titol,artista,album,any,genere,dificultat,fitxer
Bohemian Rhapsody,Queen,A Night at the Opera,1975,Rock,1,bohemian_rhapsody.mp3
```

`dificultat` és el nivell de l'artista per a l'oient: 1 *Recopilatori*, 2 *Oient fidel*, 3 *B-Sides*. Una cançó pot tenir diversos gèneres separats per ` / ` (per exemple, `Funk / Soul`) i surt a cadascun d'ells als filtres. El fitxer pot portar BOM i separar els camps amb comes o punts i coma. Si falta un fitxer o una dada és invàlida, la càrrega es rebutja i la base de dades no canvia.

## 🧪 Tests

```bash
.venv/Scripts/python -m pytest test      # Linux/macOS: .venv/bin/python -m pytest test
```

Més de 450 proves. Cada test porta l'ID de l'escenari Gherkin que verifica (`test_gs_05_...`) i el requisit al docstring; un test d'auditoria llegeix `SPECIFICATIONS.md` i `TASKS.md` i comprova que tot el que una tasca acabada declara té prova. Els tests mai toquen la base de dades real.

## 🗂️ Estructura del projecte

```text
src/
├── app.py          fàbrica Flask i punt d'entrada
├── rutes.py        pàgines i API JSON (només tradueix HTTP)
├── joc.py          regles pures: fragments, puntuació, filtres, pistes i modes
├── db.py           l'únic mòdul que escriu SQL; inclou la migració de la BD
├── esquema.sql     taules del model de dades
├── cataleg.py      càrrega i validació del catàleg des del CSV
├── models.py       dataclasses i errors del domini
├── templates/      pantalles HTML
└── static/         CSS i JavaScript (Web Audio, cercador)
test/               tests pytest, un o més per escenari Gherkin
data/cataleg.csv    catàleg de cançons (92, generat amb tools/construir_cataleg.py)
tools/              eina que genera el catàleg des del full del grup i els àudios
media/cancons/      àudio MP3 o M4A (no es versionen)
docs/img/           captures d'aquest README
```

### 🔌 API

| Mètode i ruta | Fa |
|---|---|
| `POST /api/partides` | Crea una partida (filtres i modes opcionals al cos) |
| `GET /api/partides/<id>` | Estat de la partida; la solució només si ha acabat |
| `GET /api/partides/<id>/audio` | Àudio de la solució, sense revelar-ne el nom |
| `POST /api/partides/<id>/intents` | Envia una cançó com a resposta |
| `POST /api/partides/<id>/salts` | Salta el torn |
| `POST /api/partides/<id>/pistes` | Demana una pista (−100 punts) |
| `GET /api/cancons?q=` | Suggeriments del cercador |
| `GET /api/filtres` | Gèneres, dècades, artistes i nivells disponibles |

### 🧬 Model de dades

```mermaid
classDiagram
    class Canco {
        +int id
        +string titol
        +string artista
        +string album
        +int any
        +string genere
        +int dificultat
        +string fitxer
    }
    class Partida {
        +int id
        +int canco_id
        +string estat
        +int punts
        +bool fragment_aleatori
        +float desplacament
        +bool rewind
    }
    class Intent {
        +int numero
        +string tipus
        +int canco_resposta_id
    }
    class PistaUsada {
        +string tipus
    }
    Canco "1" --> "0..*" Partida : és la solució de
    Partida "1" *-- "0..5" Intent : registra
    Partida "1" *-- "0..3" PistaUsada : demana
    Canco "0..1" <-- "0..*" Intent : és la resposta de
```

El model complet, els diagrames de seqüència i d'estats són a [`SPECIFICATIONS.md`](SPECIFICATIONS.md).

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

Cada tasca és un commit (`feat(T2.5): …`), els canvis d'especificació van en un commit propi abans del codi que els implementa, i cada iteració es tanca amb un commit `feat: Iteracio N completada`.

| Versió | Iteració | Contingut | Estat |
|:------:|----------|-----------|:-----:|
| v1.0 | 1 · MVP | Catàleg, partida, fragments, cercador, intents, puntuació, resultat | ✅ |
| v2.0 | 2 | Filtres, nivells de dificultat i pistes amb penalització | ✅ |
| v3.0 | 3 | Fragment aleatori i mode Rewind | ✅ |
| v3.1 | 4 | Catàleg real de 92 cançons i cançons amb diversos gèneres | ✅ |

## 👥 Autors

- López Sergi — 1748724
- Sánchez Moisés — 1603611

Departament de Ciències de la Computació · Universitat Autònoma de Barcelona · Curs 2026-2027
