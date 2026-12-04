# vidOZapper

**vidOZapper** genera un video **"zapping nel pozzo infinito"** a partire da una
cartella di video: prende segmenti casuali, li incolla in un unico flusso video senza nuovi
I-frame e deforma i motion vector in modo radiale con **FFglitch**, così i
canali si sciolgono l'uno nell'altro mentre la scena sembra cadere dentro un
pozzo/tunnel senza fondo.

Il progetto è in **Python** (Python 3.9+; l'effetto tunnel richiede `numpy` e
`opencv-python`) e usa:

- **FFglitch** (`ffedit`, `ffgac`) per creare e manipolare lo stream MPEG-4/2;
- **FFmpeg** (`ffmpeg`, `ffprobe`) per normalizzare i segmenti e fare l'export
  finale H.264.

C'è anche un **pannello web locale** (`python web.py`) con tutti i controlli del
programma, legenda e interfaccia italiano/inglese. I video restano sempre sul
tuo computer.

---

## Avvio rapido

### Pannello web (consigliato)

L'interfaccia web è un pannello locale: gira solo sul tuo computer, non carica
niente online. I controlli di base stanno in cima, mentre ogni effetto mostra
sotto i propri parametri specifici, regolabili uno per uno.

```bash
cd vidOZapper

# solo la prima volta (serve per l'effetto tunnel)
pip install -r requirements.txt

python web.py
```

Poi apri <http://127.0.0.1:8765>.

- Scegli la cartella dei video, l'effetto, la durata, la qualità e il montaggio.
- Ogni effetto mostra i suoi controlli specifici: velocità, camera, geometria,
  deformazione, formato intermedio.
- Il pulsante **IT / EN** cambia lingua a tutta l'interfaccia.
- La **Legenda** spiega ogni controllo con parole comuni.
- Le **Impostazioni extra** contengono durate progressive, percorsi e debug.
- Il log a destra mostra l'avanzamento e gli eventuali errori.
- Per usare un'altra porta: `python web.py --port 8766`.

Se hai già i video in `vidOZapper/videos/`, il pannello la propone da solo.
Altrimenti indica il percorso della cartella che li contiene.

### Da terminale

```bash
cd vidOZapper

# i video sorgente sono nella cartella superiore (questo esempio)
python main.py --input-dir ".." --min-sec 20 --max-sec 40 \
    --output vidOZapper.mp4
```

Se invece metti i video in `vidOZapper/videos/`:

```bash
python main.py --input-dir ./videos --min-sec 20 --max-sec 40 \
    --output vidOZapper.mp4
```

Prima di renderizzare puoi controllare piano e comandi con:

```bash
python main.py --input-dir ./videos --dry-run
```

### Caduta nel pozzo morbida (senza glitch)

Se vuoi l'effetto "pozzo" ma con immagini pulite e un morphing continuo, usa
`--effect morph`: niente datamosh, solo dissolvenze tra i canali e uno zoom
radiale continuo.

```bash
python main.py --input-dir ./videos \
    --min-sec 33 --max-sec 33 --target-sec 120 --exact-target \
    --unique-sources --effect morph --direction forward \
    --crossfade 1.5 --zoom 1.5 \
    --output vidOZapper_morph.mp4
```

### Tubo circolare con i video sulle pareti

Se vuoi un vero tubo in cui la camera cade e i video sono le pareti, usa
`--effect tube`. Gli anelli video scendono verso di te, si allargano e
scompaiono ai bordi, mentre al centro se ne formano di nuovi:

```bash
python main.py --input-dir ./videos --target-sec 120 \
    --effect tube --seed 33 \
    --output vidOZapper_tube.mp4
```

Al primo avvio, se `ffedit`/`ffgac` non sono nel `PATH`, vengono scaricati
automaticamente in `tools/ffglitch/` (serve solo per `--effect glitch`). Su
questa macchina Windows x64 i binari sono già inclusi.

---

## Requisiti

