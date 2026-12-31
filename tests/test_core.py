import os
import sys
import tempfile
import unittest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.config import load_config, save_config, DEFAULT_SETTINGS
from core.station import Station, PERON, DLUGOSC_POSTOJOWYCH, WYJAZD
from core.time import GameTime, NewDayException
from core.timetable import (
    Timetable, PRZYJAZD, ODJAZD, NIEOKRESLONA, SZEROKOSC, POLNOC
)
from core.train_object import TrainObject


class TestKolejarzCore(unittest.TestCase):
    def test_gametime_tick_and_rollover(self):
        gt = GameTime(23, 59)
        gt.unit(60)
        with self.assertRaises(NewDayException):
            gt.tick()
        self.assertEqual(gt.get_time_int(), 0)

    def test_train_object_copy_does_not_clobber_bocznica(self):
        src = TrainObject()
        dst = TrainObject()
        src.create(5, 10, 3, 1, True, False, 0)
        src.set_bocznica(42)
        dst.set_bocznica(99)
        dst.copy_from(src)
        self.assertEqual(dst.get_bocznica(), 99)
        self.assertEqual(src.get_bocznica(), 42)
        self.assertEqual(dst.get_rodzaj(), 10)
        self.assertEqual(src.get_rodzaj(), 0)

    def test_timetable_sortuj_primary_time_secondary_part(self):
        tt = Timetable()
        tt.ilosc_pociagow = 2
        tt.rozklad = [[0] * SZEROKOSC for _ in range(4)]
        tt.przyjazd = [[0, 0, 0] for _ in range(4)]
        tt.odjazd = [[0, 0, 0] for _ in range(4)]
        # Train 0: time 900, part 0
        tt.rozklad[0][1] = 900
        tt.rozklad[0][11] = 0
        tt.rozklad[0][SZEROKOSC - 2] = NIEOKRESLONA
        # Train 1: time 800, part 1 (earlier time MUST come first!)
        tt.rozklad[1][1] = 800
        tt.rozklad[1][11] = 1
        tt.rozklad[1][SZEROKOSC - 2] = NIEOKRESLONA
        tt.sortuj(PRZYJAZD)
        self.assertEqual(tt.przyjazd[0][0], 1)
        self.assertEqual(tt.przyjazd[1][0], 0)

    def test_timetable_opoznienie_no_sort_and_incremental(self):
        tt = Timetable()
        tt.ilosc_pociagow = 2
        tt.rozklad = [[0] * SZEROKOSC for _ in range(4)]
        tt.przyjazd = [[0, 800, 0], [1, 805, 0]]
        tt.rozklad[0][1] = 800
        tt.rozklad[0][SZEROKOSC - 2] = 802
        tt.rozklad[1][1] = 805
        tt.rozklad[1][SZEROKOSC - 2] = 805
        # Add 5 mins to current real time (802 -> 807), MUST NOT re-sort przyjazd
        delay = tt.Opoznienie(0, PRZYJAZD, 5)
        self.assertEqual(delay, 7)
        self.assertEqual(tt.rozklad[0][SZEROKOSC - 2], 807)
        self.assertEqual(tt.przyjazd[0][0], 0)  # Order unchanged!
        # 4-arg getter must not mutate
        self.assertEqual(tt.Opoznienie(0, NIEOKRESLONA, 0, PRZYJAZD), 7)

    def test_timetable_szopa_overloads(self):
        tt = Timetable()
        tt.ilosc_pociagow = 1
        tt.nazwa_szopy = ["Bydgoszcz", "Toruń"]
        tt.ilosc_nazw_szop = 2
        tt.przejscia = [[1, 1, 0, 0, 0, 0, 0]]
        tt.rozklad = [[0] * SZEROKOSC for _ in range(2)]
        tt.przyjazd = [[0, 800, 0]]
        tt.odjazd = [[0, 810, 0]]
        tt.rozklad[0][4] = 0
        tt.rozklad[0][8] = 0
        self.assertEqual(tt.Szopa(1), "Toruń")
        self.assertEqual(tt.Szopa(0, PRZYJAZD, PRZYJAZD), 1)

    def test_timetable_rodzaj_and_wyprzedzenie(self):
        tt = Timetable()
        tt.ilosc_pociagow = 1
        tt.rozklad = [[0] * SZEROKOSC for _ in range(2)]
        tt.przyjazd = [[0, 800, 0]]
        tt.rozklad[0][13] = 2  # OSOBOWY -> "OS" / "O"
        self.assertEqual(tt.Rodzaj(0, PRZYJAZD), "OS")
        self.assertEqual(tt.NazwaRodzajTyp(0, PRZYJAZD), "O")
        self.assertEqual(tt.Wyprzedzenie(5), 15)
        self.assertEqual(tt.Wyprzedzenie(60), 60)

    def test_timetable_nowa_doba_and_podglad(self):
        tt = Timetable()
        tt.ilosc_pociagow = 2
        tt.rozklad = [[0] * SZEROKOSC for _ in range(4)]
        tt.sklady = [[1, 2, 0], [5, 6, 7, 0]]
        tt.rozklad[0][1] = 2415
        tt.rozklad[0][5] = 2430
        tt.rozklad[0][17] = 1
        tt.rozklad[1][1] = 2350
        tt.rozklad[1][5] = 2355
        tt.NowaDoba()
        self.assertEqual(tt.rozklad[0][1], 15)
        self.assertEqual(tt.rozklad[0][SZEROKOSC - 2], NIEOKRESLONA)
        self.assertEqual(tt.rozklad[1][1], -2350)
        self.assertEqual(tt.get_podglad(0), [5, 6, 7, 0])

    def test_station_czy_punktualnie_no_hang(self):
        st = Station()
        st.ilosc_postojowych = 1
        st.pkt_postojowe = [[PERON, 1, 100, 101, 102, 1]]
        st.stan_postojowych = [[TrainObject() for _ in range(DLUGOSC_POSTOJOWYCH)]]
        # Coupled loco on the right side (no wagon with typ < 3)
        st.stan_postojowych[0][0].create(0, 10, 3, 1, True, True, 0)
        st.stan_postojowych[0][1].create(0, 10, 3, 1, True, False, 0)
        self.assertTrue(st.CzyPunktualnie(0, 102))

    def test_station_simulation_200_ticks(self):
        base = os.path.join(BASE_DIR, "Stacje")
        targets = [
            os.path.join(base, "Bydgoszcz", "2005", "bydgoszcz2005.roz"),
            os.path.join(base, "Bielsko Biała Gł", "Bielsko Biała Główna lato 2005.roz"),
            os.path.join(base, "Częstochowa", "Czestochowa98.roz"),
        ]
        for roz in targets:
            if not os.path.exists(roz):
                continue
            st = Station()
            self.assertEqual(st.WczytajRozklad(roz), 0)
            for _ in range(200):
                st.Odmierz()
                m = st.TworzPociagi(-1)
                guard = 0
                while m >= 0 and guard < 10:
                    guard += 1
                    m = st.TworzPociagi(m, 1)
                self.assertLess(guard, 10, f"Infinite mijanka loop on {roz}")

    def test_config_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            ini = os.path.join(tmp, "kolejarz.ini")
            cfg = dict(DEFAULT_SETTINGS)
            cfg["wyprzedzenie"] = 60
            cfg["color_schemat"] = "#123456"
            cfg["odjazd"] = False
            save_config(cfg, ini)
            loaded = load_config(ini)
            self.assertEqual(loaded["wyprzedzenie"], 60)
            self.assertEqual(loaded["color_schemat"], "#123456")
            self.assertFalse(loaded["odjazd"])

    def test_sav_roundtrip(self):
        import shutil
        src_dir = os.path.join(BASE_DIR, "Stacje", "Bydgoszcz", "2005")
        roz = os.path.join(src_dir, "bydgoszcz2005.roz")
        if not os.path.exists(roz):
            self.skipTest("Bydgoszcz 2005 fixture not found")
        with tempfile.TemporaryDirectory() as tmp:
            dst_roz = os.path.join(tmp, "bydgoszcz2005.roz")
            shutil.copy2(roz, dst_roz)
            shutil.copy2(os.path.join(src_dir, "Bydgoszcz Glowna.stc"), os.path.join(tmp, "Bydgoszcz Glowna.stc"))
            st = Station()
            self.assertEqual(st.WczytajRozklad(dst_roz), 0)
            st.get_Rozklad().rozklad[0][SZEROKOSC - 2] = 777
            st.Zegar.set_time(6, 15, 30)
            sav = os.path.join(tmp, "test.sav")
            self.assertEqual(st.ZapiszStan(sav), 0)
            st2 = Station()
            self.assertEqual(st2.WczytajStan(sav), 0)
            self.assertEqual(st2.Zegar.get_time_int(), 615)
            self.assertEqual(st2.get_Rozklad().rozklad[0][SZEROKOSC - 2], 777)


if __name__ == "__main__":
    unittest.main()
