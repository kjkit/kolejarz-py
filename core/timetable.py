import random
import os
from typing import List, Tuple

# Constants for train type categories
PODMIEJSKI = 0
OSOBOWY = 1
POSPIESZNY = 2
KWALIFIKOWANY = 3
TOWAROWY = 4
SPECJALNY = 5

# Constants for train routing types
POCIAG_DOCELOWY = 0
POCIAG_ZE_STACJI = 1
POCIAG_PRZELOTOWY = 2
POCIAG_ROZLACZANY = 3
POCIAG_DOCELOWY_ROZLACZANY = 4
POCIAG_BEZ_ZATRZYMANIA = 5
POCIAG_ZE_STACJI_LACZONY = 6
POWROT_LOKA = 7

# Constants for general status
PRZYJAZD = 2
ODJAZD = 1
NIEOKRESLONA = -100

# Constants for train states
BEDZIE = 0
JEST = 1
BYL = -1
CZEKA_NA_WJAZD = 2
CZEKA_NA_WYJAZD = 3
WJEZDZA = 4

# Dimensions
SZEROKOSC = 28
DLUGOSC_PRZEJSC = 7
DLUGOSC_SKLADU = 30
MAX_NAZWA = 30
DLUGOSC_NAZWY_PLIKU = 50
POLNOC = 2400

