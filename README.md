# BOS-Messung mit der IDS uEye

Öffne das Terminal im Ordner mit dieser README. **Für jede Messung reicht ein Befehl.**

| Was möchtest du machen? | Befehl | Ergebnis |
|---|---|---|
| Zwei Fotos mit und ohne Warmluft vergleichen | `./bos photo` | `analysis.png` |
| Ein 10-sekündiges BOS-Video aufnehmen | `./bos video` | `bos.mp4` |

Das Programm verwendet automatisch die vorhandene Python-Umgebung `.venv`.
Auf einem neuen Rechner brauchst du zuerst die [Installation](#installation).

**Vor jeder Aufnahme** befestigst du die Kamera und das Blatt mit dem Punktmuster.
Stelle das Muster in uEye Demo scharf und schließe das Programm.
Lass den Heißluftfön ausgeschaltet, bis die Luft wieder abgekühlt ist und sich beruhigt hat.

## 1. Fotos aufnehmen und als Grafik auswerten

```bash
./bos photo
```

1. **`1/2` – Referenz ohne Warmluft.** Lass den Heißluftfön ausgeschaltet und drücke **Enter**.
2. **`2/2` – Messbild mit Warmluft.** Schalte den Heißluftfön ein. Sobald der Luftstrom gleichmäßig ist, drücke erneut **Enter**. Halte Kamera und Punktmuster dabei ruhig.
3. Sobald `Capture finished` erscheint, kannst du den Heißluftfön ausschalten. Die Grafik entsteht automatisch. Öffne die Datei **`analysis.png`**, deren Pfad im Terminal in der Zeile `Graph` steht.

**Die untere Zeile der Grafik zeigt dein Messergebnis.** Von links nach rechts siehst du das Messbild, die horizontale Verschiebung `u`, die vertikale Verschiebung `v` und den Betrag der Verschiebung mit Richtungspfeilen. In der oberen Zeile vergleicht das Programm zur Kontrolle das Referenzbild mit sich selbst.

## 2. Video aufnehmen und als MP4 speichern

Du kannst direkt mit dem Video beginnen. Das Programm nimmt dafür ein eigenes Referenzbild auf.

```bash
./bos video
```

1. **`1/2` – Referenz ohne Warmluft.** Drücke bei ausgeschaltetem Heißluftfön **Enter**.
2. **`2/2` – Aufnahme mit Warmluft.** Schalte den Heißluftfön ein. Sobald der Luftstrom gleichmäßig ist, drücke erneut **Enter**. Die Aufnahme endet nach 10 Sekunden automatisch.
3. Sobald `Recording finished` erscheint, kannst du den Heißluftfön ausschalten. Die Auswertung kann länger dauern als die Aufnahme. Öffne anschließend die Datei **`bos.mp4`** aus der Zeile `Video saved to`.

Links siehst du das Kamerabild, rechts die horizontale Verschiebung gegenüber dem Referenzbild.

## Wo finde ich die Dateien?

Jede Messung bekommt einen eigenen Ordner mit Datum und Uhrzeit.
Bei einer Fotoaufnahme am 14.12.2026 um 14:30 Uhr sehen die Pfade so aus.

| Datei | Inhalt |
|---|---|
| `data/raw/photo_20261214_143000/reference/frame.tif` | Referenzbild ohne Warmluft |
| `data/raw/photo_20261214_143000/moving/frame.tif` | Messbild mit Warmluft |
| `results/photo_20261214_143000/analysis.png` | Vergleichsgrafik |
| `results/photo_20261214_143000/measurement_field.npz` | Numerische Messwerte |

Das fertige Video findest du unter `results/video_…/bos.mp4`.

## Vorhandene Aufnahmen erneut auswerten

Diese Beispiele verwenden die lokal gespeicherten Kerzenaufnahmen. Dafür brauchst du keine Kamera.
Für eigene Messungen ersetzt du den Pfad am Ende des Befehls durch den Ordner deiner Rohdaten.

**Grafik aus einem Bildpaar erstellen**

```bash
./bos plot data/raw/heated_f4_5ms_04
```

**MP4 aus einer Bildfolge erstellen**

```bash
./bos mp4 data/raw/video_f4_5ms_01
```

Die Kamera ist seitlich montiert. Das Programm dreht die Bilder bei der Auswertung um 90° im Uhrzeigersinn.
Verwende den Originalordner. Kopien mit der Endung `_cw90` sind bereits gedreht.

## Versuchsaufbau und Messwerte

- Als Wärmequellen dienten ein **Heißluftfön für Schrumpfschläuche** und eine Kerze. Du bedienst die Wärmequelle von Hand.
- Stelle die Blende am Objektiv auf f/4. Das Programm verwendet 5 ms Belichtungszeit, Gain 0 und bei Videos eine Zielrate von 5 Bildern pro Sekunde.
- BOS (Background-Oriented Schlieren) ermittelt die scheinbare Verschiebung des Punktmusters in Pixeln. Positives `u` zeigt nach rechts, positives `v` nach unten. Graue Zellen in den Farbkarten kennzeichnen unsichere Zuordnungen.
- Die Grafik vergrößert die Pfeile um den Faktor 40. Temperatur und Luftgeschwindigkeit lassen sich aus den Verschiebungen allein nicht bestimmen. Auch Bewegungen des Papiers beeinflussen das Ergebnis.

## Installation

Führe diese Befehle auf einem neuen Linux-Rechner einmal im Projektordner aus.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install numpy scipy Pillow "matplotlib>=3.7" pyueye
```

Für die Kamera brauchst du zusätzlich den IDS-uEye-Treiber, für den MP4-Export FFmpeg mit `libx264`.

Mit `./bos check` kannst du die Software ohne Kamera testen. Bei Erfolg erscheinen `PASS` und `OK` im Terminal.

[Ausführliche Python-Befehle (Englisch)](docs/commands.md) · [Versuchsbericht (Englisch)](reports/experiment_report_2026-11-27.txt)
