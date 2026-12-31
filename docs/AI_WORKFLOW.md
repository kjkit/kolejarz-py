# Metodyka pracy z agentami AI (Case Study: Kolejarz Python)

Dokument opisuje praktyczny, powtarzalny proces inżynierski zastosowany podczas przenoszenia symulatora kolejowego **Kolejarz v1.77** (Borland C++ Builder 6) na **Python 3 + PySide6 (Qt6)**.

Jego celem jest pokazanie — zarówno osobom stawiającym pierwsze kroki z agentami AI, jak i liderom technicznym czy rekruterom — że efektywna praca z AI to nie przypadkowy „vibe coding”, lecz **świadoma inżynieria procesu**: specyfikacja, podział ról, kalibracja modeli, testy i kontrola człowieka.

---

## 1. Cykl pracy: RE → SDD → Taski & Testy → Review → PR

W projektach opartych o istniejący kod (*legacy*) specyfikacja nie powstaje w próżni. W tym repozytorium kolejność była ściśle ustalona:

```mermaid
flowchart TD
    A["Legacy C++ v1.77 (kod źródłowy)"] --> B["Równoległy Reverse Engineering (4 agenty audytowe)"]
    B --> C["Uwagi operatora (domena kolejowa i UX)"]
    C --> D["Specyfikacja SDD (docs/)"]
    D --> E["Rozpisanie tasków i testów"]
    E --> F["Implementacja: Cloud (integracja) + Local GPU 8 GB (funkcje)"]
    F --> G["Rygorystyczny Code Review przez AI Architekta"]
    G --> H["Testy wielowarstwowe (unit / .roz / ticki / headless Qt)"]
    H --> I["Weryfikacja przez operatora w działającej grze"]
    I --> J["Pull Request (develop -> main)"]
```

**Kluczowa obserwacja:**
Dopiero połączenie **analizy kodu przez agentów** z **uwagami człowieka-operatora** tworzy dobrą specyfikację SDD (*Spec-Driven Development*). Na jej podstawie AI potrafi już precyzyjnie wygenerować małe, testowalne zadania oraz kryteria akceptacji, zamiast „zgadywać” wymagania w locie.

---

## 2. Ekonomia i kalibracja modeli lokalnych (GPU 8 GB VRAM)

Praca wyłącznie na dużych modelach chmurowych bywa kosztowna i nie zawsze potrzebna. Z kolei mniejsze modele lokalne (uruchamiane przez **LM Studio / LMS** na pojedynczej karcie **8 GB VRAM**) nie są idealne „z pudełka” — **ale zdecydowanie się opłacają, jeśli odpowiednio skalibruje się środowisko i zadanie**.

### Co zadecydowało o jakości kodu z modeli lokalnych?

| Parametr / praktyka | Dlaczego ma znaczenie na 8 GB VRAM | Jak stosowaliśmy to w projekcie |
|---|---|---|
| **Precyzyjny kontrakt zadania** | Mniejszy model gubi się w otwartych poleceniach „popraw cały moduł”. | Dostawał konkretny podpis funkcji, wejścia/wyjścia, niezmienniki z SDD oraz dyrektywę zwrotu wyłącznie wykonywalnego kodu. |
| **Długość kontekstu i KV cache** | Zbyt duże okno kontekstowe przepełnia VRAM i obniża jakość uwagi na istotnym kodzie. | Dobór krótkiego, czystego kontekstu (tylko potrzebny fragment C++ i kontraktu Python) oraz kalibracja KV cache pod limit 8 GB VRAM. |
| **Rozumowanie (*reasoning*) on/off** | Tryb *reasoning* pomaga w logice, ale marnuje czas i tokeny przy prostych zadaniach. | **Włączone** (`qwen3.5-9b-claude-4.6-opus-reasoning-distilled-v2`) dla algorytmów 1:1 z C++; **wyłączone** (`gemma-4-12b-coder-...`, `google/gemma-4-e4b`) dla izolowanych funkcji i testów. |
| **Sekwencyjność wywołań GPU** | Równoległe odpalenie 2 agentów na jednej karcie 8 GB powoduje błędy OOM lub drastyczny spadek szybkości. | Jedna kolejka wywołań — zawsze **1 zadanie na GPU naraz**. |
| **Centralny moduł + telemetria** | Doraźne skrypty HTTP/CLI wprowadzają chaos i tracą parametry. | Wszystkie wywołania idą przez jeden współdzielony moduł z automatycznym pomiarem czasu, liczby tokenów i `tok/s`. |
| **Utrwalanie reguł (`/learn`)** | Agent w nowej sesji łatwo zapomina o ograniczeniach sprzętowych. | Zasada używania jednego modułu i sekwencyjności GPU została zapisana jako trwała reguła globalna. |

**Wniosek praktyczny:**
Po spełnieniu tych warunków nawet modele uruchamiane na 8 GB VRAM generują kod dobrej jakości, który przechodzi rygorystyczny **code review AI Architekta** i testy automatyczne — przy minimalnym koszcie tokenów chmurowych.

---

## 3. Podział ról: Cloud vs Local vs Człowiek-Operator

Najlepsze rezultaty daje wyraźna separacja odpowiedzialności:

