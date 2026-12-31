import configparser
import copy
import os
from typing import Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_INI_PATH = os.path.join(BASE_DIR, "kolejarz.ini")

DEFAULT_SETTINGS = {
    "interval": 1000,
    "czas_rzeczywisty": False,
    "wyprzedzenie": 45,
    "plusminus": [
        [2, 5],
        [5, 20],
        [10, 20],
        [10, 10],
        [10, 30],
        [15, 30],
    ],
    "pauza_zaznaczanie": True,
    "pauza_podglad": False,
    "pauza_nieaktywne": True,
    "staly_rozmiar": False,
    "caly_rozklad": True,
    "ilosc_wyswietlanych": 20,
    "kolor_tlo": True,
    "color_schemat": "#FFFFFF",
    "color_przyjazdy": "#FFFFFF",
    "color_odjazdy": "#FFFFFF",
    "color_podglad": "#22222b",
    "dzwieki": True,
    "nowy_pociag": True,
    "nowy_pociag_plik": os.path.join("assets", "audio", "01.wav"),
    "opoznienie": True,
    "opoznienie_plik": os.path.join("assets", "audio", "02.wav"),
    "mijanka": True,
    "mijanka_plik": os.path.join("assets", "audio", "03.wav"),
    "odjazd": True,
    "odjazd_plik": os.path.join("assets", "audio", "04.wav"),
    "pkt_karne": True,
    "pkt_karne_plik": os.path.join("assets", "audio", "05.wav"),
    "blad": True,
    "blad_plik": os.path.join("assets", "audio", "06.wav"),
}


def load_config(ini_path: Optional[str] = None) -> dict:
    path = ini_path or DEFAULT_INI_PATH
    settings = copy.deepcopy(DEFAULT_SETTINGS)
    if not os.path.exists(path):
        return settings

    cfg = configparser.ConfigParser()
    try:
        cfg.read(path, encoding="utf-8")
    except Exception:
        return settings

    if cfg.has_section("Zegar"):
        settings["interval"] = cfg.getint("Zegar", "Interval", fallback=settings["interval"])
        settings["czas_rzeczywisty"] = cfg.getboolean("Zegar", "CzasRzeczywisty", fallback=settings["czas_rzeczywisty"])

    if cfg.has_section("Opoznienia"):
        settings["wyprzedzenie"] = cfg.getint("Opoznienia", "Wyprzedzenie", fallback=settings["wyprzedzenie"])
        pm = []
        for idx in range(6):
            d_min, d_max = settings["plusminus"][idx]
            p_min = cfg.getint("Opoznienia", f"P{idx}_min", fallback=d_min)
            p_max = cfg.getint("Opoznienia", f"P{idx}_max", fallback=d_max)
            pm.append([p_min, p_max])
        settings["plusminus"] = pm

    if cfg.has_section("Opcje"):
        settings["pauza_zaznaczanie"] = cfg.getboolean("Opcje", "PauzaZaznaczanie", fallback=settings["pauza_zaznaczanie"])
        settings["pauza_podglad"] = cfg.getboolean("Opcje", "PauzaPodglad", fallback=settings["pauza_podglad"])
        settings["pauza_nieaktywne"] = cfg.getboolean("Opcje", "PauzaNieaktywne", fallback=settings["pauza_nieaktywne"])
        settings["staly_rozmiar"] = cfg.getboolean("Opcje", "StalyRozmiar", fallback=settings["staly_rozmiar"])
        settings["caly_rozklad"] = cfg.getboolean("Opcje", "CalyRozklad", fallback=settings["caly_rozklad"])
        settings["ilosc_wyswietlanych"] = cfg.getint("Opcje", "IloscWyswietlanych", fallback=settings["ilosc_wyswietlanych"])

    if cfg.has_section("Kolor"):
        settings["kolor_tlo"] = cfg.getboolean("Kolor", "Tlo", fallback=settings["kolor_tlo"])
        settings["color_schemat"] = cfg.get("Kolor", "SchematStacji", fallback=settings["color_schemat"])
        settings["color_przyjazdy"] = cfg.get("Kolor", "Przyjazdy", fallback=settings["color_przyjazdy"])
        settings["color_odjazdy"] = cfg.get("Kolor", "Odjazdy", fallback=settings["color_odjazdy"])
        settings["color_podglad"] = cfg.get("Kolor", "Podglad", fallback=settings["color_podglad"])

    if cfg.has_section("Dzwieki"):
        settings["dzwieki"] = cfg.getboolean("Dzwieki", "Dzwieki", fallback=settings["dzwieki"])
        mapping = [
            ("nowy_pociag", "Nowy_pociag", "Nowy_pociag_plik"),
            ("opoznienie", "Opoznienie", "Opoznienie_plik"),
            ("mijanka", "Mijanka", "Mijanka_plik"),
            ("odjazd", "Odjazd", "Odjazd_plik"),
            ("pkt_karne", "Pkt_karne", "Pkt_karne_plik"),
            ("blad", "Blad", "Blad_plik"),
        ]
        for key, ini_flag, ini_file in mapping:
            settings[key] = cfg.getboolean("Dzwieki", ini_flag, fallback=settings[key])
            settings[f"{key}_plik"] = cfg.get("Dzwieki", ini_file, fallback=settings[f"{key}_plik"])

    return settings


