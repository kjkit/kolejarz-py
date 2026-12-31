import os
import random
from typing import List, Optional, Tuple, Union

from core.time import GameTime, NewDayException
from core.train_object import TrainObject
from core.locomotive_shed import LocomotiveShed, POJEMNOSC, CZAS_NAPRAWY, CZAS_ZAMAWIANIA, NAPRAWIANYCH_JEDNOCZESNIE
from core.timetable import (
    Timetable, PODMIEJSKI, OSOBOWY, POSPIESZNY, KWALIFIKOWANY, TOWAROWY, SPECJALNY,
    POCIAG_DOCELOWY, POCIAG_ZE_STACJI, POCIAG_PRZELOTOWY, POCIAG_ROZLACZANY,
    POCIAG_DOCELOWY_ROZLACZANY, POCIAG_BEZ_ZATRZYMANIA, POCIAG_ZE_STACJI_LACZONY,
    POWROT_LOKA, PRZYJAZD, ODJAZD, NIEOKRESLONA, BEDZIE, JEST, BYL,
    CZEKA_NA_WJAZD, CZEKA_NA_WYJAZD, WJEZDZA
)

# Constants matching Stacja.h
PUSTY = 0
POLE_WOLNE = 0
POLE_ZAREZERWOWANE = 1
POLE_ZAJETE = 2
WYBOR_TRASY = 3
WYBOR_TRASY_POCIAG = 4

STOI = 0
JEDZIE = 1
RUSZA = 2



WJAZD = 1
WYJAZD = 2
WJAZD_WYJAZD = 3
PERON = 4
BOCZNICA = 5
PKT_POSTOJOWY = 6
PKT_DLA_LOKOMOTYW = 7
LOKOWNIA = 8
PERON_TOWAROWY = 9

DLUGOSC_PUNKTU = 5
DLUGOSC_POSTOJOWYCH = 10
ROZMIAR_MIJANKI = 30
WOLNA_MIJANKA = -1
WYJEZDZA = -4

OK = 0
BLAD = 1
BRAK_TRASY = 2
BRAK_JEDNOZNACZNOSCI = 3
TRASY_ZAJETE = 5

POCZATEK_BOCZNICY = 55
KONIEC_BOCZNICY = 60
MAX_DLUGOSC_TRASY = 200

# Constants for coupling/decoupling
CZAS_LACZENIA = 60
CZAS_LACZENIA_LOKA = 180
CZAS_ROZLACZENIA = 60

POLNOC = 2400
DAJ_POCZATEK = -2
DAJ_KONIEC = -3