| Rola | Narzędzie / Środowisko | Główna odpowiedzialność |
|---|---|---|
| **Człowiek-Operator** | Wiedza domenowa i realne testy | Priorytety, decyzje produktowe, weryfikacja w działającej aplikacji, akceptacja PR i licencjonowania. |
| **AI Architekt** | Model chmurowy (np. **Gemini Neon**) | Reverse engineering, specyfikacja SDD, podział na taski, projektowanie promptów dla modeli lokalnych, **code review**. |
| **AI Integrator** | Szybki model chmurowy (np. **Gemini Helium**) | Spięcie zmian w wielu plikach, naprawy GUI/Qt6, uruchamianie testów i weryfikacja end-to-end. |
| **AI Developer (wykonawca)** | Lokalne **LM Studio (8 GB VRAM)** | Implementacja dobrze zdefiniowanych algorytmów, parserów, klas pomocniczych i testów — bez zgadywania architektury. |

### Przykłady realnych błędów wyłapanych przez człowieka-operatora
Nawet solidny code review AI nie zastąpi uruchomienia programu przez osobę znającą domenę. W `kolejarz-py` testy operatora ujawniły m.in.:
- **białe tło na 105 bitmapach taboru** (w tym 28 jednostkach EN57) — piksel narożny miał wartość `(252, 254, 252)` zamiast czystego `(255, 255, 255)`,
- **nachodzenie tekstu na rysunki wagonów** w podglądzie składów,
- **brak informacji o pochodzeniu lokomotyw (szopa)** oraz **brak numerów dróg wjazdu/wyjazdu**,
- **nieprawidłowy powrót prędkości symulacji** (z `2x`/`5x` na `1x` przez na sztywno wpisane `100 ms`),
- **brak kolejności wagonów/części od czoła** (`NumerCzesci`) w tooltipach i etykietach składów wieloczęściowych.

---

## 4. Weryfikacja wielowarstwowa i guardrails

Aby ograniczyć ryzyko regresji przy pracy z wieloma agentami, wdrożono cztery warstwy weryfikacji oraz jasne bezpieczniki procesu:

1. **Testy jednostkowe i integracyjne (`unittest`)** — weryfikacja logiki czasu, sortowania rozkładu, zapisu/odczytu `.sav` i `kolejarz.ini`.
2. **Testy wsadowe na prawdziwych danych** — parsowanie **693 plików `.roz`** (676 poprawnych; 17 zawiera błędy w oryginalnych plikach źródłowych).
3. **Testy symulacyjne** — 200 ticków na dużych stacjach (*Bydgoszcz 2005*, *Bielsko Biała Główna*, *Częstochowa 98*) bez wyjątków i pętli mijanki.
4. **Testy headless GUI (`QT_QPA_PLATFORM=offscreen`)** — renderowanie planszy, podglądu składów, bocznic i lokomotywowni oraz sprawdzanie tooltipów i prędkości zegara bez zawieszania się środowiska.

**Guardrails (higiena procesu):**
- **Brak automatycznych `git commit` / `git push`** — każda publikacja kodu wymaga jawnej decyzji operatora.
- **Praca na gałęzi `develop` → Pull Request do `main`** — czytelna historia zmian i weryfikacji w każdym PR.
- **Przejrzysta polityka licencyjna** — kod portu i dokumentacja na `GPL-3.0`, oryginalne zasoby gry pozostają własnością ich autorów ([NOTICE](../NOTICE)).
- **Zarządzanie procesami w tle** — zakaz zostawiania wiszących serwerów czy zablokowanych testów.

---

## 5. Checklista dla osób startujących z agentami AI

> [!TIP]
> **Praktyczna lista startowa (pre-flight):** zanim zaczniesz budować lub przepisywać projekt z agentami AI, przejdź po poniższych 6 punktach — oszczędza to godziny poprawek i sporo budżetu na tokeny.

- [ ] **Zacznij od specyfikacji, nie od kodu** — przy istniejącym projekcie najpierw zrób audyt (reverse engineering), zbierz swoje uwagi i dopiero potem generuj zadania.
- [ ] **Dziel zadania na małe kontrakty** — im mniejsze i lepiej opisane zadanie, tym skuteczniejszy będzie nawet mały model lokalny.
- [ ] **Dobieraj model do zadania** — ciężkie decyzje architektoniczne i code review oddaj modelowi w chmurze; powtarzalną implementację możesz bezpiecznie delegować lokalnie.
- [ ] **Kalibruj lokalne GPU zamiast narzekać na VRAM** — kontroluj okno kontekstowe, KV cache, włączaj *reasoning* tylko tam, gdzie jest potrzebny, i zawsze uruchamiaj wywołania sekwencyjnie.
- [ ] **Utrwalaj wnioski w regułach projektu** — jeśli coś raz zawiodło (np. sposób uruchamiania lokalnego modelu), zapisz to jako stałą regułę dla kolejnych sesji.
- [ ] **Testuj na prawdziwych danych i klikaj w aplikację** — AI przyspiesza implementację, ale to człowiek i wielowarstwowe testy pilnują jakości końcowego produktu.

### Rób vs Unikaj

| ✅ Rób | ❌ Unikaj |
|---|---|
| Spisz specyfikację (SDD) po audycie kodu i własnych uwagach | Pisania kodu od razu w stylu „vibe coding” bez kontraktu |
| Zlecaj małe funkcje z jasnym wejściem, wyjściem i testami | Otwartych promptów w stylu „przepisz cały moduł” |
| Na 8 GB VRAM kalibruj kontekst/KV i kolejkuj zadania sekwencyjnie | Równoległego uruchamiania wielu lokalnych modeli na jednym GPU |
| Wymagaj code review i testów wielowarstwowych (`unit` + realne dane + UI) | Ślepego ufania, że kod „wygląda dobrze” i na pewno działa |
| Stosuj guardrails Git (`develop` → PR, ręczne zatwierdzanie commitów) | Automatycznego commitowania i wypychania niezweryfikowanego kodu |
