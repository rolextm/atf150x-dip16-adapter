# Pogo-Halter für JTAG-Pads (J2) – ein Teil, zum Anschrauben an den Test-Clip

`holder.stl` (aufrecht drucken, Unterseite aufs Bett; die Decke über dem Board ist eine 18-mm-Brücke, ggf. Support),
`gen_jig.py` (parametrisch), `gen_jig_old_two_part.py` (alte Version mit Base), `preview.png`.

- 6 Schrägkanäle (V-Form, 30° aus der Senkrechten, Nord-/Südreihe zusätzlich 15°), Spitzen treffen J2_1..J2_6 exakt.
- Hinten (Richtung Plan-Oberkante, weg von den Pins) Lasche mit 2 Löchern Ø2,2 mm (M2), 8 mm Abstand, 3 mm vom Rand.
- Unterkante = Unterseite des Boards (Beine liegen auf der Clip-Platte, Board 1,6 mm dick darunter/dazwischen).
- Zu messen/anpassen ganz oben in gen_jig.py: BARREL_D (0,99), PLUNGER_D, E, TAB_*.
- Nicht geprüft: Höhenlage relativ zum Clip, Passform mit echten Pogo-Pins.
