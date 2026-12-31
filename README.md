# Kolejarz Python

Nowoczesny port oraz dalszy rozwój kultowego symulatora ruchu kolejowego **Kolejarz** (v1.77), przepisany z Borland C++ Builder na **Python 3 + PySide6 (Qt6)**.

Projekt rozwijany jest w podejściu **SDD (Spec-Driven Development)** — dokumentacja architektury, kontrakty rdzenia i interfejsu użytkownika znajdują się w katalogu [`docs/`](docs/).

---

## Geneza projektu i podziękowania (Credits)

Projekt powstał jako wierny port oraz kontynuacja rozwoju oryginalnego programu **Kolejarz** stworzonego przez:
- **Piotra Fulmańskiego** i **Pawła Jóźwickiego** — autorów oryginału w C++ ([paweljj/kolejarz](https://github.com/paweljj/kolejarz), archiwalny fork C++: [kjkit/kolejarz](https://github.com/kjkit/kolejarz)),
- autorów oryginalnych stacji, rozkładów jazdy, grafik taboru i dźwięków (pełna lista twórców zasobów znajduje się w oknie *O programie* oraz w dokumentacji oryginału).

### Rozwój wersji Python
Autorem portu na Pythona, refaktoryzacji silnika, nowego interfejsu Qt6 oraz wszystkich kolejnych funkcji wykraczających poza wersję v1.77 jest **Konrad Koziej (@kjkit)**.

Główne cele projektu:
- pełna kompatybilność z oryginalnymi plikami stacji (`*.stc`), rozkładów (`*.roz`) i grafikami taboru (`*.bmp`),
- działanie na współczesnych systemach (Windows / Linux / macOS) bez zależności od 32-bitowego VCL/Borland C++,
- rozbudowa symulatora o nowe funkcje, lepszą ergonomię pulpitu, testy automatyczne i skalowalny interfejs.

---

## Jak powstał ten port? (AI-assisted Reverse Engineering & SDD)

Port **Kolejarz Python** powstał jako świadomy eksperyment inżynierski łączący klasyczną inżynierię wsteczną, metodykę **SDD (Spec-Driven Development)** oraz orkiestrację wielu modeli AI — zarówno chmurowych (**Gemini**), jak i lokalnych (**LM Studio / LMS**).

```mermaid
flowchart LR
    A["Legacy C++ v1.77"] --> B["Równoległy RE (4 agenty)"]
    B --> C["SDD + uwagi operatora"]
    C --> D["Routing: Cloud / Local 8 GB"]
    D --> E["Code Review + Testy"]
    E --> F["Operator -> PR (develop -> main)"]
```

### 1. Równoległy Reverse Engineering oryginału C++
Pierwszym krokiem było równoległe przeanalizowanie oryginalnego kodu źródłowego z **Borland C++ Builder 6 (Kolejarz v1.77)** przez czterech wyspecjalizowanych agentów audytowych, każdy dla odrębnego podsystemu:
- **Silnik stacji** (`Stacja.h/.cpp`, `Struktury.h` vs `core/station.py`),
- **Rozkład jazdy i modele danych** (`Rozklad`, `Obiekt`, `Lokom`, `Inne` vs `core/`),
- **Renderowanie planszy i interfejs główny** (`FKolejarz`, `Podglad`, `WjazdWyjazd`, kafelki z `Kolejarz.res` vs `gui/`),
- **Okna dialogowe i cykl życia aplikacji** (`Poczatek`, `Uwagi`, `OLokom`, `OBocznica`, `OMijanka`, `ORozklad`, `Opcje`, `OProgramie`, `kolejarz.ini`).

Audyt ujawnił konkretne rozbieżności odpowiedzialne m.in. za zapętlanie dialogu mijanki, błędy renderowania peronów i torów na ciemnym tle, crash `paintEvent` oraz brak części oryginalnych okien.

### 2. Spec-Driven Development (SDD)
Na podstawie wyników audytu opracowano spójną specyfikację w katalogu [`docs/`](docs/):
- architekturę warstwową i diagramy Mermaid (przepływ ticka symulacji oraz maszyna stanów kliknięć),
- niezmienniki rdzenia i formaty plików (`*.stc`, `*.roz`, `*.txt`, `*.sav` v4, `kolejarz.ini`),
- kontrakty wizualne i funkcjonalne dla GUI,
- plan realizacji i mapę dalszego rozwoju.

### 3. Podział zadań między modele (Gemini + lokalne LMS)
Zadania implementacyjne zostały rozpisane świadomie pod mocne strony każdego modelu:

| Rola / Model | Środowisko | Zakres odpowiedzialności |
|---|---|---|
| **Gemini Neon** | Cloud | Architektura, specyfikacja SDD, planowanie, rygorystyczny code review kodu generowanego lokalnie i trudniejsze decyzje projektowe. |
| **Gemini Helium** | Cloud | Szybka integracja wieloplikowa (`station.py`, `main_window.py`, `station_canvas.py`), naprawy UI/Qt6, uruchamianie testów i weryfikacja. |
| **`qwen3.5-9b-claude-4.6-opus-reasoning-distilled-v2`** *(z rozumowaniem)* | Lokalne **LM Studio (LMS)** | Sekwencyjnie uruchamiane zadania wymagające analizy algorytmów 1:1 z C++ (`Timetable`, kluczowe metody `Station`). |
| **`gemma-4-12b-coder-fable5-composer2.5-v1`** *(bez rozumowania)* | Lokalne **LM Studio (LMS)** | Izolowane zadania koderskie (parser `.roz` i komponenty pomocnicze). |

Wszystkie wywołania lokalnych modeli na GPU wykonywane były **wyłącznie sekwencyjnie** i z pełnym raportowaniem telemetrii (czas pracy, liczba tokenów, szybkość `tok/s`).

### 4. Weryfikacja i kluczowe wnioski
Każda faza kończyła się automatyczną weryfikacją:
- testy jednostkowe i integracyjne (`unittest`),
- wsadowe sprawdzenie wszystkich plików `.roz` (676/693 poprawnych; pozostałe 17 zawiera usterki w oryginalnych plikach źródłowych),
- 200-tickowa symulacja na stacjach **Bydgoszcz 2005**, **Bielsko Biała Główna** i **Częstochowa 98** bez wyjątków i pętli mijanki,
- testy headless Qt (`QT_QPA_PLATFORM=offscreen`) renderujące planszę, podgląd składu, graficzne bocznice i lokomotywownię.

### 5. Wnioski: jak skutecznie pracować z agentami AI

> [!IMPORTANT]
> Ten port nie powstał w stylu przypadkowego „vibe codingu”, lecz w oparciu o **powtarzalny proces inżynierski**: specyfikację (SDD), świadomy podział ról między modele, kalibrację lokalnego GPU i kontrolę człowieka.

| Zasada | Co zadziałało w Kolejarz Python |
|---|---|
| **SDD po reverse engineeringu + głos operatora** | Przy porcie *legacy* specyfikacja nie powstaje w próżni: najpierw agenty analizują oryginał C++, człowiek doprecyzowuje wymagania domenowe, a dopiero z tak powstałego SDD generowane są zadania i testy. |
| **Modele lokalne (8 GB VRAM) opłacają się — po kalibracji** | Mniejszy model lokalny nie jest idealny „z pudełka”, ale po precyzyjnym zdefiniowaniu celu, dobraniu długości kontekstu i KV cache oraz świadomym włączaniu/wyłączaniu *reasoning* generuje kod przechodzący code review AI Architekta. |
| **Człowiek jako operator domeny (*Human-in-the-Loop*)** | Testy automatyczne nie zastąpią realnej gry; to testy operatora wyłapały m.in. tło `(252,254,252)` w 105 bitmapach taboru, brak pochodzenia lokomotyw, kolejność wagonów od czoła (`NumerCzesci`) oraz błędny powrót prędkości symulacji na `1x`. |
| **Sekwencyjność GPU i standaryzacja narzędzi** | Na 8 GB VRAM wywołania muszą iść sekwencyjnie przez jeden stały moduł z telemetrią (czas, tokeny, `tok/s`), utrwalony w regułach projektu zamiast doraźnych skryptów. |
| **Weryfikacja wielowarstwowa** | Dopiero połączenie `unittest`, wsadowego testu 693 plików `.roz`, symulacji 200 ticków i headless Qt (`offscreen`) daje realną pewność przed otwarciem PR. |
| **Guardrails i higiena procesu** | Brak automatycznych commitów/pushy, praca na gałęzi `develop` → Pull Request do `main` oraz czytelny podział licencji (`GPL-3.0` dla kodu vs oryginalne zasoby freeware). |

> [!TIP]
> Pełne case study (kalibracja 8 GB VRAM, podział ról Cloud / Local / Operator oraz **checklista dla osób startujących z agentami AI** z tabelą *Rób vs Unikaj*) znajdziesz w [`docs/AI_WORKFLOW.md`](docs/AI_WORKFLOW.md).

---

## Uruchomienie i testy

Wymagania: Python 3.10+ oraz `PySide6`.

### Automatyczne uruchomienie (hybryda `uv` → fallback `venv + pip`)

Skrypty sprawdzają Pythona (lub korzystają z `uv`, które potrafi samodzielnie pobrać Pythona 3.10+), tworzą lokalne środowisko `.venv`, doinstalowują brakujące pakiety i uruchamiają aplikację. Jeśli `uv` jest dostępne w systemie, używane jest jako priorytetowy, szybszy instalator; w przeciwnym razie następuje automatyczny fallback na standardowe `venv + pip`.

- **Windows**: kliknij dwukrotnie `run.bat` lub uruchom w terminalu:
  ```bat
  run.bat
  run.bat --debug
  ```
- **Linux**: nadaj raz prawo wykonania (`chmod +x run.sh`) i uruchom:
  ```bash
  ./run.sh
  ./run.sh --debug
  ```
- **macOS**: kliknij dwukrotnie `run.command` (lub w terminalu `chmod +x run.sh run.command && ./run.sh`).

### Bezpośrednie użycie launchera lub `uv`

```bash
# Uruchomienie przez uv (z pyproject.toml, bez konieczności ręcznej instalacji paczek)
uv run main.py

# Sprawdza środowisko, doinstalowuje brakujące paczki (uv lub pip) i uruchamia grę
python launcher.py

# Tylko sprawdzenie środowiska (bez uruchamiania gry)
python launcher.py --check-only

# Wymuś standardowe venv + pip zamiast uv
python launcher.py --no-uv

# Bez tworzenia lokalnego .venv (użyj bieżącego Pythona)
python launcher.py --no-venv
```

### Uruchomienie ręczne i testy

```powershell
# Uruchomienie standardowe (gdy pakiety są już zainstalowane)
python main.py

# Uruchomienie w trybie debugowania (szczegółowe logi + nazwy plików grafik w podglądzie składów)
python main.py --debug

# Uruchomienie testów jednostkowych i integracyjnych
python -m unittest discover -s tests -p "test_core.py" -v
```

---

## Specyfikacja (SDD)

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — architektura warstwowa i diagramy Mermaid (przepływ ticka, maszyna stanów kliknięć)
- [docs/AI_WORKFLOW.md](docs/AI_WORKFLOW.md) — metodyka pracy z agentami AI, kalibracja modeli lokalnych (8 GB VRAM) i checklista na start
- [docs/SPEC_CORE.md](docs/SPEC_CORE.md) — kontrakty danych, niezmienniki silnika symulacji oraz formaty plików (`.stc`, `.roz`, `.txt`, `.sav` v4, `kolejarz.ini`)
- [docs/SPEC_GUI.md](docs/SPEC_GUI.md) — specyfikacja renderowania planszy, podglądu składów, bocznic, lokomotywowni, okien dialogowych i skrótów
- [docs/ROADMAP.md](docs/ROADMAP.md) — cykl pracy SDD oraz mapa rozwoju (parytet v1.77 vs nowe funkcje)

---

## Licencja i zasoby

- Kod portu Python/PySide6, dokumentacja SDD (`docs/`), testy oraz nowe funkcje wykraczające poza v1.77 są udostępniane na licencji **GNU GPL v3.0** — zobacz [LICENSE](LICENSE).
- Szczegółowe informacje o prawach autorskich i rozdziale między kodem portu a oryginalnymi zasobami znajdują się w pliku [NOTICE](NOTICE).
- Oryginalne zasoby gry (`Stacje/`, `assets/`) pochodzą z freeware'owego oryginału (`paweljj/kolejarz`) i pozostają własnością ich pierwotnych autorów.