| Componente | Obbligatorio | Note |
|---|---|---|
| Python 3.9+ | sì | nessuna dipendenza pip per glitch/morph |
| numpy + opencv-python | solo `--effect tube` | `pip install -r requirements.txt` |
| FFmpeg con `libx264` | sì | usato per normalizzare e per l'MP4 finale |
| FFglitch 0.10.2 (`ffedit`, `ffgac`) | solo `--effect glitch` | auto-scaricato se manca; morph e tube non lo usano |
| `py7zr` oppure 7-Zip | solo Linux arm64 + glitch | l'archivio FFglitch è `.7z` |

### FFmpeg

Serve una build **full** con `libx264`. Il programma verifica l'encoder
all'avvio e si ferma con un messaggio chiaro se manca.

> `ffgac` di FFglitch **non** sostituisce FFmpeg per l'export finale:
> la build ufficiale non include `libx264`. Per questo FFmpeg resta
> obbligatorio.

- Windows: <https://www.gyan.dev/ffmpeg/builds/> (build *full*)
- macOS: `brew install ffmpeg`
- Linux: `sudo apt install ffmpeg` (su Debian/Ubuntu include libx264)

Puoi anche indicare percorsi espliciti:

```bash
python main.py --input-dir ./videos \
    --ffmpeg "C:\ffmpeg\bin\ffmpeg.exe" \
    --ffprobe "C:\ffmpeg\bin\ffprobe.exe"
```

### FFglitch

Ordine di ricerca:

1. `--ffglitch-dir <cartella>`;
2. `tools/ffglitch/` dentro il progetto;
3. `PATH` di sistema.

Se non trova `ffedit` e `ffgac`, scarica la release ufficiale **0.10.2** per la
piattaforma corrente e la estrae in `tools/ffglitch/`:

| Piattaforma | Archivio |
|---|---|
| Windows x86_64 | `win64/ffglitch-0.10.2-windows-x86_64.zip` |
| macOS x86_64 | `mac64/ffglitch-0.10.2-macos-x86_64.zip` |
| macOS arm64 | `macos-aarch64/ffglitch-0.10.2-macos-aarch64.zip` |
| Linux x86_64 | `linux64/ffglitch-0.10.2-linux-x86_64.zip` |
| Linux arm64 | `linux-aarch64/ffglitch-0.10.2-linux-aarch64.7z` |

Download manuale: <https://ffglitch.org/download/>

Opzioni utili:

```bash
# usa una cartella FFglitch già pronta, senza scaricare nulla
python main.py --input-dir ./videos --ffglitch-dir /opt/ffglitch

# vieta il download: se manca qualcosa, errore esplicito
python main.py --input-dir ./videos --no-download
```

---

## Come funziona

Il programma ha tre modalità: **glitch** (default, datamosh con FFglitch),
**morph** (`--effect morph`, caduta morbida senza glitch) e **tube**
(`--effect tube`, tubo circolare con i video sulle pareti). Le ultime due sono
descritte più sotto. Questa è la pipeline della modalità glitch:

```
video sorgente (N file, formati diversi)
        │
        ▼
[1] scelta casuale dei segmenti (min-sec … max-sec, evita ripetizioni immediate)
        │
        ▼
[2] normalizzazione: stessa risoluzione, 25/30 fps, yuv420p, SAR 1:1
        │
        ▼
[3] concatenazione + UNA sola ricodifica ffgac:
       MPEG-4/2, un solo I-frame iniziale, solo P-frame,
       motion vector forzati (+forcemv), niente scene-cut I-frame,
       niente macroblocchi intra nei P-frame (+nopimb, salvo --allow-p-intra)
        │
        ▼
[4] ffedit + scripts/vidOZapper.js:
       i motion vector forward vengono riscritti in direzione radiale
       dal punto di fuga, con scia ("drag") configurabile
        │
        ▼
[5] export finale: MP4 H.264 / yuv420p / +faststart, audio AAC opzionale
```

Il punto chiave è il **passo 3**: i segmenti non vengono concatenati come clip
già codificate (ognuna con il proprio keyframe), ma ricodificati insieme in
un'unica catena di P-frame. Senza I-frame il decoder non "resetta" mai
l'immagine: i tagli di canale arrivano come P-frame e i motion vector radiali
spingono i pixel vecchi verso l'esterno, creando l'effetto tunnel/melting.