def save_config(settings: dict, ini_path: Optional[str] = None) -> None:
    path = ini_path or DEFAULT_INI_PATH
    cfg = configparser.ConfigParser()
    cfg["Zegar"] = {
        "Interval": str(int(settings.get("interval", 1000))),
        "CzasRzeczywisty": str(bool(settings.get("czas_rzeczywisty", False))),
    }
    pm = settings.get("plusminus", DEFAULT_SETTINGS["plusminus"])
    opoz = {"Wyprzedzenie": str(int(settings.get("wyprzedzenie", 45)))}
    for idx in range(6):
        pair = pm[idx] if idx < len(pm) else DEFAULT_SETTINGS["plusminus"][idx]
        opoz[f"P{idx}_min"] = str(int(pair[0]))
        opoz[f"P{idx}_max"] = str(int(pair[1]))
    cfg["Opoznienia"] = opoz
    cfg["Opcje"] = {
        "PauzaZaznaczanie": str(bool(settings.get("pauza_zaznaczanie", True))),
        "PauzaPodglad": str(bool(settings.get("pauza_podglad", False))),
        "PauzaNieaktywne": str(bool(settings.get("pauza_nieaktywne", True))),
        "StalyRozmiar": str(bool(settings.get("staly_rozmiar", False))),
        "CalyRozklad": str(bool(settings.get("caly_rozklad", True))),
        "IloscWyswietlanych": str(int(settings.get("ilosc_wyswietlanych", 20))),
    }
    cfg["Kolor"] = {
        "Tlo": str(bool(settings.get("kolor_tlo", True))),
        "SchematStacji": str(settings.get("color_schemat", "#FFFFFF")),
        "Przyjazdy": str(settings.get("color_przyjazdy", "#FFFFFF")),
        "Odjazdy": str(settings.get("color_odjazdy", "#FFFFFF")),
        "Podglad": str(settings.get("color_podglad", "#22222b")),
    }
    cfg["Dzwieki"] = {
        "Dzwieki": str(bool(settings.get("dzwieki", True))),
        "Nowy_pociag": str(bool(settings.get("nowy_pociag", True))),
        "Nowy_pociag_plik": str(settings.get("nowy_pociag_plik", "")),
        "Opoznienie": str(bool(settings.get("opoznienie", True))),
        "Opoznienie_plik": str(settings.get("opoznienie_plik", "")),
        "Mijanka": str(bool(settings.get("mijanka", True))),
        "Mijanka_plik": str(settings.get("mijanka_plik", "")),
        "Odjazd": str(bool(settings.get("odjazd", True))),
        "Odjazd_plik": str(settings.get("odjazd_plik", "")),
        "Pkt_karne": str(bool(settings.get("pkt_karne", True))),
        "Pkt_karne_plik": str(settings.get("pkt_karne_plik", "")),
        "Blad": str(bool(settings.get("blad", True))),
        "Blad_plik": str(settings.get("blad_plik", "")),
    }
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        cfg.write(f)
