# SPECIFICATIONS.md — Sistema Song in a Second (v3.1)

## 0. Historial de versions
| Versió | Sprint | Canvis incorporats | Estat |
|--------|--------|--------------------|-------|
| v1.0 | Iteració 1 (MVP) | US-01..US-07; RF-01..RF-19 (catàleg amb àudio MP3 i M4A, partida, fragments d'àudio, cercador, intents, puntuació, pantalles); RNF-01..RNF-06; GS-01..GS-23; model de dades i diagrames de seqüència i d'estats. | completada |
| v2.0 | Iteració 2 | US-08..US-10; RF-20..RF-28 (filtres per gènere, dècada, artista i nivell, pistes de pagament); RNF-07; GS-24..GS-37; RF-13, RF-14, RF-16, RF-19 i RNF-05 ampliats; `PistaUsada` al model de dades i seqüència de les pistes. | completada |
| v3.0 | Iteració 3 | US-11, US-12; RF-29..RF-34 (fragment aleatori i mode Rewind); RNF-07 ampliat; GS-38..GS-45; atributs de mode a `Partida` i seqüència de reproducció del fragment. | completada |
| v3.1 | Iteració 4 | US-13; RF-35 (cançons amb diversos gèneres, per a un catàleg real); RF-20, RF-23 i RF-19 ampliats («Nova cançó» manté filtres i modes); GS-46..GS-48. | completada |

## 1. Visió General
Song in a Second és una aplicació web de tipus quiz musical: el jugador ha d'endevinar una cançó escoltant-ne inicialment només 1 segon. Disposa de 5 intents i, a cada error o torn saltat, la durada del fragment es duplica (1 s, 2 s, 4 s, 8 s i 16 s). La puntuació depèn de l'intent en què s'encerta. Les cançons són fitxers d'àudio (MP3 o M4A) emmagatzemats localment; les seves dades es guarden en una base de dades SQLite3.

La v1.0 va ser l'MVP (el nucli jugable). La v2.0 hi va afegir tres capacitats: triar el tipus de cançons de la partida amb filtres (gènere, dècada, artista i nivell de dificultat), demanar pistes a canvi de punts i actualitzar de forma automàtica una base de dades de la versió anterior. La v3.0 afegeix dos modes de joc opcionals que fan més difícil el repte: el fragment aleatori (el fragment no comença al principi de la cançó) i el mode Rewind (el fragment se sent al revés).

## 2. User Stories (Històries d'Usuari)
- US-01 [v1.0]: Com a jugador, vull començar una partida amb una cançó aleatòria del catàleg per tal d'afrontar un repte nou.
- US-02 [v1.0]: Com a jugador, vull escoltar un fragment inicial d'1 segon que s'amplia a cada intent fallit per tal de tenir més pistes sonores a mesura que avanço.
- US-03 [v1.0]: Com a jugador, vull cercar cançons escrivint-ne part del títol o de l'artista, amb suggeriments, per tal d'escollir ràpidament la meva resposta.
- US-04 [v1.0]: Com a jugador, vull enviar una cançó com a resposta i saber si he encertat per tal de decidir el meu següent pas.
- US-05 [v1.0]: Com a jugador, vull saltar un torn sense respondre per tal d'escoltar un fragment més llarg quan no tinc cap hipòtesi.
- US-06 [v1.0]: Com a jugador, vull veure la puntuació i la cançó correcta en acabar la partida per tal de conèixer el meu resultat.
- US-07 [v1.0]: Com a administrador del catàleg, vull carregar les cançons des d'un fitxer CSV per tal de poder ampliar el catàleg sense modificar el codi.
- US-08 [v2.0]: Com a jugador, vull filtrar les cançons per gènere, dècada i artista abans de començar per tal de jugar només amb la música que m'agrada.
- US-09 [v2.0]: Com a jugador, vull triar un nivell de dificultat (Recopilatori, Oient fidel o B-Sides) per tal d'adaptar el repte al meu coneixement de l'artista.
- US-10 [v2.0]: Com a jugador, vull demanar una pista (any, àlbum o artista) a canvi de punts per tal de poder avançar quan estic encallat.
- US-11 [v3.0]: Com a jugador, vull que el fragment comenci en un punt aleatori de la cançó per tal de no dependre de la introducció.
- US-12 [v3.0]: Com a jugador, vull escoltar el fragment al revés (mode Rewind) per tal d'afrontar un repte més difícil.
- US-13 [v3.1]: Com a jugador, vull que una cançó que pertany a diversos estils (per exemple, «Funk / Soul») aparegui en cadascun d'ells per tal de poder triar l'estil que m'agrada.

## 3. Models (Mermaid)

### 3.1 Model de dades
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
        +string creada
        +string filtre_genere
        +int filtre_decada
        +string filtre_artista
        +int filtre_dificultat
        +bool fragment_aleatori
        +float desplacament
        +bool rewind
    }
    class PistaUsada {
        +int id
        +int partida_id
        +string tipus
    }
    class Intent {
        +int id
        +int partida_id
        +int numero
        +string tipus
        +int canco_resposta_id
        +bool correcte
    }
    Canco "1" --> "0..*" Partida : és la solució de
    Partida "1" *-- "0..5" Intent : registra
    Partida "1" *-- "0..3" PistaUsada : demana
    Canco "0..1" <-- "0..*" Intent : és la resposta de
```
Valors: `Partida.estat` és `en_curs`, `guanyada` o `perduda`; `Intent.tipus` és `resposta` o `salt` (un `salt` no té `canco_resposta_id`); `Canco.dificultat` va d'1 a 3 (s'utilitza a partir de la v2.0); `Canco.fitxer` és el nom del fitxer d'àudio (`.mp3` o `.m4a`) dins de `media/cancons/`; `Partida.creada` és una data i hora ISO 8601; `Intent.numero` va d'1 a 5. Els quatre `Partida.filtre_*` són opcionals (nuls si el jugador no ha filtrat) i guarden els filtres de la partida; `filtre_decada` és l'any d'inici de la dècada (1970, 1980…); `PistaUsada.tipus` és `any`, `album` o `artista` i una partida no pot repetir el tipus. `Partida.fragment_aleatori` i `Partida.rewind` són els modes de la v3.0 (fals per defecte); `Partida.desplacament` és un nombre de 0 (inclòs) a 1 (exclòs) que fixa en crear la partida on comença el fragment i val sempre 0 si el fragment no és aleatori. `Canco.dificultat` 1, 2 i 3 és el nivell Recopilatori, Oient fidel i B-Sides, respectivament.

### 3.2 Cicle de vida d'una partida
```mermaid
stateDiagram-v2
    [*] --> en_curs: crear partida
    en_curs --> en_curs: resposta incorrecta o salt [intents restants > 0]
    en_curs --> guanyada: resposta correcta
    en_curs --> perduda: resposta incorrecta o salt [cinquè intent]
    guanyada --> [*]
    perduda --> [*]