class Timetable:
    def __init__(self):
        self.ilosc_pociagow = 0
        self.bocznica_towarowe = False
        
        # 2D arrays (lists of lists)
        self.rozklad: List[List[int]] = []
        self.przyjazd: List[List[int]] = []  # Index sort table for arrivals [index, time, type]
        self.odjazd: List[List[int]] = []    # Index sort table for departures [index, time, type]
        self.przejscia: List[List[int]] = [] # Locomotive transition rules
        self.prawdopodobienstwa: List[List[int]] = [] # Delay probability matrices
        self.sklady: List[List[int]] = []    # Wagon configurations
        
        # Lists of string/char representations
        self.nazwa_stacji_pliku = ""
        self.nazwa: List[str] = []           # Names of relace stacji
        self.nazwa_szopy: List[str] = []     # Names of szopy
        self.nazwa_pociagu: List[str] = []   # Names of pociagi
        
        # Tabor draw definitions
        self.nazwy_rysunkow: List[str] = [""] * 300 # Filename mapping for draw assets
        self.nazwa_typu: List[str] = [""] * 300     # Type name strings
        self.numer_typu: List[int] = [0] * 300      # Type ID mapping (1-5)
        self.hierarchia_lokow: List[int] = [0] * 300
        
        # Game stats
        self.wyprzedzenie = 45
        self.gra_testowa = False
        self.ilosc_rysunkow = 0
        self.ilosc_nazw_szop = 0
        self.ilosc_stacji = 0
        self.ilosc_nazw_pociagow = 0
        self.ilosc_przejsc = 0
        self.ilosc_nazw_lokow = 0
        self.ilosc_prawdopodobienstw = 0
        self.ilosc_skladow = 0

        # Delay configuration mappings (plusminus)
        self.plusminus = [
            [2, 5],   # Category 0
            [5, 20],  # Category 1
            [10, 20], # Category 2
            [10, 10], # Category 3
            [10, 30], # Category 4
            [15, 30]  # Category 5
        ]

        self.typ_rodzaju_pociagu = [-1] * 250
        self.nazwa_typ_rodzaju_pociagu = [["", ""] for _ in range(250)] # [3-letter, 1-letter]

        self._init_train_types()

    def _init_train_types(self) -> None:
        # Defaults
        types = [
            (0, TOWAROWY, "TW", "T"),
            (1, PODMIEJSKI, "SKM", "S"),
            (2, OSOBOWY, "OS", "O"),
            (3, PODMIEJSKI, "WKD", "W"),
            (4, POSPIESZNY, "POS", "P"),
            (5, POSPIESZNY, "TLK", "K"),
            (6, KWALIFIKOWANY, "EX", "X"),
            (7, SPECJALNY, "LOK", "L"),
            (8, KWALIFIKOWANY, "IC", "I"),
            (10, KWALIFIKOWANY, "EC", "E"),
            (12, KWALIFIKOWANY, "HOT", "H"),
            (13, KWALIFIKOWANY, "NEX", "N"),
            (14, SPECJALNY, "PC", "C"),
            (16, SPECJALNY, "BG", "B"),
            (18, KWALIFIKOWANY, "EN", "E"),
            (20, SPECJALNY, "Z", "Z"),
            (22, OSOBOWY, "REG", "R"),
            (24, POSPIESZNY, "IRN", "N"),
            (102, PODMIEJSKI, "S", "S"),
            (103, OSOBOWY, "RB", "B"),
            (104, POSPIESZNY, "RE", "E"),
            (106, KWALIFIKOWANY, "IR", "I"),
            (108, KWALIFIKOWANY, "ICN", "N"),
            (110, KWALIFIKOWANY, "ICE", "C"),
            (204, POSPIESZNY, "COR", "C"),
            (206, KWALIFIKOWANY, "EST", "E"),
            (202, OSOBOWY, "TER", "T"),
            (208, KWALIFIKOWANY, "TGV", "G"),
            (212, KWALIFIKOWANY, "TdN", "N")
        ]
        for idx, cat, s3, s1 in types:
            self.typ_rodzaju_pociagu[idx] = cat
            self.nazwa_typ_rodzaju_pociagu[idx][0] = s3
            self.nazwa_typ_rodzaju_pociagu[idx][1] = s1

    def wczytaj(self, filepath: str) -> int:
        """Parses the timetable file (.roz) and initializes datasets."""
        if not os.path.exists(filepath):
            return -1

        try:
            with open(filepath, 'r', encoding='windows-1250') as f:
                # Read all tokens (split by comma and whitespace)
                content = f.read()
                
            # Clean comments and tokens
            tokens = []
            non_empty_count = 0
            for line in content.splitlines():
                # Strip and skip comments/empty lines
                line = line.strip()
                if not line:
                    continue
                non_empty_count += 1
                if non_empty_count == 2:
                    # Station name - do not split by whitespace
                    line_tokens = [t.strip() for t in line.split(',') if t.strip()]
                else:
                    if ',' in line:
                        line_tokens = [t.strip() for t in line.split(',') if t.strip()]
                    else:
                        line_tokens = line.split()
                tokens.extend(line_tokens)
                
            if not tokens:
                return -1

            token_idx = 0

            # 1. Version
            w = int(tokens[token_idx])
            token_idx += 1

            # 2. Station filename
            self.nazwa_stacji_pliku = tokens[token_idx]
            token_idx += 1

            # 3. Base locomotives in shed (skipped in parser as handled by WczytajRozklad)
            pomin = int(tokens[token_idx])
            token_idx += 1
            
            skip_count = 3 * pomin
            if w > 1:
                skip_count += 3 * pomin
            
            token_idx += skip_count # Skip locomotive shed definitions

            # 4. Number of trains
            self.ilosc_pociagow = int(tokens[token_idx])
            token_idx += 1
            
            if self.ilosc_pociagow < 0:
                self.ilosc_pociagow = abs(self.ilosc_pociagow)
                self.bocznica_towarowe = True
            else:
                self.bocznica_towarowe = False

            # Create arrays
            self.rozklad = [[0] * SZEROKOSC for _ in range(2 * self.ilosc_pociagow)]
            self.przyjazd = [[0] * 3 for _ in range(2 * self.ilosc_pociagow)]
            self.odjazd = [[0] * 3 for _ in range(2 * self.ilosc_pociagow)]

            # 5. Parse train entries
            for i in range(self.ilosc_pociagow):
                for j in range(SZEROKOSC - 2):
                    self.rozklad[i][j] = int(tokens[token_idx])
                    token_idx += 1
                
                self.rozklad[i][SZEROKOSC - 2] = NIEOKRESLONA  # Rzeczywisty przyjazd
                self.rozklad[i][SZEROKOSC - 1] = NIEOKRESLONA  # Rzeczywisty odjazd
                self.rozklad[i][4] *= 1000  # Locomotive multiplier
                
                # Check consistency
                if self.rozklad[i][0] in (POCIAG_PRZELOTOWY, POCIAG_ROZLACZANY) and self.rozklad[i][11] and self.rozklad[i][11] == self.rozklad[i][12]:
                    return -2

            # 6. Start hour
            godzina = int(tokens[token_idx])
            token_idx += 1

            # 7. Transitions count
            self.ilosc_przejsc = int(tokens[token_idx])
            token_idx += 1
            
            self.przejscia = [[0] * DLUGOSC_PRZEJSC for _ in range(self.ilosc_przejsc)]
            for i in range(self.ilosc_przejsc):
                for j in range(DLUGOSC_PRZEJSC - 2):
                    self.przejscia[i][j] = int(tokens[token_idx])
                    token_idx += 1
                
                self.przejscia[i][5] = 0 # Allocated locomotive
                self.przejscia[i][6] = 0 # Reserve locomotive
                
                # Process transitions mapping (C++ uses Przejscia(i,2)/Przejscia(i,3) which apply abs())
                if self.przejscia[i][0] < 0:
                    self.przejscia[i][0] = abs(self.przejscia[i][0])
                    idx_arr = abs(self.przejscia[i][2])
                    idx_dep = abs(self.przejscia[i][3])
                    self.rozklad[idx_arr][4] = i
                    self.rozklad[idx_arr][8] = i
                    self.rozklad[idx_dep][4] = i
                    self.rozklad[idx_dep][8] = i
                else:
                    idx_arr = abs(self.przejscia[i][2])
                    idx_dep = abs(self.przejscia[i][3])
                    
                    if self.rozklad[idx_arr][4] != 0:
                        self.rozklad[idx_arr][4] = (self.rozklad[idx_arr][4] * 1000 + i) * -1
                    else:
                        self.rozklad[idx_arr][4] = i
                        
                    if self.rozklad[idx_dep][8] != 0:
                        self.rozklad[idx_dep][8] = (self.rozklad[idx_dep][8] * 1000 + i) * -1
                    else:
                        self.rozklad[idx_dep][8] = i

            # 8. Locomotive probability matrices
            self.ilosc_nazw_lokow = int(tokens[token_idx])
            token_idx += 1
            
            self.ilosc_prawdopodobienstw = int(tokens[token_idx])
            token_idx += 1
            
            self.prawdopodobienstwa = [[0] * self.ilosc_nazw_lokow for _ in range(self.ilosc_prawdopodobienstw)]
            for i in range(self.ilosc_prawdopodobienstw):
                for j in range(self.ilosc_nazw_lokow):
                    self.prawdopodobienstwa[i][j] = int(tokens[token_idx])
                    token_idx += 1

            # 9. Carriage configuration compositions (sklady)
            self.ilosc_skladow = int(tokens[token_idx])
            token_idx += 1
            
            self.sklady = [[0] * DLUGOSC_SKLADU for _ in range(self.ilosc_skladow)]
            for i in range(self.ilosc_skladow):
                for j in range(DLUGOSC_SKLADU):
                    val = int(tokens[token_idx])
                    token_idx += 1
                    self.sklady[i][j] = val
                    if val == 0:
                        break

            # 10. Draw assets (drawings count)
            ilosc_nazw_wagonow = int(tokens[token_idx])
            token_idx += 1
            
            self.ilosc_rysunkow = ilosc_nazw_wagonow + self.ilosc_nazw_lokow
            self.hierarchia_lokow = [0] * self.ilosc_nazw_lokow
            
            # Read line-by-line using file pointer, since drawing/station/šopa names contain spaces
            # We locate where we are in tokens by matching text or count.
            # However, the most robust way in Python is to re-parse the strings by reading the file lines!
            # Let's do that! We can open the file and parse lines.
            self._parse_names_and_drawings(filepath, w)

            # Sort tables
            self.sortuj(PRZYJAZD)
            self.sortuj(ODJAZD)

            # 11. Circular split/merge locomotive sharing propagation
            for i in range(self.ilosc_pociagow):
                if self.rozklad[i][11] - (self.rozklad[i][11] // 10) * 10 == 1:
                    j = i
                    while True:
                        j = self.rozklad[j][11] // 10
                        if j == i:
                            break
                        if self.rozklad[j][4] == 0:
                            self.rozklad[j][4] = self.rozklad[i][4]
                            
                if self.rozklad[i][12] - (self.rozklad[i][12] // 10) * 10 == 1:
                    j = i
                    while True:
                        j = self.rozklad[j][12] // 10
                        if j == i:
                            break
                        if self.rozklad[j][8] == 0:
                            self.rozklad[j][8] = self.rozklad[i][8]

            return godzina

        except Exception as e:
            print(f"Error parsing timetable file {filepath}: {e}")
            return -1

    def _parse_names_and_drawings(self, filepath: str, version: int) -> None:
        """Parses the text lists of names (locomotives, wagons, stations, pociągi, szopy).
        Preserves empty lines inside name sections and names containing commas."""
        with open(filepath, 'rb') as f:
            raw_bytes = f.read()
        raw_text = raw_bytes.decode('windows-1250', errors='replace').replace('\r\r\n', '\n').replace('\r\n', '\n').replace('\r', '\n')
        raw_lines = raw_text.split('\n')

        total = len(raw_lines)
        idx = 0

        def next_non_empty() -> str:
            nonlocal idx
            while idx < total and not raw_lines[idx].strip():
                idx += 1
            if idx >= total:
                return ""
            val = raw_lines[idx].strip()
            idx += 1
            return val

        def skip_non_empty(count: int) -> None:
            for _ in range(count):
                next_non_empty()

        # Numeric/header sections
        next_non_empty()  # version
        next_non_empty()  # stc file
        pomin_val = int(next_non_empty().split(',')[0])
        skip_non_empty(pomin_val)

        train_count_val = abs(int(next_non_empty().split(',')[0]))
        skip_non_empty(train_count_val)

        next_non_empty()  # start hour

        przejscia_val = int(next_non_empty().split(',')[0])
        skip_non_empty(przejscia_val)

        self.ilosc_nazw_lokow = int(next_non_empty().split(',')[0])
        self.ilosc_prawdopodobienstw = int(next_non_empty().split(',')[0])
        skip_non_empty(self.ilosc_prawdopodobienstw)

        self.ilosc_skladow = int(next_non_empty().split(',')[0])
        skip_non_empty(self.ilosc_skladow)

        ilosc_nazw_wagonow = int(next_non_empty().split(',')[0])
        self.ilosc_rysunkow = ilosc_nazw_wagonow + self.ilosc_nazw_lokow
        self.nazwy_rysunkow = [""] * (self.ilosc_rysunkow + 1)
        self.nazwa_typu = [""] * (self.ilosc_rysunkow + 1)
        self.numer_typu = [0] * (self.ilosc_rysunkow + 1)
        self.hierarchia_lokow = [0] * self.ilosc_nazw_lokow

        # Load locomotive drawings definitions (handle spaces in type_name like 'Cargo Sprinter')
        for nr in range(1, self.ilosc_nazw_lokow + 1):
            line = next_non_empty()
            parts = line.split()
            if len(parts) >= 4:
                self.nazwy_rysunkow[nr] = parts[0]
                self.nazwa_typu[nr] = " ".join(parts[1:-2])
                try:
                    self.numer_typu[nr] = int(parts[-2])
                except ValueError:
                    self.numer_typu[nr] = 0
                try:
                    self.hierarchia_lokow[nr - 1] = int(parts[-1])
                except ValueError:
                    self.hierarchia_lokow[nr - 1] = 0

        # Load wagon drawings definitions
        for nr in range(self.ilosc_nazw_lokow + 1, self.ilosc_rysunkow + 1):
            line = next_non_empty()
            self.nazwy_rysunkow[nr] = line.rstrip(',').strip()

        def read_name_list(count: int) -> List[str]:
            nonlocal idx
            result: List[str] = []
            # Skip any blank line separator right after the count line only if the
            # remaining lines exceed count by more than needed, otherwise preserve blanks.
            # Actually in .roz files generated by C++, count is immediately followed by
            # `count` lines (some may be empty!). So read raw lines directly.
            for _ in range(count):
                if idx < total:
                    result.append(raw_lines[idx].strip().rstrip(',').strip())
                    idx += 1
                else:
                    result.append("")
            return result

        # Szopy count + names (preserve empty lines & internal commas)
        self.ilosc_nazw_szop = int(next_non_empty().split(',')[0])
        self.nazwa_szopy = read_name_list(self.ilosc_nazw_szop)

        # Stations count + names
        self.ilosc_stacji = int(next_non_empty().split(',')[0])
        self.nazwa = read_name_list(self.ilosc_stacji)

        # Pociagi count + names
        self.ilosc_nazw_pociagow = int(next_non_empty().split(',')[0])
        self.nazwa_pociagu = read_name_list(self.ilosc_nazw_pociagow)

        # Category mapping overrides (if version > 2)
        if version > 2:
            ov_line = next_non_empty()
            if ov_line:
                override_count = int(ov_line.split(',')[0])
                for _ in range(override_count):
                    line = next_non_empty()
                    if not line:
                        continue
                    parts = line.split()
                    if len(parts) >= 4:
                        ind = int(parts[0])
                        if 0 <= ind < len(self.typ_rodzaju_pociagu):
                            self.typ_rodzaju_pociagu[ind] = int(parts[1])
                            self.nazwa_typ_rodzaju_pociagu[ind][0] = parts[2]
                            self.nazwa_typ_rodzaju_pociagu[ind][1] = parts[3]

    def sortuj(self, criterion: int) -> None:
        """Sorts the timetable indices by departure or arrival times (stable Timsort replacement for C++ bubblesort)."""
        if criterion == ODJAZD:
            # Build sorting list
            sort_list = []
            for i in range(self.ilosc_pociagow):
                # Key 2: connect state digit
                k2 = self.rozklad[i][12] - (self.rozklad[i][12] // 10) * 10
                # Key 1: departure time (scheduled or real)
                k1 = self.rozklad[i][5] if self.rozklad[i][SZEROKOSC - 1] == NIEOKRESLONA else self.rozklad[i][SZEROKOSC - 1]
                sort_list.append((i, k1, k2))
            
            # C++ sorts stably by k2 first, then stably by k1 -> primary key is k1 (time), secondary is k2 (part digit)
            sort_list.sort(key=lambda x: (x[1], x[2]))
            
            self.odjazd = [[item[0], item[1], item[2]] for item in sort_list]
            
        elif criterion == PRZYJAZD:
            sort_list = []
            for i in range(self.ilosc_pociagow):
                # Key 2: split state digit
                k2 = self.rozklad[i][11] - (self.rozklad[i][11] // 10) * 10
                # Key 1: arrival time (scheduled or real)
                k1 = self.rozklad[i][1] if self.rozklad[i][SZEROKOSC - 2] == NIEOKRESLONA else self.rozklad[i][SZEROKOSC - 2]
                sort_list.append((i, k1, k2))
            
            sort_list.sort(key=lambda x: (x[1], x[2]))
            self.przyjazd = [[item[0], item[1], item[2]] for item in sort_list]

    def dodaj_czas(self, t1: int, t2: int) -> int:
        """Helper to add minutes to a time encoded in HHMM format (matches C++ truncation toward 0)."""
        sign = -1 if t1 < 0 else 1
        a = abs(t1)
        m1 = sign * ((a // 100) * 60 + (a % 100)) + t2
        if m1 < 0:
            m1 = 0
        return (m1 // 60) * 100 + (m1 % 60)

    # Logic Getters/Setters matching C++
    def get_bocznica_towarowe(self) -> bool:
        return self.bocznica_towarowe

    def get_gra_testowa(self) -> bool:
        return self.gra_testowa

    def set_gra_testowa(self, test: bool) -> None:
        self.gra_testowa = test

    def czy_gra_testowa(self) -> bool:
        return self.gra_testowa

    def czy_podglad(self) -> bool:
        return self.ilosc_skladow > 0

    def get_ilosc_pociagow(self) -> int:
        return self.ilosc_pociagow

    def get_ilosc_rysunkow(self) -> int:
        return self.ilosc_rysunkow

    def czy_laczenie(self, pozycja: int, rodzaj: int) -> int:
        if rodzaj == NIEOKRESLONA:
            return self.rozklad[pozycja][12]
        elif rodzaj == PRZYJAZD:
            return self.rozklad[self.przyjazd[pozycja][0]][12]
        else:
            return self.rozklad[self.odjazd[pozycja][0]][12]

    def czy_rozlaczenie(self, pozycja: int, rodzaj: int) -> int:
        if rodzaj == NIEOKRESLONA:
            return self.rozklad[pozycja][11]
        elif rodzaj == PRZYJAZD:
            return self.rozklad[self.przyjazd[pozycja][0]][11]
        else:
            return self.rozklad[self.odjazd[pozycja][0]][11]

    def czy_zmiana_loka(self, pozycja: int, rodzaj: int, przejscia_enabled: bool) -> bool:
        train_idx = self.przyjazd[pozycja][0] if rodzaj == PRZYJAZD else self.odjazd[pozycja][0]
        
        a = self.rozklad[train_idx][4]
        b = self.rozklad[train_idx][8]
        
        if a >= 1000 or b >= 1000 or a < 0 or b < 0:
            return False
            
        la = self.przejscia[a][5] if self.przejscia[a][5] != 0 else self.przejscia[a][0]
        lb = self.przejscia[b][5] if self.przejscia[b][5] != 0 else self.przejscia[b][0]
        
        if przejscia_enabled:
            return not (la == lb and self.przejscia[a][1] == self.przejscia[b][1])
        else:
            return not (la == lb)

    def get_dokad(self, pozycja: int) -> int:
        return self.rozklad[pozycja][6]

    def get_dokad_str(self, pozycja: int, rodzaj: int) -> str:
        if rodzaj == NIEOKRESLONA:
            train_idx = pozycja
            dokad = 0 if self.rozklad[train_idx][0] in (POCIAG_DOCELOWY, POCIAG_DOCELOWY_ROZLACZANY) else self.rozklad[train_idx][7]
        elif rodzaj == PRZYJAZD:
            train_idx = self.przyjazd[pozycja][0]
            if self.rozklad[train_idx][0] in (POCIAG_DOCELOWY, POCIAG_DOCELOWY_ROZLACZANY, POCIAG_ZE_STACJI, POCIAG_ZE_STACJI_LACZONY):
                dokad = 0
            else:
                dokad = self.rozklad[train_idx][7]
        else:
            train_idx = self.odjazd[pozycja][0]
            dokad = self.rozklad[train_idx][7]
            
        if 0 <= dokad < len(self.nazwa):
            return self.nazwa[dokad]
        return ""

    def get_skad_str(self, pozycja: int, rodzaj: int) -> str:
        if rodzaj == NIEOKRESLONA and pozycja == NIEOKRESLONA:
            skad = 0
        elif rodzaj == NIEOKRESLONA:
            train_idx = pozycja
            skad = 0 if self.rozklad[train_idx][0] in (POCIAG_ZE_STACJI, POCIAG_ZE_STACJI_LACZONY) else self.rozklad[train_idx][3]
        elif rodzaj == PRZYJAZD:
            train_idx = self.przyjazd[pozycja][0]
            skad = self.rozklad[train_idx][3]
        else:
            train_idx = self.odjazd[pozycja][0]
            if self.rozklad[train_idx][0] in (POCIAG_DOCELOWY, POCIAG_DOCELOWY_ROZLACZANY, POCIAG_ZE_STACJI, POCIAG_ZE_STACJI_LACZONY):
                skad = 0
            else:
                skad = self.rozklad[train_idx][3]
                
        if 0 <= skad < len(self.nazwa):
            return self.nazwa[skad]
        return ""

    def get_godzina(self, pozycja: int, rodzaj: int, godzina: int, ustaw: int = NIEOKRESLONA) -> int:
        if rodzaj == NIEOKRESLONA:
            train_idx = pozycja
        elif rodzaj == PRZYJAZD:
            train_idx = self.przyjazd[pozycja][0]
        else:
            train_idx = self.odjazd[pozycja][0]
            
        field_idx = 1 if godzina == PRZYJAZD else 5
        
        if ustaw != NIEOKRESLONA:
            self.rozklad[train_idx][field_idx] = ustaw
            return ustaw
        return self.rozklad[train_idx][field_idx]

    def get_godzina_rzeczywista(self, pozycja: int, rodzaj: int, godzina: int, ustaw: int = NIEOKRESLONA) -> int:
        if rodzaj == NIEOKRESLONA:
            train_idx = pozycja
        elif rodzaj == PRZYJAZD:
            train_idx = self.przyjazd[pozycja][0]
        else:
            train_idx = self.odjazd[pozycja][0]
            
        field_idx = SZEROKOSC - 2 if godzina == PRZYJAZD else SZEROKOSC - 1
        
        if ustaw != NIEOKRESLONA:
            self.rozklad[train_idx][field_idx] = ustaw
            return ustaw
            
        godz = self.rozklad[train_idx][field_idx]
        if godz == NIEOKRESLONA:
            return self.rozklad[train_idx][1 if godzina == PRZYJAZD else 5]
        return godz

    def get_ilosc_pociagow_w_trakcji_podwojnej(self, rodzaj: int, ograniczenie: int = 0) -> int:
        if not ograniczenie:
            ograniczenie = self.ilosc_pociagow
        licznik = 0
        if rodzaj == PRZYJAZD:
            for i in range(ograniczenie):
                if self.rozklad[self.przyjazd[i][0]][4] < 0:
                    licznik += 1
        else:
            for i in range(ograniczenie):
                if self.rozklad[self.odjazd[i][0]][8] < 0:
                    licznik += 1
                if self.rozklad[self.odjazd[i][0]][0] == POWROT_LOKA:
                    licznik -= 1
        return licznik

    def kasowanie_przejscia(self, pozycja: int) -> None:
        val = self.rozklad[pozycja][4]
        if val >= 1000:
            return
        elif val < 0:
            t = abs(val)
            self.przejscia[t // 1000][5] = 0
            self.przejscia[t % 1000][5] = 0
        else:
            self.przejscia[val][5] = 0

    def korygowanie_przejscia(self, pozycja: int, lok: int, dwa: int = 0) -> None:
        val_dep = self.rozklad[pozycja][8]
        if self.rozklad[pozycja][4] >= 1000:
            return
        elif val_dep < 0:
            t = abs(val_dep)
            if dwa == 1:
                self.przejscia[t // 1000][5] = lok
            elif dwa == 2:
                self.przejscia[t % 1000][5] = lok
        else:
            self.przejscia[val_dep][5] = lok

    def get_lok(self, pozycja: int, rodzaj: int) -> int:
        train_idx = self.przyjazd[pozycja][0] if rodzaj == PRZYJAZD else self.odjazd[pozycja][0]
        field_idx = 4 if rodzaj == PRZYJAZD else 8
        val = self.rozklad[train_idx][field_idx]
        
        if self.rozklad[train_idx][4] >= 1000:
            return self.rozklad[train_idx][4] // 1000
            
        if val < 0:
            l = abs(val)
            l_first = l // 1000
            l_second = l % 1000
            
            la = self.przejscia[l_first][5] if self.przejscia[l_first][5] != 0 else self.przejscia[l_first][0]
            lb = self.przejscia[l_second][5] if self.przejscia[l_second][5] != 0 else self.przejscia[l_second][0]
            
            return -(la * 1000 + lb)
        else:
            return self.przejscia[val][5] if self.przejscia[val][5] != 0 else self.przejscia[val][0]

    def get_lokomotywa(self, pozycja: int, rodzaj: int, punkt: int) -> int:
        if rodzaj == NIEOKRESLONA:
            train_idx = pozycja
        elif rodzaj == PRZYJAZD:
            train_idx = self.przyjazd[pozycja][0]
        else:
            train_idx = self.odjazd[pozycja][0]
            
        field_idx = 4 if punkt == PRZYJAZD else 8
        val = self.rozklad[train_idx][field_idx]
        
        if self.rozklad[train_idx][4] >= 1000:
            return self.rozklad[train_idx][4] // 1000
            
        if val < 0:
            t = abs(val)
            if punkt == PRZYJAZD:
                la = self.przejscia[t // 1000][5] if self.przejscia[t // 1000][5] != 0 else self.przejscia[t // 1000][0]
                lb = self.przejscia[t % 1000][5] if self.przejscia[t % 1000][5] != 0 else self.przejscia[t % 1000][0]
            else:
                la = self.przejscia[t // 1000][0]
                lb = self.przejscia[t % 1000][0]
            return -(la * 1000 + lb)
        else:
            if punkt == PRZYJAZD:
                return self.przejscia[val][5] if self.przejscia[val][5] != 0 else self.przejscia[val][0]
            else:
                return self.przejscia[val][0]

    def get_nazwa_pociagu(self, pozycja: int, rodzaj: int, godzina: int) -> str:
        if rodzaj == NIEOKRESLONA:
            train_idx = pozycja
        elif rodzaj == PRZYJAZD:
            train_idx = self.przyjazd[pozycja][0]
        else:
            train_idx = self.odjazd[pozycja][0]
            
        nr = self.rozklad[train_idx][20] if godzina == PRZYJAZD else self.rozklad[train_idx][21]
        
        if not nr or nr > len(self.nazwa_pociagu):
            return ""
        return self.nazwa_pociagu[nr - 1]

    def get_nazwa_rodzaj_typ(self, pozycja: int, rodzaj: int) -> str:
        if rodzaj == NIEOKRESLONA:
            train_idx = pozycja
            field_idx = 13
        elif rodzaj == PRZYJAZD:
            train_idx = self.przyjazd[pozycja][0]
            field_idx = 13
        else:
            train_idx = self.odjazd[pozycja][0]
            field_idx = 14
        if not (0 <= train_idx < len(self.rozklad)):
            return ""
        r = self.rozklad[train_idx][field_idx]
        if 0 <= r < len(self.nazwa_typ_rodzaju_pociagu):
            return self.nazwa_typ_rodzaju_pociagu[r][1][:1]
        return ""

    def get_rodzaj(self, pozycja: int, rodzaj: int) -> str:
        if rodzaj == NIEOKRESLONA:
            train_idx = pozycja
            field_idx = 13
        elif rodzaj == PRZYJAZD:
            train_idx = self.przyjazd[pozycja][0]
            field_idx = 13
        else:
            train_idx = self.odjazd[pozycja][0]
            field_idx = 14
        if not (0 <= train_idx < len(self.rozklad)):
            return ""
        r = self.rozklad[train_idx][field_idx]
        if 0 <= r < len(self.nazwa_typ_rodzaju_pociagu):
            return self.nazwa_typ_rodzaju_pociagu[r][0]
        return ""

    def Rodzaj(self, pozycja: int, rodzaj: int) -> str:
        return self.get_rodzaj(pozycja, rodzaj)

    def Wyprzedzenie(self, ustaw: int = NIEOKRESLONA) -> int:
        if ustaw != NIEOKRESLONA:
            self.wyprzedzenie = ustaw if ustaw > 15 else 15
        return self.wyprzedzenie

    def get_nazwa_typu(self, i: int) -> str:
        if 0 <= i < len(self.nazwa_typu):
            return self.nazwa_typu[i]
        return ""

    def nowa_doba(self) -> None:
        for i in range(self.ilosc_pociagow):
            if self.rozklad[i][1] >= POLNOC:
                self.rozklad[i][1] -= POLNOC
                self.rozklad[i][SZEROKOSC - 2] = NIEOKRESLONA
            else:
                if self.rozklad[i][SZEROKOSC - 2] >= POLNOC:
                    self.rozklad[i][SZEROKOSC - 2] -= POLNOC
                self.rozklad[i][1] = -self.rozklad[i][1]
            if self.rozklad[i][5] >= POLNOC:
                self.rozklad[i][5] -= POLNOC
                self.rozklad[i][SZEROKOSC - 1] = NIEOKRESLONA
            else:
                if self.rozklad[i][SZEROKOSC - 1] >= POLNOC:
                    self.rozklad[i][SZEROKOSC - 1] -= POLNOC
                else:
                    self.rozklad[i][SZEROKOSC - 1] = 0
                self.rozklad[i][5] = -self.rozklad[i][5]

    def NowaDoba(self) -> None:
        self.nowa_doba()

    def get_numer_str(self, pozycja: int, rodzaj: int, godzina: int) -> str:
        if rodzaj == NIEOKRESLONA:
            train_idx = pozycja
        elif rodzaj == PRZYJAZD:
            train_idx = self.przyjazd[pozycja][0]
        else:
            train_idx = self.odjazd[pozycja][0]
            
        nr = self.rozklad[train_idx][9] if godzina == PRZYJAZD else self.rozklad[train_idx][10]
        if not nr:
            return ""
        return str(nr)

    def get_numer_czesci(self, pozycja: int, rodzaj: int) -> int:
        if pozycja < 0 or pozycja >= len(self.rozklad):
            return 0
        val = self.rozklad[pozycja][11 if rodzaj == PRZYJAZD else 12]
        if not val or val <= 0:
            return 0
        return val % 10

    def get_numer_typu(self, i: int) -> int:
        if 0 <= i < len(self.numer_typu):
            return self.numer_typu[i]
        return 0

    def get_numer_w_rozkladzie(self, pozycja: int, rodzaj: int, laczenie: bool = False) -> int:
        """Returns the train index inside the raw timetable table."""
        if rodzaj == NIEOKRESLONA:
            return pozycja
        elif rodzaj == PRZYJAZD:
            train_idx = self.przyjazd[pozycja][0]
            if laczenie:
                return self.rozklad[train_idx][11]
            return train_idx
        else:
            train_idx = self.odjazd[pozycja][0]
            if laczenie:
                return self.rozklad[train_idx][11]
            return train_idx

    def NumerWRozkladzie(self, pozycja: int, rodzaj: int, laczenie: bool = False) -> int:
        return self.get_numer_w_rozkladzie(pozycja, rodzaj, laczenie)

    def NumerCzesci(self, pozycja: int, rodzaj: int) -> int:
        return self.get_numer_czesci(pozycja, rodzaj)

    def opoznienie_update(self, czas: int) -> int:
        """Decides train delays at the wyprzedzenie interval (matches C++ Rozklad.cpp:1030-1285)."""
        wynik = 0
        if self.czy_gra_testowa():
            return 0

        early_max = {
            TOWAROWY: 5,
            OSOBOWY: 5,
            PODMIEJSKI: 2,
            POSPIESZNY: 10,
            KWALIFIKOWANY: 10,
            SPECJALNY: 14,
        }
        pm_idx = {
            PODMIEJSKI: 0,
            OSOBOWY: 1,
            POSPIESZNY: 2,
            KWALIFIKOWANY: 3,
            TOWAROWY: 4,
            SPECJALNY: 5,
        }

        for i in range(self.ilosc_pociagow):
            if (self.rozklad[i][SZEROKOSC - 2] == NIEOKRESLONA and
                self.dodaj_czas(self.rozklad[i][1], -self.wyprzedzenie) <= czas and
                self.rozklad[i][0] not in (POCIAG_ROZLACZANY, POCIAG_DOCELOWY_ROZLACZANY)):

                pr = random.randint(0, 100)
                cat = self.rodzaj_typ(self.rozklad[i][13])
                if cat not in pm_idx:
                    continue
                p_acc, p_del = self.plusminus[pm_idx[cat]]
                op = False

                if p_acc > pr:
                    pr_val = random.randint(0, early_max[cat])
                    self.rozklad[i][SZEROKOSC - 2] = self.dodaj_czas(self.rozklad[i][1], -pr_val)
                    self.rozklad[i][SZEROKOSC - 1] = self.rozklad[i][5]
                    wynik = 1
                elif (p_acc + p_del) > pr:
                    op = True
                elif (p_acc + p_del + 1) > pr:
                    if cat == PODMIEJSKI:
                        pr_val = random.randint(0, 9)
                    else:
                        pr_val = random.randint(0, 19) + 120
                    self.rozklad[i][SZEROKOSC - 2] = self.dodaj_czas(self.rozklad[i][1], pr_val)
                    self.rozklad[i][SZEROKOSC - 1] = self.dodaj_czas(self.rozklad[i][5], pr_val + 30)
                    wynik = 1
                else:
                    self.rozklad[i][SZEROKOSC - 2] = self.rozklad[i][1]
                    self.rozklad[i][SZEROKOSC - 1] = self.rozklad[i][5]

                if op:
                    roll = random.randint(1, 100)
                    if roll < 50:
                        d_min = random.randint(1, 10)
                    elif roll < 70:
                        d_min = random.randint(11, 30)
                    elif roll < 85:
                        d_min = random.randint(31, 60)
                    elif roll < 95:
                        d_min = random.randint(61, 90)
                    else:
                        d_min = random.randint(91, 120)
                    if cat == PODMIEJSKI:
                        d_min = random.randint(0, 4)

                    self.rozklad[i][SZEROKOSC - 2] = self.dodaj_czas(self.rozklad[i][1], d_min)
                    if self.rozklad[i][0] in (POCIAG_DOCELOWY, POCIAG_DOCELOWY_ROZLACZANY):
                        godz_od = self.dodaj_czas(self.rozklad[i][SZEROKOSC - 2], 10)
                        self.rozklad[i][SZEROKOSC - 1] = godz_od if godz_od > self.rozklad[i][5] else self.rozklad[i][5]
                    else:
                        self.rozklad[i][SZEROKOSC - 1] = self.dodaj_czas(self.rozklad[i][5], d_min)
                    wynik = 1

                # Propagate across split chain [11]
                if self.rozklad[i][11]:
                    godz = self.rozklad[i][SZEROKOSC - 2]
                    r = self.rozklad[i][11] // 10
                    b = self.rozklad[i][1]
                    diff = (godz // 100) * 60 + (godz % 100) - ((b // 100) * 60 + (b % 100))
                    steps = 0
                    while 0 <= r < self.ilosc_pociagow and steps < self.ilosc_pociagow + 2:
                        self.rozklad[r][SZEROKOSC - 2] = godz
                        self.rozklad[r][SZEROKOSC - 1] = self.dodaj_czas(self.rozklad[r][5], diff)
                        if self.rozklad[r][12]:
                            self._sync_merge_departure(r)
                        nxt = self.rozklad[r][11]
                        if (nxt - (nxt // 10) * 10) == 1 or nxt == 0:
                            break
                        r = nxt // 10
                        steps += 1

                # Propagate across merge chain [12]
                if self.rozklad[i][12]:
                    self._sync_merge_departure(i)

                # Random locomotive substitution
                lok = self.rozklad[i][4]
                lok2 = -1
                if lok >= 1000:
                    continue
                elif lok < -1000:
                    lok_abs = -lok
                    lok2 = lok_abs % 1000
                    lok = lok_abs // 1000
                for cand in (lok, lok2):
                    if cand < 0 or cand >= len(self.przejscia):
                        continue
                    if self.przejscia[cand][2] >= 0 or self.przejscia[cand][5] or not self.przejscia[cand][4]:
                        continue
                    prob_row = abs(self.przejscia[cand][4]) - 1
                    if not (0 <= prob_row < len(self.prawdopodobienstwa)):
                        continue
                    losowa = random.randint(0, 100)
                    suma = 0
                    row = self.prawdopodobienstwa[prob_row]
                    for p_idx in range(min(self.ilosc_nazw_lokow, len(row))):
                        suma += row[p_idx]
                        if suma > losowa:
                            self.przejscia[cand][6] = self.przejscia[cand][0]
                            self.przejscia[cand][0] = p_idx + 1
                            break

        if wynik == 1:
            self.sortuj(ODJAZD)
            self.sortuj(PRZYJAZD)

        return wynik

    def _sync_merge_departure(self, start_idx: int) -> None:
        godz_od = self.rozklad[start_idx][SZEROKOSC - 1]
        rr = start_idx
        steps = 0
        while 0 <= rr < self.ilosc_pociagow and steps < self.ilosc_pociagow + 2:
            if self.rozklad[rr][SZEROKOSC - 1] > godz_od:
                godz_od = self.rozklad[rr][SZEROKOSC - 1]
            nxt = self.rozklad[rr][12] // 10
            if nxt == start_idx or nxt == rr:
                break
            rr = nxt
            steps += 1
        rr = start_idx
        steps = 0
        while 0 <= rr < self.ilosc_pociagow and steps < self.ilosc_pociagow + 2:
            self.rozklad[rr][SZEROKOSC - 1] = godz_od
            nxt = self.rozklad[rr][12] // 10
            if nxt == start_idx or nxt == rr:
                break
            rr = nxt
            steps += 1

    def Opoznienie(self, *args) -> int:
        if len(args) == 1:
            return self.opoznienie_update(args[0])
        pozycja = args[0]
        rodzaj = args[1]
        if len(args) == 2:
            return self.opoznienie_get_set(pozycja, rodzaj, 0, rodzaj)
        opoznienie = args[2]
        godzina = args[3] if len(args) > 3 else NIEOKRESLONA
        return self.opoznienie_get_set(pozycja, rodzaj, opoznienie, godzina)

    @staticmethod
    def _delay_minutes(real_hhmm: int, sched_hhmm: int) -> int:
        b = sched_hhmm
        if b < 0:
            b = -b
            bm = 1440 - ((b // 100) * 60 + (b % 100))
            b_mins = -bm
        else:
            b_mins = (b // 100) * 60 + (b % 100)
        a_mins = (real_hhmm // 100) * 60 + (real_hhmm % 100)
        return a_mins - b_mins

    def opoznienie_get_set(self, pozycja: int, rodzaj: int, opoznienie: int = 0, godzina: int = NIEOKRESLONA) -> int:
        """Matches C++ tRozklad::Opoznienie(pozycja, rodzaj, opoznienie, godzina).
        Adds `opoznienie` to CURRENT real time (never overwrites from scheduled time)
        and does NOT call sortuj() so active loops like TworzPociagi remain stable."""
        if rodzaj == NIEOKRESLONA:
            if not (0 <= pozycja < len(self.rozklad)):
                return 0
            if godzina == PRZYJAZD:
                if self.rozklad[pozycja][SZEROKOSC - 2] != NIEOKRESLONA:
                    if opoznienie:
                        self.rozklad[pozycja][SZEROKOSC - 2] = self.dodaj_czas(self.rozklad[pozycja][SZEROKOSC - 2], opoznienie)
                    return self._delay_minutes(self.rozklad[pozycja][SZEROKOSC - 2], self.rozklad[pozycja][1])
            else:
                if self.rozklad[pozycja][SZEROKOSC - 1] != NIEOKRESLONA:
                    if opoznienie:
                        self.rozklad[pozycja][SZEROKOSC - 1] = self.dodaj_czas(self.rozklad[pozycja][SZEROKOSC - 1], opoznienie)
                    return self._delay_minutes(self.rozklad[pozycja][SZEROKOSC - 1], self.rozklad[pozycja][5])
            return 0
        elif rodzaj == PRZYJAZD:
            if not (0 <= pozycja < len(self.przyjazd)):
                return 0
            train_idx = self.przyjazd[pozycja][0]
            if not (0 <= train_idx < len(self.rozklad)):
                return 0
            if self.rozklad[train_idx][SZEROKOSC - 2] != NIEOKRESLONA:
                if opoznienie:
                    new_real = self.dodaj_czas(self.rozklad[train_idx][SZEROKOSC - 2], opoznienie)
                    self.rozklad[train_idx][SZEROKOSC - 2] = new_real
                    if self.rozklad[train_idx][11]:
                        rr = self.rozklad[train_idx][11] // 10
                        steps = 0
                        while 0 <= rr < self.ilosc_pociagow and rr != train_idx and steps < self.ilosc_pociagow + 2:
                            self.rozklad[rr][SZEROKOSC - 2] = new_real
                            nxt = self.rozklad[rr][11] // 10
                            if nxt == rr:
                                break
                            rr = nxt
                            steps += 1
                return self._delay_minutes(self.rozklad[train_idx][SZEROKOSC - 2], self.rozklad[train_idx][1])
            return 0
        else:
            if not (0 <= pozycja < len(self.odjazd)):
                return 0
            train_idx = self.odjazd[pozycja][0]
            if not (0 <= train_idx < len(self.rozklad)):
                return 0
            if self.rozklad[train_idx][SZEROKOSC - 1] != NIEOKRESLONA:
                if opoznienie:
                    self.rozklad[train_idx][SZEROKOSC - 1] = self.dodaj_czas(self.rozklad[train_idx][SZEROKOSC - 1], opoznienie)
                return self._delay_minutes(self.rozklad[train_idx][SZEROKOSC - 1], self.rozklad[train_idx][5])
            return 0

    def get_peron(self, pozycja: int, rodzaj: int, godzina: int) -> int:
        if rodzaj == NIEOKRESLONA:
            train_idx = pozycja
        elif rodzaj == PRZYJAZD:
            train_idx = self.przyjazd[pozycja][0]
        else:
            train_idx = self.odjazd[pozycja][0]
            
        return self.rozklad[train_idx][18 if godzina == PRZYJAZD else 19]

    def get_peron_str(self, peron: int) -> str:
        if peron > 0:
            return str(peron)
        return ""

    def get_plusminus(self, x: int, y: int, wartosc: int = NIEOKRESLONA) -> int:
        if wartosc != NIEOKRESLONA:
            self.plusminus[x][y] = wartosc
            return wartosc
        return self.plusminus[x][y]

    def get_podglad(self, pozycja: int) -> List[int]:
        if 0 <= pozycja < len(self.rozklad):
            nr = self.rozklad[pozycja][17]
            if 0 <= nr < len(self.sklady):
                return list(self.sklady[nr])
        return []

    def powrot_loka(self, odnosnik: int, lok: int, wjazd: int = NIEOKRESLONA) -> None:
        if lok == NIEOKRESLONA:
            # Remove the PowrotLoka entry
            if 0 <= odnosnik < self.ilosc_pociagow:
                self.rozklad.pop(odnosnik)
                self.rozklad.append([0] * SZEROKOSC) # Keep size padded
                self.ilosc_pociagow -= 1
        else:
            # Append a new PowrotLoka entry to the timetable list
            self.rozklad[self.ilosc_pociagow] = [0] * SZEROKOSC
            self.rozklad[self.ilosc_pociagow][0] = POWROT_LOKA
            self.rozklad[self.ilosc_pociagow][1] = self.dodaj_czas(self.rozklad[odnosnik][1], 30)
            self.rozklad[self.ilosc_pociagow][SZEROKOSC - 2] = self.rozklad[self.ilosc_pociagow][1]
            self.rozklad[self.ilosc_pociagow][2] = wjazd
            self.rozklad[self.ilosc_pociagow][4] = lok * 1000
            self.rozklad[self.ilosc_pociagow][13] = POWROT_LOKA
            self.rozklad[self.ilosc_pociagow][15] = BEDZIE
            self.rozklad[self.ilosc_pociagow][SZEROKOSC - 1] = 9999
            
            self.ilosc_pociagow += 1
            
        self.sortuj(PRZYJAZD)
        self.sortuj(ODJAZD)

    def get_pozycja_start(self, nr: int) -> int:
        return self.rozklad[nr][23]

    def get_przejscia_val(self, x: int, y: int) -> int:
        return abs(self.przejscia[x][y])

    def get_rodzaj_numer(self, pozycja: int, rodzaj: int) -> int:
        if rodzaj == NIEOKRESLONA:
            train_idx = pozycja
            col = 13
        elif rodzaj == PRZYJAZD:
            train_idx = self.przyjazd[pozycja][0]
            col = 13
        else:
            train_idx = self.odjazd[pozycja][0]
            col = 14
        return self.rozklad[train_idx][col]

    def rodzaj_typ(self, typ: int) -> int:
        if 0 <= typ < len(self.typ_rodzaju_pociagu):
            return self.typ_rodzaju_pociagu[typ]
        return -1

    def get_rodzaj_wagonu(self, pozycja: int, rodzaj: int) -> int:
        if rodzaj == NIEOKRESLONA:
            train_idx = pozycja
        elif rodzaj == PRZYJAZD:
            train_idx = self.przyjazd[pozycja][0]
        else:
            train_idx = self.odjazd[pozycja][0]
            
        return self.rozklad[train_idx][16]

    def get_stan(self, pozycja: int, rodzaj: int, ustaw: int = NIEOKRESLONA) -> int:
        if pozycja < 0:
            return JEST
        if rodzaj == NIEOKRESLONA:
            train_idx = pozycja
        elif rodzaj == PRZYJAZD:
            train_idx = self.przyjazd[pozycja][0]
        else:
            train_idx = self.odjazd[pozycja][0]
            
        if ustaw != NIEOKRESLONA:
            self.rozklad[train_idx][15] = ustaw
            if rodzaj == PRZYJAZD and ustaw in (WJEZDZA, CZEKA_NA_WJAZD) and self.rozklad[train_idx][11]:
                godz = self.rozklad[train_idx][SZEROKOSC - 2]
                rr = self.rozklad[train_idx][11] // 10
                steps = 0
                while 0 <= rr < self.ilosc_pociagow and rr != train_idx and steps < self.ilosc_pociagow + 2:
                    self.rozklad[rr][SZEROKOSC - 2] = godz
                    self.rozklad[rr][15] = ustaw
                    nxt = self.rozklad[rr][11] // 10
                    if nxt == rr:
                        break
                    rr = nxt
                    steps += 1
            return ustaw
        return self.rozklad[train_idx][15]

    def get_szopa_str(self, numer: int) -> str:
        if 0 <= numer < len(self.nazwa_szopy):
            return self.nazwa_szopy[numer]
        return ""

    def get_szopa_idx(self, pozycja: int, rodzaj: int, punkt: int = NIEOKRESLONA) -> int:
        """Matches C++ tRozklad::Szopa(int pozycja, int rodzaj, int punkt)."""
        if rodzaj == NIEOKRESLONA:
            train_idx = pozycja
            if not (0 <= train_idx < len(self.rozklad)):
                return NIEOKRESLONA
            if self.rozklad[train_idx][4] >= 1000:
                return self.rozklad[train_idx][8]
            if punkt == PRZYJAZD:
                val = self.rozklad[train_idx][4]
                if val < 0:
                    t = -val
                    t1, t2 = t // 1000, t % 1000
                    b = (0 if self.przejscia[t1][5] else self.przejscia[t1][1]) * 1000
                    b += 0 if self.przejscia[t2][5] else self.przejscia[t2][1]
                    return -b
                return 0 if self.przejscia[val][5] else self.przejscia[val][1]
            else:
                val = self.rozklad[train_idx][8]
                if val < 0:
                    t = -val
                    t1, t2 = t // 1000, t % 1000
                    return -(self.przejscia[t1][1] * 1000 + self.przejscia[t2][1])
                return self.przejscia[val][1]
        elif rodzaj == PRZYJAZD:
            train_idx = self.przyjazd[pozycja][0]
            if self.rozklad[train_idx][4] >= 1000:
                b = self.rozklad[train_idx][8]
            elif self.rozklad[train_idx][4] < 0:
                t = -self.rozklad[train_idx][4]
                t1, t2 = t // 1000, t % 1000
                b = (0 if self.przejscia[t1][5] else self.przejscia[t1][1]) * 1000
                b += 0 if self.przejscia[t2][5] else self.przejscia[t2][1]
                b = -b
            else:
                val = self.rozklad[train_idx][4]
                b = 0 if self.przejscia[val][5] else self.przejscia[val][1]
            if self.rozklad[train_idx][11]:
                t = self.rozklad[train_idx][11] % 10
                if t != 1:
                    return NIEOKRESLONA
            return b
        else:
            train_idx = self.odjazd[pozycja][0]
            if self.rozklad[train_idx][4] >= 1000:
                b = self.rozklad[train_idx][8]
            elif self.rozklad[train_idx][8] < 0:
                t = -self.rozklad[train_idx][8]
                t1, t2 = t // 1000, t % 1000
                b = -(self.przejscia[t1][1] * 1000 + self.przejscia[t2][1])
            else:
                b = self.przejscia[self.rozklad[train_idx][8]][1]
            if self.rozklad[train_idx][12]:
                t = self.rozklad[train_idx][12] % 10
                if t != 1:
                    return NIEOKRESLONA
            return b

    def get_tor_start(self, nr: int) -> int:
        return self.rozklad[nr][24]

    def get_typ_pociagu(self, pozycja: int, rodzaj: int, ustaw: int = NIEOKRESLONA) -> int:
        if pozycja < 0:
            return POWROT_LOKA
        if rodzaj == NIEOKRESLONA:
            train_idx = pozycja
        elif rodzaj == PRZYJAZD:
            train_idx = self.przyjazd[pozycja][0]
        else:
            train_idx = self.odjazd[pozycja][0]
            
        if ustaw != NIEOKRESLONA:
            self.rozklad[train_idx][0] = ustaw
            return ustaw
        return self.rozklad[train_idx][0]

    def get_wjazd_wsp(self, pozycja: int, rodzaj: int) -> int:
        if rodzaj == PRZYJAZD:
            return self.rozklad[self.przyjazd[pozycja][0]][2]
        elif rodzaj == ODJAZD:
            return self.rozklad[self.odjazd[pozycja][0]][2]
        return self.rozklad[pozycja][2]

    def get_wspolrzedna_start(self, nr: int) -> int:
        return self.rozklad[nr][22]

    def get_wyjazd_wsp(self, pozycja: int, rodzaj: int) -> int:
        if rodzaj == NIEOKRESLONA:
            return self.rozklad[pozycja][6]
        elif rodzaj == PRZYJAZD:
            return self.rozklad[self.przyjazd[pozycja][0]][6]
        return self.rozklad[self.odjazd[pozycja][0]][6]

    def save_state(self, filepath: str) -> None:
        """Appends timetable state to a savegame file in the original format."""
        with open(filepath, "a", encoding="windows-1250") as f:
            f.write(f"{self.ilosc_pociagow}\n")
            for i in range(self.ilosc_pociagow):
                row = self.rozklad[i]
                # Format exactly as HHMM or integers
                line = " ".join(map(str, row))
                f.write(line + "\n")

    def load_state_file(self, f) -> None:
        """Loads timetable state from an opened original savegame file."""
        line = f.readline().strip()
        self.ilosc_pociagow = int(line)
        
        # Grow arrays if needed
        self.rozklad = [[0] * SZEROKOSC for _ in range(2 * self.ilosc_pociagow)]
        
        for i in range(self.ilosc_pociagow):
            line = f.readline().strip()
            row = list(map(int, line.split()))
            for j in range(len(row)):
                if j < SZEROKOSC:
                    self.rozklad[i][j] = row[j]
                    
        self.sortuj(PRZYJAZD)
        self.sortuj(ODJAZD)

    # C++ Compatibility Interface for Station logic
    def Lokomotywa(self, pozycja: int, rodzaj: int, punkt: int) -> int:
        return self.get_lokomotywa(pozycja, rodzaj, punkt)

    def Tor(self, nr: int) -> int:
        return self.get_tor_start(nr)

    def Godzina(self, pozycja: int, rodzaj: int, godzina: int, ustaw: int = NIEOKRESLONA) -> int:
        return self.get_godzina(pozycja, rodzaj, godzina, ustaw)

    def Wspolrzedna(self, nr: int) -> int:
        return self.get_wspolrzedna_start(nr)

    def GraTestowa(self, test: bool = None) -> bool:
        if test is not None:
            self.set_gra_testowa(test)
            return False
        return self.get_gra_testowa()

    def Szopa(self, *args):
        if len(args) == 1:
            return self.get_szopa_str(args[0])
        pozycja = args[0]
        rodzaj = args[1]
        punkt = args[2] if len(args) > 2 else NIEOKRESLONA
        return self.get_szopa_idx(pozycja, rodzaj, punkt)


    def Stan(self, pozycja: int, rodzaj: int, ustaw: int = NIEOKRESLONA) -> int:
        return self.get_stan(pozycja, rodzaj, ustaw)

    def PowrotLoka(self, odnosnik: int, lok: int, wjazd: int = NIEOKRESLONA) -> None:
        self.powrot_loka(odnosnik, lok, wjazd)

    def GodzinaRzeczywista(self, pozycja: int, rodzaj: int, godzina: int, ustaw: int = NIEOKRESLONA) -> int:
        return self.get_godzina_rzeczywista(pozycja, rodzaj, godzina, ustaw)

    def TypPociagu(self, pozycja: int, rodzaj: int, ustaw: int = NIEOKRESLONA) -> int:
        return self.get_typ_pociagu(pozycja, rodzaj, ustaw)

    def Pozycja(self, nr: int) -> int:
        return self.get_pozycja_start(nr)

    def RodzajWagonu(self, pozycja: int, rodzaj: int) -> int:
        return self.get_rodzaj_wagonu(pozycja, rodzaj)

    def Wjazd(self, pozycja: int, rodzaj: int) -> int:
        return self.get_wjazd_wsp(pozycja, rodzaj)

    def NazwaRodzajTyp(self, pozycja: int, rodzaj: int) -> str:
        return self.get_nazwa_rodzaj_typ(pozycja, rodzaj)

    def Peron(self, pozycja: int, rodzaj: int, godzina: int) -> int:
        return self.get_peron(pozycja, rodzaj, godzina)

    def Wyjazd(self, pozycja: int, rodzaj: int) -> int:
        return self.get_wyjazd_wsp(pozycja, rodzaj)

    def Numer(self, pozycja: int, rodzaj: int, godzina: int) -> str:
        return self.get_numer_str(pozycja, rodzaj, godzina)

    def Dokad(self, pozycja: int, rodzaj: int = None):
        if rodzaj is None:
            return self.get_dokad(pozycja)
        return self.get_dokad_str(pozycja, rodzaj)

    def CzyLaczenie(self, pozycja: int, rodzaj: int) -> int:
        return self.czy_laczenie(pozycja, rodzaj)

    def Skad(self, pozycja: int, rodzaj: int) -> str:
        return self.get_skad_str(pozycja, rodzaj)

    def NazwaTypu(self, i: int) -> str:
        return self.get_nazwa_typu(i)



