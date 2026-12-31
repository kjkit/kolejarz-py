# Specyfikacja interfejsu użytkownika (`gui/`)

## 1. Plansza stacji (`gui/station_canvas.py`)
- Domyślny kolor tła: `#FFFFFF` (zgodny z `clWhite` w oryginale C++).
- Ścieżki zasobów (`assets/tiles`, `Stacje`) rozwiązywane względem `__file__` (niezależnie od CWD).
- **Przezroczystość kafli**:
  - kafelki peronowe (`tile_idx // 10 == 43`, tj. `431..438`) maskowane kolorem piksela `(0, 0)` (srebrny), aby białe wnętrze peronu pozostało nieprzezroczyste;
  - pozostałe kafelki maskowane kolorem `Qt.white`.
- Stany torów (`POLE_WOLNE`, `POLE_ZAREZERWOWANE`, `POLE_ZAJETE`, `WYBOR_TRASY`, `WYBOR_TRASY_POCIAG`) odwzorowywane wyłącznie oryginalnymi wariantami kafli (`01/02/03/07`) — bez przekłamujących półprzezroczystych nakładek.
- Skalowanie: `QScrollArea` z natywnym rozmiarem `14px` (100%), zoomami `150%` / `200%` i trybem `Dopasuj do okna` z użyciem **`Qt.FastTransformation`**.
- `paintEvent()`: pojedynczy obiekt `QPainter(self)` w bloku `try ... finally: painter.end()`.

---

## 2. Podgląd wybranego składu (`gui/consist_widget.py`)
- Stała wysokość: `155 px` (bitmapy taboru mają do `41 px` wysokości i rysowane są od `y = 5`).
- Strefa kliknięć (łączenie LPM z lewej / PPM z prawej): `0 < y < 48`.
- Tekst pod wagonami rozpoczyna się od **`y = 49`** (krok `15 px`), dzięki czemu nie zachodzi na bitmapy:
  - `y = 49`: peron + numer pociągu (lub typ lokomotywy)
  - `y = 64`: `Wj:<nr> Wyj:<nr> <HH:MM> (+opóźnienie)`
  - `y = 79`: `z: <Skąd>`
  - `y = 94`: `do: <Dokąd>`
  - `y = 109`: `Szopa: <pochodzenie>` (dla lokomotyw i EZT/SZT przy włączonym `Przejscia()`)
  - `y = 124`: nazwa pliku bitmapy — **wyłącznie przy uruchomieniu z flagą `--debug`**.
- Tooltip (`mouseMoveEvent`) pokazuje typ, `Pochodzenie (Szopa)`, `Droga wjazdu / wyjazdu`, `Przyjazd / Odjazd`, `Relacja`, `Opóźnienie` oraz `Plik:` wyłącznie w trybie `--debug`.
- Odczyt opóźnienia w `paintEvent` wyłącznie 4-argumentowym getterem `Opoznienie(p_idx, NIEOKRESLONA, 0, dir_flag)`.
- Przezroczystość bitmap: konwersja `QImage` do `Format_ARGB32` i maskowanie koloru rogu `(0, 0)` (w `assets/tabor/` wszystkie prawie-białe tła, w tym 28 EN57, zostały znormalizowane do `(255, 255, 255)`).

---

## 3. Bocznice (`SidingCanvas` / `SidingsDialog` / `SidingTrackSelectionDialog`)
- Wierny graficzny port `OBocznica.cpp`:
  - Po lewej stronie każdego toru: **semafor** (zielony gdy skład w ruchu, czerwony gdy gotowy do wyjazdu).
  - Kliknięcie semafora zapisuje `station.Bocznica(pozycja, 0, abs_track)`, zamyka okno i uruchamia wybór celu trasy w `MainWindow`.
  - Kliknięcie wagonu: **LPM** łączy/rozłącza z lewej, **PPM** z prawej.
  - Tryb `selection_mode=True` (wjazd na bocznicę) zwraca bezwzględny indeks `abs_track` w `stan_postojowych`.
  - Z menu `Rozkład → Bocznice...` wszystkie bocznice stacji wyświetlane są w zakładkach (`QTabWidget`).

---

## 4. Lokomotywownia (`LocomotiveShedDialog`)
- 5 kolumn: `Grafika` (przezroczyste BMP lokomotywy, wysokość wiersza `48 px`), `Typ`, `Pochodzenie (Szopa)`, `Status`, `Czas oczekiwania`.
- Wyraźny nagłówek informujący, czy tryb uwzględniania pochodzenia lokomotyw (`Przejscia()`) jest aktywny.
- Przycisk *Zamów lokomotywę* nie wywołuje nadmiarowego `Station.Aktualizuj()`.

---

## 5. Pozostałe okna dialogowe i skróty klawiszowe
- `StartGameDialog` (`Poczatek.cpp`): wybór `Gra testowa`, `Uwzględniaj pochodzenie lokomotyw`, przycisk `Uwagi`.
- `FullTimetableDialog` (`ORozklad.cpp`): pełny rozkład Przyjazdy / Odjazdy, dwuklik na tabeli w głównym oknie, skróty `ESC`/`Spacja` (zamknięcie) i `D` (eksport do BMP).
- `EntriesExitsDialog` (`WjazdWyjazd.cpp`): parametry wszystkich wjazdów/wyjazdów (`Wyprzedzenie`, `Odstęp`, `Mijanka`).
- `FullConsistPreviewDialog` (`Podglad.cpp`): pełny przewijany podgląd składu (`Spacja` przy wybranym pociągu).
- `MijankaPermissionDialog` (`OMijanka.cpp`): pozwolenie wjazdu z polem `QSpinBox` (`1..99` min) oraz tryb info-only (LPM na mijance lub klawisze `1..9`).
- `OptionsDialog` (`Opcje.cpp`): 5 zakładek (`Zegar`, `Opóźnienia`, `Ogólne`, `Kolory`, `Dźwięki`) zapisywanych do `kolejarz.ini`.
- `NotesDialog` (`Uwagi.cpp`): otwierany tylko gdy plik `.txt` istnieje.
- `AboutDialog` (`OProgramie.cpp`): informacje o autorach oryginału C++ i portu Python.