```

### 3.3 Seqüència d'un intent de resposta
```mermaid
sequenceDiagram
    actor J as Jugador
    participant UI as Navegador (joc.js)
    participant API as API Flask (rutes.py)
    participant R as Regles (joc.py)
    participant BD as SQLite (db.py)

    J->>UI: escriu "queen"
    UI->>API: GET /api/cancons?q=queen
    API->>BD: cerca per títol o artista
    BD-->>API: cançons coincidents
    API-->>UI: llista de suggeriments
    J->>UI: escull una cançó i prem Enviar
    UI->>API: POST /api/partides/{id}/intents {canco_id}
    API->>BD: llegeix la partida i els seus intents
    BD-->>API: partida en curs, N intents consumits
    API->>R: avaluar_intent(solució, resposta, N)
    alt la resposta és correcta
        R-->>API: guanyada, punts = 1000 - 200 · N
        API->>BD: desa l'intent i tanca la partida
        API-->>UI: correcte, punts i cançó revelada
    else és incorrecta i no era l'últim intent
        R-->>API: en_curs, durada = 2^(N+1) s
        API->>BD: desa l'intent
        API-->>UI: incorrecte, intents restants i nova durada
        UI->>J: reprodueix el fragment ampliat
    else és incorrecta i era el cinquè intent
        R-->>API: perduda, 0 punts
        API->>BD: desa l'intent i tanca la partida
        API-->>UI: incorrecte, partida perduda i cançó revelada
    end
```

### 3.4 Seqüència d'una pista
```mermaid
sequenceDiagram
    actor J as Jugador
    participant UI as Navegador (joc.js)
    participant API as API Flask (rutes.py)
    participant R as Regles (joc.py)
    participant BD as SQLite (db.py)

    J->>UI: prem la pista «Àlbum»
    UI->>API: POST /api/partides/{id}/pistes {tipus: "album"}
    API->>BD: llegeix la partida i les pistes ja demanades
    BD-->>API: partida en curs, P pistes usades
    alt la pista ja s'havia demanat
        API-->>UI: el mateix valor, sense cap cost nou
    else és l'artista i hi ha filtre d'artista
        API-->>UI: 409, pista no disponible
    else és una pista nova
        API->>BD: desa la pista
        API->>R: punts_intent(N, P + 1)
        R-->>API: punts possibles = max(0, 1000 - 200 · (N - 1) - 100 · (P + 1))
        API-->>UI: tipus, valor i punts possibles
        UI->>J: mostra la pista i els punts actualitzats
    end
```

### 3.5 Seqüència de la reproducció d'un fragment
```mermaid
sequenceDiagram
    actor J as Jugador
    participant UI as Navegador (joc.js)
    participant API as API Flask (rutes.py)
    participant WA as Web Audio API

    J->>UI: crea la partida amb «Fragment aleatori» i «Rewind»
    UI->>API: POST /api/partides {fragment_aleatori: true, rewind: true}
    API-->>UI: id de la partida
    UI->>API: GET /api/partides/{id}
    API-->>UI: durada_actual, desplacament, fragment_aleatori, rewind
    UI->>API: GET /api/partides/{id}/audio
    API-->>UI: fitxer d'àudio
    UI->>WA: decodeAudioData(fitxer)
    WA-->>UI: buffer i durada total
    Note over UI: inici = desplacament · màx(0, durada total − 16 s)
    alt mode Rewind
        UI->>UI: copia el fragment [inici, inici + durada_actual] invertit
        UI->>WA: start() del fragment invertit
    else mode normal
        UI->>WA: start(0, inici, durada_actual)
    end
    WA-->>J: se sent el fragment
```

## 4. Requisits
En aquest apartat, «el sistema» és Song in a Second. Els requisits es redacten amb el patró SOPHIST: *El sistema ha de <proveir a l'actor la capacitat de | ser capaç de | …> <objecte> <condicions>*.

### 4.1 Requisits funcionals: catàleg
- RF-01 [v1.0]: El sistema ha de guardar les cançons del catàleg (títol, artista, àlbum, any, gènere, dificultat i nom del fitxer d'àudio) en una base de dades SQLite3 local, el fitxer de la qual és `data/song.db`.
- RF-02 [v1.0]: El sistema ha de proveir a l'administrador del catàleg la capacitat de carregar el catàleg mitjançant el comandament `python src/cataleg.py carregar`, que llegeix `data/cataleg.csv` i substitueix les cançons de la base de dades per les del fitxer, una per fila, i confirma l'operació amb el missatge `Catàleg carregat: <N> cançons.`
- RF-03 [v1.0]: Si una fila de `data/cataleg.csv` fa referència a un fitxer d'àudio que no existeix a `media/cancons/`, el sistema ha de rebutjar la càrrega mostrant per la sortida d'errors el missatge `Error: fitxer d'àudio inexistent: <fitxer> (fila <F>).`, finalitzar amb el codi de sortida 1 i no modificar la base de dades.
- RF-04 [v1.0]: Si una fila de `data/cataleg.csv` té un camp buit, un `any` que no és un enter o una `dificultat` fora de l'interval d'1 a 3 o un `fitxer` amb una extensió diferent de `.mp3` i `.m4a`, el sistema ha de rebutjar la càrrega mostrant per la sortida d'errors el missatge `Error: fila <F> invàlida (<camp>).`, finalitzar amb el codi de sortida 1 i no modificar la base de dades.

