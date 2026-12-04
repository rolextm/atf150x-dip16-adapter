# ATF150x DIP-16-Adapter – PROM- & Logik-Ersatz (Kurzfassung)

Zwei-Platinen-Adapter, der ein bipolares **DIP-16-PROM** (82S23/82S123/82S126/82S129 …) oder einen kleinen
16-poligen Logikbaustein durch einen **ATF1502AS/ATF1504AS** ersetzt. Er steckt ohne Drähte im Original-Sockel
und wird per JTAG programmiert. Gebaut für die Reparatur einer **PDP-11/05 (KD11-B, M7260-Mikrocode)**.

Nicht nur PROMs: im Prinzip lassen sich viele bis fast alle DIP-16-Bausteine (Gatter, Muxe wie 74S158, Decoder, kleine Zustandsautomaten) ersetzen, solange sie ins Makrozellen-/Produktterm-Budget passen. VCC (16) und GND (8) sind fest, der Rest frei belegbar.

Wichtig: **echtes Open-Collector-Verhalten** – jeder Ausgang zieht nur nach Low oder ist hochohmig, er treibt nie High.

* Hardware: `hardware/rev_j/` (KiCad, Gerber, Pinzuordnung)
* Werkzeug: `tools/promgen.py` (Image → CUPL → Fit → Verifikation → JED/SVF), `tools/program.sh` (urjtag, beliebiger JTAG-Programmer)
* Beispiele: `examples/` (23A03A1, 23A05A1, 23A06A1, 23A11A1 auf ATF1502; 23A04A2, 23A05A2, 23A10A2 auf ATF1504; 74S158; Selbsttest)
* Details auf Englisch: [README.md](README.md), [docs/](docs/)

Aufbau: sehr knapp in der Höhe: im Standard-IC-Sockel passt es im UNIBUS-Backplane-Slotabstand nur mit wenig Luft bis zur nächsten Platine. Als Beine 0,5-mm-Bronzedraht: 16 Drahtstücke in einen Präzisionssockel stecken und sehr kurz abknipsen, an die untere Platine löten, obere Platine auflegen und mit denselben Drähten verlöten, Chip mit Heißluft festlöten, alle Verbindungen prüfen.

Stolpersteine: `ref_freq=1000000` bei urjtag, Verify-Maske im SVF, TQFP-Pins 37–40 sind reine Eingänge,
256x4-OC-PROMs brauchen den ATF1504. **Nie zwei Ausgänge verdrahten, nur weil ihre Daten gleich sind** –
auf der Platine sind es verschiedene Signale.