Il programma **verifica** i tipi di frame dello stream intermedio e si ferma se
trova più di un I-frame (a meno di `--allow-keyframes`).

---

## Modalità morph: caduta morbida senza glitch

`--effect morph` usa una pipeline completamente diversa, pensata per un
morphing pulito e continuo:

```
[1] segmenti normalizzati (stessa risoluzione / fps / pixel format)
        │
        ▼
[2] dissolvenza incrociata (xfade "fade") tra un canale e il successivo
        │
        ▼
[3] zoom radiale continuo e lineare nel tempo (zoompan),
    centrato sul punto di fuga
        │
        ▼
[4] export unico H.264 + audio AAC (con acrossfade tra i segmenti)
```

- Nessun motion vector forzato, nessun I-frame "rubato", nessun blocco: le
  immagini restano pulite.
- La sensazione di caduta è data dallo **zoom progressivo**: da `1.0` a
  `--zoom` con `--direction forward`, oppure da `--zoom` a `1.0` con
  `backward` (risalita).
- La dissolvenza tra i canali è `--crossfade` secondi (default `1.2`).
- Il morph **non richiede FFglitch**: serve solo FFmpeg.
- La durata finale resta quella pianificata: la dissolvenza "mangia" secondi,
  ma i segmenti vengono allungati automaticamente di altrettanto materiale.

### Taratura del morph

| `--zoom` | Sensazione |
|---|---|
| `1.0` | nessuno zoom, solo dissolvenze |
| `1.2` | push-in appena percepibile |
| `1.5` | caduta morbida classica (default) |
| `1.8` | caduta decisa |
| `2.2` | caduta forte (i bordi diventano morbidi) |

| `--crossfade` | Effetto |
|---|---|
| `0` | taglio netto tra i canali, zoom comunque continuo |
| `0.5` | dissolvenza rapida |
| `1.2` | default |
| `2.5` | fusione lenta e sognante |
| `3`+ | quasi un morphing da una scena all'altra |

Esempi:

```bash
# caduta forte ma pulita
python main.py --input-dir ./videos --effect morph \
    --zoom 1.9 --crossfade 1.0 --direction forward

# risalita dal pozzo (zoom indietro)
python main.py --input-dir ./videos --effect morph \
    --zoom 1.8 --direction backward

# solo dissolvenze, nessuno zoom
python main.py --input-dir ./videos --effect morph --zoom 1.0

# punto di fuga spostato e leggermente oscillante
python main.py --input-dir ./videos --effect morph \
    --center-x 0.55 --center-y 0.45 --wobble 0.05 --wobble-speed 0.02
```

Con `--effect morph` le opzioni dei motion vector (`--radial`, `--drift`,
`--glitch-mix`, `--carry`, `--drag`, `--power`, `--max-mv`, `--reset-every`),
`--codec`, `--qscale`, `--allow-p-intra` e `--allow-keyframes` non vengono
usate. Restano validi `--resolution`, `--fps`, `--direction`, `--center-x/y`,
`--wobble`, `--crf`, `--preset`, `--audio-bitrate` e `--no-audio`.

---

## Modalità tubo: i video sono le pareti

`--effect tube` non è un filtro FFmpeg: ogni frame viene disegnato in Python
(numpy + OpenCV) e passato a FFmpeg per la codifica. La scena è l'interno di un
cilindro; la camera cade lungo l'asse e ogni "anello" del tubo è una sezione di
un canale, avvolta a 360°.

```
[1] il seed sceglie canale e punto di partenza di ogni anello
        │
        ▼
[2] per ogni pixel un raggio dal centro ottico interseca il cilindro:
    ne ricava profondità e angolo sulla parete (camera con pitch/yaw/roll)
        │
        ▼
[3] ogni anello attivo campiona il suo video in coordinate cilindriche
    (2 copie specchiate attorno al tubo, senza cuciture)
        │
        ▼
[4] nebbia sulla profondità + statico lontano sul fondo, poi rawvideo a FFmpeg
```

- Si vedono **3-4 anelli alla volta**: i più vicini sono grandi ai bordi dello
  schermo, quelli lontani si perdono nel buio verso il punto di fuga. Quando un
  video ti supera, il successivo è già dietro di lui.
