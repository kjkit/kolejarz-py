from typing import List, Optional
from core.train_object import TrainObject

# Constants for slot/locomotive states
ZEPSUTA = 1
NAPRAWIANA = 2
SPRAWNA = 3
GOTOWA = 4
ZAMOWIONA = 5

# Constants for slot occupancy status
WOLNE = 6
ZAJETE = 7

# Return codes
OK = 0
BRAK_MIEJSCA = 9
BRAK = 10
CHWILOWY_BRAK = 11

# Parameters
POJEMNOSC = 14
CZAS_NAPRAWY = 15
CZAS_ZAMAWIANIA = 16
NAPRAWIANYCH_JEDNOCZESNIE = 17

class ShedSlot:
    def __init__(self):
        self.obiekt = TrainObject()
        self.stan = SPRAWNA
        self.czas = 0
        self.status = WOLNE

class ReportField:
    def __init__(self, obiekt: TrainObject, stan: int, czas: int):
        self.obiekt = obiekt
        self.stan = stan
        self.czas = czas

class ShedReport:
    def __init__(self):
        self.zepsutych = 0
        self.naprawianych = 0
        self.sprawnych = 0
        self.gotowych = 0
        self.zamowionych = 0
        self.dl = 0
        self.pola: List[ReportField] = []

