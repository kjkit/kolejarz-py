# Specyfikacja rdzenia symulacji (`core/`)

## 1. Struktury danych

### Plansza i punkty (`core/station.py`)
- `obraz[row][col]` / `stan[row][col]` — indeksowanie 0-based; współrzędna kodowana jako `coord = row * 100 + col`.
  - `obraz == 0`: puste pole
  - `1..9`: cyfry pomocnicze (numery torów/wjazdów)
  - `-1..-35`: litery alfabetu polskiego
  - `-36`, `-37`: ikony specjalne lokomotywowni (`_36.png`) i bocznicy (`_37.png`)
  - `10..99`: tor zelektryfikowany
  - `>= 100`: tor niezelektryfikowany
- `pkt_postojowe[i][0..5]`:
  - `[0]`: typ punktu (`WJAZD=1`, `WYJAZD=2`, `WJAZD_WYJAZD=3`, `PERON=4`, `BOCZNICA=5`, `PKT_DLA_LOKOMOTYW=6`, `PKT_POSTOJOWY=7`, `LOKOWNIA=8`, `PERON_TOWAROWY=9`)
  - `[1]`: pojemność (bocznica) lub spakowany czas wyprzedzenia/odstępu (`wyp*100 + odstep`)
  - `[2..4]`: współrzędne punktu na planszy
  - `[5]`: numer wjazdu/wyjazdu (`numer * 10 + strona`), offset bocznicy albo numer peronu
- `stan_postojowych[i][0..9]`: `DLUGOSC_POSTOJOWYCH = 10` obiektów `TrainObject`.
  - Wiersze `0..ilosc_postojowych-1`: punkty na planszy
  - Wiersze `ilosc_postojowych..ilosc_postojowych+dlugosc_bocznic-1`: tory bocznic
- `mijanka[i][0..30]` (`ROZMIAR_MIJANKI = 30`):
  - Segmenty po 3 komórki (`idx = (odcinek - 1) * 3`): `[train_idx, remaining_ticks, initial_ticks]`
  - `[30]`: stan odcinka (`WOLNA_MIJANKA=-1`, `WJEZDZA=4`, `WYJEZDZA=-4`)

### Rozkład jazdy (`core/timetable.py`)
- `rozklad[i][0..27]` (`SZEROKOSC = 28`), `przyjazd[i][0..2]`, `odjazd[i][0..2]`.
- `przejscia[i][0..6]` (`DLUGOSC_PRZEJSC = 7`): `[typ_loka, szopa, arr_idx, dep_idx, prob_row, przydzielona_lok, rezerwa_lok]`.
- Stałe kierunków: `ODJAZD = 1`, `PRZYJAZD = 2`, `NIEOKRESLONA = -100`, `POLNOC = 2400`.

---

## 2. Kluczowe niezmienniki (invariants)

1. **`Timetable.sortuj()`**: klucz główny to czas `k1` (rzeczywisty lub planowy), drugorzędny to cyfra części `k2` (`(x[1], x[2])`), sortowanie stabilne.
2. **`Timetable.Opoznienie(pozycja, rodzaj, opoznienie, godzina)`**:
   - 2 argumenty → getter opóźnienia w minutach (ze znakiem).
   - 3 argumenty → dodaje `opoznienie` do **bieżącego** czasu rzeczywistego i **NIE** wywołuje `sortuj()` (gwarancja braku pętli nieskończonej w `TworzPociagi`).
   - 4 argumenty z `opoznienie=0` → czysty getter bez mutacji danych.
3. **`Timetable.Szopa()`**:
   - 1 argument `Szopa(numer) -> str` (nazwa lokomotywowni).
   - 2 lub 3 argumenty `Szopa(pozycja, rodzaj, punkt=NIEOKRESLONA) -> int` (indeks szopy z obsługą trakcji podwójnej i override `przejscia[..][5]`).
4. **`Timetable.NowaDoba()`**: odejmuje `POLNOC = 2400` od czasów `>= 2400`, neguje czasy planowe z poprzedniej doby, nie resetuje stanów pociągów.
5. **`Station.przejscia`**: domyślnie `True` (zgodnie z `Poczatek.dfm` w C++).
6. **`Station.NazwaNr(i, j)`**: zwraca `stan_postojowych[i][j].Rodzaj()` (ID rysunku/typu taboru), nigdy `pkt_postojowe[i][5]`.
7. **`Station.Bocznica(wsp_lub_poz, rodzaj, track=-1)`**: dla `track >= 0` zapisuje bezwzględny indeks toru bocznicy zarówno gdy pierwszy argument jest współrzędną, jak i indeksem `pozycja`.
8. **`Station.DrogaZaznaczona()`**: przesuwanie wagonów w prawo przy wjeździe na peron nie może używać ujemnych indeksów Pythona (`range(upper, shift_len - 1, -1)`).
9. **`Station.CzyPunktualnie()`**: pętla `while i >= 0` zawsze dekrementuje `i`, zapobiegając zawieszeniu UI.
10. **`TrainObject.copy_from()`**: nie kopiuje i nie zeruje `_bocznica` (metadane toru).

---

## 3. Formaty plików i kodowanie

| Plik | Kodowanie | Uwagi |
|---|---|---|
| `*.stc` | `windows-1250` | Układ torów, wymiary, punkty postojowe, parametry lokomotywowni i mijanek. |
| `*.roz` | `windows-1250` | Wersje 1–3; sekcje nazw zachowują puste linie i przecinki, obsługa `\r\r\n` oraz spacji w nazwach lokomotyw (np. `Cargo Sprinter`). |
| `*.txt` | `UTF-8` (fallback `windows-1250`) | Uwagi do rozkładu; normalizacja `\r\r\n -> \n`. |
| `*.sav` | `windows-1250` (format **v4**) | Pełny stan: nagłówek wersji `4`, nazwy plików (mogą zawierać spacje), zegar, `przejscia`, `stan` (czyszczenie `WYBOR_TRASY`), `mijanka`, `Lokomotywownia` (+ `set_baza`), `stan_postojowych`, pełna tabela `rozklad` i `przejscia`. |
| `kolejarz.ini` | `UTF-8` | 5 sekcji (`[Zegar]`, `[Opoznienia]`, `[Opcje]`, `[Kolor]`, `[Dzwieki]`) zarządzane przez `core/config.py`. |