- La camera non guarda solo in basso: **si alza**, oscilla a destra e sinistra,
  ruota lentamente su sé stessa e aggiunge un piccolo dondolio. Il punto di fuga
  si sposta di conseguenza, come una vera caduta.
- In fondo al tunnel c'è una macchia di **statico TV** rumorosa e animata, a
  distanza fissa: resta sempre lontana e non viene mai raggiunta.
- Ogni anello resta visibile per una decina di secondi, quindi i canali
  cambiano continuamente (zapping) senza tagli netti.
- `--direction backward` risale il tubo: gli anelli si restringono verso il
  centro.
- L'audio **mixa insieme** i canali degli anelli visibili: ogni anello entra
  con una dissolvenza sovrapposta di `--tube-audio-window` secondi, così si
  sentono 3-4 voci contemporaneamente invece di un blocco per volta.
- Serve `numpy` + `opencv-python`; FFglitch non viene usato.
- La durata è sempre esatta (`--target-sec`), non serve `--exact-target`.

### Taratura del tubo

| `--tube-speed` | Sensazione |
|---|---|
| `0.25` | caduta lenta, sognante |
| `0.5` | default |
| `0.8` | zapping veloce |
| `1.2` | caduta precipitosa |

| `--tube-band` | Effetto |
|---|---|
| `0.9` | anelli sottili, molti canali insieme |
| `1.4` | default |
| `2.2` | anelli alti, meno canali per volta |

| `--tube-gap` | Effetto |
|---|---|
| `0` | parete continua, nessuno stacco nero |
| `0.25` | default, si vede il buio tra un canale e l'altro |
| `0.6` | schermi separati che fluttuano nel tubo |

| Altre opzioni | Note |
|---|---|
| `--tube-fov` | campo visivo verticale (default 75; 60 meno deformato, 95 più estremo) |
| `--tube-copies` | copie del frame attorno al tubo (default 2, specchiate; 1 = panorama unico) |
| `--tube-tilt` | quanto la camera alza lo sguardo, in gradi (default 18; 0 = sguardo fisso) |
| `--tube-turn` | quanto la camera gira a destra/sinistra (default 25; 0 = solo avanti) |
| `--tube-spin` | rollio continuo in gradi/secondo (default 4; 0 = nessuna rotazione) |
| `--tube-roll-wobble` | dondolio lento del rollio, in gradi (default 6) |
| `--tube-fog` | profondità della nebbia in raggi (default 6; 3 = tubo corto, 10 = pozzo profondo) |
| `--tube-static` | distanza dello statico in fondo al tunnel, in raggi (default 6; 0 = spento) |
| `--tube-audio-window` | finestra di sovrapposizione audio, in secondi (default 10) |
| `--tube-texture` | risoluzione della texture degli anelli (default 640) |

Esempi:

```bash
# tubo classico, 2 minuti
python main.py --input-dir ./videos --target-sec 120 \
    --effect tube --seed 33

# zapping frenetico, anelli sottili e rotazione veloce
python main.py --input-dir ./videos --target-sec 60 --effect tube \
    --tube-speed 0.8 --tube-band 1.1 --tube-spin 10 --tube-gap 0.15

# discesa lenta e profonda
python main.py --input-dir ./videos --target-sec 120 --effect tube \
    --tube-speed 0.3 --tube-fog 9 --tube-spin 2

# risalita dal tubo
python main.py --input-dir ./videos --target-sec 60 --effect tube \
    --direction backward

# un solo panorama attorno al tubo, senza copie specchiate
python main.py --input-dir ./videos --target-sec 60 --effect tube \
    --tube-copies 1

# camera più inquieta, statico più vicino e audio più sovrapposto
python main.py --input-dir ./videos --target-sec 120 --effect tube \
    --tube-tilt 24 --tube-turn 35 --tube-spin 6 \
    --tube-static 4 --tube-audio-window 14
```