class LocomotiveShed:
    def __init__(self):
        self.max_pojemnosc = 0
        self.obecna_ilosc = 0
        self.max_naprawianych_jednoczesnie = 0
        self.czas_zamawiania = 0
        self.czas_naprawy = 0
        self.mozna_wystawic = False
        self.baza: Optional[TrainObject] = None  # Destination target for released locomotive
        self.stan: List[ShedSlot] = []

    def set_baza(self, wsk: TrainObject) -> None:
        self.baza = wsk

    def set_mozna_wystawic(self, a: bool) -> None:
        self.mozna_wystawic = a

    def get_mozna_wystawic(self) -> bool:
        return self.mozna_wystawic

    def czy_jest_miejsce(self) -> bool:
        return self.obecna_ilosc < self.max_pojemnosc

    def przyjmij(self, co: TrainObject) -> int:
        if self.obecna_ilosc < self.max_pojemnosc:
            # Find first free slot
            slot = None
            for s in self.stan:
                if s.status == WOLNE:
                    slot = s
                    break
            
            if slot is None:
                return BRAK_MIEJSCA

            slot.obiekt.copy_from(co)
            slot.status = ZAJETE
            if slot.obiekt.get_sprawnosc():
                slot.stan = SPRAWNA
                slot.czas = 0
            else:
                slot.stan = ZEPSUTA
                slot.czas = self.czas_naprawy
                slot.obiekt.set_sprawnosc(False)
            
            self.obecna_ilosc += 1
            self.sortuj()
            return OK

        return BRAK_MIEJSCA

    def sortuj(self) -> None:
        """Sorts slots by locomotive type (rodzaj) and number (numer), keeping free slots at the end."""
        occupied = [s for s in self.stan if s.status == ZAJETE]
        free = [s for s in self.stan if s.status == WOLNE]

        # Sort occupied by rodzaj * 1000 + numer
        occupied.sort(key=lambda s: s.obiekt.get_rodzaj() * 1000 + s.obiekt.get_numer())

        self.stan = occupied + free

    def zamow(self, typ: int, numer: int = -1) -> int:
        byla = False
        
        for slot in self.stan:
            if slot.status == ZAJETE and slot.obiekt.get_rodzaj() == typ:
                if numer == -1 or slot.obiekt.get_numer() == numer:
                    byla = True
                    if slot.stan == SPRAWNA:
                        slot.stan = ZAMOWIONA
                        slot.czas = self.czas_zamawiania
                        return OK

        if byla:
            return CHWILOWY_BRAK
        return BRAK

    def parametry(self, parametr: int, wartosc: int = -1) -> int:
        # Support fallback 0-3 index mappings in case they are used in UI or old code
        if parametr == 0:
            parametr = POJEMNOSC
        elif parametr == 1:
            parametr = NAPRAWIANYCH_JEDNOCZESNIE
        elif parametr == 2:
            parametr = CZAS_ZAMAWIANIA
        elif parametr == 3:
            parametr = CZAS_NAPRAWY

        if wartosc == -1:  # Read
            if parametr == POJEMNOSC:
                return self.max_pojemnosc
            elif parametr == CZAS_NAPRAWY:
                return self.czas_naprawy
            elif parametr == CZAS_ZAMAWIANIA:
                return self.czas_zamawiania
            elif parametr == NAPRAWIANYCH_JEDNOCZESNIE:
                return self.max_naprawianych_jednoczesnie
            return -1
        else:  # Set
            if parametr == POJEMNOSC:
                self.max_pojemnosc = wartosc
                self.obecna_ilosc = 0
                self.stan = [ShedSlot() for _ in range(wartosc)]
                return OK
            elif parametr == CZAS_NAPRAWY:
                self.czas_naprawy = wartosc
                return OK
            elif parametr == CZAS_ZAMAWIANIA:
                self.czas_zamawiania = wartosc
                return OK
            elif parametr == NAPRAWIANYCH_JEDNOCZESNIE:
                self.max_naprawianych_jednoczesnie = wartosc
                return OK
            return -1

    def reset(self) -> None:
        self.max_pojemnosc = 0
        self.obecna_ilosc = 0
        self.max_naprawianych_jednoczesnie = 0
        self.czas_zamawiania = 0
        self.czas_naprawy = 0
        self.mozna_wystawic = False
        self.stan = []

    def aktualizuj(self) -> None:
        ile_naprawianych = 0
        byla_gotowa = False
        zepsuta = False

        # 1. Update active tasks
        for slot in self.stan:
            if slot.status == ZAJETE:
                if slot.stan == ZEPSUTA:
                    zepsuta = True
                elif slot.stan == NAPRAWIANA:
                    ile_naprawianych += 1
                    slot.czas -= 1
                    if slot.czas == 0:
                        slot.obiekt.set_sprawnosc(True)
                        slot.stan = SPRAWNA
                elif slot.stan == ZAMOWIONA:
                    slot.czas -= 1
                    if slot.czas == 0:
                        slot.stan = GOTOWA
                elif slot.stan == GOTOWA:
                    if self.mozna_wystawic and self.baza is not None:
                        byla_gotowa = True
                        self.mozna_wystawic = False
                        slot.status = WOLNE
                        self.obecna_ilosc -= 1
                        
                        # Copy the object to the exit track target
                        self.baza.copy_from(slot.obiekt)

        # 2. Trigger new repairs
        if zepsuta:
            for slot in self.stan:
                if slot.status == ZAJETE and slot.stan == ZEPSUTA:
                    if ile_naprawianych < self.max_naprawianych_jednoczesnie:
                        slot.stan = NAPRAWIANA
                        ile_naprawianych += 1
                    else:
                        break

        # 3. Re-sort if any locomotive was released
        if byla_gotowa:
            self.sortuj()

    def daj_raport(self) -> ShedReport:
        raport = ShedReport()
        
        for slot in self.stan:
            if slot.status == ZAJETE:
                if slot.stan == ZEPSUTA:
                    raport.zepsutych += 1
                elif slot.stan == NAPRAWIANA:
                    raport.zepsutych += 1
                    raport.naprawianych += 1
                elif slot.stan == ZAMOWIONA:
                    raport.zamowionych += 1
                elif slot.stan == SPRAWNA:
                    raport.sprawnych += 1
                elif slot.stan == GOTOWA:
                    raport.gotowych += 1
                
                raport.pola.append(ReportField(slot.obiekt, slot.stan, slot.czas))
                raport.dl += 1
                
        return raport

    def w_naprawie(self) -> int:
        return sum(1 for slot in self.stan if slot.status == ZAJETE and slot.stan == NAPRAWIANA)

    def rezerwa(self) -> int:
        return sum(1 for slot in self.stan if slot.status == ZAJETE and slot.stan == SPRAWNA)

    def czy_mozna_zamowic(self) -> bool:
        return any(slot.status == ZAJETE and slot.stan == SPRAWNA for slot in self.stan)

    def ilosc(self) -> int:
        return self.obecna_ilosc

    def typ(self, idx: int) -> int:
        if 0 <= idx < self.obecna_ilosc:
            return self.stan[idx].obiekt.get_rodzaj()
        return 0

    def numer(self, idx: int) -> int:
        if 0 <= idx < self.obecna_ilosc:
            return self.stan[idx].obiekt.get_numer()
        return 0

    def czy_w_naprawie(self, idx: int) -> bool:
        if 0 <= idx < self.obecna_ilosc:
            return self.stan[idx].stan == NAPRAWIANA
        return False

    def czy_zamowiona(self, idx: int) -> bool:
        if 0 <= idx < self.obecna_ilosc:
            return self.stan[idx].stan in (ZAMOWIONA, GOTOWA)
        return False

    def czy_sprawna(self, idx: int) -> bool:
        if 0 <= idx < self.obecna_ilosc:
            return self.stan[idx].stan == SPRAWNA
        return False

    def czas(self, idx: int) -> int:
        if 0 <= idx < self.obecna_ilosc:
            return self.stan[idx].czas
        return 0

    def save_state(self, filepath: str) -> None:
        """Appends locomotive shed state to a savegame file in the original format."""
        with open(filepath, "a", encoding="windows-1250") as f:
            f.write(f"{self.max_pojemnosc} {self.obecna_ilosc} {self.max_naprawianych_jednoczesnie} 0 {self.czas_zamawiania} {self.czas_naprawy} {1 if self.mozna_wystawic else 0}\n")
            for i in range(self.obecna_ilosc):
                slot = self.stan[i]
                f.write(f"{slot.obiekt.get_typ()} {slot.obiekt.get_rozklad()} {slot.obiekt.get_rodzaj()} {slot.obiekt.get_numer()} {1 if slot.obiekt.get_sprawnosc() else 0} {1 if slot.obiekt.get_polaczenie() else 0} {slot.obiekt.get_ruch()} {slot.obiekt.get_czas()} {slot.obiekt.get_bocznica()} {slot.stan} {slot.czas} {slot.status}\n")

    def load_state_file(self, f) -> None:
        """Reads locomotive shed state from an opened original savegame file."""
        line = f.readline().strip()
        parts = list(map(int, line.split()))
        
        self.max_pojemnosc = parts[0]
        self.obecna_ilosc = parts[1]
        self.max_naprawianych_jednoczesnie = parts[2]
        # parts[3] is unused in class
        self.czas_zamawiania = parts[4]
        self.czas_naprawy = parts[5]
        self.mozna_wystawic = parts[6] == 1

        self.parametry(POJEMNOSC, self.max_pojemnosc)
        self.obecna_ilosc = parts[1]

        for i in range(self.obecna_ilosc):
            line = f.readline().strip()
            item = list(map(int, line.split()))
            slot = self.stan[i]
            
            slot.obiekt.set_typ(item[0])
            slot.obiekt.set_rozklad(item[1])
            slot.obiekt.set_rodzaj(item[2])
            slot.obiekt.set_numer(item[3])
            slot.obiekt.set_sprawnosc(item[4] == 1)
            slot.obiekt.set_polaczenie(item[5] == 1)
            slot.obiekt.set_ruch(item[6])
            slot.obiekt.set_czas(item[7])
            slot.obiekt.set_bocznica(item[8])
            slot.stan = item[9]
            slot.czas = item[10]
            slot.status = item[11]
            
        self.sortuj()