class Station:
    def __init__(self):
        self.Zegar = GameTime()
        self.Rozklad = Timetable()
        self.Lokomotywownia = LocomotiveShed()
        
        self.nazwa_pliku_stacji = ""
        self.nazwy_rysunkow = [""] * 300
        
        self.obraz: List[List[int]] = []
        self.stan: List[List[int]] = []
        self.trasa: List[List[int]] = []
        
        self.szerokosc = 0
        self.wysokosc = 0
        self.ilosc_tras = 0
        self.ilosc_postojowych = 0
        self.dlugosc_bocznic = 0
        
        self.pkt_postojowe: List[List[int]] = []
        self.stan_postojowych: List[List[TrainObject]] = []
        self.mijanka: List[List[int]] = []
        self.przejscia = True
        
        # Track path selector state
        self._poczatek = 0
        self._koniec = 0

    def get_szerokosc(self) -> int:
        return self.szerokosc

    def get_wysokosc(self) -> int:
        return self.wysokosc

    def get_ilosc_postojowych(self) -> int:
        return self.ilosc_postojowych

    def get_pkt_postojowe(self) -> List[List[int]]:
        return self.pkt_postojowe

    def get_stan_postojowych(self) -> List[List[TrainObject]]:
        return self.stan_postojowych

    def get_obraz(self) -> List[List[int]]:
        return self.obraz

    def get_stan(self) -> List[List[int]]:
        return self.stan

    def get_trasa(self) -> List[List[int]]:
        return self.trasa

    def get_ilosc_tras(self) -> int:
        return self.ilosc_tras

    def get_Zegar(self) -> GameTime:
        return self.Zegar

    def get_Rozklad(self) -> Timetable:
        return self.Rozklad

    def get_Lokomotywownia(self) -> LocomotiveShed:
        return self.Lokomotywownia

    def Wczytaj(self, filepath: str) -> int:
        self.Lokomotywownia.reset()
        if not os.path.exists(filepath):
            return 1
            
        try:
            with open(filepath, 'r', encoding='windows-1250') as f:
                content = f.read().replace('\n', ',').replace('\r', ',')
                tokens = [t.strip() for t in content.split(',') if t.strip()]
                
            if not tokens:
                return 1
                
            token_idx = 0
            wersja = int(tokens[token_idx])
            token_idx += 1
            self.wysokosc = int(tokens[token_idx])
            token_idx += 1
            self.szerokosc = int(tokens[token_idx])
            token_idx += 1
            
            self.obraz = [[0] * self.szerokosc for _ in range(self.wysokosc)]
            self.stan = [[POLE_WOLNE] * self.szerokosc for _ in range(self.wysokosc)]
            
            for i in range(self.wysokosc):
                for j in range(self.szerokosc):
                    self.obraz[i][j] = int(tokens[token_idx])
                    token_idx += 1
                    
            self.ilosc_tras = int(tokens[token_idx])
            token_idx += 1
            
            self.trasa = [[0] * MAX_DLUGOSC_TRASY for _ in range(self.ilosc_tras)]
            for i in range(self.ilosc_tras):
                self.trasa[i][0] = int(tokens[token_idx])
                token_idx += 1
                self.trasa[i][1] = int(tokens[token_idx])
                token_idx += 1
                for j in range(3, MAX_DLUGOSC_TRASY):
                    val = int(tokens[token_idx])
                    token_idx += 1
                    self.trasa[i][j] = val
                    if val == 0:
                        self.trasa[i][2] = self.trasa[i][j - 1]
                        break
                        
            self.ilosc_postojowych = int(tokens[token_idx])
            token_idx += 1
            self.dlugosc_bocznic = int(tokens[token_idx])
            token_idx += 1
            
            self.pkt_postojowe = [[0] * (DLUGOSC_PUNKTU + 1) for _ in range(self.ilosc_postojowych)]
            self.mijanka = [[-1] * (ROZMIAR_MIJANKI + 1) for _ in range(self.ilosc_postojowych)]
            self.stan_postojowych = [[TrainObject() for _ in range(DLUGOSC_POSTOJOWYCH)] for _ in range(self.ilosc_postojowych + self.dlugosc_bocznic)]
            
            for i in range(self.ilosc_postojowych):
                for j in range(DLUGOSC_PUNKTU + 1):
                    self.pkt_postojowe[i][j] = int(tokens[token_idx])
                    token_idx += 1
                    
            jednostka = int(tokens[token_idx])
            token_idx += 1
            jednostka = self.Zegar.unit(jednostka)
            
            szopa = False
            for i in range(self.ilosc_postojowych):
                if self.pkt_postojowe[i][0] == WJAZD_WYJAZD:
                    odstep = self.pkt_postojowe[i][1] // 100
                    mijanki = self.pkt_postojowe[i][1] % 100
                    if not odstep or not mijanki:
                        return 2
                    if odstep * 10 < mijanki:
                        return 2
                    cz = odstep
                    jedn = self.Zegar.unit()
                    for j in range(0, ROZMIAR_MIJANKI, 3):
                        if cz < mijanki:
                            self.mijanka[i][j] = 0
                            self.mijanka[i][j + 1] = 0
                            if cz + odstep <= mijanki:
                                self.mijanka[i][j + 2] = odstep * 60 // jedn
                            else:
                                self.mijanka[i][j + 2] = (mijanki - cz) * 60 // jedn
                            cz += odstep
                        else:
                            break
                elif self.pkt_postojowe[i][0] == LOKOWNIA:
                    szopa = True
                    self.pkt_postojowe[0], self.pkt_postojowe[i] = self.pkt_postojowe[i], self.pkt_postojowe[0]
                    
            if not szopa:
                return 3
                
            param = int(tokens[token_idx])
            token_idx += 1
            if param < 1:
                return 4
            self.Lokomotywownia.parametry(POJEMNOSC, param)
            
            param = int(tokens[token_idx])
            token_idx += 1
            if param < 1:
                return 4
            self.Lokomotywownia.parametry(NAPRAWIANYCH_JEDNOCZESNIE, param)
            
            param = int(tokens[token_idx])
            token_idx += 1
            if param < 1:
                return 4
            self.Lokomotywownia.parametry(CZAS_ZAMAWIANIA, param * 60 // jednostka - 2)
            
            param = int(tokens[token_idx])
            token_idx += 1
            if param < 1:
                return 4
            self.Lokomotywownia.parametry(CZAS_NAPRAWY, param * 60 // jednostka)
            
            return 0
        except Exception as e:
            print(f"Error parsing station stc file {filepath}: {e}")
            return 1

    def WczytajRozklad(self, roz_filepath: str) -> int:
        if not os.path.exists(roz_filepath):
            return 1
            
        try:
            with open(roz_filepath, 'r', encoding='windows-1250') as f:
                lines = [line.strip() for line in f.readlines() if line.strip()]
            if not lines:
                return 1
            wersja = int(lines[0].split(',')[0])
            if wersja not in (1, 2, 3):
                return 2
            stc_base = lines[1].split(',')[0].strip()
            
            # STC file is located in the same directory as the ROZ file
            dir_path = os.path.dirname(roz_filepath)
            stc_path = os.path.join(dir_path, stc_base + ".stc")
            self.nazwa_pliku_stacji = stc_base + ".stc"
            self._current_roz_filepath = roz_filepath
            
            blad = self.Wczytaj(stc_path)
            if blad == 1:
                return 3
            elif blad == 2:
                return 5
            elif blad == 3:
                return 6
            elif blad == 4:
                return 7
                
            godzina = self.Rozklad.wczytaj(roz_filepath)
            if godzina == -1:
                return 1
            elif godzina == -2:
                return 4
            else:
                self.Zegar.set_time(godzina // 100, godzina % 100)
                
            # Copy drawing filenames from timetable mapping
            self.nazwy_rysunkow = self.Rozklad.nazwy_rysunkow
            
            # Setup LocomotiveShed base object array link
            for poz in range(self.ilosc_postojowych):
                if self.pkt_postojowe[poz][0] == LOKOWNIA:
                    break
            self.Lokomotywownia.set_baza(self.stan_postojowych[poz][0])
            
            # Second pass token parser for starting locomotives
            tokens = []
            for line in lines:
                line_tokens = [t.strip() for t in line.split(',') if t.strip()]
                tokens.extend(line_tokens)
                
            ilosc_lokow = int(tokens[2])
            token_ptr = 3 # skips version, name, pomin

            
            for _ in range(ilosc_lokow):
                rodzaj = int(tokens[token_ptr])
                token_ptr += 1
                ilosc = int(tokens[token_ptr])
                token_ptr += 1
                szopa = int(tokens[token_ptr])
                token_ptr += 1
                
                wspolrzedna = 0
                pozycja = 0
                tor = 0
                if wersja > 1:
                    wspolrzedna = int(tokens[token_ptr])
                    token_ptr += 1
                    pozycja = int(tokens[token_ptr])
                    token_ptr += 1
                    tor = int(tokens[token_ptr])
                    token_ptr += 1
                    
                for _ in range(ilosc):
                    polaczenie = False
                    if wspolrzedna < 0:
                        polaczenie = True
                        wspolrzedna = -wspolrzedna
                        
                    if wspolrzedna == 0:
                        temp_obj = TrainObject()
                        pr = random.randint(0, 100)
                        if pr < 5 and not self.CzyGraTestowa():
                            temp_obj.Tworz(0, rodzaj, self.Rozklad.get_numer_typu(rodzaj), szopa, False)
                        else:
                            temp_obj.Tworz(0, rodzaj, self.Rozklad.get_numer_typu(rodzaj), szopa)
                        self.Lokomotywownia.przyjmij(temp_obj)
                    else:
                        wsp_idx = self.NrPunktu(wspolrzedna)
                        if self.pkt_postojowe[wsp_idx][0] != BOCZNICA:
                            if self.pkt_postojowe[wsp_idx][0] in (PERON, PERON_TOWAROWY):
                                if self.stan_postojowych[wsp_idx][pozycja].Rodzaj() != PUSTY:
                                    return 10
                                self.stan_postojowych[wsp_idx][pozycja].Tworz(
                                    0, rodzaj, self.Rozklad.get_numer_typu(rodzaj), szopa, True, polaczenie
                                )
                                self._set_stan_zajete(self.pkt_postojowe[wsp_idx][2])
                                self._set_stan_zajete(self.pkt_postojowe[wsp_idx][3])
                                self._set_stan_zajete(self.pkt_postojowe[wsp_idx][4])
                            elif self.pkt_postojowe[wsp_idx][0] == PKT_DLA_LOKOMOTYW:
                                if pozycja != 0:
                                    return 12
                                if self.stan_postojowych[wsp_idx][pozycja].Rodzaj() != PUSTY:
                                    return 10
                                self.stan_postojowych[wsp_idx][pozycja].Tworz(
                                    0, rodzaj, self.Rozklad.get_numer_typu(rodzaj), szopa, True, polaczenie
                                )
                                self._set_stan_zajete(self.pkt_postojowe[wsp_idx][2])
                            else:
                                if self.stan_postojowych[wsp_idx][pozycja].Rodzaj() != PUSTY:
                                    return 10
                                if pozycja > 0 and not self.stan_postojowych[wsp_idx][pozycja - 1].Polaczenie():
                                    return 12
                                self.stan_postojowych[wsp_idx][pozycja].Tworz(
                                    0, rodzaj, self.Rozklad.get_numer_typu(rodzaj), szopa, True, polaczenie
                                )
                                self._set_stan_zajete(self.pkt_postojowe[wsp_idx][2])
                        else:
                            pozyc = self.ilosc_postojowych + self.pkt_postojowe[wsp_idx][5] + tor
                            if self.stan_postojowych[pozyc][pozycja].Rodzaj() != PUSTY:
                                return 10
                            self.stan_postojowych[pozyc][pozycja].Tworz(
                                0, rodzaj, self.Rozklad.get_numer_typu(rodzaj), szopa, True, polaczenie
                            )
                            
            # Setup initial trains
            ilosc_pociagow = self.Rozklad.get_ilosc_pociagow()
            tblpociagow = [[0] * 5 for _ in range(ilosc_pociagow + 1)]

            tblpociagow[0] = [1, 1, 1, 1, 1]
            
            for i in range(ilosc_pociagow):
                if self.Rozklad.Stan(i, NIEOKRESLONA) == JEST:
                    wsp = self.Rozklad.Wspolrzedna(i)
                    if wsp != 0:
                        wsp_abs = abs(wsp)
                        p_idx = self.NrPunktu(wsp_abs)
                        p_type = self.pkt_postojowe[p_idx][0]
                        if p_type == PERON:
                            tblpociagow[tblpociagow[0][0]][0] = i
                            tblpociagow[0][0] += 1
                        elif p_type == BOCZNICA:
                            tblpociagow[tblpociagow[0][2]][2] = i
                            tblpociagow[0][2] += 1
                        elif p_type == PERON_TOWAROWY:
                            tblpociagow[tblpociagow[0][1]][1] = i
                            tblpociagow[0][1] += 1
                        else:
                            return 8
                    elif self.Rozklad.get_bocznica_towarowe():
                        tblpociagow[tblpociagow[0][4]][4] = i
                        tblpociagow[0][4] += 1
                    else:
                        if self.Rozklad.rodzaj_typ(self.Rozklad.rozklad[i][13]) != TOWAROWY:
                            tblpociagow[tblpociagow[0][3]][3] = i
                            tblpociagow[0][3] += 1
                        else:
                            tblpociagow[tblpociagow[0][4]][4] = i
                            tblpociagow[0][4] += 1
                            
            # Place on passenger platforms
            for i in range(1, tblpociagow[0][0]):
                train_idx = tblpociagow[i][0]
                wsp = self.Rozklad.Wspolrzedna(train_idx)
                wsp_abs = abs(wsp)
                wsp_idx = self.NrPunktu(wsp_abs)
                polacz = wsp < 0
                pos = self.Rozklad.Pozycja(train_idx)
                if self.stan_postojowych[wsp_idx][pos].Rodzaj() == PUSTY:
                    l_type = self.Rozklad.Lokomotywa(train_idx, NIEOKRESLONA, ODJAZD)
                    if l_type > 0 and self.Rozklad.get_numer_typu(l_type) < 3:
                        self.stan_postojowych[wsp_idx][pos].Tworz(
                            train_idx, l_type, self.Rozklad.get_numer_typu(l_type),
                            self.Rozklad.Szopa(train_idx, NIEOKRESLONA, ODJAZD), True, polacz
                        )
                    else:
                        wagon_type = self.Rozklad.RodzajWagonu(train_idx, NIEOKRESLONA)
                        self.stan_postojowych[wsp_idx][pos].Tworz(train_idx, wagon_type, 0, 0, True, polacz)
                    self._set_stan_zajete(self.pkt_postojowe[wsp_idx][2])
                    self._set_stan_zajete(self.pkt_postojowe[wsp_idx][3])
                    self._set_stan_zajete(self.pkt_postojowe[wsp_idx][4])
                else:
                    return 11
                    
            # Place on freight platforms
            for i in range(1, tblpociagow[0][1]):
                train_idx = tblpociagow[i][1]
                wsp = self.Rozklad.Wspolrzedna(train_idx)
                wsp_abs = abs(wsp)
                wsp_idx = self.NrPunktu(wsp_abs)
                polacz = wsp < 0
                pos = self.Rozklad.Pozycja(train_idx)
                if self.stan_postojowych[wsp_idx][pos].Rodzaj() == PUSTY:
                    l_type = self.Rozklad.Lokomotywa(train_idx, NIEOKRESLONA, ODJAZD)
                    if l_type > 0 and self.Rozklad.get_numer_typu(l_type) < 3:
                        self.stan_postojowych[wsp_idx][pos].Tworz(
                            train_idx, l_type, self.Rozklad.get_numer_typu(l_type),
                            self.Rozklad.Szopa(train_idx, NIEOKRESLONA, ODJAZD), True, polacz
                        )
                    else:
                        wagon_type = self.Rozklad.RodzajWagonu(train_idx, NIEOKRESLONA)
                        self.stan_postojowych[wsp_idx][pos].Tworz(train_idx, wagon_type, 0, 0, True, polacz)
                    self._set_stan_zajete(self.pkt_postojowe[wsp_idx][2])
                    self._set_stan_zajete(self.pkt_postojowe[wsp_idx][3])
                    self._set_stan_zajete(self.pkt_postojowe[wsp_idx][4])
                else:
                    return 11
                    
            # Place randomly on freight platforms
            freight_platforms = [idx for idx in range(self.ilosc_postojowych) if self.pkt_postojowe[idx][0] == PERON_TOWAROWY]
            wolne = [True] * len(freight_platforms)
            
            for i in range(1, tblpociagow[0][4]):
                train_idx = tblpociagow[i][4]
                placed = False
                for limit in range(1000):
                    if not any(wolne):
                        break
                    pos_choice = random.randint(0, len(freight_platforms) - 1)
                    while not wolne[pos_choice]:
                        pos_choice = random.randint(0, len(freight_platforms) - 1)
                    wsp_idx = freight_platforms[pos_choice]
                    
                    for h in range(3):
                        if self.stan_postojowych[wsp_idx][h].Rodzaj() == PUSTY:
                            l_type = self.Rozklad.Lokomotywa(train_idx, NIEOKRESLONA, ODJAZD)
                            if l_type > 0 and self.Rozklad.get_numer_typu(l_type) < 3:
                                if self.Rozklad.get_numer_typu(l_type) == 1 and self.obraz[self.pkt_postojowe[wsp_idx][2] // 100][self.pkt_postojowe[wsp_idx][2] % 100] >= 100:
                                    i -= 1
                                    h = 3
                                else:
                                    self.stan_postojowych[wsp_idx][h].Tworz(
                                        train_idx, l_type, self.Rozklad.get_numer_typu(l_type),
                                        self.Rozklad.Szopa(train_idx, NIEOKRESLONA, ODJAZD)
                                    )
                            else:
                                wagon_type = self.Rozklad.RodzajWagonu(train_idx, NIEOKRESLONA)
                                self.stan_postojowych[wsp_idx][h].Tworz(train_idx, wagon_type, 0, 0)
                            self._set_stan_zajete(self.pkt_postojowe[wsp_idx][2])
                            self._set_stan_zajete(self.pkt_postojowe[wsp_idx][3])
                            self._set_stan_zajete(self.pkt_postojowe[wsp_idx][4])
                            if h == 2:
                                wolne[pos_choice] = False
                            h = 3
                            placed = True
                            break
                    if placed:
                        break
                if not placed:
                    return 9
                    
            # Place passenger trains on specific sidings
            for i in range(1, tblpociagow[0][2]):
                train_idx = tblpociagow[i][2]
                wsp = self.Rozklad.Wspolrzedna(train_idx)
                wsp_abs = abs(wsp)
                wsp_idx = self.NrPunktu(wsp_abs)
                polacz = wsp < 0
                bocznica = self.pkt_postojowe[wsp_idx][5] + self.ilosc_postojowych + self.Rozklad.Tor(train_idx)
                pos = self.Rozklad.Pozycja(train_idx)
                if self.stan_postojowych[bocznica][pos].Rodzaj() == PUSTY:
                    l_type = self.Rozklad.Lokomotywa(train_idx, NIEOKRESLONA, ODJAZD)
                    if l_type > 0 and self.Rozklad.get_numer_typu(l_type) < 3:
                        self.stan_postojowych[bocznica][pos].Tworz(
                            train_idx, l_type, self.Rozklad.get_numer_typu(l_type),
                            self.Rozklad.Szopa(train_idx, NIEOKRESLONA, ODJAZD), True, polacz
                        )
                    else:
                        wagon_type = self.Rozklad.RodzajWagonu(train_idx, NIEOKRESLONA)
                        self.stan_postojowych[bocznica][pos].Tworz(train_idx, wagon_type, 0, 0, True, polacz)
                else:
                    return 11
                    
            # Place randomly on sidings (use while loop so EZT retry works!)
            idx_sid_rand = 1
            max_retries = 0
            while idx_sid_rand < tblpociagow[0][3] and max_retries < 500:
                train_idx = tblpociagow[idx_sid_rand][3]
                bocznica = random.randint(0, self.dlugosc_bocznic - 1)
                tries = 0
                while self.stan_postojowych[bocznica + self.ilosc_postojowych][2].Rodzaj() != PUSTY and tries < 200:
                    bocznica = random.randint(0, self.dlugosc_bocznic - 1)
                    tries += 1
                bocznica += self.ilosc_postojowych
                
                wsp_idx = 0
                for z in range(self.ilosc_postojowych):
                    if self.pkt_postojowe[z][0] == BOCZNICA:
                        start_sid = self.pkt_postojowe[z][5]
                        end_sid = start_sid + self.pkt_postojowe[z][1]
                        if start_sid <= (bocznica - self.ilosc_postojowych) < end_sid:
                            wsp_idx = z
                            break
                            
                retry = False
                for j in range(DLUGOSC_POSTOJOWYCH):
                    if self.stan_postojowych[bocznica][j].Rodzaj() == PUSTY:
                        l_type = self.Rozklad.Lokomotywa(train_idx, NIEOKRESLONA, ODJAZD)
                        if l_type > 0 and self.Rozklad.get_numer_typu(l_type) < 3:
                            if self.Rozklad.get_numer_typu(l_type) == 1 and self.obraz[self.pkt_postojowe[wsp_idx][2] // 100][self.pkt_postojowe[wsp_idx][2] % 100] >= 100:
                                retry = True
                                break
                            else:
                                self.stan_postojowych[bocznica][j].Tworz(
                                    train_idx, l_type, self.Rozklad.get_numer_typu(l_type),
                                    self.Rozklad.Szopa(train_idx, NIEOKRESLONA, ODJAZD)
                                )
                        else:
                            wagon_type = self.Rozklad.RodzajWagonu(train_idx, NIEOKRESLONA)
                            self.stan_postojowych[bocznica][j].Tworz(train_idx, wagon_type, 0, 0)
                        break
                if retry:
                    max_retries += 1
                    continue
                idx_sid_rand += 1
                        
            # Adjust connections and shift items to front (remove holes)
            for i in range(self.ilosc_postojowych + self.dlugosc_bocznic):
                zajeta = 0
                for j in range(DLUGOSC_POSTOJOWYCH):
                    if self.stan_postojowych[i][j].Rodzaj() != PUSTY:
                        zajeta += 1
                    else:
                        for p in range(j, DLUGOSC_POSTOJOWYCH):
                            if self.stan_postojowych[i][p].Rodzaj() != PUSTY:
                                self.stan_postojowych[i][zajeta].Kopiuj(self.stan_postojowych[i][p])
                                zajeta += 1
                                break
                if zajeta > 0:
                    self.stan_postojowych[i][zajeta - 1].Polaczenie(False)
                    
            return 0
        except Exception as e:
            print(f"Error parsing timetable file {roz_filepath}: {e}")
            return 1





    def _set_stan_zajete(self, coord: int) -> None:
        if coord > 0:
            col = coord % 100
            row = coord // 100
            if 0 <= row < self.wysokosc and 0 <= col < self.szerokosc:
                self.stan[row][col] = POLE_ZAJETE

    def _set_stan_wolne(self, coord: int) -> None:
        if coord > 0:
            col = coord % 100
            row = coord // 100
            if 0 <= row < self.wysokosc and 0 <= col < self.szerokosc:
                self.stan[row][col] = POLE_WOLNE

    def Aktualizuj(self) -> None:
        # Check if the locomotive exit track is occupied
        i = 0
        while i < self.ilosc_postojowych and self.pkt_postojowe[i][0] != LOKOWNIA:
            i += 1
        if i < self.ilosc_postojowych and self.stan_postojowych[i][0].Rodzaj() != PUSTY:
            col = self.pkt_postojowe[i][2] % 100
            row = self.pkt_postojowe[i][2] // 100
            if 0 <= row < self.wysokosc and 0 <= col < self.szerokosc:
                self.stan[row][col] = POLE_ZAJETE
            self.Lokomotywownia.set_mozna_wystawic(False)
        else:
            self.Lokomotywownia.set_mozna_wystawic(True)
        self.Lokomotywownia.aktualizuj()

    def Anuluj(self) -> int:
        for i in range(self.wysokosc):
            for j in range(self.szerokosc):
                if self.stan[i][j] == WYBOR_TRASY:
                    self.stan[i][j] = POLE_WOLNE
        return OK

    def Bocznica(self, wsp: int, rodzaj: int, track: int = -1) -> int:
        poz = self.NrPunktu(wsp)
        if poz == -1 and 0 <= wsp < self.ilosc_postojowych:
            poz = wsp
        if poz == -1:
            return -1
        if track >= 0:
            self.stan_postojowych[poz][rodzaj].Bocznica(track)
            return track
        if rodzaj == POCZATEK_BOCZNICY:
            return self.pkt_postojowe[poz][5] + self.ilosc_postojowych
        else:
            return self.pkt_postojowe[poz][5] + self.ilosc_postojowych + self.pkt_postojowe[poz][1] - 1

    def CzasMijanki(self) -> None:
        for i in range(self.ilosc_postojowych):
            if self.mijanka[i][ROZMIAR_MIJANKI] != WOLNA_MIJANKA:
                for p in range(0, ROZMIAR_MIJANKI, 3):
                    if self.mijanka[i][p + 1] > 1:
                        self.mijanka[i][p + 1] -= 1
                    elif self.mijanka[i][p + 1] == 1:
                        # Move train to next block
                        if self.mijanka[i][ROZMIAR_MIJANKI] == WJEZDZA and p == 0:
                            if not self.CzyStoiPociag(self.pkt_postojowe[i][2]):
                                powrot = False
                                lok = self.TworzPociag(self.mijanka[i][p], i)
                                if lok < 0:
                                    # locomotive return
                                    poz = -lok
                                    lok = 0
                                    powrot = True
                                else:
                                    poz = i
                                    
                                r = self.mijanka[i][p]
                                jedn = self.Zegar.unit()
                                self.stan_postojowych[poz][lok].Czas((self.pkt_postojowe[poz][1] // 100) * 60 // jedn)
                                if not self.stan_postojowych[poz][lok].Czas():
                                    self.stan_postojowych[poz][lok].Czas(1)
                                if not powrot:
                                    self.Rozklad.GodzinaRzeczywista(
                                        r, NIEOKRESLONA, PRZYJAZD,
                                        self.Rozklad.dodaj_czas(self.Zegar.get_time_int(), self.Wyprzedz(i, True))
                                    )
                                self.mijanka[i][p] = 0
                                self.mijanka[i][p + 1] = 0
                        elif self.mijanka[i][ROZMIAR_MIJANKI] == WJEZDZA and p > 0:
                            if not self.mijanka[i][p - 2]:
                                self.mijanka[i][p - 3] = self.mijanka[i][p]
                                self.mijanka[i][p - 2] = self.mijanka[i][p - 1]
                                self.mijanka[i][p] = 0
                                self.mijanka[i][p + 1] = 0
                        elif self.mijanka[i][ROZMIAR_MIJANKI] == WYJEZDZA:
                            if p + 3 >= ROZMIAR_MIJANKI:
                                self.mijanka[i][p] = 0
                                self.mijanka[i][p + 1] = 0
                            else:
                                if not self.mijanka[i][p + 4]:
                                    self.mijanka[i][p + 3] = self.mijanka[i][p]
                                    self.mijanka[i][p + 4] = self.mijanka[i][p + 5]
                                    self.mijanka[i][p] = 0
                                    self.mijanka[i][p + 1] = 0
                # check if all blocks are free
                f = True
                if self.pkt_postojowe[i][0] == WJAZD_WYJAZD:
                    for p in range(1, ROZMIAR_MIJANKI, 3):
                        if self.mijanka[i][p] > 0:
                            f = False
                            break
                    if f:
                        poz = self.pkt_postojowe[i][2]
                        if self.mijanka[i][ROZMIAR_MIJANKI] in (WYJEZDZA, WJEZDZA) and self.stan[poz // 100][poz % 100] != POLE_WOLNE:
                            continue
                        self.mijanka[i][ROZMIAR_MIJANKI] = WOLNA_MIJANKA
                    if self.mijanka[i][ROZMIAR_MIJANKI] == WJEZDZA:
                        poz = self.pkt_postojowe[i][2]
                        if self.stan[poz // 100][poz % 100] == POLE_WOLNE:
                            self.stan[poz // 100][poz % 100] = POLE_ZAREZERWOWANE

    def CzyDobryPunkt(self, poz_p: int, poczatek: int, koniec: int) -> bool:
        if self.pkt_postojowe[poz_p][2] == poczatek:
            i = 0
            while i < DLUGOSC_POSTOJOWYCH and self.stan_postojowych[poz_p][i].Rodzaj() != PUSTY and self.stan_postojowych[poz_p][i].Polaczenie():
                if self.stan_postojowych[poz_p][i].Typ() < 3:
                    break
                i += 1
        else:
            i = 0
            while i < DLUGOSC_POSTOJOWYCH and self.stan_postojowych[poz_p][i].Rodzaj() != PUSTY:
                i += 1
            i -= 1
            while i >= 0 and self.stan_postojowych[poz_p][i].Rodzaj() != PUSTY:
                if i > 0:
                    if not self.stan_postojowych[poz_p][i - 1].Polaczenie():
                        break
                else:
                    break
                if self.stan_postojowych[poz_p][i].Typ() < 3:
                    break
                i -= 1
                
        if self.stan_postojowych[poz_p][i].Typ() < 3:
            if self.Rozklad.get_dokad(self.stan_postojowych[poz_p][i].Rozklad()) != koniec:
                return False
        return True

    def CzyJedzie(self, poz_p: int, poczatek: int) -> bool:
        if self.pkt_postojowe[poz_p][2] == poczatek:
            if self.CzyRuch(poz_p, 0):
                return True
        else:
            i = DLUGOSC_POSTOJOWYCH - 1
            while i >= 1:
                if self.stan_postojowych[poz_p][i].Rodzaj() != PUSTY:
                    break
                i -= 1
            if self.CzyRuch(poz_p, i):
                return True
        return False

    def CzyLokomotywa(self, poz_p: int, p_y: int, k_y: int, poczatek: int) -> bool:
        if self.pkt_postojowe[poz_p][0] == BOCZNICA:
            poz_p = self.stan_postojowych[poz_p][0].Bocznica()
            if p_y < k_y:
                i = DLUGOSC_POSTOJOWYCH - 1
                while i >= 0 and self.stan_postojowych[poz_p][i].Rodzaj() == PUSTY:
                    i -= 1
                if self.stan_postojowych[poz_p][i].Typ() < 3:
                    return False
                if i > 0:
                    if self.stan_postojowych[poz_p][i - 1].Polaczenie():
                        return False
            else:
                if self.stan_postojowych[poz_p][0].Typ() < 3 or self.stan_postojowych[poz_p][0].Polaczenie():
                    return False
        elif self.pkt_postojowe[poz_p][2] == poczatek:
            if self.stan_postojowych[poz_p][0].Typ() < 3 or self.stan_postojowych[poz_p][0].Polaczenie():
                return False
        else:
            i = DLUGOSC_POSTOJOWYCH - 1
            while i >= 0 and self.stan_postojowych[poz_p][i].Rodzaj() == PUSTY:
                i -= 1
            if self.stan_postojowych[poz_p][i].Typ() < 3:
                return False
            if i > 0:
                if self.stan_postojowych[poz_p][i - 1].Polaczenie():
                    return False
        return True

    def CzyManewry(self, poz_p: int, p_y: int, k_y: int) -> bool:
        i = poz_p
        if self.pkt_postojowe[poz_p][0] == BOCZNICA:
            i = self.stan_postojowych[poz_p][0].Bocznica()
            
        if p_y > k_y:
            for x in range(DLUGOSC_POSTOJOWYCH):
                if self.stan_postojowych[i][x].Czas() != 0:
                    return True
                if not self.stan_postojowych[i][x].Polaczenie():
                    break
        else:
            x = 0
            while x < DLUGOSC_POSTOJOWYCH and self.stan_postojowych[i][x].Rodzaj() != PUSTY:
                x += 1
            x -= 1
            while x >= 0:
                if self.stan_postojowych[i][x].Czas() != 0:
                    return True
                if x > 0:
                    if not self.stan_postojowych[i][x - 1].Polaczenie():
                        break
                x -= 1
        return False

    def CzyPostuj(self, poz_p: int) -> bool:
        if self.pkt_postojowe[poz_p][0] in (WJAZD, WJAZD_WYJAZD):
            poz = 0
            if not self.pkt_postojowe[poz_p][5] % 2:
                # right wjazd
                for i in range(DLUGOSC_POSTOJOWYCH - 1, -1, -1):
                    if self.stan_postojowych[poz_p][i].Rodzaj() != PUSTY:
                        poz = i
                        break
            if self.Rozklad.TypPociagu(self.stan_postojowych[poz_p][poz].Rozklad(), NIEOKRESLONA) == POCIAG_BEZ_ZATRZYMANIA:
                return False
            else:
                return True
        return False

    def CzyPrzod(self, poz_p: int, poczatek: int) -> int:
        if self.pkt_postojowe[poz_p][0] in (WJAZD, WJAZD_WYJAZD):
            return 0
            
        lok = 0
        wagon = 0
        jedn = 0
        rozkl = -1
        
        if self.pkt_postojowe[poz_p][2] == poczatek:
            for i in range(DLUGOSC_POSTOJOWYCH):
                typ = self.stan_postojowych[poz_p][i].Typ()
                if typ == 0:
                    if not lok and not jedn:
                        return 1
                    if rozkl == -1:
                        rozkl = self.stan_postojowych[poz_p][i].Rozklad()
                    wagon += 1
                    t = self.stan_postojowych[poz_p][i].Rozklad()
                    t = self.Rozklad.czy_laczenie(t, NIEOKRESLONA)
                    t = t - (t // 10) * 10
                    if t:
                        if t != wagon + jedn:
                            return 5
                    else:
                        if wagon + jedn != 1:
                            return 6
                elif typ in (1, 2):
                    if wagon:
                        return 3
                    if rozkl == -1:
                        rozkl = self.stan_postojowych[poz_p][i].Rozklad()
                    jedn += 1
                    t = self.stan_postojowych[poz_p][i].Rozklad()
                    t = self.Rozklad.czy_laczenie(t, NIEOKRESLONA)
                    t = t - (t // 10) * 10
                    if t:
                        if t != jedn + wagon:
                            return 5
                    else:
                        if wagon + jedn != 1:
                            return 6
                elif typ in (3, 4, 5):
                    if wagon or jedn:
                        return 4
                    lok += 1
                    
                if not self.stan_postojowych[poz_p][i].Polaczenie():
                    break
                    
            if lok and not wagon and not jedn:
                return 2
                
            t = self.Rozklad.Lokomotywa(rozkl, NIEOKRESLONA, ODJAZD)
            if jedn:
                if lok > 1:
                    return 7
                elif lok and self.stan_postojowych[poz_p][1].Sprawnosc():
                    return 7
                elif self.przejscia and lok and self.stan_postojowych[poz_p][0].Numer():
                    return 9
                else:
                    t = 0
            elif t < 0:
                t = 2
            else:
                t = 1
                
            if t == 1 and lok > 1:
                if lok > 2:
                    return 7
                elif not self.stan_postojowych[poz_p][1].Sprawnosc() and lok > 2:
                    return 7
                elif self.stan_postojowych[poz_p][1].Sprawnosc() and lok > 1:
                    return 7
            elif t == 2 and lok > 2:
                if lok > 3:
                    return 7
                elif not self.stan_postojowych[poz_p][1].Sprawnosc() and not self.stan_postojowych[poz_p][2].Sprawnosc() and lok > 3:
                    return 7
                elif self.stan_postojowych[poz_p][1].Sprawnosc() and not self.stan_postojowych[poz_p][2].Sprawnosc() and lok > 2:
                    return 7
                elif self.stan_postojowych[poz_p][1].Sprawnosc() and self.stan_postojowych[poz_p][2].Sprawnosc() and lok > 2:
                    return 7
            elif t == 2 and lok < 2:
                return 8
                
            if t == 1 and lok == 1:
                if self.przejscia and self.Rozklad.Szopa(rozkl, NIEOKRESLONA, ODJAZD) != self.stan_postojowych[poz_p][0].Numer() and self.stan_postojowych[poz_p][0].Numer():
                    return 9
                if self.przejscia and self.Rozklad.Lokomotywa(rozkl, NIEOKRESLONA, ODJAZD) != self.stan_postojowych[poz_p][0].Rodzaj() and self.stan_postojowych[poz_p][0].Numer():
                    return 10
            elif t == 1 and lok == 2:
                if self.przejscia and self.stan_postojowych[poz_p][0].Numer():
                    return 9
                if self.przejscia and self.Rozklad.Szopa(rozkl, NIEOKRESLONA, ODJAZD) != self.stan_postojowych[poz_p][1].Numer() and self.stan_postojowych[poz_p][1].Numer():
                    return 9
            elif t == 2 and lok == 2:
                if not self.stan_postojowych[poz_p][0].Sprawnosc() or not self.stan_postojowych[poz_p][1].Sprawnosc():
                    return 8
                u = -self.Rozklad.Szopa(rozkl, NIEOKRESLONA, ODJAZD)
                uu = -self.Rozklad.Lokomotywa(rozkl, NIEOKRESLONA, ODJAZD)
                if self.przejscia and u // 1000 != self.stan_postojowych[poz_p][0].Numer() and self.stan_postojowych[poz_p][0].Numer():
                    return 9
                if self.przejscia and uu // 1000 != self.stan_postojowych[poz_p][0].Rodzaj() and self.stan_postojowych[poz_p][0].Numer():
                    return 10
                u = u - (u // 1000) * 1000
                uu = uu - (uu // 1000) * 1000
                if self.przejscia and u != self.stan_postojowych[poz_p][1].Numer() and self.stan_postojowych[poz_p][1].Numer():
                    return 9
                if self.przejscia and uu != self.stan_postojowych[poz_p][1].Rodzaj() and self.stan_postojowych[poz_p][1].Numer():
                    return 10
            elif t == 2 and lok == 3:
                if self.przejscia and self.stan_postojowych[poz_p][0].Numer():
                    return 9
                u = -self.Rozklad.Szopa(rozkl, NIEOKRESLONA, ODJAZD)
                uu = -self.Rozklad.Lokomotywa(rozkl, NIEOKRESLONA, ODJAZD)
                if self.przejscia and u // 1000 != self.stan_postojowych[poz_p][1].Numer() and self.stan_postojowych[poz_p][1].Numer():
                    return 9
                if self.przejscia and uu // 1000 != self.stan_postojowych[poz_p][1].Rodzaj() and self.stan_postojowych[poz_p][1].Numer():
                    return 10
                u = u - (u // 1000) * 1000
                uu = uu - (uu // 1000) * 1000
                if self.przejscia and u != self.stan_postojowych[poz_p][2].Numer() and self.stan_postojowych[poz_p][2].Numer():
                    return 9
                if self.przejscia and uu != self.stan_postojowych[poz_p][2].Rodzaj() and self.stan_postojowych[poz_p][2].Numer():
                    return 10
        else:
            i = DLUGOSC_POSTOJOWYCH - 1
            while i >= 0 and self.stan_postojowych[poz_p][i].Rodzaj() == PUSTY:
                i -= 1
            old_i = i
            while i >= 0:
                typ = self.stan_postojowych[poz_p][i].Typ()
                if typ == 0:
                    if not lok and not jedn:
                        return 1
                    if rozkl == -1:
                        rozkl = self.stan_postojowych[poz_p][i].Rozklad()
                    wagon += 1
                    t = self.stan_postojowych[poz_p][i].Rozklad()
                    t = self.Rozklad.czy_laczenie(t, NIEOKRESLONA)
                    t = t - (t // 10) * 10
                    if t:
                        if t != wagon + jedn:
                            return 5
                    else:
                        if wagon + jedn != 1:
                            return 6
                elif typ in (1, 2):
                    if wagon:
                        return 3
                    if rozkl == -1:
                        rozkl = self.stan_postojowych[poz_p][i].Rozklad()
                    jedn += 1
                    t = self.stan_postojowych[poz_p][i].Rozklad()
                    t = self.Rozklad.czy_laczenie(t, NIEOKRESLONA)
                    t = t - (t // 10) * 10
                    if t:
                        if t != wagon + jedn:
                            return 5
                    else:
                        if wagon + jedn != 1:
                            return 6
                elif typ in (3, 4, 5):
                    if wagon or jedn:
                        return 4
                    lok += 1
                    
                if i > 0 and not self.stan_postojowych[poz_p][i - 1].Polaczenie():
                    break
                i -= 1
                
            if lok and not wagon and not jedn:
                return 2
                
            t = self.Rozklad.Lokomotywa(rozkl, NIEOKRESLONA, ODJAZD)
            if jedn:
                if lok > 1:
                    return 7
                elif lok and self.stan_postojowych[poz_p][old_i - 1].Sprawnosc():
                    return 7
                elif self.przejscia and lok and self.stan_postojowych[poz_p][old_i].Numer():
                    return 9
                else:
                    t = 0
            elif t < 0:
                t = 2
            else:
                t = 1
                
            if t == 1 and lok > 1:
                if lok > 2:
                    return 7
                elif not self.stan_postojowych[poz_p][old_i - 1].Sprawnosc() and lok > 2:
                    return 7
                elif self.stan_postojowych[poz_p][old_i - 1].Sprawnosc() and lok > 1:
                    return 7
            elif t == 2 and lok > 2:
                if lok > 3:
                    return 7
                elif not self.stan_postojowych[poz_p][old_i - 1].Sprawnosc() and not self.stan_postojowych[poz_p][old_i - 2].Sprawnosc() and lok > 3:
                    return 7
                elif self.stan_postojowych[poz_p][old_i - 1].Sprawnosc() and not self.stan_postojowych[poz_p][old_i - 2].Sprawnosc() and lok > 2:
                    return 7
                elif self.stan_postojowych[poz_p][old_i - 1].Sprawnosc() and self.stan_postojowych[poz_p][old_i - 2].Sprawnosc() and lok > 2:
                    return 7
            elif t == 2 and lok < 2:
                return 8
                
            if t == 1 and lok == 1:
                if self.przejscia and self.Rozklad.Szopa(rozkl, NIEOKRESLONA, ODJAZD) != self.stan_postojowych[poz_p][old_i].Numer() and self.stan_postojowych[poz_p][old_i].Numer():
                    return 9
                if self.przejscia and self.Rozklad.Lokomotywa(rozkl, NIEOKRESLONA, ODJAZD) != self.stan_postojowych[poz_p][old_i].Rodzaj() and self.stan_postojowych[poz_p][old_i].Numer():
                    return 10
            elif t == 1 and lok == 2:
                if self.przejscia and self.stan_postojowych[poz_p][old_i].Numer():
                    return 9
                if self.przejscia and self.Rozklad.Szopa(rozkl, NIEOKRESLONA, ODJAZD) != self.stan_postojowych[poz_p][old_i - 1].Numer() and self.stan_postojowych[poz_p][old_i - 1].Numer():
                    return 9
            elif t == 2 and lok == 2:
                if not self.stan_postojowych[poz_p][old_i].Sprawnosc() or not self.stan_postojowych[poz_p][old_i - 1].Sprawnosc():
                    return 8
                u = -self.Rozklad.Szopa(rozkl, NIEOKRESLONA, ODJAZD)
                uu = -self.Rozklad.Lokomotywa(rozkl, NIEOKRESLONA, ODJAZD)
                if self.przejscia and u // 1000 != self.stan_postojowych[poz_p][old_i].Numer() and self.stan_postojowych[poz_p][old_i].Numer():
                    return 9
                if self.przejscia and uu // 1000 != self.stan_postojowych[poz_p][old_i].Rodzaj() and self.stan_postojowych[poz_p][old_i].Numer():
                    return 10
                u = u - (u // 1000) * 1000
                uu = uu - (uu // 1000) * 1000
                if self.przejscia and u != self.stan_postojowych[poz_p][old_i - 1].Numer() and self.stan_postojowych[poz_p][old_i - 1].Numer():
                    return 9
                if self.przejscia and uu != self.stan_postojowych[poz_p][old_i - 1].Rodzaj() and self.stan_postojowych[poz_p][old_i - 1].Numer():
                    return 10
            elif t == 2 and lok == 3:
                if self.przejscia and self.stan_postojowych[poz_p][old_i].Numer():
                    return 9
                u = -self.Rozklad.Szopa(rozkl, NIEOKRESLONA, ODJAZD)
                uu = -self.Rozklad.Lokomotywa(rozkl, NIEOKRESLONA, ODJAZD)
                if self.przejscia and u // 1000 != self.stan_postojowych[poz_p][old_i - 1].Numer() and self.stan_postojowych[poz_p][old_i - 1].Numer():
                    return 9
                if self.przejscia and uu // 1000 != self.stan_postojowych[poz_p][old_i - 1].Rodzaj() and self.stan_postojowych[poz_p][old_i - 1].Numer():
                    return 10
                u = u - (u // 1000) * 1000
                uu = uu - (uu // 1000) * 1000
                if self.przejscia and u != self.stan_postojowych[poz_p][old_i - 2].Numer() and self.stan_postojowych[poz_p][old_i - 2].Numer():
                    return 9
                if self.przejscia and uu != self.stan_postojowych[poz_p][old_i - 2].Rodzaj() and self.stan_postojowych[poz_p][old_i - 2].Numer():
                    return 10
                    
        return 100

    def CzyPunkt(self, w: int) -> int:
        for i in range(self.ilosc_postojowych):
            for j in range(2, DLUGOSC_PUNKTU):
                if self.pkt_postojowe[i][j] == w:
                    return self.pkt_postojowe[i][0]
        return 0

    def CzyPunktualnie(self, poz_p: int, poczatek: int) -> bool:
        if self.pkt_postojowe[poz_p][2] == poczatek:
            i = 0
            while i < DLUGOSC_POSTOJOWYCH:
                if self.stan_postojowych[poz_p][i].Typ() < 3 and self.stan_postojowych[poz_p][i].Rodzaj() != PUSTY:
                    break
                if not self.stan_postojowych[poz_p][i].Polaczenie():
                    i = DLUGOSC_POSTOJOWYCH
                i += 1
                
            if i < DLUGOSC_POSTOJOWYCH:
                pozycja = self.stan_postojowych[poz_p][i].Rozklad()
                if self.Rozklad.Godzina(pozycja, NIEOKRESLONA, ODJAZD) - self.Rozklad.dodaj_czas(self.Zegar.get_time_int(), 30) > 0:
                    return False
        else:
            i = DLUGOSC_POSTOJOWYCH - 1
            while i >= 0 and self.stan_postojowych[poz_p][i].Rodzaj() == PUSTY:
                i -= 1
            while i >= 0:
                if self.stan_postojowych[poz_p][i].Typ() < 3 and self.stan_postojowych[poz_p][i].Rodzaj() != PUSTY:
                    break
                if i > 0:
                    if not self.stan_postojowych[poz_p][i - 1].Polaczenie():
                        i = -1
                        break
                i -= 1
            if i >= 0:
                pozycja = self.stan_postojowych[poz_p][i].Rozklad()
                if self.Rozklad.Godzina(pozycja, NIEOKRESLONA, ODJAZD) - self.Rozklad.dodaj_czas(self.Zegar.get_time_int(), 30) > 0:
                    return False
        return True

    def CzyTowarowy(self, poz_p: int) -> bool:
        for i in range(DLUGOSC_POSTOJOWYCH):
            if self.stan_postojowych[poz_p][i].Rodzaj() == PUSTY:
                return False
            elif 0 <= self.stan_postojowych[poz_p][i].Typ() <= 2:
                if self.Rozklad.rodzaj_typ(self.Rozklad.rozklad[self.stan_postojowych[poz_p][i].Rozklad()][13]) == TOWAROWY:
                    return True
                else:
                    return False
        return False

    def CzyRuch(self, i: int, j: int) -> bool:
        if self.stan_postojowych[i][j].Ruch() != STOI:
            return True
        elif self.stan_postojowych[i][j].Typ() > 0:
            return False
        else:
            # wagon: check connections to the right
            u = j
            while u < DLUGOSC_POSTOJOWYCH:
                if self.stan_postojowych[i][u].Ruch() != STOI:
                    return True
                if not self.stan_postojowych[i][u].Polaczenie():
                    break
                u += 1
                
            # check connections to the left
            u = j - 1
            while u >= 0:
                if self.stan_postojowych[i][u].Ruch() != STOI and self.stan_postojowych[i][u].Polaczenie():
                    return True
                if not self.stan_postojowych[i][u].Polaczenie():
                    break
                u -= 1
            return False

    def CzyStoiPociag(self, wsp: int) -> bool:
        for i in range(self.ilosc_postojowych):
            for j in range(2, DLUGOSC_PUNKTU):
                if self.pkt_postojowe[i][j] == wsp:
                    for k in range(DLUGOSC_POSTOJOWYCH):
                        if self.stan_postojowych[i][k].Rodzaj() != PUSTY:
                            return True
                    return False
        return False

    def CzyZjechac(self, i: int, j: int) -> bool:
        if self.stan_postojowych[i][j].Typ() > 2:
            return True
        r = self.stan_postojowych[i][j].Rozklad()
        if self.Rozklad.rodzaj_typ(self.Rozklad.rozklad[r][13]) == SPECJALNY:
            return True
        if self.Rozklad.TypPociagu(r, NIEOKRESLONA) in (POCIAG_DOCELOWY, POCIAG_DOCELOWY_ROZLACZANY):
            return False
        else:
            return True

    def CzyMoznaZjechac(self, poz_p: int, poczatek: int) -> bool:
        if self.pkt_postojowe[poz_p][2] == poczatek:
            i = 0
            while i < DLUGOSC_POSTOJOWYCH and self.stan_postojowych[poz_p][i].Rodzaj() != PUSTY and self.stan_postojowych[poz_p][i].Polaczenie():
                if self.stan_postojowych[poz_p][i].Typ() < 3:
                    break
                i += 1
        else:
            i = 0
            while i < DLUGOSC_POSTOJOWYCH and self.stan_postojowych[poz_p][i].Rodzaj() != PUSTY:
                i += 1
            i -= 1
            while i >= 0 and self.stan_postojowych[poz_p][i].Rodzaj() != PUSTY:
                if i > 0:
                    if not self.stan_postojowych[poz_p][i - 1].Polaczenie():
                        break
                else:
                    break
                if self.stan_postojowych[poz_p][i].Typ() < 3:
                    break
                i -= 1
                
        if 0 <= i < DLUGOSC_POSTOJOWYCH and self.stan_postojowych[poz_p][i].Typ() < 3:
            if not self.CzyZjechac(poz_p, i):
                return False
        return True

    def DrogaZaznaczona(self, pociag: TrainObject) -> None:
        z_i = 0
        z_j = 0
        wyjdz = False
        for z_i in range(self.ilosc_postojowych + self.dlugosc_bocznic):
            for z_j in range(DLUGOSC_POSTOJOWYCH):
                if self.stan_postojowych[z_i][z_j] == pociag:
                    wyjdz = True
                    break
            if wyjdz:
                break
                
        if not wyjdz:
            return
            
        koniec_coord = self.stan_postojowych[z_i][z_j].KoniecTrasy()
        if not koniec_coord:
            return
            
        do_i = 0
        wyjdz = False
        for do_i in range(self.ilosc_postojowych):
            for do_j in range(2, DLUGOSC_PUNKTU):
                if self.pkt_postojowe[do_i][do_j] == koniec_coord:
                    wyjdz = True
                    break
            if wyjdz:
                break
                
        if not wyjdz:
            return
            
        poczatek = z_j
        koniec = z_j
        while koniec < DLUGOSC_POSTOJOWYCH and self.stan_postojowych[z_i][koniec].Polaczenie():
            koniec += 1
        while poczatek > 0 and self.stan_postojowych[z_i][poczatek - 1].Polaczenie():
            poczatek -= 1
            
        p = 0
        if self.pkt_postojowe[do_i][0] in (PERON, PERON_TOWAROWY):
            while p < DLUGOSC_POSTOJOWYCH:
                if self.stan_postojowych[do_i][p].Rodzaj() == PUSTY:
                    break
                p += 1
            if p == DLUGOSC_POSTOJOWYCH:
                return
                
            if do_j == 2:
                # entering platform from left: shift existing items to right (guard bounds & no negative indices)
                if self.stan_postojowych[do_i][0].Rodzaj() != PUSTY:
                    shift_len = koniec - poczatek + 1
                    upper = min(p + shift_len - 1, DLUGOSC_POSTOJOWYCH - 1)
                    for l in range(upper, shift_len - 1, -1):
                        self.stan_postojowych[do_i][l].Kopiuj(self.stan_postojowych[do_i][l - shift_len])
                    p = 0
                    
        warunek = p + (koniec - poczatek)
        l = 0
        while p <= warunek:
            self.stan_postojowych[do_i][p].Kopiuj(self.stan_postojowych[z_i][poczatek + l])
            p += 1
            l += 1
            
        # shift platform elements if space left
        if z_i < self.ilosc_postojowych and self.stan_postojowych[z_i][0].Rodzaj() == PUSTY and self.pkt_postojowe[z_i][0] in (PERON, PERON_TOWAROWY):
            p = 0
            for j in range(1, DLUGOSC_POSTOJOWYCH):
                if self.stan_postojowych[z_i][j].Rodzaj() != PUSTY:
                    self.stan_postojowych[z_i][p].Kopiuj(self.stan_postojowych[z_i][j])
                    p += 1
                    
        # clear cells if platform now empty
        if z_i < self.ilosc_postojowych and self.stan_postojowych[z_i][0].Rodzaj() == PUSTY and self.pkt_postojowe[z_i][0] in (PERON, PERON_TOWAROWY):
            for x in range(2, DLUGOSC_PUNKTU):
                self._set_stan_wolne(self.pkt_postojowe[z_i][x])
                
        # Handle siding destination special case
        if self.pkt_postojowe[do_i][0] == BOCZNICA and self.stan_postojowych[do_i][0].Rodzaj() != PUSTY:
            x = self.stan_postojowych[do_i][0].Bocznica()
            p = 0
            if x < 0:
                x = -x
                if self.stan_postojowych[x][0].Rodzaj() != PUSTY:
                    g = 0
                    while g < DLUGOSC_POSTOJOWYCH and self.stan_postojowych[x][g].Rodzaj() != PUSTY:
                        g += 1
                    dlugosc = 0
                    while dlugosc < DLUGOSC_POSTOJOWYCH and self.stan_postojowych[do_i][dlugosc].Rodzaj() != PUSTY:
                        dlugosc += 1
                        
                    p = g - 1 + dlugosc
                    while p >= 0 and g > 0:
                        self.stan_postojowych[x][p].Kopiuj(self.stan_postojowych[x][g - 1])
                        p -= 1
                        g -= 1
                    p = 0
            else:
                while p < DLUGOSC_POSTOJOWYCH and self.stan_postojowych[x][p].Rodzaj() != PUSTY:
                    p += 1
                    
            for a in range(DLUGOSC_POSTOJOWYCH):
                if p >= DLUGOSC_POSTOJOWYCH:
                    break
                if self.stan_postojowych[do_i][a].Rodzaj() != PUSTY:
                    self.stan_postojowych[x][p].Kopiuj(self.stan_postojowych[do_i][a])
                    p += 1
                else:
                    break

    def Godzina(self, pozycja: int, rodzaj: int, godzina: int) -> str:
        # returns HHMM formatted string
        val = self.Rozklad.get_godzina(pozycja, rodzaj, godzina)
        if val == NIEOKRESLONA:
            return ""
        return f"{val//100:02d}:{val%100:02d}"

    def GodzinaRzeczywista(self, pozycja: int, rodzaj: int, godzina: int) -> str:
        val = self.Rozklad.get_godzina_rzeczywista(pozycja, rodzaj, godzina)
        if val == NIEOKRESLONA:
            return ""
        val_display = val
        if val_display > POLNOC:
            val_display -= POLNOC
        return f"{val_display//100:02d}:{val_display%100:02d}"

    def KtoZajmujePunkt(self, wsp: int) -> int:
        for i in range(self.ilosc_postojowych):
            for j in range(2, DLUGOSC_PUNKTU):
                if self.pkt_postojowe[i][j] == wsp:
                    for k in range(DLUGOSC_POSTOJOWYCH):
                        if self.stan_postojowych[i][k].Typ() > 0:
                            return i * 100 + k
                    return 0
        return 0

    def Laczenie(self, wsp: int, pozycja: int, nr: int = -1) -> str:
        jednostka = self.Zegar.unit()
        info = ""
        p_type = self.CzyPunkt(wsp)
        if p_type in (PERON, PERON_TOWAROWY):
            nr_p = self.NrPunktu(wsp)
            if self.CzyRuch(nr_p, pozycja) or self.CzyRuch(nr_p, pozycja + 1):
                return "Pociąg jest w ruchu."
            if self.stan_postojowych[nr_p][pozycja].Czas() or self.stan_postojowych[nr_p][pozycja + 1].Czas():
                return "Trwa łączenie/rozłączanie."
            if self.stan_postojowych[nr_p][pozycja + 1].Rodzaj() != PUSTY:
                if self.stan_postojowych[nr_p][pozycja].Polaczenie():
                    self.stan_postojowych[nr_p][pozycja].Czas(CZAS_ROZLACZENIA // jednostka)
                    self.stan_postojowych[nr_p][pozycja + 1].Czas(CZAS_ROZLACZENIA // jednostka)
                else:
                    if self.stan_postojowych[nr_p][pozycja].Typ() or self.stan_postojowych[nr_p][pozycja + 1].Typ():
                        self.stan_postojowych[nr_p][pozycja].Czas(CZAS_LACZENIA_LOKA // jednostka)
                        self.stan_postojowych[nr_p][pozycja + 1].Czas(CZAS_LACZENIA_LOKA // jednostka)
                    else:
                        self.stan_postojowych[nr_p][pozycja].Czas(CZAS_LACZENIA // jednostka)
                        self.stan_postojowych[nr_p][pozycja + 1].Czas(CZAS_LACZENIA // jednostka)
            else:
                return "Na prawo nic nie stoi."
        elif p_type == BOCZNICA:
            nr_p = nr if nr >= 0 else self.NrPunktu(wsp)
            if nr_p < 0 or nr_p >= len(self.stan_postojowych):
                return "Niepoprawny numer toru bocznicy."
            if pozycja < 0 or pozycja + 1 >= DLUGOSC_POSTOJOWYCH:
                return "Na prawo nic nie stoi."
            if self.CzyRuch(nr_p, pozycja) or self.CzyRuch(nr_p, pozycja + 1):
                return "Pociąg jest w ruchu."
            if self.stan_postojowych[nr_p][pozycja].Czas() or self.stan_postojowych[nr_p][pozycja + 1].Czas():
                return "Trwa łączenie/rozłączanie."
            if self.stan_postojowych[nr_p][pozycja + 1].Rodzaj() != PUSTY:
                if self.stan_postojowych[nr_p][pozycja].Polaczenie():
                    self.stan_postojowych[nr_p][pozycja].Czas(CZAS_ROZLACZENIA // jednostka)
                    self.stan_postojowych[nr_p][pozycja + 1].Czas(CZAS_ROZLACZENIA // jednostka)
                else:
                    if self.stan_postojowych[nr_p][pozycja].Typ() or self.stan_postojowych[nr_p][pozycja + 1].Typ():
                        self.stan_postojowych[nr_p][pozycja].Czas(CZAS_LACZENIA_LOKA // jednostka)
                        self.stan_postojowych[nr_p][pozycja + 1].Czas(CZAS_LACZENIA_LOKA // jednostka)
                    else:
                        self.stan_postojowych[nr_p][pozycja].Czas(CZAS_LACZENIA // jednostka)
                        self.stan_postojowych[nr_p][pozycja + 1].Czas(CZAS_LACZENIA // jednostka)
            else:
                return "Na prawo nic nie stoi."
        else:
            return "W tym punkcie nie wolno łączyć/rozłączać składów."
        return ""

    def Lok(self, pozycja: int, rodzaj: int) -> str:
        val = self.Rozklad.get_lok(pozycja, rodzaj)
        if val == 0:
            return ""
        if val < 0:
            val = -val
            t1 = self.Rozklad.get_nazwa_typu(val // 1000)
            t2 = self.Rozklad.get_nazwa_typu(val % 1000)
            return f"{t1}+{t2}"
        return self.Rozklad.get_nazwa_typu(val)

    def Miejsce(self, pozycja: int, poczatek: int, p_y: int, k_y: int) -> bool:
        old_poczatek = poczatek
        if self.pkt_postojowe[poczatek][0] == BOCZNICA:
            poczatek = self.stan_postojowych[poczatek][0].Bocznica()
            
        dlugosc = 0
        if p_y < k_y:
            # moving right
            i = DLUGOSC_POSTOJOWYCH - 1
            while i >= 0 and self.stan_postojowych[poczatek][i].Rodzaj() == PUSTY:
                i -= 1
            while i >= 0:
                if self.stan_postojowych[poczatek][i].Rodzaj() == PUSTY:
                    break
                dlugosc += 1
                if dlugosc > 1 and not self.stan_postojowych[poczatek][i].Polaczenie():
                    break
                i -= 1
        else:
            # moving left
            for dlugosc in range(DLUGOSC_POSTOJOWYCH):
                if self.stan_postojowych[poczatek][dlugosc].Rodzaj() == PUSTY:
                    break
                if not self.stan_postojowych[poczatek][dlugosc].Polaczenie():
                    dlugosc += 1
                    break
                    
        if pozycja >= self.ilosc_postojowych:
            # Siding
            ilosc = 0
            while ilosc < DLUGOSC_POSTOJOWYCH and self.stan_postojowych[pozycja][ilosc].Rodzaj() != PUSTY:
                ilosc += 1
            return (ilosc + dlugosc) <= DLUGOSC_POSTOJOWYCH
        elif self.pkt_postojowe[pozycja][0] == LOKOWNIA:
            return self.Lokomotywownia.czy_jest_miejsce() and self.stan_postojowych[pozycja][0].Rodzaj() == PUSTY
        elif self.pkt_postojowe[pozycja][0] not in (PERON, PERON_TOWAROWY):
            return self.stan_postojowych[pozycja][0].Rodzaj() == PUSTY
        else:
            # platform
            if self.pkt_postojowe[old_poczatek][0] in (WJAZD, WJAZD_WYJAZD):
                return self.stan_postojowych[pozycja][0].Rodzaj() == PUSTY
            ilosc = 0
            while ilosc < DLUGOSC_POSTOJOWYCH and self.stan_postojowych[pozycja][ilosc].Rodzaj() != PUSTY:
                ilosc += 1
            return (ilosc + dlugosc) <= DLUGOSC_POSTOJOWYCH

    def Mijanka(self, punkt: int, odcinek: int = 0) -> int:
        if not (0 <= punkt < len(self.mijanka)):
            return -1
        if odcinek == ROZMIAR_MIJANKI:
            return self.mijanka[punkt][ROZMIAR_MIJANKI]
        elif odcinek == 0:
            # count of blocks
            c = 0
            for p in range(0, ROZMIAR_MIJANKI, 3):
                if self.mijanka[punkt][p] != -1:
                    c += 1
            return c
        elif odcinek > 0:
            idx = (odcinek - 1) * 3
            if 0 <= idx + 1 < ROZMIAR_MIJANKI and self.mijanka[punkt][idx + 1] != 0:
                return self.mijanka[punkt][idx]
            return -1
        return -1

    def Nazwa(self, i: int, j: int = NIEOKRESLONA) -> str:
        # Returns the textual name of platform or exit line
        if j == NIEOKRESLONA:
            p_type = self.pkt_postojowe[i][0]
            val = self.pkt_postojowe[i][5]
            if p_type == PERON:
                return self.Peron(val)
            elif p_type == LOKOWNIA:
                return "Lokomotywownia"
            elif p_type == PERON_TOWAROWY:
                return f"Tow. {val}"
            elif p_type == BOCZNICA:
                return f"Bocznica {val}"
            elif p_type == PKT_DLA_LOKOMOTYW:
                return "Tor lok."
            elif p_type == PKT_POSTOJOWY:
                return "Tor post."
            elif p_type in (WJAZD, WYJAZD, WJAZD_WYJAZD):
                side = "L" if val % 2 else "P"
                num = val // 10
                t_str = "Wj" if p_type == WJAZD else ("Wy" if p_type == WYJAZD else "WjWy")
                return f"{t_str} {num}{side}"
            return ""
        else:
            return self.Rozklad.get_skad_str(i, j) if j == PRZYJAZD else self.Rozklad.get_dokad_str(i, j)

    def NazwaNr(self, i: int, j: int) -> int:
        # Matches C++ Stacja.cpp:1455: returns rolling stock type ID (Rodzaj) at slot [i][j]
        if 0 <= i < len(self.stan_postojowych) and 0 <= j < len(self.stan_postojowych[i]):
            return self.stan_postojowych[i][j].Rodzaj()
        return 0

    def NrPunktu(self, wsp: int) -> int:
        for i in range(self.ilosc_postojowych):
            for j in range(2, DLUGOSC_PUNKTU):
                if self.pkt_postojowe[i][j] == wsp:
                    return i
        return -1

    def Obiekt(self, wsp: int, koniec: int = 0) -> Optional[TrainObject]:
        for i in range(self.ilosc_postojowych):
            if self.pkt_postojowe[i][2] == wsp:
                track_idx = i
                if self.pkt_postojowe[i][0] == BOCZNICA:
                    b_idx = self.stan_postojowych[i][0].Bocznica()
                    if 0 <= b_idx < len(self.stan_postojowych):
                        track_idx = b_idx
                    
                if koniec % 100 - wsp % 100 > 0:
                    # moving right
                    for j in range(DLUGOSC_POSTOJOWYCH - 1, -1, -1):
                        if self.stan_postojowych[track_idx][j].Typ() > 0:
                            return self.stan_postojowych[track_idx][j]
                        if j > 0:
                            if self.stan_postojowych[track_idx][j].Rodzaj() != PUSTY and not self.stan_postojowych[track_idx][j - 1].Polaczenie():
                                return None
                        else:
                            return None
                else:
                    # moving left
                    for j in range(DLUGOSC_POSTOJOWYCH):
                        if self.stan_postojowych[track_idx][j].Typ() > 0:
                            return self.stan_postojowych[track_idx][j]
                        if not self.stan_postojowych[track_idx][j].Polaczenie():
                            return None
            if self.pkt_postojowe[i][4] == wsp:
                for j in range(DLUGOSC_POSTOJOWYCH - 1, -1, -1):
                    if self.stan_postojowych[i][j].Typ() > 0:
                        return self.stan_postojowych[i][j]
                    if j > 0:
                        if self.stan_postojowych[i][j].Rodzaj() != PUSTY and not self.stan_postojowych[i][j - 1].Polaczenie():
                            return None
                    else:
                        return None
        return None

    def Odmierz(self) -> int:
        w = 0
        try:
            self.Zegar.tick()
        except NewDayException:
            self.Rozklad.nowa_doba()
        w = self.Poruszanie()
        ww = self.Rozklad.Opoznienie(self.Zegar.get_time_int())
        self.Aktualizuj()
        return w + 10 * ww

    def Peron(self, peron: int) -> str:
        # Roman numerals conversion helper
        if peron <= 0:
            return ""
        val = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
        if 1 <= peron <= 10:
            return val[peron - 1]
        return str(peron)

    def Podglad(self, i: int, j: int) -> List[int]:
        # Returns compositions details
        return self.Rozklad.get_podglad(self.stan_postojowych[i][j].Rozklad())

    def Poruszanie(self) -> int:
        wynik = 0
        for i in range(self.ilosc_postojowych + self.dlugosc_bocznic):
            for j in range(DLUGOSC_POSTOJOWYCH):
                status_ruch = self.stan_postojowych[i][j].Ruch()
                status_czas = self.stan_postojowych[i][j].Czas()
                
                if status_ruch == RUSZA and i < self.ilosc_postojowych and \
                   (self.pkt_postojowe[i][0] == WJAZD or (self.pkt_postojowe[i][0] == WJAZD_WYJAZD and self.mijanka[i][ROZMIAR_MIJANKI] != WYJEZDZA)) and \
                   status_czas:
                    if status_czas == 1:
                        self.stan_postojowych[i][j].Czas(0)
                        for t in range(DLUGOSC_POSTOJOWYCH):
                            r = self.stan_postojowych[i][t].Rozklad()
                            if r >= 0 and self.stan_postojowych[i][t].Rodzaj() != PUSTY:
                                self.Rozklad.Stan(r, NIEOKRESLONA, JEST)
                        self.stan_postojowych[i][j].Ruch(STOI)
                        poz = self.pkt_postojowe[i][2]
                        self._set_stan_zajete(poz)
                        wynik = 1
                elif status_ruch == RUSZA and i < self.ilosc_postojowych and \
                     (self.pkt_postojowe[i][0] == WYJAZD or (self.pkt_postojowe[i][0] == WJAZD_WYJAZD and self.mijanka[i][ROZMIAR_MIJANKI] == WYJEZDZA)) and \
                     status_czas:
                    if status_czas == 1:
                        self.stan_postojowych[i][j].Czas(0)
                        temp_obj = TrainObject()
                        rozkl = 0
                        lok = 0
                        for jj in range(DLUGOSC_POSTOJOWYCH):
                            if self.stan_postojowych[i][jj].Rodzaj() != PUSTY:
                                if self.stan_postojowych[i][jj].Typ() < 3:
                                    if self.stan_postojowych[i][jj].Typ() > 0:
                                        lok += 1
                                    rozkl = self.stan_postojowych[i][jj].Rozklad()
                                    if self.pkt_postojowe[i][0] == WJAZD_WYJAZD:
                                        self.mijanka[i][ROZMIAR_MIJANKI] = WYJEZDZA
                                        self.mijanka[i][1] = self.mijanka[i][2]
                                        self.mijanka[i][0] = rozkl
                                    
                                    if self.Rozklad.TypPociagu(rozkl, NIEOKRESLONA) == POCIAG_ZE_STACJI:
                                        self.Rozklad.TypPociagu(rozkl, NIEOKRESLONA, POCIAG_DOCELOWY)
                                    elif self.Rozklad.TypPociagu(rozkl, NIEOKRESLONA) == POCIAG_ZE_STACJI_LACZONY:
                                        self.Rozklad.TypPociagu(rozkl, NIEOKRESLONA, POCIAG_DOCELOWY_ROZLACZANY)
                                        
                                    g = self.Rozklad.Godzina(rozkl, NIEOKRESLONA, ODJAZD)
                                    self.Rozklad.Godzina(rozkl, NIEOKRESLONA, ODJAZD, g + POLNOC)
                                    if g < 0:
                                        self.Rozklad.Godzina(rozkl, NIEOKRESLONA, ODJAZD, -g)
                                        self.Rozklad.GodzinaRzeczywista(rozkl, NIEOKRESLONA, ODJAZD, NIEOKRESLONA)
                                    else:
                                        self.Rozklad.GodzinaRzeczywista(rozkl, NIEOKRESLONA, ODJAZD, g + POLNOC)
                                        g = self.Rozklad.Godzina(rozkl, NIEOKRESLONA, PRZYJAZD)
                                        self.Rozklad.GodzinaRzeczywista(rozkl, NIEOKRESLONA, PRZYJAZD, g)
                                    self.Rozklad.Stan(rozkl, NIEOKRESLONA, BEDZIE)
                                else:
                                    lok += 1
                            else:
                                break
                                
                        if self.pkt_postojowe[i][5] % 2:
                            # left exit
                            typ_loka = self.Rozklad.Lokomotywa(rozkl, NIEOKRESLONA, ODJAZD)
                            szopa_loka = self.Rozklad.Szopa(rozkl, NIEOKRESLONA, ODJAZD)
                            if lok == 1:
                                if self.stan_postojowych[i][1].Typ() in (1, 2):
                                    self.Rozklad.PowrotLoka(rozkl, self.stan_postojowych[i][0].Rodzaj(), self.WspWjazd(self.pkt_postojowe[i][5] // 10))
                                elif szopa_loka != self.stan_postojowych[i][0].Numer() or typ_loka != self.stan_postojowych[i][0].Rodzaj():
                                    self.Rozklad.korygowanie_przejscia(rozkl, self.stan_postojowych[i][0].Rodzaj())
                            elif lok == 2:
                                if self.stan_postojowych[i][1].Sprawnosc():
                                    szopa_loka = -szopa_loka
                                    typ_loka = -typ_loka
                                    if szopa_loka // 1000 != self.stan_postojowych[i][0].Numer() or typ_loka // 1000 != self.stan_postojowych[i][0].Rodzaj():
                                        self.Rozklad.korygowanie_przejscia(rozkl, self.stan_postojowych[i][0].Rodzaj(), 1)
                                    szopa_loka = szopa_loka - (szopa_loka // 1000) * 1000
                                    typ_loka = typ_loka - (typ_loka // 1000) * 1000
                                    if szopa_loka != self.stan_postojowych[i][1].Numer() or typ_loka != self.stan_postojowych[i][1].Rodzaj():
                                        self.Rozklad.korygowanie_przejscia(rozkl, self.stan_postojowych[i][1].Rodzaj(), 2)
                                else:
                                    self.Rozklad.PowrotLoka(rozkl, self.stan_postojowych[i][0].Rodzaj(), self.WspWjazd(self.pkt_postojowe[i][5] // 10))
                            else:
                                self.Rozklad.PowrotLoka(rozkl, self.stan_postojowych[i][0].Rodzaj(), self.WspWjazd(self.pkt_postojowe[i][5] // 10))
                        else:
                            # right exit
                            v = DLUGOSC_POSTOJOWYCH - 1
                            while v >= 0 and self.stan_postojowych[i][v].Rodzaj() == PUSTY:
                                v -= 1
                            typ_loka = self.Rozklad.Lokomotywa(rozkl, NIEOKRESLONA, ODJAZD)
                            szopa_loka = self.Rozklad.Szopa(rozkl, NIEOKRESLONA, ODJAZD)
                            if lok == 1:
                                if self.stan_postojowych[i][v - 1].Typ() in (1, 2):
                                    self.Rozklad.PowrotLoka(rozkl, self.stan_postojowych[i][v].Rodzaj(), self.WspWjazd(self.pkt_postojowe[i][5] // 10))
                                elif szopa_loka != self.stan_postojowych[i][v].Numer() or typ_loka != self.stan_postojowych[i][v].Rodzaj():
                                    self.Rozklad.korygowanie_przejscia(rozkl, self.stan_postojowych[i][v].Rodzaj())
                            elif lok == 2:
                                if self.stan_postojowych[i][v - 1].Sprawnosc():
                                    szopa_loka = -szopa_loka
                                    typ_loka = -typ_loka
                                    if szopa_loka // 1000 != self.stan_postojowych[i][v].Numer() or typ_loka // 1000 != self.stan_postojowych[i][v].Rodzaj():
                                        self.Rozklad.korygowanie_przejscia(rozkl, self.stan_postojowych[i][v].Rodzaj(), 1)
                                    szopa_loka = szopa_loka - (szopa_loka // 1000) * 1000
                                    typ_loka = typ_loka - (typ_loka // 1000) * 1000
                                    if szopa_loka != self.stan_postojowych[i][v - 1].Numer() or typ_loka != self.stan_postojowych[i][v - 1].Rodzaj():
                                        self.Rozklad.korygowanie_przejscia(rozkl, self.stan_postojowych[i][v - 1].Rodzaj(), 2)
                                else:
                                    self.Rozklad.PowrotLoka(rozkl, self.stan_postojowych[i][v].Rodzaj(), self.WspWjazd(self.pkt_postojowe[i][5] // 10))
                            else:
                                self.Rozklad.PowrotLoka(rozkl, self.stan_postojowych[i][v].Rodzaj(), self.WspWjazd(self.pkt_postojowe[i][5] // 10))
                                
                        for x in range(DLUGOSC_POSTOJOWYCH):
                            if self.stan_postojowych[i][x].Rodzaj() != PUSTY:
                                temp_obj.Kopiuj(self.stan_postojowych[i][x])
                            else:
                                break
                        poz = self.pkt_postojowe[i][2]
                        self._set_stan_wolne(poz)
                elif status_ruch == RUSZA:
                    if i >= self.ilosc_postojowych:
                        # siding departure: find siding point index
                        b = 0
                        for b in range(self.ilosc_postojowych):
                            if self.pkt_postojowe[b][0] == BOCZNICA and \
                               self.pkt_postojowe[b][5] + self.pkt_postojowe[b][1] + self.ilosc_postojowych - 1 >= i and \
                               self.pkt_postojowe[b][5] + self.ilosc_postojowych <= i:
                                break
                        if self.stan_postojowych[i][j].KoniecTrasy() % 100 - self.stan_postojowych[i][j].PoczatekTrasy() % 100 > 0:
                            # right
                            koniec = 0
                            while koniec < DLUGOSC_POSTOJOWYCH and self.stan_postojowych[i][koniec].Rodzaj() != PUSTY:
                                koniec += 1
                            koniec -= 1
                            poczatek = koniec - 1
                            while poczatek >= 0 and self.stan_postojowych[i][poczatek].Polaczenie():
                                poczatek -= 1
                            poczatek += 1
                            
                            v = 0
                            while self.stan_postojowych[i][v + poczatek].Rodzaj() != PUSTY:
                                self.stan_postojowych[b][v].Kopiuj(self.stan_postojowych[i][v + poczatek])
                                v += 1
                            for v in range(koniec, -1, -1):
                                if self.stan_postojowych[b][v].Typ() > 0:
                                    self.stan_postojowych[b][v].Ruch(JEDZIE)
                                    self.DrogaZaznaczona(self.stan_postojowych[b][v])
                                    break
                        else:
                            # left
                            for v in range(DLUGOSC_POSTOJOWYCH):
                                self.stan_postojowych[b][v].Kopiuj(self.stan_postojowych[i][v])
                                if not self.stan_postojowych[b][v].Polaczenie():
                                    break
                            if self.stan_postojowych[i][0].Rodzaj() == PUSTY:
                                sklad = 0
                                while sklad < DLUGOSC_POSTOJOWYCH and self.stan_postojowych[i][sklad].Rodzaj() == PUSTY:
                                    sklad += 1
                                p = 0
                                while sklad < DLUGOSC_POSTOJOWYCH and self.stan_postojowych[i][sklad].Rodzaj() != PUSTY:
                                    self.stan_postojowych[i][p].Kopiuj(self.stan_postojowych[i][sklad])
                                    sklad += 1
                                    p += 1
                            for v in range(DLUGOSC_POSTOJOWYCH):
                                if self.stan_postojowych[b][v].Typ() > 0:
                                    self.stan_postojowych[b][v].Ruch(JEDZIE)
                                    self.DrogaZaznaczona(self.stan_postojowych[b][v])
                                    break
                    elif self.pkt_postojowe[i][0] in (PERON, PERON_TOWAROWY):
                        n = self.NrPunktu(self.stan_postojowych[i][j].KoniecTrasy())
                        if n >= 0 and n < self.ilosc_postojowych and self.pkt_postojowe[n][0] in (WYJAZD, WJAZD_WYJAZD):
                            if self.stan_postojowych[i][j].Typ() < 3:
                                pozycja = self.stan_postojowych[i][j].Rozklad()
                                if self.Rozklad.Godzina(pozycja, NIEOKRESLONA, ODJAZD) - self.Zegar.get_time_int() <= 0:
                                    self.Rozklad.Stan(pozycja, NIEOKRESLONA, BYL)
                                    self.stan_postojowych[i][j].Ruch(JEDZIE)
                                    self.DrogaZaznaczona(self.stan_postojowych[i][j])
                                    self.Rozklad.GodzinaRzeczywista(pozycja, NIEOKRESLONA, ODJAZD, self.Zegar.get_time_int())
                            else:
                                if self.stan_postojowych[i][j].KoniecTrasy() % 100 - self.stan_postojowych[i][j].PoczatekTrasy() % 100 > 0:
                                    # right
                                    w = j
                                    lok_found = False
                                    if w > 0:
                                        while w > 0:
                                            if self.stan_postojowych[i][w].Typ() < 3:
                                                break
                                            if not self.stan_postojowych[i][w - 1].Polaczenie():
                                                lok_found = True
                                                break
                                            w -= 1
                                        if not lok_found and w == 0:
                                            if self.stan_postojowych[i][w].Typ() >= 3:
                                                lok_found = True
                                    else:
                                        lok_found = True
                                        
                                    if lok_found:
                                        self.stan_postojowych[i][j].Ruch(JEDZIE)
                                        self.DrogaZaznaczona(self.stan_postojowych[i][j])
                                        self.Rozklad.GodzinaRzeczywista(self.stan_postojowych[i][j].Rozklad(), NIEOKRESLONA, ODJAZD, self.Zegar.get_time_int())
                                    else:
                                        pozycja = self.stan_postojowych[i][w].Rozklad()
                                        if self.Rozklad.Godzina(pozycja, NIEOKRESLONA, ODJAZD) - self.Zegar.get_time_int() <= 0:
                                            while w >= 0:
                                                if self.stan_postojowych[i][w].Typ() < 3:
                                                    self.Rozklad.Stan(self.stan_postojowych[i][w].Rozklad(), NIEOKRESLONA, BYL)
                                                    self.Rozklad.GodzinaRzeczywista(self.stan_postojowych[i][w].Rozklad(), NIEOKRESLONA, ODJAZD, self.Zegar.get_time_int())
                                                if w == 0:
                                                    break
                                                if not self.stan_postojowych[i][w - 1].Polaczenie():
                                                    break
                                                w -= 1
                                            self.stan_postojowych[i][j].Ruch(JEDZIE)
                                            self.DrogaZaznaczona(self.stan_postojowych[i][j])
                                else:
                                    # left
                                    w = j
                                    lok_found = False
                                    while w < DLUGOSC_POSTOJOWYCH:
                                        if self.stan_postojowych[i][w].Typ() < 3:
                                            break
                                        if not self.stan_postojowych[i][w].Polaczenie():
                                            lok_found = True
                                            break
                                        w += 1
                                    if lok_found:
                                        self.stan_postojowych[i][j].Ruch(JEDZIE)
                                        self.DrogaZaznaczona(self.stan_postojowych[i][j])
                                        self.Rozklad.GodzinaRzeczywista(self.stan_postojowych[i][j].Rozklad(), NIEOKRESLONA, ODJAZD, self.Zegar.get_time_int())
                                    else:
                                        pozycja = self.stan_postojowych[i][w].Rozklad()
                                        if self.Rozklad.Godzina(pozycja, NIEOKRESLONA, ODJAZD) - self.Zegar.get_time_int() <= 0:
                                            while w < DLUGOSC_POSTOJOWYCH:
                                                if self.stan_postojowych[i][w].Typ() < 3:
                                                    self.Rozklad.Stan(self.stan_postojowych[i][w].Rozklad(), NIEOKRESLONA, BYL)
                                                    self.Rozklad.GodzinaRzeczywista(self.stan_postojowych[i][w].Rozklad(), NIEOKRESLONA, ODJAZD, self.Zegar.get_time_int())
                                                if not self.stan_postojowych[i][w].Polaczenie():
                                                    break
                                                w += 1
                                            self.stan_postojowych[i][j].Ruch(JEDZIE)
                                            self.DrogaZaznaczona(self.stan_postojowych[i][j])
                        else:
                            self.stan_postojowych[i][j].Ruch(JEDZIE)
                            self.DrogaZaznaczona(self.stan_postojowych[i][j])
                    elif self.pkt_postojowe[i][0] in (WJAZD, WJAZD_WYJAZD):
                        for p in range(DLUGOSC_POSTOJOWYCH):
                            if self.stan_postojowych[i][p].Typ() < 3 and self.stan_postojowych[i][p].Rodzaj() != PUSTY:
                                g = self.Rozklad.Godzina(self.stan_postojowych[i][p].Rozklad(), NIEOKRESLONA, PRZYJAZD)
                                if g < 0:
                                    self.Rozklad.Godzina(self.stan_postojowych[i][p].Rozklad(), NIEOKRESLONA, PRZYJAZD, -g)
                                    self.Rozklad.GodzinaRzeczywista(self.stan_postojowych[i][p].Rozklad(), NIEOKRESLONA, PRZYJAZD, NIEOKRESLONA)
                                else:
                                    self.Rozklad.Godzina(self.stan_postojowych[i][p].Rozklad(), NIEOKRESLONA, PRZYJAZD, g + POLNOC)
                                    g = self.Rozklad.GodzinaRzeczywista(self.stan_postojowych[i][p].Rozklad(), NIEOKRESLONA, PRZYJAZD)
                                    if g > POLNOC:
                                        g -= POLNOC
                                    self.Rozklad.GodzinaRzeczywista(self.stan_postojowych[i][p].Rozklad(), NIEOKRESLONA, PRZYJAZD, g + POLNOC)
                        n = self.NrPunktu(self.stan_postojowych[i][j].KoniecTrasy())
                        nn = self.NrPunktu(self.stan_postojowych[i][j].PoczatekTrasy())
                        if (nn >= 0 and nn < self.ilosc_postojowych and n >= 0 and n < self.ilosc_postojowych and
                            self.pkt_postojowe[nn][0] in (WJAZD, WJAZD_WYJAZD)) and (self.pkt_postojowe[n][0] in (WYJAZD, WJAZD_WYJAZD)):
                            self.Rozklad.Stan(self.stan_postojowych[i][j].Rozklad(), NIEOKRESLONA, BYL)
                        self.stan_postojowych[i][j].Ruch(JEDZIE)
                        self.DrogaZaznaczona(self.stan_postojowych[i][j])
                    else:
                        self.stan_postojowych[i][j].Ruch(JEDZIE)
                        self.DrogaZaznaczona(self.stan_postojowych[i][j])
                elif status_ruch == JEDZIE:
                    poz = self.stan_postojowych[i][j].Pozycja()
                    self._set_stan_wolne(poz)
                    nr = self.NrPunktu(poz)
                    if nr >= 0:
                        if self.pkt_postojowe[nr][0] in (PERON, PERON_TOWAROWY) and self.stan_postojowych[nr][0].Rodzaj() != PUSTY:
                            self._set_stan_zajete(poz)
                            
                    poz = self.stan_postojowych[i][j].Odcinek()
                    if poz:
                        self._set_stan_zajete(poz)
                    else:
                        # reached end of path
                        for x in range(2, DLUGOSC_PUNKTU):
                            if i < self.ilosc_postojowych:
                                poz = self.pkt_postojowe[i][x]
                                self._set_stan_zajete(poz)
                                if self.pkt_postojowe[i][0] == WJAZD_WYJAZD:
                                    break
                        if i < self.ilosc_postojowych:
                            p_type = self.pkt_postojowe[i][0]
                            if p_type == WYJAZD:
                                for jj in range(DLUGOSC_POSTOJOWYCH):
                                    if self.stan_postojowych[i][jj].Rodzaj() != PUSTY:
                                        if self.stan_postojowych[i][jj].Typ():
                                            self.stan_postojowych[i][jj].Ruch(RUSZA)
                                            jedn = self.Zegar.unit()
                                            self.stan_postojowych[i][jj].Czas(self.pkt_postojowe[i][1] * 60 // jedn)
                                            if not self.stan_postojowych[i][jj].Czas():
                                                self.stan_postojowych[i][jj].Czas(2)
                                poz = self.pkt_postojowe[i][2]
                                col = poz % 100
                                row = poz // 100
                                if 0 <= row < self.wysokosc and 0 <= col < self.szerokosc:
                                    self.stan[row][col] = POLE_ZAREZERWOWANE
                            elif p_type == WJAZD_WYJAZD:
                                for jj in range(DLUGOSC_POSTOJOWYCH):
                                    if self.stan_postojowych[i][jj].Rodzaj() != PUSTY:
                                        if self.stan_postojowych[i][jj].Typ():
                                            self.stan_postojowych[i][jj].Ruch(RUSZA)
                                            jedn = self.Zegar.unit()
                                            self.stan_postojowych[i][jj].Czas((self.pkt_postojowe[i][1] // 100) * 60 // jedn)
                                            if not self.stan_postojowych[i][jj].Czas():
                                                self.stan_postojowych[i][jj].Czas(2)
                                            self.mijanka[i][ROZMIAR_MIJANKI] = WYJEZDZA
                                poz = self.pkt_postojowe[i][2]
                                col = poz % 100
                                row = poz // 100
                                if 0 <= row < self.wysokosc and 0 <= col < self.szerokosc:
                                    self.stan[row][col] = POLE_ZAREZERWOWANE
                            elif p_type == LOKOWNIA:
                                self.Lokomotywownia.przyjmij(self.stan_postojowych[i][0])
                                poz = self.pkt_postojowe[i][2]
                                self._set_stan_wolne(poz)
                            elif p_type == PERON:
                                r = self.stan_postojowych[i][j].Rozklad()
                                if self.Rozklad.TypPociagu(r, NIEOKRESLONA) in (POCIAG_DOCELOWY, POCIAG_DOCELOWY_ROZLACZANY) and self.Rozklad.Stan(r, NIEOKRESLONA) == JEST:
                                    self.Rozklad.GodzinaRzeczywista(r, NIEOKRESLONA, PRZYJAZD, self.Zegar.get_time_int() + POLNOC)
                                    
                # revert trains direction when scheduled
                if self.stan_postojowych[i][j].Typ() < 3 and self.stan_postojowych[i][j].Rodzaj() != PUSTY:
                    r = self.stan_postojowych[i][j].Rozklad()
                    if self.Rozklad.TypPociagu(r, NIEOKRESLONA) == POCIAG_DOCELOWY and \
                       self.Rozklad.dodaj_czas(self.Rozklad.GodzinaRzeczywista(r, NIEOKRESLONA, PRZYJAZD), -1435) <= self.Zegar.get_time_int() and \
                       self.Rozklad.dodaj_czas(self.Rozklad.GodzinaRzeczywista(r, NIEOKRESLONA, PRZYJAZD), -1435) > 0:
                        self.Rozklad.TypPociagu(r, NIEOKRESLONA, POCIAG_ZE_STACJI)
                    elif self.Rozklad.TypPociagu(r, NIEOKRESLONA) == POCIAG_DOCELOWY_ROZLACZANY and \
                         self.Rozklad.dodaj_czas(self.Rozklad.GodzinaRzeczywista(r, NIEOKRESLONA, PRZYJAZD), -1435) <= self.Zegar.get_time_int() and \
                         self.Rozklad.dodaj_czas(self.Rozklad.GodzinaRzeczywista(r, NIEOKRESLONA, PRZYJAZD), -1435) > 0:
                        self.Rozklad.TypPociagu(r, NIEOKRESLONA, POCIAG_ZE_STACJI_LACZONY)
                        
        for i in range(self.ilosc_postojowych + self.dlugosc_bocznic):
            for j in range(DLUGOSC_POSTOJOWYCH):
                status_czas = self.stan_postojowych[i][j].Czas()
                if status_czas > 0:
                    if self.stan_postojowych[i][j].Czas(status_czas - 1) == 0:
                        if j + 1 < DLUGOSC_POSTOJOWYCH:
                            self.stan_postojowych[i][j + 1].Czas(max(0, self.stan_postojowych[i][j + 1].Czas() - 1))
                        if self.stan_postojowych[i][j].Polaczenie():
                            self.stan_postojowych[i][j].Polaczenie(False)
                        else:
                            self.stan_postojowych[i][j].Polaczenie(True)
                            
        self.CzasMijanki()
        return wynik

    def StanPociagu(self, pozycja: int, rodzaj: int, ustaw: int = NIEOKRESLONA) -> int:
        godz = self.Rozklad.get_godzina_rzeczywista(pozycja, rodzaj, rodzaj)
        if self.Zegar.get_time_int() >= godz and self.Rozklad.Stan(pozycja, rodzaj) == JEST and rodzaj == ODJAZD:
            self.Rozklad.Stan(pozycja, rodzaj, CZEKA_NA_WYJAZD)
        if ustaw != NIEOKRESLONA:
            self.Rozklad.Stan(pozycja, rodzaj, ustaw)
        return self.Rozklad.Stan(pozycja, rodzaj)

    def Szopa(self, pozycja: int, rodzaj: int = NIEOKRESLONA) -> Optional[str]:
        if not self.przejscia:
            return None
        if rodzaj == NIEOKRESLONA:
            return self.Rozklad.Szopa(pozycja)
        else:
            w = self.Rozklad.Szopa(pozycja, rodzaj)
            if w != NIEOKRESLONA:
                if w < 0:
                    w = -w
                    t1 = self.Rozklad.Szopa(w // 1000)
                    t2 = self.Rozklad.Szopa(w % 1000)
                    return f"{t1}|{t2}"
                else:
                    return self.Rozklad.Szopa(w)
            return None

    def TworzPociagi(self, rrr: int = -2, czekaj: int = 0) -> int:
        if self.Zegar.second != 0:
            return -1
            
        for i in range(self.Rozklad.get_ilosc_pociagow()):
            n = self.Rozklad.Wjazd(i, PRZYJAZD)
            n = self.NrPunktu(n)
            # Skip trains whose entry point is not found in the station point list
            if n < 0 or n >= self.ilosc_postojowych:
                continue
            # check if train should spawn now
            if (self.Rozklad.Stan(i, PRZYJAZD) in (BEDZIE, CZEKA_NA_WJAZD)) and \
               self.Rozklad.dodaj_czas(self.Rozklad.get_godzina_rzeczywista(i, PRZYJAZD, PRZYJAZD), -self.Wyprzedz(n)) <= self.Zegar.get_time_int() and \
               self.Rozklad.TypPociagu(i, PRZYJAZD) not in (POCIAG_ROZLACZANY, POCIAG_DOCELOWY_ROZLACZANY):
                
                poz = self.NrPunktu(self.Rozklad.Wjazd(i, PRZYJAZD))
                if poz < 0 or poz >= self.ilosc_postojowych:
                    continue
                if self.pkt_postojowe[poz][0] == WJAZD_WYJAZD:
                    # check if intermediate path is blocked
                    if self.mijanka[poz][ROZMIAR_MIJANKI] == WYJEZDZA or \
                       (self.mijanka[poz][ROZMIAR_MIJANKI] == WOLNA_MIJANKA and self.mijanka[poz][2] == -1 and self.stan[self.pkt_postojowe[poz][2] // 100][self.pkt_postojowe[poz][2] % 100] != POLE_WOLNE) or \
                       (self.mijanka[poz][ROZMIAR_MIJANKI] != WJEZDZA and self.mijanka[poz][2] != -1 and self.stan[self.pkt_postojowe[poz][2] // 100][self.pkt_postojowe[poz][2] % 100] != POLE_WOLNE):
                        
                        pkt = self.Rozklad.Wjazd(i, PRZYJAZD)
                        czekac = 0
                        if self.stan[pkt // 100][pkt % 100] != POLE_WOLNE:
                            if self.CzyStoiPociag(pkt):
                                self.Rozklad.Stan(i, PRZYJAZD, CZEKA_NA_WJAZD)
                                kto = self.KtoZajmujePunkt(pkt)
                                kto_x = kto // 100
                                kto_y = kto % 100
                                czekac = self.stan_postojowych[kto_x][kto_y].Czas()
                                jedn = self.Zegar.unit()
                                czekac = czekac * jedn // 60
                            else:
                                czekac = self.pkt_postojowe[poz][1] % 100
                        else:
                            # block on intermediate path occupied
                            for u in range(1, ROZMIAR_MIJANKI, 3):
                                if self.mijanka[poz][u] != -1:
                                    if self.mijanka[poz][u]:
                                        czekac = self.mijanka[poz][u]
                                    else:
                                        czekac += self.mijanka[poz][u]
                            jedn = self.Zegar.unit()
                            czekac = czekac * jedn // 60
                            
                        czekac += 1
                        self.Rozklad.Opoznienie(i, PRZYJAZD, czekac)
                        self.Rozklad.Stan(i, PRZYJAZD, CZEKA_NA_WJAZD)
                    else:
                        # single track block is free for entry
                        koniec = 0
                        while koniec < ROZMIAR_MIJANKI and self.mijanka[poz][koniec] != -1:
                            koniec += 1
                        if koniec < 3:
                            # no intermediate points
                            if not self.CzyStoiPociag(self.Rozklad.Wjazd(i, PRZYJAZD)) and self.stan[self.pkt_postojowe[poz][2] // 100][self.pkt_postojowe[poz][2] % 100] == POLE_WOLNE:
                                if rrr != i:
                                    return i
                                if czekaj:
                                    self.Rozklad.Stan(i, PRZYJAZD, CZEKA_NA_WJAZD)
                                    self.Rozklad.Opoznienie(i, PRZYJAZD, czekaj)
                                else:
                                    powrot = False
                                    lok = self.TworzPociag(i, n)
                                    poz = self.NrPunktu(self.Rozklad.Wjazd(i, PRZYJAZD))
                                    if lok < 0:
                                        poz = -lok
                                        lok = 0
                                        powrot = True
                                    r = self.Rozklad.get_numer_w_rozkladzie(i, PRZYJAZD)
                                    jedn = self.Zegar.unit()
                                    self.stan_postojowych[poz][lok].Czas((self.pkt_postojowe[poz][1] % 100) * 60 // jedn)
                                    if not self.stan_postojowych[poz][lok].Czas():
                                        self.stan_postojowych[poz][lok].Czas(1)
                                    if not powrot:
                                        self.Rozklad.GodzinaRzeczywista(r, NIEOKRESLONA, PRZYJAZD, self.Rozklad.dodaj_czas(self.Zegar.get_time_int(), self.Wyprzedz(n)))
                            else:
                                self.Rozklad.Stan(i, PRZYJAZD, CZEKA_NA_WJAZD)
                                kto = self.KtoZajmujePunkt(self.Rozklad.Wjazd(i, PRZYJAZD))
                                kto_x = kto // 100
                                kto_y = kto % 100
                                czekac = self.stan_postojowych[kto_x][kto_y].Czas()
                                jedn = self.Zegar.unit()
                                czekac = czekac * jedn // 60 + 1
                                self.Rozklad.Opoznienie(i, PRZYJAZD, czekac)
                        else:
                            # there are intermediate points on single track line
                            if not self.mijanka[poz][koniec - 2]:
                                if rrr != i:
                                    return i
                                if czekaj:
                                    self.Rozklad.Stan(i, PRZYJAZD, CZEKA_NA_WJAZD)
                                    self.Rozklad.Opoznienie(i, PRZYJAZD, czekaj)
                                else:
                                    self.mijanka[poz][koniec - 3] = self.Rozklad.get_numer_w_rozkladzie(i, PRZYJAZD)
                                    self.mijanka[poz][koniec - 2] = self.mijanka[poz][koniec - 1]
                                    self.mijanka[poz][ROZMIAR_MIJANKI] = WJEZDZA
                                    self.Rozklad.Stan(i, PRZYJAZD, WJEZDZA)
                            else:
                                self.Rozklad.Stan(i, PRZYJAZD, CZEKA_NA_WJAZD)
                                czekac = self.mijanka[poz][koniec - 2]
                                jedn = self.Zegar.unit()
                                czekac = czekac * jedn // 60 + 1
                                self.Rozklad.Opoznienie(i, PRZYJAZD, czekac)
                else:
                    # normal double-track entrance
                    poz = self.pkt_postojowe[poz][2]
                    if self.CzyStoiPociag(self.Rozklad.Wjazd(i, PRZYJAZD)) or self.stan[poz // 100][poz % 100] != POLE_WOLNE:
                        if self.Rozklad.Stan(i, PRZYJAZD) != CZEKA_NA_WJAZD:
                            self.Rozklad.Stan(i, PRZYJAZD, CZEKA_NA_WJAZD)
                            kto = self.KtoZajmujePunkt(self.Rozklad.Wjazd(i, PRZYJAZD))
                            kto_x = kto // 100
                            kto_y = kto % 100
                            czekac = self.stan_postojowych[kto_x][kto_y].Czas()
                            jedn = self.Zegar.unit()
                            czekac = czekac * jedn // 60 + 1
                            self.Rozklad.Opoznienie(i, PRZYJAZD, czekac)
                        else:
                            continue
                    else:
                        powrot = False
                        lok = self.TworzPociag(i, n)
                        poz = self.NrPunktu(self.Rozklad.Wjazd(i, PRZYJAZD))
                        if lok < 0:
                            poz = -lok
                            lok = 0
                            powrot = True
                        r = self.Rozklad.get_numer_w_rozkladzie(i, PRZYJAZD)
                        jedn = self.Zegar.unit()
                        self.stan_postojowych[poz][lok].Czas(self.pkt_postojowe[poz][1] * 60 // jedn)
                        if not self.stan_postojowych[poz][lok].Czas():
                            self.stan_postojowych[poz][lok].Czas(1)
                        if not powrot:
                            self.Rozklad.GodzinaRzeczywista(r, NIEOKRESLONA, PRZYJAZD, self.Rozklad.dodaj_czas(self.Zegar.get_time_int(), self.Wyprzedz(n)))
        return -1

    def TworzPociag(self, i: int, n: int) -> int:
        # returns slot index of locomotive or -siding_index if locomotive return
        wartosc = 0
        poz = self.NrPunktu(self.Rozklad.Wjazd(i, PRZYJAZD))
        # Safety guard: if point is not found, skip
        if poz < 0 or poz >= self.ilosc_postojowych:
            return 0
        if n < 0 or n >= self.ilosc_postojowych:
            return 0
        if self.pkt_postojowe[n][0] == WJAZD_WYJAZD:
            poz = n
            
        nr2 = -1
        if self.pkt_postojowe[poz][5] % 2:
            # left wjazd
            r = self.Rozklad.get_numer_w_rozkladzie(i, PRZYJAZD)
            if self.pkt_postojowe[n][0] == WJAZD_WYJAZD and self.mijanka[n][1] != -1:
                r = i
            awaria = False
            kopiuj = True
            if self.Rozklad.Opoznienie(r, NIEOKRESLONA) >= 120:
                awaria = True
                
            p = DLUGOSC_POSTOJOWYCH - 1
            while p >= 0:
                self.Rozklad.Stan(r, NIEOKRESLONA, WJEZDZA)
                if self.Rozklad.TypPociagu(r, NIEOKRESLONA) == POWROT_LOKA:
                    self.stan_postojowych[poz][0].Tworz(-1, self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD), self.Rozklad.get_numer_typu(self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD)), self.Rozklad.Szopa(r, NIEOKRESLONA, PRZYJAZD), not awaria, False, RUSZA)
                    nr2 = self.Rozklad.Wjazd(r, NIEOKRESLONA)
                    wartosc = -self.NrPunktu(self.Rozklad.Wjazd(r, NIEOKRESLONA))
                    self.Rozklad.PowrotLoka(r, NIEOKRESLONA)
                    kopiuj = False
                    break
                elif self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD) < 0 or self.Rozklad.get_numer_typu(self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD)) > 2 or self.Rozklad.get_numer_typu(self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD)) == 0:
                    # consist with loc
                    if p == DLUGOSC_POSTOJOWYCH - 1:
                        if self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD) < 0:
                            # double traction
                            t = -self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD)
                            s = -self.Rozklad.Szopa(r, NIEOKRESLONA, PRZYJAZD)
                            self.stan_postojowych[poz][p].Tworz(r, t // 1000, self.Rozklad.get_numer_typu(t // 1000), s // 1000, not awaria, False, RUSZA)
                            p -= 1
                            t = t - (t // 1000) * 1000
                            s = s - (s // 1000) * 1000
                            self.stan_postojowych[poz][p].Tworz(r, t, self.Rozklad.get_numer_typu(t), s, not awaria, False)
                            p -= 1
                        else:
                            self.stan_postojowych[poz][p].Tworz(r, self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD), self.Rozklad.get_numer_typu(self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD)), self.Rozklad.Szopa(r, NIEOKRESLONA, PRZYJAZD), not awaria, False, RUSZA)
                            p -= 1
                    else:
                        # wagons
                        typ_wagonu = self.Rozklad.RodzajWagonu(r, NIEOKRESLONA)
                        if self.Rozklad.czy_rozlaczenie(r, NIEOKRESLONA):
                            self.stan_postojowych[poz][p].Tworz(r, typ_wagonu, 0, 0, True)
                            r = self.Rozklad.czy_rozlaczenie(r, NIEOKRESLONA) // 10
                            p -= 1
                            temp = self.Rozklad.czy_rozlaczenie(r, NIEOKRESLONA)
                            if (temp - (temp // 10) * 10) == 1:
                                break
                        else:
                            self.stan_postojowych[poz][p].Tworz(r, typ_wagonu, 0, 0)
                            p -= 1
                            break
                else:
                    # consist not decoupleable
                    if self.Rozklad.czy_rozlaczenie(r, NIEOKRESLONA):
                        if p == DLUGOSC_POSTOJOWYCH - 1:
                            self.stan_postojowych[poz][p].Tworz(r, self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD), self.Rozklad.get_numer_typu(self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD)), self.Rozklad.Szopa(r, NIEOKRESLONA, PRZYJAZD), not awaria, False, RUSZA)
                        else:
                            self.stan_postojowych[poz][p].Tworz(r, self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD), self.Rozklad.get_numer_typu(self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD)), self.Rozklad.Szopa(r, NIEOKRESLONA, PRZYJAZD), not awaria, False)
                        r = self.Rozklad.czy_rozlaczenie(r, NIEOKRESLONA) // 10
                        p -= 1
                        temp = self.Rozklad.czy_rozlaczenie(r, NIEOKRESLONA)
                        if (temp - (temp // 10) * 10) == 1:
                            break
                    else:
                        if p == DLUGOSC_POSTOJOWYCH - 1:
                            self.stan_postojowych[poz][p].Tworz(r, self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD), self.Rozklad.get_numer_typu(self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD)), self.Rozklad.Szopa(r, NIEOKRESLONA, PRZYJAZD), not awaria, False, RUSZA)
                        else:
                            self.stan_postojowych[poz][p].Tworz(r, self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD), self.Rozklad.get_numer_typu(self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD)), self.Rozklad.Szopa(r, NIEOKRESLONA, PRZYJAZD), not awaria, False)
                        p -= 1
                        break
                awaria = False
            self.Rozklad.kasowanie_przejscia(r)
            if kopiuj:
                p += 1
                k = 0
                while k < DLUGOSC_POSTOJOWYCH and p < DLUGOSC_POSTOJOWYCH:
                    self.stan_postojowych[poz][k].Kopiuj(self.stan_postojowych[poz][p])
                    self.stan_postojowych[poz][k].Polaczenie(True)
                    k += 1
                    p += 1
                self.stan_postojowych[poz][k - 1].Polaczenie(False)
                wartosc = k - 1
        else:
            # right wjazd
            r = self.Rozklad.get_numer_w_rozkladzie(i, PRZYJAZD)
            if self.pkt_postojowe[n][0] == WJAZD_WYJAZD and self.mijanka[n][1] != -1:
                r = i
            awaria = False
            if self.Rozklad.Opoznienie(r, NIEOKRESLONA) >= 120:
                awaria = True
                
            p = 0
            while p < DLUGOSC_POSTOJOWYCH:
                self.Rozklad.Stan(r, NIEOKRESLONA, WJEZDZA)
                if self.Rozklad.TypPociagu(r, NIEOKRESLONA) == POWROT_LOKA:
                    self.stan_postojowych[poz][0].Tworz(-1, self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD), self.Rozklad.get_numer_typu(self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD)), self.Rozklad.Szopa(r, NIEOKRESLONA, PRZYJAZD), not awaria, False, RUSZA)
                    nr2 = self.Rozklad.Wjazd(r, NIEOKRESLONA)
                    wartosc = -self.NrPunktu(self.Rozklad.Wjazd(r, NIEOKRESLONA))
                    self.Rozklad.PowrotLoka(r, NIEOKRESLONA)
                    break
                elif self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD) < 0 or self.Rozklad.get_numer_typu(self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD)) > 2 or self.Rozklad.get_numer_typu(self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD)) == 0:
                    if p == 0:
                        if self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD) < 0:
                            t = -self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD)
                            s = -self.Rozklad.Szopa(r, NIEOKRESLONA, PRZYJAZD)
                            self.stan_postojowych[poz][p].Tworz(r, t // 1000, self.Rozklad.get_numer_typu(t // 1000), s // 1000, not awaria, True, RUSZA)
                            p += 1
                            t = t - (t // 1000) * 1000
                            s = s - (s // 1000) * 1000
                            self.stan_postojowych[poz][p].Tworz(r, t, self.Rozklad.get_numer_typu(t), s, not awaria, True)
                            p += 1
                        else:
                            self.stan_postojowych[poz][p].Tworz(r, self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD), self.Rozklad.get_numer_typu(self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD)), self.Rozklad.Szopa(r, NIEOKRESLONA, PRZYJAZD), not awaria, True, RUSZA)
                            p += 1
                    else:
                        typ_wagonu = self.Rozklad.RodzajWagonu(r, NIEOKRESLONA)
                        if self.Rozklad.czy_rozlaczenie(r, NIEOKRESLONA):
                            self.stan_postojowych[poz][p].Tworz(r, typ_wagonu, 0, 0, True, True)
                            r = self.Rozklad.czy_rozlaczenie(r, NIEOKRESLONA) // 10
                            p += 1
                            temp = self.Rozklad.czy_rozlaczenie(r, NIEOKRESLONA)
                            if (temp - (temp // 10) * 10) == 1:
                                break
                        else:
                            self.stan_postojowych[poz][p].Tworz(r, typ_wagonu, 0, 0)
                            p += 1
                            break
                else:
                    if self.Rozklad.czy_rozlaczenie(r, NIEOKRESLONA):
                        if p == 0:
                            self.stan_postojowych[poz][p].Tworz(r, self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD), self.Rozklad.get_numer_typu(self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD)), self.Rozklad.Szopa(r, NIEOKRESLONA, PRZYJAZD), not awaria, True, RUSZA)
                        else:
                            self.stan_postojowych[poz][p].Tworz(r, self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD), self.Rozklad.get_numer_typu(self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD)), self.Rozklad.Szopa(r, NIEOKRESLONA, PRZYJAZD), not awaria, True)
                        r = self.Rozklad.czy_rozlaczenie(r, NIEOKRESLONA) // 10
                        p += 1
                        temp = self.Rozklad.czy_rozlaczenie(r, NIEOKRESLONA)
                        if (temp - (temp // 10) * 10) == 1:
                            break
                    else:
                        if p == 0:
                            self.stan_postojowych[poz][p].Tworz(r, self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD), self.Rozklad.get_numer_typu(self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD)), self.Rozklad.Szopa(r, NIEOKRESLONA, PRZYJAZD), not awaria, False, RUSZA)
                        else:
                            self.stan_postojowych[poz][p].Tworz(r, self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD), self.Rozklad.get_numer_typu(self.Rozklad.Lokomotywa(r, NIEOKRESLONA, PRZYJAZD)), self.Rozklad.Szopa(r, NIEOKRESLONA, PRZYJAZD), not awaria, False)
                        p += 1
                        break
                awaria = False
            p -= 1
            self.stan_postojowych[poz][p].Polaczenie(False)
            if wartosc > 0:
                # resets returning locomotive value
                wartosc = 0
            self.Rozklad.kasowanie_przejscia(r)
            
        nr = 0
        if nr2 > -1:
            nr = nr2
        else:
            if self.pkt_postojowe[n][0] == WJAZD_WYJAZD:
                nr = self.pkt_postojowe[n][2]
            else:
                nr = self.Rozklad.Wjazd(i, PRZYJAZD)
        if 0 <= nr // 100 < self.wysokosc and 0 <= nr % 100 < self.szerokosc:
            self.stan[nr // 100][nr % 100] = POLE_ZAREZERWOWANE
        return wartosc

    def WczytajStan(self, filepath: str) -> int:
        if not os.path.exists(filepath):
            return 1
            
        try:
            with open(filepath, "r", encoding="windows-1250") as f:
                line = f.readline().strip()
                wersja = int(line.split()[0]) # read version
                
                # Layout file path (may contain spaces!)
                stc_name = f.readline().strip()
                self.nazwa_pliku_stacji = stc_name
                
                # Check station folder and file path
                dir_path = os.path.dirname(filepath)
                stc_path = os.path.join(dir_path, stc_name)
                
                # Load layout
                blad = self.Wczytaj(stc_path)
                if blad == 1: return 3
                elif blad == 2: return 5
                elif blad == 3: return 6
                elif blad == 4: return 7
                
                # Game time setup
                hour, minute, second, unit = map(int, f.readline().strip().split())
                self.Zegar.set_time(hour, minute, second)
                self.Zegar.unit(unit)
                
                # Przejscia mapping switch
                self.przejscia = int(f.readline().strip().split()[0]) == 1
                
                # Timetable filepath (may contain spaces!)
                roz_name = f.readline().strip()
                roz_path = os.path.join(dir_path, roz_name)
                
                # Load base timetable then restore runtime state if saved (wersja >= 4)
                if os.path.exists(roz_path):
                    self.Rozklad.wczytaj(roz_path)
                    self.nazwy_rysunkow = self.Rozklad.nazwy_rysunkow
                
                # Grid states (clear any leftover WYBOR_TRASY selections)
                for i in range(self.wysokosc):
                    line = f.readline().strip()
                    row_vals = list(map(int, line.split()))
                    for j in range(self.szerokosc):
                        v = row_vals[j]
                        if v in (WYBOR_TRASY, WYBOR_TRASY_POCIAG):
                            v = POLE_WOLNE
                        self.stan[i][j] = v
                        
                # Siding tracks capacities
                for i in range(self.ilosc_postojowych):
                    line = f.readline().strip()
                    row_vals = list(map(int, line.split()))
                    for j in range(ROZMIAR_MIJANKI + 1):
                        self.mijanka[i][j] = row_vals[j]
                        
                # LocomotiveShed state
                self.Lokomotywownia.load_state_file(f)
                for i in range(self.ilosc_postojowych):
                    if self.pkt_postojowe[i][0] == LOKOWNIA:
                        self.Lokomotywownia.set_baza(self.stan_postojowych[i][0])
                        break
                
                # Trains and consist objects details
                for i in range(self.ilosc_postojowych + self.dlugosc_bocznic):
                    for j in range(DLUGOSC_POSTOJOWYCH):
                        line = f.readline().strip()
                        if not line:
                            continue
                        item = list(map(int, line.split()))
                        obj = self.stan_postojowych[i][j]
                        obj.set_typ(item[0])
                        obj.set_rozklad(item[1])
                        obj.set_rodzaj(item[2])
                        obj.set_numer(item[3])
                        obj.set_sprawnosc(item[4] == 1)
                        obj.set_polaczenie(item[5] == 1)
                        obj.set_ruch(item[6])
                        obj.set_czas(item[7])
                        obj.set_bocznica(item[8])
                        
                        # trasa path elements
                        if item[9] > 0:
                            path = []
                            for idx in range(10, 10 + item[9]):
                                path.append(item[idx])
                            obj.set_trasa(path)
                        else:
                            obj.set_trasa(None)

                # Restore runtime timetable state (wersja >= 4)
                if wersja >= 4:
                    self.Rozklad.load_state_file(f)
                    przej_line = f.readline().strip()
                    if przej_line:
                        p_count = int(przej_line)
                        for pi in range(p_count):
                            pl = f.readline().strip()
                            if pl and pi < len(self.Rozklad.przejscia):
                                self.Rozklad.przejscia[pi] = list(map(int, pl.split()))
                            
                return 0
        except Exception as e:
            print(f"Error loading state from {filepath}: {e}")
            return 1

    def ZapiszStan(self, filepath: str) -> int:
        try:
            with open(filepath, "w", encoding="windows-1250") as f:
                # 1. Version header (4 = includes full runtime Rozklad + przejscia state)
                f.write("4\n")
                # 2. Layout filename
                f.write(f"{os.path.basename(self.nazwa_pliku_stacji)}\n")
                # 3. Game time
                f.write(f"{self.Zegar.hour} {self.Zegar.minute} {self.Zegar.second} {self.Zegar.unit()}\n")
                # 4. Przejscia mapping
                f.write(f"{1 if self.przejscia else 0}\n")
                # 5. Timetable filename
                roz_name = os.path.basename(getattr(self, "_current_roz_filepath", "") or self.Rozklad.nazwa_stacji_pliku)
                f.write(f"{roz_name}\n")
                
                # 6. Grid states
                for i in range(self.wysokosc):
                    f.write(" ".join(map(str, self.stan[i])) + "\n")
                    
                # 7. Siding block states
                for i in range(self.ilosc_postojowych):
                    f.write(" ".join(map(str, self.mijanka[i])) + "\n")
                    
            # 8. Append locomotive shed data
            self.Lokomotywownia.save_state(filepath)
            
            # 9. Consists object details
            with open(filepath, "a", encoding="windows-1250") as f:
                for i in range(self.ilosc_postojowych + self.dlugosc_bocznic):
                    for j in range(DLUGOSC_POSTOJOWYCH):
                        obj = self.stan_postojowych[i][j]
                        path = obj.Trasa()
                        path_len = len(path) if path else 0
                        f.write(f"{obj.Typ()} {obj.Rozklad()} {obj.Rodzaj()} {obj.Numer()} {1 if obj.Sprawnosc() else 0} {1 if obj.Polaczenie() else 0} {obj.Ruch()} {obj.Czas()} {obj.Bocznica()} {path_len}")
                        if path_len > 0:
                            f.write(" " + " ".join(map(str, path)))
                        f.write("\n")

            # 10. Append full runtime timetable state + przejscia overrides
            self.Rozklad.save_state(filepath)
            with open(filepath, "a", encoding="windows-1250") as f:
                f.write(f"{len(self.Rozklad.przejscia)}\n")
                for row in self.Rozklad.przejscia:
                    f.write(" ".join(map(str, row)) + "\n")
                        
            return 0
        except Exception as e:
            print(f"Error saving state to {filepath}: {e}")
            return 1

    def WjazdWyjazd(self, w: int = 0) -> int:
        """Matches C++ tStacja::WjazdWyjazd(int w):
        w == 0 -> total count of WJAZD/WYJAZD/WJAZD_WYJAZD points.
        w > 0  -> packed int for w-th entry/exit (1-indexed)."""
        count = 0
        for i in range(self.ilosc_postojowych):
            pkt = self.pkt_postojowe[i]
            if pkt[0] in (WJAZD, WYJAZD, WJAZD_WYJAZD):
                count += 1
                if w > 0 and count == w:
                    return pkt[0] + (pkt[5] // 10) * 10 + pkt[3] * 100 + pkt[1] * 1000
        return count if w == 0 else 0

    def Wspolrzedna(self, z: int, _do: int) -> int:
        for i in range(self.ilosc_postojowych):
            for j in range(2, DLUGOSC_PUNKTU):
                if self.pkt_postojowe[i][j] == _do:
                    z_offset = z % 100
                    do_offset = _do % 100
                    p = self.pkt_postojowe[i][2] if z_offset < do_offset else self.pkt_postojowe[i][4]
                    return p % 100
        return 0

    def WspWjazd(self, numer: int) -> int:
        for i in range(self.ilosc_postojowych):
            if self.pkt_postojowe[i][0] in (WJAZD_WYJAZD, WJAZD) and self.pkt_postojowe[i][5] // 10 == numer:
                return self.pkt_postojowe[i][2]
        return -1

    def WspWjazdu(self, numer: int) -> int:
        for i in range(self.ilosc_postojowych):
            if self.pkt_postojowe[i][0] == WJAZD_WYJAZD and self.pkt_postojowe[i][5] // 10 == numer:
                return self.pkt_postojowe[i][2]
        return -1

    def Wyprzedz(self, pozycja: int, mijanka: bool = False) -> int:
        if mijanka:
            return self.pkt_postojowe[pozycja][3] + self.pkt_postojowe[pozycja][1] // 100
        elif self.pkt_postojowe[pozycja][0] == WJAZD:
            return self.pkt_postojowe[pozycja][3] + self.pkt_postojowe[pozycja][1]
        elif self.pkt_postojowe[pozycja][0] == WJAZD_WYJAZD:
            return self.pkt_postojowe[pozycja][3] + self.pkt_postojowe[pozycja][1] % 100
        else:
            return 0

    def WszystkieTrasy(self, poczatek: int, koniec: int, elek: int) -> int:
        jest = 0
        byla_zla = 0
        
        for i in range(self.ilosc_tras):
            moze_byc = False
            if elek == TrainObject.ELEKTRYCZNA:
                if ((self.trasa[i][3] == poczatek and self.trasa[i][2] == koniec and self.trasa[i][1] == TrainObject.ELEKTRYCZNA) or
                    (self.trasa[i][2] == poczatek and self.trasa[i][3] == koniec and self.trasa[i][0] == 1 and self.trasa[i][1] == TrainObject.ELEKTRYCZNA)):
                    moze_byc = True
            else:
                if ((self.trasa[i][3] == poczatek and self.trasa[i][2] == koniec) or
                    (self.trasa[i][2] == poczatek and self.trasa[i][3] == koniec and self.trasa[i][0] == 1)):
                    moze_byc = True
                    
            if moze_byc:
                dobra = True
                for j in range(2, MAX_DLUGOSC_TRASY):
                    coord = self.trasa[i][j]
                    if coord == 0:
                        break
                    col = coord % 100
                    row = coord // 100
                    if 0 <= row < self.wysokosc and 0 <= col < self.szerokosc:
                        if self.stan[row][col] == POLE_ZAREZERWOWANE:
                            byla_zla = 1
                            dobra = False
                            break
                        if self.stan[row][col] == POLE_ZAJETE and coord != koniec and coord != poczatek:
                            byla_zla = 1
                            dobra = False
                            break
                            
                if dobra:
                    jest += 1
                    for j in range(2, MAX_DLUGOSC_TRASY):
                        coord = self.trasa[i][j]
                        if coord == 0:
                            break
                        col = coord % 100
                        row = coord // 100
                        if 0 <= row < self.wysokosc and 0 <= col < self.szerokosc:
                            if self.stan[row][col] != POLE_ZAJETE:
                                self.stan[row][col] = WYBOR_TRASY
                            elif self.stan[row][col] == POLE_ZAJETE and coord == koniec:
                                self.stan[row][col] = WYBOR_TRASY
                                
        if jest == 0:
            if byla_zla == 1:
                return TRASY_ZAJETE
            else:
                return BRAK_TRASY
                
        col = poczatek % 100
        row = poczatek // 100
        if 0 <= row < self.wysokosc and 0 <= col < self.szerokosc:
            self.stan[row][col] = WYBOR_TRASY_POCIAG
            
        return OK

    def Zaznacz(self, *args) -> int:
        if len(args) == 0:
            return self.Anuluj()
        elif len(args) == 2:
            p1, p2 = args
            if isinstance(p1, TrainObject):
                return self.Zaznacz_wsk(p1, p2, 1)
            else:
                return self.Zaznacz_pts(p1, p2, 1)
        elif len(args) == 3:
            p1, p2, elek = args
            if isinstance(p1, TrainObject):
                return self.Zaznacz_wsk(p1, p2, elek)
            else:
                return self.Zaznacz_pts(p1, p2, elek)
        elif len(args) == 1:
            p1 = args[0]
            if p1 == -1:
                return self.Anuluj()
            elif p1 == DAJ_POCZATEK:
                return self._poczatek
            elif p1 == DAJ_KONIEC:
                return self._koniec
        return BLAD

    def Zaznacz_pts(self, p1: int, p2: int, elek: int) -> int:
        if p1 == -1 and p2 == -1:
            return self.Anuluj()
        elif p1 > -1 and p2 > -1:
            self._poczatek = p1
            self._koniec = p2
            return self.WszystkieTrasy(p1, p2, elek)
        elif p1 == DAJ_POCZATEK:
            return self._poczatek
        elif p1 == DAJ_KONIEC:
            return self._koniec
        return BLAD

    def Zaznacz_wsk(self, wsk: TrainObject, pkt: int, elek: int) -> int:
        col = pkt % 100
        row = pkt // 100
        if 0 <= row < self.wysokosc and 0 <= col < self.szerokosc:
            if self.stan[row][col] != WYBOR_TRASY:
                return BRAK_TRASY
        else:
            return BRAK_TRASY
            
        poczatek = self._poczatek
        koniec = self._koniec
        
        jest = 0
        gdzie = -1
        
        for i in range(self.ilosc_tras):
            moze_byc = False
            if elek == TrainObject.ELEKTRYCZNA:
                if ((self.trasa[i][3] == poczatek and self.trasa[i][2] == koniec and self.trasa[i][1] == TrainObject.ELEKTRYCZNA) or
                    (self.trasa[i][2] == poczatek and self.trasa[i][3] == koniec and self.trasa[i][0] == 1 and self.trasa[i][1] == TrainObject.ELEKTRYCZNA)):
                    moze_byc = True
            else:
                if ((self.trasa[i][3] == poczatek and self.trasa[i][2] == koniec) or
                    (self.trasa[i][2] == poczatek and self.trasa[i][3] == koniec and self.trasa[i][0] == 1)):
                    moze_byc = True
                    
            if moze_byc:
                pkt_nalezy = False
                cala_wybor = True
                
                for j in range(2, MAX_DLUGOSC_TRASY):
                    val = self.trasa[i][j]
                    if val == 0:
                        if pkt_nalezy and cala_wybor:
                            gdzie = i
                        break
                        
                    if val == pkt:
                        pkt_nalezy = True
                        
                    t_col = val % 100
                    t_row = val // 100
                    if 0 <= t_row < self.wysokosc and 0 <= t_col < self.szerokosc:
                        if self.stan[t_row][t_col] != WYBOR_TRASY and val != poczatek and val != koniec:
                            cala_wybor = False
                            
                if pkt_nalezy and cala_wybor:
                    jest += 1
                    
        if jest == 0:
            return BRAK_TRASY
        elif jest == 1:
            tablica = [0] * MAX_DLUGOSC_TRASY
            end_idx = 0
            for j in range(2, MAX_DLUGOSC_TRASY):
                if self.trasa[gdzie][j] == 0:
                    end_idx = j
                    break
                    
            if self.trasa[gdzie][3] == poczatek and self.trasa[gdzie][2] == koniec:
                idx_curr = end_idx - 1
                k = 0
                while idx_curr > 2:
                    tablica[k] = self.trasa[gdzie][idx_curr]
                    idx_curr -= 1
                    k += 1
            else:
                k = 0
                for idx_curr in range(3, end_idx):
                    tablica[k] = self.trasa[gdzie][idx_curr]
                    k += 1
                    
            python_path = [val for val in tablica if val != 0]
            wsk.Trasa(python_path)
            wsk.Ruch(RUSZA)
            
            for j in range(2, MAX_DLUGOSC_TRASY):
                val = self.trasa[gdzie][j]
                if val == 0:
                    break
                t_col = val % 100
                t_row = val // 100
                if 0 <= t_row < self.wysokosc and 0 <= t_col < self.szerokosc:
                    if self.stan[t_row][t_col] == WYBOR_TRASY_POCIAG:
                        self.stan[t_row][t_col] = POLE_ZAJETE
                    if self.stan[t_row][t_col] != POLE_ZAJETE:
                        self.stan[t_row][t_col] = POLE_ZAREZERWOWANE
                        
            self.Anuluj()
            return OK
        else:
            return BRAK_JEDNOZNACZNOSCI

    def Zaznaczanie(self, poczatek: int, koniec: int, p_k: int = -1) -> Optional[str]:
        komunikat = None
        p_y = poczatek % 100
        k_y = koniec % 100
        poz_p = self.NrPunktu(poczatek)
        poz_k = self.NrPunktu(koniec)
        
        if poczatek == koniec:
            return "Wskazano dwa razy ten sam punkt"
            
        if p_k != -1:
            if k_y < p_y:
                self.stan_postojowych[poz_k][0].Bocznica(p_k)
            else:
                self.stan_postojowych[poz_k][0].Bocznica(-p_k)
            if not self.Miejsce(p_k, poz_p, p_y, k_y):
                return "Brak wolnego miejsca w punkcie docelowym"
        else:
            if not self.Miejsce(poz_k, poz_p, p_y, k_y):
                return "Brak wolnego miejsca w punkcie docelowym"
                
        if self.CzyJedzie(poz_p, poczatek):
            return "Ten pociąg jeszcze jedzie"
            
        if self.pkt_postojowe[poz_k][0] == LOKOWNIA:
            if not self.CzyLokomotywa(poz_p, p_y, k_y, poczatek):
                return "Tylko pojedyńcza lokomotywa może pojechać do lokomotywowni"
                
        if self.pkt_postojowe[poz_k][0] == PKT_DLA_LOKOMOTYW:
            if not self.CzyLokomotywa(poz_p, p_y, k_y, poczatek):
                return "Tylko pojedyńcza lokomotywa może wjechać na ten punkt"
                
        if self.pkt_postojowe[poz_k][0] in (WYJAZD, WJAZD_WYJAZD):
            przod_val = self.CzyPrzod(poz_p, poczatek)
            if przod_val == 1:
                return "Brak lokomotywy na początku składu"
            elif przod_val == 2:
                return "Sama lokomotywa nie może opuścić stacji"
            elif przod_val == 3:
                return "Jednostka musi się znajdować na początku składu"
            elif przod_val == 4:
                return "Lokomotywa musi się znajdować na początku składu"
            elif przod_val == 5:
                return "Nieprawidłowa kolejność wagonów w składzie"
            elif przod_val == 6:
                return "Nieprawidłowe zestawienie składu"
            elif przod_val == 7:
                return "Za dużo lokomotyw podłaczono do składu"
            elif przod_val == 8:
                return "Za mało lokomotyw podłaczono do składu"
            elif przod_val == 9:
                return "Lokomotywa pochodzi z niewłaściwej lokomotywowni"
            elif przod_val == 10:
                return "Lokomotywa pochodzi z właściwej lokomotywowni, ale ma niewłaściwy typ"
                
            if not self.CzyDobryPunkt(poz_p, poczatek, koniec):
                return "Zły punkt wyjazdowy dla tego pociągu"
                
            if not self.CzyPunktualnie(poz_p, poczatek):
                return "Za wcześnie na zaznaczenie wyjazdu"
                
            if self.CzyPostuj(poz_p):
                return "Pociag musi sie zatrzymac przy peronie"
                
        if self.pkt_postojowe[poz_p][0] in (PERON, PERON_TOWAROWY):
            if self.pkt_postojowe[poz_p][2] == poczatek:
                if not self.stan_postojowych[poz_p][0].Sprawnosc() and self.stan_postojowych[poz_p][0].Polaczenie():
                    return "Uszkodzona lokomotywa nie może ciągnąć składu."
                if not self.stan_postojowych[poz_p][0].Sprawnosc() and self.stan_postojowych[poz_p][0].Typ() < 3:
                    return "Uszkodzona jednostka nie może się samodzielnie poruszać."
            else:
                i = 0
                while i < DLUGOSC_POSTOJOWYCH and self.stan_postojowych[poz_p][i].Rodzaj() != PUSTY:
                    i += 1
                i -= 1
                if i > 0:
                    if not self.stan_postojowych[poz_p][i].Sprawnosc() and self.stan_postojowych[poz_p][i - 1].Polaczenie():
                        return "Uszkodzona lokomotywa nie może ciągnąć składu."
                if not self.stan_postojowych[poz_p][i].Sprawnosc() and self.stan_postojowych[poz_p][i].Typ() < 3:
                    return "Uszkodzona jednostka nie może się samodzielnie poruszać."
                    
            if not self.CzyMoznaZjechac(poz_p, poczatek):
                return "Ten pociąg musi postać 5 min. przy peronie."
                
        if self.CzyManewry(poz_p, p_y, k_y):
            return "Trwa łączenie/rozłączanie"
            
        if self.pkt_postojowe[poz_p][0] in (WJAZD, WJAZD_WYJAZD):
            if self.pkt_postojowe[poz_k][0] == PERON_TOWAROWY and not self.CzyTowarowy(poz_p):
                return "Pociąg pasażerski nie może wjechać na tory towarowe"
                
        return None

    def CzyGraTestowa(self) -> bool:
        return self.Rozklad.czy_gra_testowa()

    def GraTestowa(self, test: bool) -> None:
        self.Rozklad.GraTestowa(test)
        
    def Przejscia(self, p: int = -1) -> bool:
        if p != -1:
            self.przejscia = bool(p)
        return self.przejscia
