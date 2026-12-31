# Architektura aplikacji (`kolejarz_python`)

## 1. Podział na warstwy

| Warstwa | Pliki | Odpowiedzialność |
|---|---|---|
| **Punkt wejścia** | `main.py` | Parsowanie flag (`--debug`), konfiguracja logowania UTF-8 (`kolejarz.log`), uruchomienie `QApplication` i `MainWindow`. |
| **Prezentacja (PySide6)** | `gui/main_window.py` | Główne okno, menu, tabele Przyjazdy/Odjazdy, `QScrollArea`, obsługa myszy/klawiatury, timery, dźwięki, cykl życia `kolejarz.ini`. |
| | `gui/station_canvas.py` | Renderowanie planszy stacji (`14x14` pixel-art, `Qt.FastTransformation`, maska rogu dla peronów, overlay pociągów w ruchu). |
| | `gui/consist_widget.py` | Podgląd wybranego składu pod planszą (bitmapy taboru, `Wj`/`Wyj`, `Szopa`, łączenie LPM/PPM, tooltipy). |
| | `gui/dialogs.py` | `OptionsDialog` (5 zakładek), `LocomotiveShedDialog` (BMP + pochodzenie), `SidingCanvas` / `SidingsDialog` / `SidingTrackSelectionDialog`, `NotesDialog`, `MijankaPermissionDialog`. |
| | `gui/extra_dialogs.py` | `StartGameDialog`, `FullTimetableDialog`, `EntriesExitsDialog`, `FullConsistPreviewDialog`, `AboutDialog`. |
| **Rdzeń symulacji** | `core/station.py` | Silnik stacji (`Station`): siatka `obraz`/`stan`, punkty postojowe, trasy, ruch, mijanki, łączenie/rozłączanie, zapis/odczyt `.sav` v4. |
| | `core/timetable.py` | Rozkład jazdy (`Timetable`): parser `.roz`, sortowanie, opóźnienia, podmiany lokomotyw, `NowaDoba`, relacje i szopy. |
| | `core/locomotive_shed.py` | Lokomotywownia (`LocomotiveShed`): naprawy, rezerwa, zamówienia, raporty. |
| | `core/train_object.py` | Pojedynczy obiekt taboru (`TrainObject`): lokomotywa, EZT, autobus szynowy lub wagon. |
| | `core/time.py` | Zegar gry (`GameTime`) i wyjątek przejścia doby (`NewDayException`). |
| | `core/config.py` | Odczyt i zapis `kolejarz.ini` (`configparser`, 5 sekcji zgodnych z C++). |
| **Testy** | `tests/test_core.py` | Testy jednostkowe i integracyjne (`unittest`), m.in. symulacja 200 ticków i round-trip `.sav` / `kolejarz.ini`. |

---

## 2. Diagram komponentów i przepływu warstw

```mermaid
flowchart TD
    Main["main.py (--debug, logging UTF-8)"] --> MW["MainWindow (gui/main_window.py)"]

    subgraph GUI["Warstwa prezentacji (PySide6 / Qt6)"]
        MW --> SC["StationCanvas (QScrollArea)"]
        MW --> CW["TrainConsistWidget"]
        MW --> DLG["dialogs.py (Options, Shed, Sidings, Mijanka, Notes)"]
        MW --> EDLG["extra_dialogs.py (Start, FullTimetable, Entries, Preview, About)"]
    end

    subgraph CORE["Rdzeń symulacji (core/)"]
        ST["Station (core/station.py)"]
        TT["Timetable (core/timetable.py)"]
        LS["LocomotiveShed (core/locomotive_shed.py)"]
        TO["TrainObject (core/train_object.py)"]
        GT["GameTime (core/time.py)"]
        CFG["config.py (kolejarz.ini)"]
        ST --> TT
        ST --> LS
        ST --> TO
        ST --> GT
    end

    subgraph ASSETS["Zasoby i pliki"]
        STC["Stacje/*.stc (windows-1250)"]
        ROZ["Stacje/*.roz (windows-1250)"]
        TXT["Stacje/*.txt (UTF-8)"]
        SAV["*.sav (v4)"]
        INI["kolejarz.ini (UTF-8)"]
        IMG["assets/tiles + assets/tabor + assets/audio"]
    end

    MW --> ST
    MW --> CFG
    SC --> ST
    CW --> ST
    DLG --> ST
    EDLG --> ST

    ST --> STC
    TT --> ROZ
    MW --> TXT
    ST --> SAV
    CFG --> INI
    SC --> IMG
    CW --> IMG
    DLG --> IMG
```

