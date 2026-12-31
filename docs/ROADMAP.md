# Mapa rozwoju i workflow SDD

## 1. Cykl pracy SDD (Spec-Driven Development)

Każda nowa funkcjonalność lub zmiana w repozytorium powinna przechodzić przez 4 etapy:
1. **Specyfikacja (`docs/`)**: aktualizacja kontraktu danych/zachowania w `SPEC_CORE.md`, `SPEC_GUI.md` lub `ARCHITECTURE.md` przed pisaniem kodu.
2. **Testy (`tests/`)**: dopisanie testów jednostkowych lub integracyjnych odzwierciedlających specyfikację.
3. **Implementacja (`core/`, `gui/`)**: minimalna, czytelna zmiana spełniająca kontrakt.
4. **Weryfikacja**: `python -m unittest discover -s tests -p "test_core.py" -v` oraz test smoke Qt (`QT_QPA_PLATFORM=offscreen`).

---

## 2. Zrealizowany parytet z oryginałem C++ (v1.77)

- [x] Rdzeń rozkładu (`Timetable`): sortowanie, `Szopa()` (1-arg/3-arg), `Opoznienie()` (oba warianty), `NowaDoba()`, `Podglad()`, `Rodzaj()`, `Wyprzedzenie()`.
- [x] Parser `.roz` (676/693 plików przechodzi; 17 ma usterki w oryginalnych danych źródłowych).
- [x] Silnik stacji (`Station`): naprawa pętli `CzyPunktualnie`, `DrogaZaznaczona`, `CzasMijanki`, `Mijanka`, `CzyMoznaZjechac`, `WjazdWyjazd`, `Obiekt` (lewo/prawo), `Bocznica` (3-arg), `NazwaNr`.
- [x] Renderowanie stacji (`StationCanvas`): tło `#FFFFFF`, maska peronów, `QScrollArea`, `Qt.FastTransformation`, tryby zoom/fit, ikony `-36`/`-37`.
- [x] Podgląd składu (`TrainConsistWidget`): brak nachodzenia tekstu na BMP, `Wj`/`Wyj`, `Szopa`, poprawione tooltipy, nazwy plików wyłącznie w `--debug`, oczyszczone 105 BMP (w tym 28 EN57).
- [x] Graficzne bocznice (`SidingCanvas` / `SidingsDialog`): semafory, wyjazd z bocznicy, łączenie LPM/PPM, wybór toru docelowego.
- [x] Lokomotywownia (`LocomotiveShedDialog`): BMP lokomotyw + pochodzenie (`Szopa`).
- [x] Komplet okien C++ (`StartGameDialog`, `FullTimetableDialog`, `EntriesExitsDialog`, `FullConsistPreviewDialog`, `AboutDialog`, 5-zakładkowy `OptionsDialog`).
- [x] Trwałość ustawień (`kolejarz.ini`) i pełny zapis/odczyt stanu gry (`.sav` v4).

---

## 3. Planowane kierunki rozwoju (poza v1.77)

- [ ] Pełne naliczanie i historia **punktów karnych** (`Station.punkty`) z podsumowaniem sesji dyżurnego.
- [ ] Graficzny widok lokomotywowni z grupowaniem po typie (jak w `OLokom.cpp`) i podpowiedzią, z której szopy wymagana jest lokomotywa dla najbliższego pociągu.
- [ ] Interaktywny **podgląd trasy i konfliktu przebiegów** na planszy (podświetlanie numeru toru i tooltipy na punktach aktywnych).
- [ ] Nowoczesny **edytor stacji i rozkładów** w katalogu `editors/` (zastępujący stare `Edytor2` / `ESiR` / `Kreator`).
- [ ] **Wersja WWW (desktop)**: warstwa webowa nad istniejącym, niezależnym od Qt rdzeniem `core/` (`FastAPI + WebSocket` lub `Pyodide`) z renderowaniem planszy na `HTML5 <canvas>` z gotowych zasobów `assets/`.
- [ ] **Wersja mobilna WWW / PWA**: responsywny interfejs dotykowy dla smartfonów i tabletów (pinch-to-zoom / pan na planszy, zakładki *Plansza / Rozkład / Skład / Szopa*, zamiana PPM/hover na dolny pasek akcji *bottom sheet*).
