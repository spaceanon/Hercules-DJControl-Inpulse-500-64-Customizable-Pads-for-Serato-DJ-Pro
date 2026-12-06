# Inpulse Extended · Kurzanleitung

Zielsysteme für das portable Paket sind Windows 10 und Windows 11 x64. Die Referenz verwendet einen Hercules DJControl Inpulse 500 mit Firmware 1.66 und Serato DJ Pro. Die Oberfläche ist englisch. [Stand der Kompatibilitätstests](WINDOWS_COMPATIBILITY.md)

1. Das portable ZIP vollständig entpacken und **Inpulse Extended.exe** neben dem Ordner `_app` starten. Falls die Microsoft Visual C++ x64 Runtime fehlt, den offiziellen Download bestätigen und den Microsoft-Installer abschließen. Sobald die Laufzeitbibliotheken bereit sind, startet die App.
2. Controller anschließen. **Setup Wizard** zeigt fehlende Voraussetzungen und die offiziellen Downloads für Serato, den Hercules-Treiber und loopMIDI. Falls der MIDI-Port fehlt, **Open loopMIDI** und **Copy Port Name** wählen, den Namen in das loopMIDI-Namensfeld einfügen und auf **+** klicken. Bei Bedarf nach einer Installation **Retry Connection** wählen. [Abhängigkeiten und Herstellerlinks](DEPENDENCIES.md)
3. **Start Serato** wählen, falls das aktive Profil Serato nicht automatisch startet. Den Controller eingesteckt lassen. Die App erkennt auch spätere Serato-Starts. Bei bereits geöffneten Controller-Ports bietet sie **Restart Serato** an. Nur bestätigen, wenn die Wiedergabe unterbrochen werden kann.
4. HOT CUE, LOOP, SLICER oder SAMPLER halten, um eine Zusatzbank zu öffnen. Kurzes Drücken oder SHIFT bringt die Originalsteuerung zurück. **Settings → Hold Duration** stellt die Haltedauer zwischen 500 und 3000 ms ein. Standard sind 1000 ms.
5. In **Serato Setup → MIDI** für den virtuellen Port **Inpulse Extended** die Option **Enable Output Lighting** deaktivieren. So entsteht keine MIDI-Rückkopplung über den Port. Die Pad-LEDs steuert Inpulse Extended.
6. Pad per Rechtsklick öffnen und **Assign Function** wählen. Die Bibliothek zeigt gespeicherte Eingaben und bietet Filter für Kategorie, Deck und Slot. Neue Eingaben über **Advanced → MIDI Learn → Send MIDI Note** anlernen und in Serato speichern. Bei Bedarf dessen XML unter **Settings → MIDI Preset** auswählen.

Mit Strg- oder Umschalt-Klick mehrere Pads auswählen. **Copy**, **Cut** und **Paste** behalten die Anordnung bei. Beim Wechsel aufs andere Deck muss dort eine gleichwertige Zuordnung gespeichert sein. **Clear Pad** gibt die Auswahl lokal frei, die Pads werden dunkel und zeigen **Unassigned**. Die Serato-Funktionen bleiben in der Bibliothek verfügbar. Die separate Löschfunktion steht unter **Advanced → Clear Assignment in Serato**.

Unter **Settings** stehen vier unabhängige Tray- und Windows-Startoptionen bereit. Das Pad-Symbol kann unter dem Pfeil neben der Uhr liegen. Doppelklick öffnet das Fenster, Rechtsklick das Menü. **Exit** stellt die Originalsteuerung wieder her und beendet die App. Ist der Infobereich nicht verfügbar, bleibt die App als regulär minimiertes Fenster erreichbar. Zum Beenden über X in diesem Fall **Close to system tray** deaktivieren. Nach einem Umzug des portablen Ordners lässt sich ein aktiver Autostarteintrag mit **Update Startup Path** korrigieren.

Beim MIDI-Ausfall versucht die App eine Wiederverbindung. Weitere Versuche lassen sich unter **Settings → Setup Wizard → Retry Connection** anstoßen. Bei einem hängenden loopMIDI hilft **Restart loopMIDI** nach Bestätigung der MIDI-Unterbrechung. Falls Serato den Port danach nicht erkennt, **Restart Serato** wählen und bestätigen.

Für ein Update das neue ZIP in einen frischen Ordner entpacken, die bisherige App beenden und die neue EXE starten. Profile und Pad-Belegungen liegen weiterhin im selben Ordner des Windows-Benutzerkontos.

**Help** erklärt Bedienung und Fehlerbehebung. **Settings → Setup Wizard** prüft die Voraussetzungen und verwendet vorhandene gültige Bibliotheken. Bei Bedarf sichert der Assistent die Belegungen und bereitet ein neues Preset vor. Nach Freigabe legt er eine neue XML im Serato-MIDI-Ordner ab. Alternativ die XML selbst kopieren. In **Serato Settings → MIDI** den virtuellen Port aktivieren, **Enable Output Lighting** ausgeschaltet lassen und das angezeigte Preset mit **Load** laden. Der Assistent prüft die Übernahme automatisch. Unter **Advanced** stehen die Prüfung einer von Serato gespeicherten Kopie, die Erweiterung für kleine Beat-Jump-Größen und die Wiederherstellung bereit. [Setup und Wiederherstellung](SERATO_PREPARED_PRESET.md)

## Aus Quellcode starten und bauen

Die Befehle im Hauptverzeichnis des Repositorys mit CPython 3.10 x64 ausführen. Die Anforderungen legen PySide6 Essentials 6.8.3 und PyInstaller 6.22.3 fest. Der Build nutzt den Windows-.NET-Framework-C#-Compiler für den Starter und Node.js für die Modustests.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r docs/requirements-build.txt
.\.venv\Scripts\python.exe src/app.py
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```

Der Build erzeugt `dist\1.4.0\Inpulse Extended\Inpulse Extended.exe` und `dist\Inpulse-Extended-1.4.0-portable-win-x64.zip`. Die EXE und ihren Ordner `_app` zusammenlassen. Profile und Diagnoseprotokoll liegen unter `%LOCALAPPDATA%\Inpulse Extended\`.

[Englische Hauptanleitung](../README.md) · [Hardwaretests](HARDWARE_TEST.md) · [Lizenzstatus](LICENSING.md)