Con `--effect tube` non vengono usati `--min-sec`, `--max-sec`,
`--exact-target`, `--unique-sources`, le opzioni dei motion vector,
`--crossfade` e `--zoom`. Restano validi `--seed`, `--resolution`, `--fps`,
`--direction`, `--crf`, `--preset`, `--audio-bitrate`, `--no-audio`,
`--temp-dir` e `--keep-temp`.

---

## Opzioni principali

```
--input-dir DIR          cartella dei video sorgente (obbligatorio)
--output FILE.mp4        output (default: vidOZapper.mp4)
--min-sec / --max-sec    durata min/max di ogni segmento (default 20 / 40)
--target-sec             durata totale desiderata (default 180; 0 = un segmento)
--exact-target           ritaglia l'ultimo segmento per una durata esatta
--unique-sources         usa tutte le sorgenti una volta prima di ripeterle
--seed N                 selezione ripetibile
--resolution WxH         default 1280x720 (lati pari)
--fps {25,30}            default 25
--effect {glitch,morph,tube}
                         glitch = datamosh; morph = caduta morbida;
                         tube = tubo con i video sulle pareti
--crossfade SEC          dissolvenza tra canali (morph; default 1.2)
--zoom FATTORE           zoom massimo della caduta (morph; default 1.5)
--tube-speed R/S         velocita' di caduta nel tubo (default 0.5)
--tube-band R            altezza di un anello video (default 1.4)
--tube-gap FRAZ          buio tra un anello e l'altro (default 0.25)
--tube-fov GRADI         campo visivo verticale del tubo (default 75)
--tube-copies N          copie del frame attorno al tubo (default 2)
--tube-tilt GRADI        quanto la camera alza lo sguardo (default 18)
--tube-turn GRADI        quanto la camera gira a destra/sinistra (default 25)
--tube-spin GRADI/S      rollio continuo della camera (default 4)
--tube-roll-wobble GRADI dondolio lento del rollio (default 6)
--tube-fog R             profondita' della nebbia (default 6)
--tube-static R          statico in fondo al tunnel (default 6; 0 = spento)
--tube-audio-window SEC  sovrapposizione audio tra anelli (default 10)
--tube-texture PX        larghezza texture degli anelli (default 640)
--no-audio               esclude l'audio
--dry-run                mostra piano e comandi senza renderizzare
--keep-temp              conserva i file intermedi
--verbose                stampa ogni comando eseguito
```

### Pozzo / motion vector

| Opzione | Default | Effetto |
|---|---|---|
| `--radial` | `9.0` | spinta radiale in px/frame: **velocità dello zoom** |
| `--drift` | `2.5` | spinta uniforme in avanti, riempie la zona centrale |
| `--glitch-mix` | `1.0` | percentuale di glitch sui MV: `0` = originali intatti, `0.2` = 80% originale e 20% tunnel |
| `--direction` | `forward` | `forward` = cadere nel pozzo, `backward` = risalire |
| `--center-x` | `0.5` | punto di fuga X (`0..1` oppure `0..100`) |
| `--center-y` | `0.5` | punto di fuga Y (`0..1` oppure `0..100`) |
| `--carry` | `0.20` | quanto tenere i motion vector originali |
| `--drag` | `0.45` | scia temporale dei motion vector (`0..0.98`) |
| `--drag-decay` | `0.82` | decadimento della scia frame dopo frame |
| `--power` | `1.0` | curva di profondità: `>1` concentra la spinta sui bordi |
| `--wobble` | `0.0` | oscillazione del punto di fuga (`0..1`) |
| `--wobble-speed` | `0.05` | velocità dell'oscillazione |
| `--max-mv` | `48` | clamp di sicurezza dei motion vector |
| `--reset-every` | `0` | azzera la scia ogni N frame (`0` = mai) |

---

## Taratura (tuning)

### Velocità dello zoom

- **Lenta / elegante**: `--radial 3 --drift 1`
- **Default**: `--radial 9 --drift 2.5`
- **Veloce / ipnotica**: `--radial 14 --drift 4`
- **Solo bordo**: `--radial 12 --power 1.8 --drift 0`
- **Ferma al centro**: diminuisci `--drift`, aumenta `--power`.

`--radial` è in pixel per frame: a 25 fps, `9` significa circa 225 px/s al
bordo. Su 720p è già un effetto deciso; su 360p sembra più veloce.