---

## 3. Sekwencja pojedynczego ticka symulacji

```mermaid
sequenceDiagram
    participant Timer as QTimer (simulation_tick)
    participant MW as MainWindow
    participant ST as Station
    participant GT as GameTime
    participant TT as Timetable
    participant Dlg as MijankaPermissionDialog
    participant UI as StationCanvas / Tabele

    Timer->>MW: timeout()
    MW->>ST: Odmierz()
    ST->>GT: tick()
    alt Przejscie polnocy (NewDayException)
        ST->>TT: nowa_doba()
    end
    ST->>ST: Poruszanie() + CzasMijanki()
    ST->>TT: Opoznienie(zegar)
    ST-->>MW: w (nowy pociag / opoznienie)
    opt w != 0
        MW->>MW: play_sound("nowy_pociag" / "opoznienie")
    end

    MW->>ST: TworzPociagi(-1)
    loop Dopoki m >= 0 (limit bezpieczenstwa 10)
        MW->>Timer: stop()
        MW->>Dlg: exec() (Zezwalam=0 / Czekaj=N min)
        Dlg-->>MW: decision
        MW->>ST: TworzPociagi(m, decision)
        MW->>Timer: start()
    end

    MW->>ST: Aktualizuj()
    MW->>UI: tick_triggered() + update_clocks_and_timetable()
```

---

## 4. Maszyna stanów interakcji użytkownika i układania tras

```mermaid
stateDiagram-v2
    [*] --> Idle

    Idle --> TrainSelected: "PPM na torze ze skladem"
    Idle --> ShedOpen: "PPM na LOKOWNIA (pole wolne)"
    Idle --> TrainSelected: "PPM na LOKOWNIA (lokomotywa stoi)"
    Idle --> SidingOpen: "PPM na BOCZNICA"
    Idle --> MijankaInfo: "LPM na WJAZD_WYJAZD lub klawisz 1..9"

    ShedOpen --> Idle: "Zamknij / Zamow"
    MijankaInfo --> Idle: "Zamknij"
    SidingOpen --> Idle: "Zamknij / Laczenie LPM/PPM"
    SidingOpen --> TrainSelected: "Klikniecie semafora (wyjazd z bocznicy)"

    TrainSelected --> PreviewOpen: "Klawisz Spacja"
    PreviewOpen --> TrainSelected: "ESC / Spacja"
    TrainSelected --> RoutePickTarget: "LPM na celu (np. peron, wyjazd, bocznica)"
    TrainSelected --> Idle: "PPM na pustym polu"

    RoutePickTarget --> SidingTargetPick: "Cel == BOCZNICA"
    SidingTargetPick --> RouteHighlighted: "Wybor toru (indeks bezwzgledny)"
    SidingTargetPick --> TrainSelected: "Anuluj"

    RoutePickTarget --> RouteHighlighted: "Zaznaczanie OK i Zaznacz() == 0"
    RoutePickTarget --> TrainSelected: "Blad trasy (dzwiek blad)"

    RouteHighlighted --> Idle: "LPM na wyroznionym torze (Zaznacz == 0)"
    RouteHighlighted --> Idle: "PPM (anulowanie trasy)"
```