### 4.2 Requisits funcionals: partida
- RF-05 [v1.0]: El sistema ha de proveir al jugador la capacitat de crear una partida mitjançant `POST /api/partides`, que escull una cançó aleatòria del catàleg com a solució i retorna l'`id` de la partida, `estat` igual a `en_curs`, `intents_restants` igual a 5, `durada_actual` igual a 1 i `punts_possibles` igual a 1000; si el catàleg no conté cap cançó, el sistema ha de rebutjar la creació amb el codi HTTP 409 i el missatge `Error: el catàleg està buit.`
- RF-06 [v1.0, ampliat a la v3.0]: El sistema ha de proveir al jugador la capacitat d'obtenir l'àudio de la cançó solució d'una partida, en curs o acabada, mitjançant `GET /api/partides/<id>/audio`, sense revelar-ne el nom del fitxer i amb el tipus MIME que correspon a la seva extensió (`audio/mpeg` per a `.mp3` i `audio/mp4` per a `.m4a`), i el reproductor ha de reproduir només el fragment de la durada vigent, que comença al principi de la cançó llevat que la partida tingui el fragment aleatori (RF-34).
- RF-07 [v1.0]: El sistema ha de fixar la durada del fragment d'àudio de l'intent número N en 2^(N−1) segons, és a dir, 1, 2, 4, 8 i 16 segons per als intents 1 a 5.
- RF-08 [v1.0]: El sistema ha de proveir al jugador la capacitat de cercar cançons mitjançant `GET /api/cancons?q=<text>`, que retorna com a màxim 8 cançons (`id`, `titol` i `artista`) amb el text contingut en el títol o en l'artista, sense distingir majúscules de minúscules ni accents, ordenades alfabèticament pel títol; si `q` té menys de 2 caràcters, la llista retornada és buida.
- RF-09 [v1.0]: Quan el jugador envia mitjançant `POST /api/partides/<id>/intents` l'identificador de la cançó solució, el sistema ha de marcar la partida com a `guanyada`, assignar-li la puntuació de l'intent actual i retornar `correcte` igual a `true`, els `punts` i la cançó revelada.
- RF-10 [v1.0]: Quan el jugador envia l'identificador d'una cançó que no és la solució i li queden intents, el sistema ha de registrar l'intent, mantenir la partida `en_curs` i retornar `correcte` igual a `false`, els `intents_restants` i la `durada_actual` del fragment següent.
- RF-11 [v1.0]: El sistema ha de proveir al jugador la capacitat de saltar un torn mitjançant `POST /api/partides/<id>/salts`, que consumeix un intent sense resposta i retorna els `intents_restants` i la `durada_actual` del fragment següent.
- RF-12 [v1.0]: Quan l'intent cinquè acaba sense encert (per resposta incorrecta o per salt), el sistema ha de marcar la partida com a `perduda`, assignar-li 0 punts i retornar la cançó solució revelada.
- RF-13 [v1.0, ampliat a la v2.0]: El sistema ha de calcular la puntuació d'una partida guanyada a l'intent número N amb P pistes usades com 1000 − 200·(N − 1) − 100·P punts, amb un mínim de 0; sense pistes són 1000, 800, 600, 400 i 200 punts.
- RF-14 [v1.0, ampliat a la v2.0]: Si el jugador envia una resposta, un salt o una petició de pista a una partida que ja no està `en_curs`, el sistema ha de rebutjar l'operació amb el codi HTTP 409 i el missatge `Error: la partida ja ha acabat.`
- RF-15 [v1.0]: Si l'identificador de partida indicat en una petició no correspon a cap partida, el sistema ha de respondre amb el codi HTTP 404 i el missatge `Error: no existeix cap partida amb ID <id>.`
- RF-16 [v1.0, ampliat a la v2.0]: El sistema ha de proveir al jugador la capacitat de consultar una partida mitjançant `GET /api/partides/<id>`, que retorna `id`, `estat`, `punts`, `intents_restants`, `durada_actual`, `punts_possibles`, la llista d'intents fets (número, tipus, `correcte` i, si és una resposta, el títol i l'artista de la cançó enviada), els `filtres` de la partida (`genere`, `decada`, `artista` i `dificultat`, nuls si no s'han aplicat), les `pistes` demanades (`tipus` i `valor`), les `pistes_disponibles` (els tipus que encara es poden demanar) i els modes de la v3.0 (RF-32); la cançó solució (`titol`, `artista`, `album` i `any`) només s'ha d'incloure quan la partida no està `en_curs`; en aquest cas, `durada_actual` i `punts_possibles` valen `null`.
- RF-17 [v1.0]: Si el cos d'una resposta no conté un `canco_id` enter o la cançó enviada no existeix al catàleg, el sistema ha de rebutjar la resposta amb el codi HTTP 400 i, respectivament, el missatge `Error: cal indicar el canco_id (enter).` o `Error: no existeix cap cançó amb ID <id>.`, sense consumir cap intent.

### 4.3 Requisits funcionals: filtres i pistes (v2.0)
- RF-20 [v2.0, ampliat a la v3.1]: El sistema ha de proveir al jugador la capacitat de filtrar la cançó solució en crear la partida mitjançant el cos opcional de `POST /api/partides` amb els camps `genere`, `decada` (any d'inici de la dècada), `artista` i `dificultat` (1, 2 o 3), de manera que la solució s'escull a l'atzar entre les cançons que compleixen tots els filtres indicats; `genere` i `artista` es comparen sense distingir majúscules de minúscules ni accents (un `genere` coincideix amb una cançó si és un dels seus gèneres, RF-35), i una `dificultat` N inclou les cançons dels nivells 1 a N.
- RF-21 [v2.0]: Si cap cançó del catàleg compleix els filtres indicats, el sistema ha de rebutjar la creació de la partida amb el codi HTTP 409 i el missatge `Error: cap cançó coincideix amb els filtres.`, sense crear cap partida.
- RF-22 [v2.0]: Si un filtre és invàlid (`decada` que no és un enter múltiple de 10, `dificultat` fora de l'interval d'1 a 3, o `genere` o `artista` que no és un text), el sistema ha de rebutjar la creació de la partida amb el codi HTTP 400 i el missatge `Error: filtre invàlid (<camp>).`
- RF-23 [v2.0, ampliat a la v3.1]: El sistema ha de proveir al jugador la capacitat de consultar els filtres disponibles mitjançant `GET /api/filtres`, que retorna les llistes ordenades de `generes` (cada gènere individual, RF-35), `decades` i `artistes` presents al catàleg, i els tres `nivells` de dificultat (`nivell` i `nom`).
- RF-24 [v2.0]: El sistema ha de proveir al jugador la capacitat de demanar una pista d'una partida en curs mitjançant `POST /api/partides/<id>/pistes` amb el cos `{"tipus": "any" | "album" | "artista"}`, que retorna el `tipus`, el `valor` de la cançó solució i els `punts_possibles` actualitzats; cada pista nova resta 100 punts a la puntuació possible, i demanar una pista ja demanada retorna el mateix valor sense cap cost addicional.
- RF-25 [v2.0]: Si el jugador demana la pista de l'`artista` en una partida creada amb el filtre d'artista, el sistema ha de rebutjar la petició amb el codi HTTP 409 i el missatge `Error: la pista de l'artista no està disponible amb el filtre d'artista.`, i el llistat de `pistes_disponibles` no ha d'incloure `artista`.
- RF-26 [v2.0]: Si el `tipus` d'una pista no és `any`, `album` ni `artista`, el sistema ha de rebutjar la petició amb el codi HTTP 400 i el missatge `Error: tipus de pista invàlid.`
- RF-27 [v2.0]: El sistema ha de mostrar a la pàgina d'inici, abans del botó «Nova partida», els filtres de gènere, dècada, artista i nivell de dificultat, carregats de `GET /api/filtres`, i ha d'avisar el jugador amb el missatge de l'API quan cap cançó coincideix amb els filtres escollits.
- RF-28 [v2.0]: El sistema ha de mostrar a la pantalla de joc els botons de pista «Any», «Àlbum» i «Artista» amb el seu cost de 100 punts, mostrar el valor de les pistes ja demanades i deshabilitar el botó d'una pista ja demanada o no disponible.

### 4.4 Requisits funcionals: modes de joc (v3.0)
- RF-29 [v3.0]: El sistema ha de proveir al jugador la capacitat d'activar, en crear la partida mitjançant el cos opcional de `POST /api/partides`, el mode de fragment aleatori (`fragment_aleatori` igual a `true`) i el mode Rewind (`rewind` igual a `true`), que es poden combinar entre ells i amb els filtres, i que no modifiquen ni la durada dels fragments ni la puntuació.
- RF-30 [v3.0]: Si `fragment_aleatori` o `rewind` no és un booleà, el sistema ha de rebutjar la creació de la partida amb el codi HTTP 400 i el missatge `Error: mode invàlid (<camp>).`, sense crear cap partida; un valor nul s'interpreta com a mode desactivat.
- RF-31 [v3.0]: Quan el mode de fragment aleatori està activat, el sistema ha de fixar en crear la partida un `desplacament` aleatori de 0 (inclòs) a 1 (exclòs) que no canvia durant la partida; si el mode no està activat, el `desplacament` val 0.
- RF-32 [v3.0]: El sistema ha d'incloure a `GET /api/partides/<id>` els camps `fragment_aleatori`, `rewind` i `desplacament`, també mentre la partida és en curs.

### 4.5 Requisits funcionals: interfície d'usuari
- RF-18 [v1.0]: El sistema ha de mostrar a la pàgina d'inici (`GET /`) un botó «Nova partida» i, un cop creada la partida, una pantalla de joc que ha de contenir el reproductor amb una línia de temps de 5 segments (1, 2, 4, 8 i 16 s), l'indicador d'intent actual de la forma `Intent N / 5`, l'historial d'intents, un camp de cerca amb la llista de suggeriments i els botons «Saltar» i «Enviar».
- RF-19 [v1.0, ampliat a la v2.0 i a la v3.1]: Quan la partida acaba, el sistema ha de mostrar una pantalla de resultat amb el missatge `Correcte!` o `Partida perduda`, el títol, l'artista, l'àlbum i l'any de la cançó solució, la puntuació obtinguda i un botó «Nova cançó» que crea una nova partida amb els mateixos filtres i modes que l'anterior; si el jugador ha demanat pistes, també el nombre de pistes usades i els punts que li han costat.

- RF-33 [v3.0]: El sistema ha de mostrar a la pàgina d'inici dues caselles, «Fragment aleatori» i «Rewind», desmarcades per defecte, i enviar-ne l'estat en crear la partida.
- RF-34 [v3.0]: El sistema ha de reproduir, en una partida amb el fragment aleatori, el fragment que comença a `desplacament · màx(0, durada total − 16)` segons (de manera que el fragment de 16 s sempre càpiga dins de la cançó) i, en una partida amb Rewind, el fragment invertit; ha de mostrar a la pantalla de joc una etiqueta per a cada mode actiu.
- RF-35 [v3.1]: El sistema ha d'interpretar el camp `genere` d'una cançó com una llista de gèneres separats per ` / ` (per exemple, `Funk / Soul / Disco`), de manera que el filtre per gènere (RF-20) triï una cançó si el gènere demanat és un dels seus gèneres i que `GET /api/filtres` (RF-23) llisti cada gènere individual una sola vegada; un `genere` sense separadors es comporta com fins ara.

### 4.6 Requisits no funcionals
- RNF-01 [v1.0]: El sistema ha d'utilitzar únicament la biblioteca estàndard de Python 3.11, Flask i, per als tests, `pytest`.
- RNF-02 [v1.0]: El sistema ha de desar totes les dades persistents en un únic fitxer SQLite3, `data/song.db`, que es crea automàticament si no existeix.
- RNF-03 [v1.0]: Si es produeix un error en una petició a l'API, el sistema ha de respondre amb un codi HTTP 4xx i un cos JSON de la forma `{"error": "<missatge>"}`.
- RNF-04 [v1.0]: El sistema ha de llegir `data/cataleg.csv` en codificació UTF-8, amb o sense marca BOM, i acceptar la coma o el punt i coma com a separador de camps; també ha d'escriure tots els seus textos en UTF-8.
- RNF-05 [v1.0, ampliat a la v2.0]: Mentre una partida està `en_curs`, el sistema no ha d'incloure en cap resposta de l'API el títol, l'artista, l'àlbum, l'any ni el nom del fitxer de la cançó solució, llevat del valor de les pistes que el jugador ha demanat explícitament (RF-24); el títol i el nom del fitxer no es revelen mai amb una pista.
- RNF-06 [v1.0]: El sistema ha de ser capaç de carregar i cercar un catàleg de com a mínim 100 cançons i de respondre a cada petició de l'API en menys de 500 ms.
- RNF-07 [v2.0, ampliat a la v3.0]: El sistema ha d'actualitzar automàticament en arrencar una base de dades `data/song.db` creada amb la v1.0 o la v2.0, afegint-hi les columnes i les taules de les versions posteriors sense perdre'n les cançons, les partides, els intents ni les pistes.

### 4.7 Contracte de l'API
| Mètode i ruta | Cos | Resposta correcta | Requisits |
|---------------|-----|-------------------|-----------|
| `POST /api/partides` | opcional `{genere, decada, artista, dificultat, fragment_aleatori, rewind}` | 201 `{id, estat, intents_restants, durada_actual, punts_possibles}` | RF-05, RF-20, RF-21, RF-22, RF-29, RF-30, RF-31 |
| `GET /api/partides/<id>` | — | 200 estat de la partida (amb `filtres`, `pistes`, `pistes_disponibles`, `fragment_aleatori`, `rewind` i `desplacament`) | RF-16, RF-32 |
| `GET /api/partides/<id>/audio` | — | 200 `audio/mpeg` (`.mp3`) o `audio/mp4` (`.m4a`) | RF-06 |
| `POST /api/partides/<id>/intents` | `{canco_id}` | 200 `{correcte, estat, intents_restants, durada_actual, punts}` i `canco` si la partida ha acabat | RF-09, RF-10, RF-12, RF-17 |
| `POST /api/partides/<id>/salts` | — | 200 `{estat, intents_restants, durada_actual, punts}` i `canco` si la partida ha acabat | RF-11, RF-12 |
| `GET /api/cancons?q=<text>` | — | 200 `[{id, titol, artista}]` | RF-08 |
| `GET /api/filtres` | — | 200 `{generes, decades, artistes, nivells}` | RF-23 |
| `POST /api/partides/<id>/pistes` | `{tipus}` | 200 `{tipus, valor, punts_possibles}` | RF-24, RF-25, RF-26, RF-14 |

## 5. Criteris d'acceptació i proves (Gherkin scenarios)
Convencions: «el catàleg conté» significa que la taula de cançons té aquests registres; `T` és la cançó solució d'una partida; «intents consumits» és el nombre d'intents ja registrats.

### 5.1 Catàleg
- GS-16 [v1.0]: Càrrega correcta del catàleg (verifica RF-01, RF-02, RNF-04)
  Atès que `data/cataleg.csv` conté 3 cançons amb camps vàlids i els seus 3 fitxers d'àudio existeixen a `media/cancons/`
  quan l'administrador executa `python src/cataleg.py carregar`
  aleshores el sistema mostra `Catàleg carregat: 3 cançons.`
  i el codi de sortida és 0
  i la base de dades conté exactament aquestes 3 cançons, amb els accents intactes.
    Exemples:
    | format del CSV                       |
    | UTF-8 amb comes                      |
    | UTF-8 amb BOM i comes                |
    | UTF-8 amb punts i coma               |

- GS-17 [v1.0]: Fitxer d'àudio inexistent al CSV (verifica RF-03)
  Atès que `data/cataleg.csv` conté una cançó amb `fitxer` igual a `falta.mp3` a la fila 2 i aquest fitxer no existeix
  quan l'administrador executa `python src/cataleg.py carregar`
  aleshores el sistema mostra per la sortida d'errors `Error: fitxer d'àudio inexistent: falta.mp3 (fila 2).`
  i el codi de sortida és 1
  i la base de dades no canvia.

- GS-20 [v1.0]: Fila del CSV invàlida (verifica RF-04)
  Atès que `data/cataleg.csv` conté una fila 3 amb un camp invàlid
  quan l'administrador executa `python src/cataleg.py carregar`
  aleshores el sistema mostra per la sortida d'errors `Error: fila 3 invàlida (<camp>).`
  i el codi de sortida és 1
  i la base de dades no canvia.
    Exemples:
    | fila 3 amb el defecte                 | camp      |
    | `titol` buit                          | titol     |
    | `any` igual a `mil`                   | any       |
    | `dificultat` igual a 4                | dificultat |
    | `dificultat` igual a 0                | dificultat |
    | `fitxer` igual a `a.wav`              | fitxer    |

- GS-21 [v1.0]: Catàleg de 100 cançons (verifica RNF-06)
  Atès que el catàleg conté 100 cançons
  quan el jugador crea una partida i cerca `can`, que coincideix amb més de 8 cançons
  aleshores cada resposta de l'API triga menys de 500 ms
  i la cerca retorna com a màxim 8 cançons.

### 5.2 Partida
- GS-01 [v1.0]: Creació d'una partida (verifica RF-05, RNF-05)
  Atès que el catàleg conté 3 cançons
  quan el jugador envia `POST /api/partides`
  aleshores el sistema respon 201
  i el cos conté `estat` `en_curs`, `intents_restants` 5, `durada_actual` 1 i `punts_possibles` 1000
  i el cos no conté cap dada de la cançó solució.

- GS-23 [v1.0]: Creació d'una partida amb el catàleg buit (verifica RF-05, RNF-03)
  Atès que el catàleg no conté cap cançó
  quan el jugador envia `POST /api/partides`
  aleshores el sistema respon 409 amb el cos `{"error": "Error: el catàleg està buit."}`
  i no es crea cap partida.

- GS-02 [v1.0]: Durada del fragment segons l'intent (verifica RF-07)
  Atès que hi ha una partida en curs amb `<N>` intents consumits
  quan el jugador consulta la partida
  aleshores `durada_actual` és `<durada>`.
    Exemples:
    | N | durada |
    | 0 | 1      |
    | 1 | 2      |
    | 2 | 4      |
    | 3 | 8      |
    | 4 | 16     |

- GS-15 [v1.0]: Àudio d'una partida (verifica RF-06)
  Atès que hi ha una partida `<estat>` la cançó solució de la qual és un fitxer `.mp3` o `.m4a`
  quan el jugador envia `GET /api/partides/<id>/audio`
  aleshores el sistema respon 200 amb el tipus `audio/mpeg` (fitxer `.mp3`) o `audio/mp4` (fitxer `.m4a`)
  i el cos és el contingut del fitxer d'àudio de la cançó solució
  i cap capçalera ni ruta de la resposta conté el títol, l'artista ni el nom del fitxer.
    Exemples:
    | estat   | extensió |
    | en_curs  | .mp3     |
    | en_curs  | .m4a     |
    | guanyada | .mp3     |
    | perduda  | .m4a     |

- GS-03 [v1.0]: Cerca amb coincidències (verifica RF-08)
  Atès que el catàleg conté 'Bohemian Rhapsody' de 'Queen', 'Dancing Queen' d''ABBA' i 'Stayin' Alive' de 'Bee Gees'
  quan el jugador envia `GET /api/cancons?q=queen`
  aleshores el sistema retorna 'Bohemian Rhapsody' i 'Dancing Queen', per aquest ordre,
  i cada resultat conté `id`, `titol` i `artista`.

- GS-04 [v1.0]: Cerca sense coincidències o amb text massa curt (verifica RF-08)
  Atès que el catàleg conté 'Bohemian Rhapsody' de 'Queen'
  quan el jugador envia `GET /api/cancons?q=<text>`
  aleshores el sistema retorna una llista buida.
    Exemples:
    | text   | motiu                       |
    | zzzz   | cap cançó coincideix        |
    | b      | menys de 2 caràcters        |
    | (buit) | text buit                   |

- GS-05 [v1.0]: Encert al primer intent (verifica RF-09, RF-13)
  Atès que hi ha una partida en curs amb 0 intents consumits
  quan el jugador envia com a resposta l'`id` de la cançó solució
  aleshores el sistema retorna `correcte` `true`, `estat` `guanyada` i `punts` 1000
  i la resposta inclou la cançó revelada.

- GS-06 [v1.0]: Puntuació segons l'intent de l'encert (verifica RF-13)
  Atès que hi ha una partida en curs amb `<N>` intents fallits consumits
  quan el jugador envia com a resposta l'`id` de la cançó solució
  aleshores el sistema retorna `punts` igual a `<punts>`.
    Exemples:
    | N | punts |
    | 0 | 1000  |
    | 1 | 800   |
    | 2 | 600   |
    | 3 | 400   |
    | 4 | 200   |

- GS-07 [v1.0]: Resposta incorrecta amb intents restants (verifica RF-10)
  Atès que hi ha una partida en curs amb 0 intents consumits
  quan el jugador envia com a resposta l'`id` d'una cançó que no és la solució
  aleshores el sistema retorna `correcte` `false`, `estat` `en_curs`, `intents_restants` 4 i `durada_actual` 2
  i la consulta de la partida inclou aquest intent a l'historial amb el títol i l'artista de la cançó enviada.

- GS-08 [v1.0]: Saltar un torn (verifica RF-11)
  Atès que hi ha una partida en curs amb 1 intent consumit
  quan el jugador envia `POST /api/partides/<id>/salts`
  aleshores el sistema retorna `estat` `en_curs`, `intents_restants` 3 i `durada_actual` 4
  i la consulta de la partida inclou un intent de tipus `salt` sense cançó enviada.

- GS-09 [v1.0]: Partida perduda al cinquè intent (verifica RF-12)
  Atès que hi ha una partida en curs amb 4 intents fallits consumits
  quan el jugador `<acció>`
  aleshores el sistema retorna `estat` `perduda` i `punts` 0
  i la resposta inclou la cançó solució revelada.
    Exemples:
    | acció                                              |
    | envia l'`id` d'una cançó que no és la solució      |
    | envia `POST /api/partides/<id>/salts`              |

- GS-10 [v1.0]: Partida ja acabada (verifica RF-14, RNF-03)
  Atès que hi ha una partida `guanyada`
  quan el jugador envia una resposta o un salt a aquesta partida
  aleshores el sistema respon 409 amb el cos `{"error": "Error: la partida ja ha acabat."}`
  i la partida no canvia.

- GS-11 [v1.0]: Partida inexistent (verifica RF-15, RNF-03)
  Atès que no existeix cap partida amb ID 99
  quan el jugador envia `GET /api/partides/99`, `POST /api/partides/99/intents` o `POST /api/partides/99/salts`
  aleshores el sistema respon 404 amb el cos `{"error": "Error: no existeix cap partida amb ID 99."}`

- GS-12 [v1.0]: Una partida en curs no revela la cançó (verifica RF-16, RNF-05)
  Atès que hi ha una partida en curs amb 1 intent consumit
  quan el jugador consulta la partida
  aleshores el cos conté `estat` `en_curs` i l'historial d'intents
  i el cos no conté el camp `canco`
  i el text de la resposta no conté el títol, l'artista, l'àlbum, l'any ni el fitxer de la cançó solució.

- GS-13 [v1.0]: Una partida acabada revela la cançó (verifica RF-16)
  Atès que hi ha una partida `perduda`
  quan el jugador consulta la partida
  aleshores el cos conté `estat` `perduda` i el camp `canco` amb el títol, l'artista, l'àlbum i l'any de la cançó solució.

- GS-14 [v1.0]: Resposta amb una cançó inexistent o sense identificador (verifica RF-17, RNF-03)
  Atès que hi ha una partida en curs amb 0 intents consumits
  quan el jugador envia com a resposta el cos `<cos>`
  aleshores el sistema respon 400 amb el cos `{"error": "<missatge>"}`
  i la partida continua amb 0 intents consumits.
    Exemples:
    | cos                      | missatge                                |
    | {"canco_id": 9999}       | Error: no existeix cap cançó amb ID 9999. |
    | {}                       | Error: cal indicar el canco_id (enter). |
    | {"canco_id": "abc"}      | Error: cal indicar el canco_id (enter). |

### 5.3 Interfície d'usuari
- GS-18 [v1.0]: Pantalla d'inici i de joc (verifica RF-18)
  Atès que el catàleg conté cançons
  quan el jugador obre `GET /`
  aleshores la pàgina conté el botó «Nova partida»
  i la pantalla de joc conté el reproductor amb 5 segments, l'indicador `Intent 1 / 5`, l'historial d'intents, el camp de cerca i els botons «Saltar» i «Enviar».

- GS-19 [v1.0]: Pantalla de resultat (verifica RF-19)
  Atès que hi ha una partida `guanyada` amb 800 punts
  quan el jugador obre la pantalla de resultat d'aquesta partida
  aleshores la pàgina mostra `Correcte!`, el títol, l'artista, l'àlbum i l'any de la cançó, `800` punts i el botó «Nova cançó».

### 5.4 Requisits no funcionals
- GS-22 [v1.0]: Format dels errors de l'API (verifica RNF-03)
  Atès que el jugador envia una petició que provoca un error de l'API (partida inexistent, partida acabada o cançó inexistent)
  quan el sistema respon
  aleshores el codi HTTP és 404, 409 o 400 segons l'error
  i el cos és un JSON amb l'única clau `error`.

### 5.5 Filtres i pistes (v2.0)
- GS-24 [v2.0]: Filtres en crear la partida (verifica RF-20)
  Atès que el catàleg conté 'Bohemian Rhapsody' (Queen, Rock, 1975), 'Dancing Queen' (ABBA, Pop, 1976) i 'Stayin' Alive' (Bee Gees, Disco, 1977)
  quan el jugador envia `POST /api/partides` amb el cos `<filtres>`
  aleshores la cançó solució de la partida creada és `<solució>`.
    Exemples:
    | filtres                                          | solució           |
    | {"genere": "disco"}                              | Stayin' Alive     |
    | {"genere": "POP"}                                | Dancing Queen     |
    | {"artista": "queen"}                             | Bohemian Rhapsody |
    | {"decada": 1970, "genere": "Pop"}                | Dancing Queen     |
    | {"decada": 1970, "artista": "Queen"}             | Bohemian Rhapsody |

- GS-25 [v2.0]: Nivell de dificultat (verifica RF-20)
  Atès que el catàleg conté una cançó de nivell 1, una de nivell 2 i una de nivell 3
  quan el jugador crea moltes partides amb `{"dificultat": <N>}`
  aleshores la solució sempre és una cançó de nivell menor o igual que `<N>`
  i amb `<N>` igual a 3 pot ser qualsevol cançó del catàleg.
    Exemples:
    | N | nivells possibles de la solució | nom del nivell |
    | 1 | 1                               | Recopilatori   |
    | 2 | 1 i 2                           | Oient fidel    |
    | 3 | 1, 2 i 3                        | B-Sides        |

- GS-26 [v2.0]: Cap cançó coincideix amb els filtres (verifica RF-21, RNF-03)
  Atès que el catàleg no conté cap cançó de la dècada 1990
  quan el jugador envia `POST /api/partides` amb `{"decada": 1990}`
  aleshores el sistema respon 409 amb el cos `{"error": "Error: cap cançó coincideix amb els filtres."}`
  i no es crea cap partida.

- GS-27 [v2.0]: Filtre invàlid (verifica RF-22, RNF-03)
  Atès que el catàleg conté cançons
  quan el jugador envia `POST /api/partides` amb el cos `<cos>`
  aleshores el sistema respon 400 amb el cos `{"error": "Error: filtre invàlid (<camp>)."}`
  i no es crea cap partida.
    Exemples:
    | cos                      | camp       |
    | {"decada": 1975}         | decada     |
    | {"decada": "setanta"}    | decada     |
    | {"dificultat": 4}        | dificultat |
    | {"dificultat": 0}        | dificultat |
    | {"genere": 7}            | genere     |
    | {"artista": ["Queen"]}   | artista    |

- GS-28 [v2.0]: Llista de filtres disponibles (verifica RF-23)
  Atès que el catàleg conté 'Bohemian Rhapsody' (Queen, Rock, 1975), 'Dancing Queen' (ABBA, Pop, 1976) i 'Stayin' Alive' (Bee Gees, Disco, 1977)
  quan el jugador envia `GET /api/filtres`
  aleshores el sistema retorna `generes` `["Disco", "Pop", "Rock"]`, `decades` `[1970]` i `artistes` `["ABBA", "Bee Gees", "Queen"]`
  i `nivells` amb els noms `Recopilatori`, `Oient fidel` i `B-Sides` per als nivells 1, 2 i 3.

- GS-29 [v2.0]: Demanar una pista (verifica RF-24, RNF-05)
  Atès que hi ha una partida en curs amb 0 intents consumits la solució de la qual és 'Stayin' Alive' de 'Bee Gees' (1977, 'Saturday Night Fever')
  quan el jugador envia `POST /api/partides/<id>/pistes` amb `{"tipus": "<tipus>"}`
  aleshores el sistema retorna el `valor` `<valor>` i `punts_possibles` 900
  i la consulta de la partida inclou la pista, però no el títol de la solució.
    Exemples:
    | tipus   | valor                |
    | any     | 1977                 |
    | album   | Saturday Night Fever |
    | artista | Bee Gees             |

- GS-30 [v2.0]: Una pista repetida no es cobra dues vegades (verifica RF-24)
  Atès que el jugador ja ha demanat la pista `any` d'una partida en curs
  quan torna a demanar la pista `any`
  aleshores el sistema retorna el mateix `valor`
  i els `punts_possibles` no baixen més.

- GS-31 [v2.0]: Pista d'artista amb el filtre d'artista (verifica RF-25, RNF-03)
  Atès que hi ha una partida en curs creada amb el filtre `{"artista": "Queen"}`
  quan el jugador demana la pista `artista`
  aleshores el sistema respon 409 amb el cos `{"error": "Error: la pista de l'artista no està disponible amb el filtre d'artista."}`
  i `pistes_disponibles` de la partida és `["any", "album"]`
  i `punts_possibles` no canvia.

- GS-32 [v2.0]: Pista invàlida o partida acabada (verifica RF-26, RF-14, RF-15, RNF-03)
  Atès que hi ha una partida `<estat>`
  quan el jugador envia `POST /api/partides/<id>/pistes` amb el cos `<cos>`
  aleshores el sistema respon `<codi>` amb el cos `{"error": "<missatge>"}`.
    Exemples:
    | estat    | cos                 | codi | missatge                            |
    | en_curs  | {"tipus": "titol"}  | 400  | Error: tipus de pista invàlid.      |
    | en_curs  | {}                  | 400  | Error: tipus de pista invàlid.      |
    | guanyada | {"tipus": "any"}    | 409  | Error: la partida ja ha acabat.     |

- GS-33 [v2.0]: Puntuació amb pistes (verifica RF-13)
  Atès que hi ha una partida en curs amb `<N>` intents fallits consumits i `<P>` pistes usades
  quan el jugador envia com a resposta l'`id` de la cançó solució
  aleshores el sistema retorna `punts` igual a `<punts>`.
    Exemples:
    | N | P | punts |
    | 0 | 1 | 900   |
    | 0 | 3 | 700   |
    | 2 | 2 | 400   |
    | 4 | 1 | 100   |
    | 4 | 3 | 0     |

- GS-34 [v2.0]: Filtres a la pàgina d'inici (verifica RF-27)
  Atès que el catàleg conté cançons
  quan el jugador obre `GET /`
  aleshores la pàgina conté els selectors de gènere, dècada, artista i nivell abans del botó «Nova partida»
  i el selector de nivell ofereix `Recopilatori`, `Oient fidel` i `B-Sides`
  i la pàgina inclou l'àrea on es mostra l'avís de filtres sense coincidències.

- GS-35 [v2.0]: Pistes a la pantalla de joc (verifica RF-28)
  Atès que el jugador ha obert la pantalla de joc
  quan l'observa
  aleshores conté els botons «Any», «Àlbum» i «Artista», cadascun amb el cost de 100 punts
  i una àrea on es mostren les pistes demanades.

- GS-36 [v2.0]: Resultat amb pistes (verifica RF-19)
  Atès que hi ha una partida `guanyada` amb 700 punts en què s'han demanat 2 pistes
  quan el jugador obre la pantalla de resultat
  aleshores la pàgina mostra `Pistes usades: 2 (−200 punts)`.

- GS-37 [v2.0]: Migració automàtica de la base de dades (verifica RNF-07)
  Atès que existeix una `data/song.db` creada amb l'esquema de la v1.0 amb 2 cançons i una partida
  quan s'arrenca l'aplicació
  aleshores la base de dades té la taula de pistes i els filtres de la partida
  i les 2 cançons i la partida continuen existint
  i arrencar de nou l'aplicació no provoca cap error.

### 5.6 Modes de joc (v3.0)
- GS-38 [v3.0]: Crear una partida amb modes (verifica RF-29, RF-32)
  Atès que el catàleg conté cançons
  quan el jugador envia `POST /api/partides` amb el cos `<cos>`
  aleshores el sistema respon 201
  i la consulta de la partida retorna `fragment_aleatori` `<aleatori>` i `rewind` `<rewind>`.
    Exemples:
    | cos                                              | aleatori | rewind |
    | (sense cos)                                      | false    | false  |
    | {"fragment_aleatori": true}                      | true     | false  |
    | {"rewind": true}                                 | false    | true   |
    | {"fragment_aleatori": true, "rewind": true}      | true     | true   |
    | {"rewind": null}                                 | false    | false  |
    | {"rewind": true, "genere": "Disco"}              | false    | true   |

- GS-39 [v3.0]: Mode invàlid (verifica RF-30, RNF-03)
  Atès que el catàleg conté cançons
  quan el jugador envia `POST /api/partides` amb el cos `<cos>`
  aleshores el sistema respon 400 amb el cos `{"error": "Error: mode invàlid (<camp>)."}`
  i no es crea cap partida.
    Exemples:
    | cos                              | camp             |
    | {"rewind": "si"}                 | rewind           |
    | {"rewind": 1}                    | rewind           |
    | {"fragment_aleatori": "true"}    | fragment_aleatori |
    | {"fragment_aleatori": []}        | fragment_aleatori |

- GS-40 [v3.0]: Desplaçament del fragment aleatori (verifica RF-31)
  Atès que el jugador crea partides amb i sense el mode de fragment aleatori
  quan en consulta l'estat
  aleshores sense el mode el `desplacament` és 0
  i amb el mode el `desplacament` és un nombre de 0 (inclòs) a 1 (exclòs)
  i amb moltes partides el desplaçament no és sempre el mateix.

- GS-41 [v3.0]: El desplaçament no canvia durant la partida (verifica RF-31, RF-32)
  Atès que hi ha una partida amb el fragment aleatori i amb 0 intents consumits
  quan el jugador consulta la partida, falla un intent i la torna a consultar
  aleshores el `desplacament` és el mateix en totes les consultes
  i el `desplacament` és visible mentre la partida és en curs.

- GS-42 [v3.0]: Els modes no canvien la puntuació (verifica RF-29, RF-13)
  Atès que hi ha una partida amb els modes `fragment_aleatori` i `rewind` activats i 1 intent fallit consumit
  quan el jugador consulta la partida
  aleshores `durada_actual` és 2 i `punts_possibles` és 800
  i quan envia com a resposta l'`id` de la cançó solució el sistema retorna `punts` 800.

- GS-43 [v3.0]: Caselles de mode a la pàgina d'inici (verifica RF-33)
  Atès que el catàleg conté cançons
  quan el jugador obre `GET /`
  aleshores la pàgina conté les caselles «Fragment aleatori» i «Rewind», desmarcades
  i les caselles són abans del botó «Nova partida».

- GS-44 [v3.0]: Reproducció segons el mode (verifica RF-34, RF-06)
  Atès que el jugador ha obert la pantalla de joc
  quan l'observa
  aleshores hi ha una etiqueta per al mode de fragment aleatori i una altra per al mode Rewind, amagades si el mode no és actiu
  i el reproductor calcula l'inici com `desplacament · màx(0, durada total − 16)` i inverteix el fragment si el mode Rewind és actiu.

- GS-45 [v3.0]: Migració de la v2.0 a la v3.0 (verifica RNF-07)
  Atès que existeix una `data/song.db` creada amb l'esquema de la v2.0 amb una partida i una pista
  quan s'arrenca l'aplicació
  aleshores la partida té els camps `fragment_aleatori`, `desplacament` i `rewind` amb els valors per defecte
  i la partida i la pista continuen existint.

### 5.7 Cançons amb diversos gèneres (v3.1)
- GS-46 [v3.1]: Filtre per un dels gèneres d'una cançó (verifica RF-35, RF-20)
  Atès que el catàleg conté 'Superstition' (Stevie Wonder, 'Soul / Funk') i 'Hey Jude' (The Beatles, 'Rock')
  quan el jugador envia `POST /api/partides` amb el cos `<filtres>`
  aleshores la cançó solució de la partida creada és `<solució>`.
    Exemples:
    | filtres                  | solució      |
    | {"genere": "Soul"}       | Superstition |
    | {"genere": "funk"}       | Superstition |
    | {"genere": "Rock"}       | Hey Jude     |

- GS-47 [v3.1]: Llista de gèneres individuals (verifica RF-35, RF-23)
  Atès que el catàleg conté cançons amb els gèneres 'Soul / Funk', 'Funk / Acid Jazz' i 'Rock'
  quan el jugador envia `GET /api/filtres`
  aleshores el sistema retorna `generes` `["Acid Jazz", "Funk", "Rock", "Soul"]`, sense cap gènere compost.

- GS-48 [v3.1]: «Nova cançó» manté els filtres i els modes (verifica RF-19, RF-20, RF-29)
  Atès que el jugador ha començat una partida amb el filtre d'artista 'The Beatles' i el mode Rewind i l'ha acabada
  quan prem «Nova cançó» a la pantalla de resultat
  aleshores el sistema crea una partida amb el filtre d'artista 'The Beatles' i el mode Rewind
  i la cançó solució de la nova partida és d'aquest artista.

## 6. Glossari
- **Cançó solució**: cançó que el jugador ha d'endevinar en una partida; la tria el sistema aleatòriament en crear-la.
- **Partida en curs**: partida amb estat `en_curs`; admet respostes i salts.
- **Intent**: acció del jugador que consumeix un dels 5 torns d'una partida, ja sigui una resposta o un salt.
- **Intent consumit**: intent ja registrat; l'intent actual és el número N = intents consumits + 1.
- **Salt**: intent sense resposta; consumeix un torn i amplia el fragment igual que una resposta incorrecta.
- **Fragment**: part inicial de l'àudio de la cançó solució, de 2^(N−1) segons a l'intent N.
- **Puntuació**: 1000 − 200·(N − 1) punts si s'encerta a l'intent N, i 0 punts si la partida es perd.
- **Catàleg**: conjunt de cançons de la base de dades; es carrega des de `data/cataleg.csv`.
- **Suggeriment**: cançó retornada pel cercador per al text escrit pel jugador.
- **Filtre**: restricció opcional (gènere, dècada, artista o nivell) que redueix les cançons entre les quals s'escull la solució.
- **Nivell de dificultat**: valor d'1 a 3 de cada cançó (Recopilatori, Oient fidel, B-Sides); un filtre de nivell N inclou els nivells 1 a N.
- **Fragment aleatori**: mode en què el fragment no comença al segon 0, sinó en un punt de la cançó fixat en crear la partida.
- **Desplaçament**: fracció de 0 a 1 que, multiplicada pel marge disponible de la cançó, dona l'inici del fragment aleatori.
- **Rewind**: mode en què el fragment es reprodueix invertit, de darrere cap endavant.
- **Pista**: dada de la cançó solució (any, àlbum o artista) que el jugador pot revelar a canvi de 100 punts.

## 7. Matriu de traçabilitat
| Història | Requisits | Escenaris | Tasques |
|----------|-----------|-----------|---------|
| US-01 | RF-05, RF-18 | GS-01, GS-18, GS-23 | 1.4, 1.8 |
| US-02 | RF-06, RF-07 | GS-02, GS-15 | 1.3, 1.5, 1.8 |
| US-03 | RF-08 | GS-03, GS-04 | 1.7, 1.8 |
| US-04 | RF-09, RF-10, RF-13, RF-14, RF-15, RF-17 | GS-05, GS-06, GS-07, GS-10, GS-11, GS-14 | 1.3, 1.6 |
| US-05 | RF-11, RF-12 | GS-08, GS-09 | 1.6 |
| US-06 | RF-16, RF-19 | GS-12, GS-13, GS-19 | 1.4, 1.9 |
| US-07 | RF-01, RF-02, RF-03, RF-04 | GS-16, GS-17, GS-20 | 1.1, 1.2 |
| US-08 | RF-20, RF-21, RF-22, RF-23, RF-27, RF-19 | GS-24, GS-26, GS-27, GS-28, GS-34, GS-48 | 2.2, 2.3, 2.4, 2.6, 4.5 |
| US-09 | RF-20, RF-23 | GS-25, GS-28 | 2.2, 2.3, 2.4 |
| US-10 | RF-13, RF-24, RF-25, RF-26, RF-28, RF-19 | GS-29, GS-30, GS-31, GS-32, GS-33, GS-35, GS-36 | 2.2, 2.5, 2.7 |
| US-11 | RF-29, RF-30, RF-31, RF-32, RF-33, RF-34 | GS-38, GS-39, GS-40, GS-41, GS-42, GS-43, GS-44 | 3.2, 3.3, 3.4, 3.5 |
| US-12 | RF-29, RF-30, RF-33, RF-34 | GS-38, GS-39, GS-43, GS-44 | 3.2, 3.3, 3.4, 3.5 |
| US-13 | RF-35, RF-20, RF-23 | GS-46, GS-47 | 4.1, 4.2 |
| (transversal) | RNF-01..RNF-07 | GS-01, GS-12, GS-21, GS-22, GS-23, GS-37, GS-45 | 1.1, 1.4, 1.10, 2.1, 2.8, 3.1, 3.6 |

Les tasques de la v1.0 es validen finalment a la tasca 1.10 les de la v2.0, a la tasca 2.8 les de la v3.0, a la tasca 3.6 i les de la v3.1, a la tasca 4.3.