### Direzione (avanti/indietro)

```bash
# cadere dentro il pozzo (default)
python main.py --input-dir ./videos --direction forward

# risalire / risucchio inverso
python main.py --input-dir ./videos --direction backward
```

La percezione del verso dipende anche dal codec e dal contenuto: se l'effetto
sembra "invertito" rispetto a quello che vuoi, cambia `--direction` oppure
prova `--radial` con lo stesso valore e `--direction` opposto.

### Trascinamento / scia ("drag")

- **Nessuna scia, zoom pulito**: `--drag 0 --carry 0`
- **Leggera**: `--drag 0.25 --carry 0.1`
- **Default**: `--drag 0.45 --carry 0.2`
- **Molto melmoso**: `--drag 0.7 --drag-decay 0.92 --max-mv 64`
- **Scia che si resetta**: `--reset-every 75` (circa 3 secondi a 25 fps)

`--carry` tiene un po' del movimento reale della scena; `--drag` accumula i
vettori nel tempo; `--drag-decay` decide quanto resta della scia.

### Visibilità dei video (quanto glitch)

`--glitch-mix` mescola i motion vector originali con l'effetto tunnel:

- `--glitch-mix 0` → nessun tunnel, video originale;
- `--glitch-mix 0.2` → **80% movimento originale + 20% tunnel** (video ben
  riconoscibile, consigliato);
- `--glitch-mix 0.5` → metà e metà;
- `--glitch-mix 1` → effetto pieno (default).

