from typing import List, Optional, Union

class TrainObject:
    # Constants for movement state
    STOI = 0
    JEDZIE = 1
    RUSZA = 2

    # Constants for locomotive type
    SPALINOWA = 0
    ELEKTRYCZNA = 1

    # Constants for object type
    WAGON = 0
    EZT = 1
    AUTOBUS_SZYNOWY = 2
    LOK_ELEKTRYCZNY = 3
    LOK_SPALINOWY = 4
    PAROWOZ = 5

    def __init__(self):
        self._rozklad: int = 0
        self._rodzaj: int = 0  # 0 represents PUSTY
        self._typ: int = 0     # 0 represents WAGON
        self._numer: int = 0   # Shed number or wagon type
        self._sprawnosc: bool = True
        self._polaczenie: bool = False  # Connected with the object to the right
        self._ruch: int = self.STOI
        self._trasa: Optional[List[int]] = None  # List of coordinate ints representing the path
        self._czas: int = 0
        self._bocznica: int = 0

    def create(self, rozklad: int, rodzaj: int, typ: int, numer: int, 
               sprawnosc: bool = True, polaczenie: bool = False, ruch: int = STOI) -> None:
        self._rozklad = rozklad
        self._rodzaj = rodzaj
        self._typ = typ
        self._numer = numer
        self._sprawnosc = sprawnosc
        self._polaczenie = polaczenie
        self._ruch = ruch
        self._trasa = None
        self._czas = 0
        self._bocznica = 0

    def copy_from(self, other: 'TrainObject') -> None:
        self._rozklad = other._rozklad
        self._rodzaj = other._rodzaj
        self._typ = other._typ
        self._numer = other._numer
        self._sprawnosc = other._sprawnosc
        self._polaczenie = other._polaczenie
        self._ruch = other._ruch
        self._trasa = other._trasa
        self._czas = other._czas
        # C++ Obiekt.cpp:89-109 intentionally does NOT copy or reset _bocznica

        # Reset the source object
        other._rozklad = 0
        other._rodzaj = 0
        other._typ = 0
        other._numer = 0
        other._sprawnosc = True
        other._polaczenie = False
        other._ruch = self.STOI
        other._trasa = None
        other._czas = 0

    # Getters/Setters properties
    def get_bocznica(self) -> int:
        return self._bocznica

    def set_bocznica(self, b: int) -> None:
        self._bocznica = b

    def get_czas(self) -> int:
        return self._czas

    def set_czas(self, c: int) -> None:
        self._czas = c

    def get_numer(self) -> int:
        return self._numer

    def set_numer(self, n: int) -> None:
        self._numer = n

    def get_rodzaj(self) -> int:
        return self._rodzaj

    def set_rodzaj(self, r: int) -> None:
        self._rodzaj = r

    def get_rozklad(self) -> int:
        if self._rodzaj >= 100:
            return -1
        return self._rozklad

    def set_rozklad(self, r: int) -> None:
        if self._rodzaj < 100:
            self._rozklad = r

    def get_ruch(self) -> int:
        if self._typ > 0:
            return self._ruch
        return self.STOI

    def set_ruch(self, r: int) -> None:
        if self._typ > 0:
            self._ruch = r

    def get_sprawnosc(self) -> bool:
        return self._sprawnosc

    def set_sprawnosc(self, spr: bool) -> None:
        self._sprawnosc = spr

    def get_polaczenie(self) -> bool:
        return self._polaczenie

    def set_polaczenie(self, p: bool) -> None:
        self._polaczenie = p

    def get_typ(self) -> int:
        return self._typ

    def set_typ(self, t: int) -> None:
        self._typ = t

    def get_typ_loka(self) -> int:
        if self._typ in (self.EZT, self.LOK_ELEKTRYCZNY):
            return self.ELEKTRYCZNA
        return self.SPALINOWA

    def set_trasa(self, trasa_list: Optional[List[int]]) -> None:
        self._trasa = trasa_list

    def get_trasa_element(self, idx: int) -> int:
        if self._trasa and 0 <= idx < len(self._trasa):
            return self._trasa[idx]
        return 0

    def get_poczatek_trasy(self) -> int:
        if self._trasa and len(self._trasa) > 0:
            return self._trasa[-1]
        return 0

    def get_koniec_trasy(self) -> int:
        if self._trasa and len(self._trasa) > 0:
            return self._trasa[0]
        return 0

    def get_pozycja(self) -> int:
        if self._trasa and len(self._trasa) > 0:
            return self._trasa[-1]
        return 0

    def advance_odcinek(self) -> int:
        if not self._trasa or len(self._trasa) == 0:
            return 0
        self._trasa.pop()
        if len(self._trasa) == 0:
            self._ruch = self.STOI
            self._trasa = None
            return 0
        else:
            return self._trasa[-1]

    def has_trasa(self) -> bool:
        return self._trasa is not None and len(self._trasa) > 0

    # C++ compatibility interface
    def Bocznica(self, i: int = 0) -> int:
        if i != 0:
            self._bocznica = i
        return self._bocznica

    def Czas(self, c: int = -1) -> int:
        if c > -1:
            self._czas = c
        return self._czas

    def KoniecTrasy(self) -> int:
        return self.get_koniec_trasy()

    def Kopiuj(self, skad: 'TrainObject') -> None:
        self.copy_from(skad)

    def Numer(self, n: int = 0) -> int:
        if n != 0:
            self._numer = n
        return self._numer

    def Odcinek(self) -> int:
        return self.advance_odcinek()

    def PoczatekTrasy(self) -> int:
        return self.get_poczatek_trasy()

    def Polaczenie(self, p: Union[bool, int] = -1) -> bool:
        if p != -1:
            self._polaczenie = bool(p)
        return self._polaczenie

    def Pozycja(self) -> int:
        return self.get_pozycja()

    def Rodzaj(self, r: int = 0) -> int:
        if r == 0:
            return self._rodzaj
        else:
            if r > 0:
                self._rodzaj = r
                return r
        return 0

    def Rozklad(self, r: int = -1) -> int:
        if r == -1:
            if self._rodzaj >= 100:
                return -1
            return self._rozklad
        else:
            if self._rodzaj < 100:
                self._rozklad = r
                return self._rozklad
            return -1

    def Ruch(self, r: int = -1) -> int:
        if r < 0:
            if self._typ > 0:
                return self._ruch
            return self.STOI
        else:
            if self._typ > 0:
                self._ruch = r
                return self._ruch
            return self.STOI

    def Sprawnosc(self, spr: Union[bool, int] = -100) -> bool:
        if spr != -100:
            self._sprawnosc = bool(spr)
        return self._sprawnosc

    def Trasa(self, arg=None):
        if arg is None:
            return self._trasa
        elif isinstance(arg, (list, tuple)):
            self._trasa = list(arg)
            return self._trasa
        elif isinstance(arg, int):
            return self.get_trasa_element(arg)
        return None

    def Typ(self, t: int = 0) -> int:
        if t == 0:
            return self._typ
        else:
            if t > 0:
                self._typ = t
                return t
        return 0

    def TypLoka(self) -> int:
        return self.get_typ_loka()

    def Tworz(self, ro: int, r: int, t: int, nr: int, spr: bool = True, pol: bool = False, ru: int = STOI) -> None:
        self.create(ro, r, t, nr, spr, pol, ru)