Per un risultato "80% visibile" conviene anche disattivare la scia, mantenere
interamente i motion vector originali (`--carry 1`) e lasciare che i tagli di
scena ricostruiscano il nuovo canale (`--allow-p-intra`). La ricetta testata
(SSIM ≈0.77 rispetto al video non glitchato, contro ≈0.41 dell'effetto pieno):

```bash
python main.py --input-dir ./videos \
    --glitch-mix 0.08 --radial 20 --power 1.5 --carry 1 \
    --drag 0 --allow-p-intra
```

Il `--glitch-mix` mescola i MV finali con gli originali:
`mv = originale + mix * (glitch - originale)`. Con `--carry 1` il movimento
reale resta al 100% e il tunnel aggiunge solo una spinta radiale leggera.

### Punto di fuga e instabilità

```bash
# pozzo spostato a destra e in basso
python main.py --input-dir ./videos --center-x 0.72 --center-y 0.62

# punto di fuga che ondeggia
python main.py --input-dir ./videos --wobble 0.08 --wobble-speed 0.03
```

### Ricette pronte

```bash
# visibile all'80% (poco glitch, scene riconoscibili)
python main.py --input-dir ./videos \
    --glitch-mix 0.08 --radial 20 --power 1.5 --carry 1 \
    --drag 0 --allow-p-intra

# soft
python main.py --input-dir ./videos \
    --radial 4 --drift 1 --drag 0.2 --max-mv 24

# classico
python main.py --input-dir ./videos

# estremo
python main.py --input-dir ./videos \
    --radial 15 --drift 4 --drag 0.7 --drag-decay 0.92 --max-mv 64 \
    --power 1.3

# caduta morbida, zero glitch (consigliata)
python main.py --input-dir ./videos --effect morph \
    --zoom 1.5 --crossfade 1.5 --direction forward

# caduta decisa ma pulita
python main.py --input-dir ./videos --effect morph \
    --zoom 1.9 --crossfade 1.0 --direction forward

# solo dissolvenze tra canali, immagine ferma
python main.py --input-dir ./videos --effect morph \
    --zoom 1.0 --crossfade 2.0

# tubo circolare: i video sono le pareti
python main.py --input-dir ./videos --target-sec 120 \
    --effect tube --seed 33

# tubo veloce e stretto (piu' canali insieme)
python main.py --input-dir ./videos --target-sec 60 --effect tube \
    --tube-speed 0.8 --tube-band 1.1 --tube-spin 10

# tubo lento e profondo
python main.py --input-dir ./videos --target-sec 120 --effect tube \
    --tube-speed 0.3 --tube-fog 9 --tube-spin 2

# scena nuova più leggibile (meno fusione tra canali, glitch)
python main.py --input-dir ./videos --allow-p-intra
```

---

## Qualità, codec e prestazioni

| Opzione | Default | Note |
|---|---|---|
| `--codec` | `mpeg4` | `mpeg2video` è l'alternativa |
| `--qscale` | `2` | qualità dello stream intermedio (1…31) |
| `--crf` | `18` | qualità dell'H.264 finale |
| `--preset` | `veryfast` | preset x264 |
| `--audio-bitrate` | `192k` | AAC finale |
| `--allow-p-intra` | off | consente macroblocchi intra nei P-frame (solo `mpeg4`) |
| `--allow-keyframes` | off | accetta più I-frame nello stream intermedio |

- `--codec mpeg4` è il default consigliato: motion vector più flessibili.
- `--codec mpeg2video` cambia il "sapore" del glitch ed è utile se vuoi
  sperimentare.
- Con `--allow-p-intra` i tagli di scena possono ricostruire meglio il nuovo
  canale (meno strisciate), ma si perde parte dell'effetto datamosh.
- Per render più veloci: abbassa `--target-sec`, usa `--resolution 960x540`,
  `--preset ultrafast`, alza `--crf`.
- Per più qualità: `--resolution 1920x1080 --crf 16 --preset slow` (molto più
  lento).
- Il tubo è disegnato per-frame in Python con ray-casting: a 1280x720 costa
  circa 3-4× la durata del video su una CPU desktop recente. Per velocizzare
  usa `--resolution 960x540` o `--tube-texture 480`.

La durata finale è la somma dei segmenti scelti (glitch e morph): può superare
`--target-sec` fino a circa `--max-sec` meno un frame, perché i segmenti sono
interi. Con `--exact-target` l'ultimo segmento viene accorciato per ottenere
esattamente la durata richiesta. Con `--effect tube` la durata è sempre esatta.

Esempio: 2 minuti con cambio canale ogni 33 secondi e sorgenti tutte diverse:

```bash
python main.py --input-dir ./videos \
    --min-sec 33 --max-sec 33 --target-sec 120 --exact-target \
    --unique-sources --direction forward \
    --output vidOZapper_2min.mp4
```

---

## Audio

L'audio viene estratto dagli stessi segmenti video, ricampionato a 48 kHz
stereo e ritagliato sulla durata **frame-aligned** di ciascun segmento, poi
accodato e codificato in AAC. In questo modo resta allineato ai tagli.

```bash
# senza audio
python main.py --input-dir ./videos --no-audio

# audio a bitrate più alto
python main.py --input-dir ./videos --audio-bitrate 256k
```

Se un segmento proviene da un video senza audio, per quel pezzo viene usato
silenzio. Se nessun video ha audio, l'export finale è senza traccia audio.

---

## File temporanei e debug

Tutti i passaggi usano una cartella temporanea (di sistema, oppure
`--temp-dir`). Viene cancellata a fine render, conservata con `--keep-temp` o
in caso di errore per il debug.

Contenuto tipico:

```
seg_000.mp4 … seg_NNN.mp4    segmenti normalizzati
aud_000.wav … aud_NNN.wav    audio dei segmenti
audio.wav                    audio concatenato
video_list.txt               lista concat video
intermediate.avi             MPEG-4/2 con un solo I-frame
glitched.avi                 risultato di ffedit
tube_aud_000_0.wav …         estratti audio dei singoli anelli
tube_audio.wav               mix audio sovrapposto del tubo
tube_encode.log              log dell'encoder del tubo
```

```bash
python main.py --input-dir ./videos --keep-temp --temp-dir ./tmp_render
```

---

## Struttura del progetto

```
vidOZapper/
├── main.py                     CLI e pipeline completa
├── tube.py                     renderer dell'effetto tubo (numpy + OpenCV)
├── web.py                      server del pannello web locale
├── webui/
│   ├── index.html              struttura del pannello
│   ├── style.css               grafica responsive
│   └── app.js                  lingua IT/EN, controlli e log live
├── scripts/
│   └── vidOZapper.js        script FFglitch/ffedit dei motion vector
├── tools/
│   └── ffglitch/               ffedit, ffgac, fflive, qjs (auto-scaricati)
├── requirements.txt            numpy e opencv-python per il tunnel
├── README.md
├── .gitignore                  esclude video, output e binari locali
└── vidOZapper.mp4           output di esempio (se generato)
```

`scripts/vidOZapper.js` riceve i parametri da `ffedit -sp`. Poiché il parser
di `ffedit 0.10.x` accetta **solo numeri interi** (niente decimali), il Python
passa i valori moltiplicati per 100/1000 e lo script li riporta alla scala
reale (`radial_x100`, `center_x_pct`, ecc.). Non è necessario modificarli a
mano: usa le opzioni della CLI.

---

## Problemi comuni

**`mancano ffmpeg, ffprobe`**
Installa FFmpeg e assicurati che sia nel `PATH`, oppure passa `--ffmpeg` e
`--ffprobe`.

**`il tuo FFmpeg non include libx264`**
Hai una build minimale. Scarica una build *full* (Windows: gyan.dev;
macOS/Linux: pacchetto di sistema con libx264).

**`trovati N I-frame: il flusso non è continuo`**
Lo stream intermedio contiene keyframe di scena. Di solito non accade con
`-g max -sc_threshold max`; se succede puoi:
- riprovare con un altro `--seed`;
- usare `--allow-keyframes` (l'effetto tunnel si interrompe a ogni keyframe);
- provare `--codec mpeg2video`.

**`ffedit non ha prodotto glitched.avi`**
Controlla che `tools/ffglitch/` contenga `ffedit` e che lo script
`scripts/vidOZapper.js` esista. Con `--verbose` vedi il comando completo e
l'output.

**L'audio è leggermente fuori sync**
I segmenti sono ritagliati su frame interi; piccoli scarti possono restare se i
sorgenti sono VFR. Prova `--fps 25`, evita sorgenti con frame rate molto
irregolare, oppure usa `--no-audio`.

**Il render è lento**
Riduci `--target-sec` e `--resolution`, usa `--preset ultrafast` e
`--crf 22`. La fase più pesante è la doppia codifica (ffgac + x264 finale).

**Bande nere ai lati**
È voluto: i video vengono scalati mantenendo l'aspect ratio e riempiti con
padding nero per avere tutti la stessa risoluzione. Scegli una `--resolution`
vicina al formato dei sorgenti per ridurre le bande.

**Linux arm64: errore sull'archivio `.7z`**
Installa `py7zr` (`pip install py7zr`) oppure 7-Zip (`7z`, `7za` o `7zr`).

**Nomi file con emoji su Windows**
Il programma sostituisce i caratteri non rappresentabili nella console con
`?`: è solo un problema di stampa, i file vengono letti correttamente.

**La porta 8765 è già occupata**
Avvia il pannello su un'altra porta:

```bash
python web.py --port 8766
```

---

## Mettere il progetto su GitHub

Il repository deve contenere solo codice e documentazione. Video, output,
anteprime, archivi e binari di FFglitch sono già esclusi da `.gitignore`.

```bash
cd vidOZapper

git init
git add .
git status
git commit -m "Initial commit: vidOZapper"
git branch -M main

# crea prima un repository vuoto su github.com, poi:
git remote add origin https://github.com/TUO-UTENTE/vidOZapper.git
git push -u origin main
```

Se il repository esiste già e vuoi usare SSH:

```bash
git remote add origin git@github.com:TUO-UTENTE/vidOZapper.git
git push -u origin main
```

---

## Note

- FFglitch è un progetto di Ramiro Polla: <https://ffglitch.org/> —
  documentazione: <https://ffglitch.org/docs/0.10.2/>.
- La versione usata è fissata in `main.py` (`FFGLITCH_VERSION = "0.10.2"`).
- Rispetta le licenze di FFglitch/FFmpeg e i diritti sui video sorgente: usali
  solo se hai il permesso di farlo.
- L'MP4 finale ha keyframe H.264 normali (servono al player): il vincolo "un
  solo I-frame" riguarda lo stream intermedio manipolato da `ffedit`.
