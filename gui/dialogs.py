import os
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QCheckBox,
    QSlider, QLineEdit, QFileDialog, QColorDialog, QTableWidget,
    QTableWidgetItem, QHeaderView, QTextEdit, QGroupBox, QFormLayout,
    QTabWidget, QWidget, QSpinBox, QScrollArea, QToolTip
)
from PySide6.QtGui import QColor, QFont, QPainter, QPixmap, QImage, QPen, QBrush, QMouseEvent
from PySide6.QtCore import Qt, Signal

_DIALOGS_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class OptionsDialog(QDialog):
    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle("Opcje")
        self.resize(500, 600)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1e24;
                color: #ffffff;
            }
            QLabel {
                color: #e0e0e0;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QPushButton {
                background-color: #3a3a4a;
                color: #ffffff;
                border: 1px solid #5a5a6a;
                border-radius: 4px;
                padding: 6px 12px;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #4a4a5a;
                border-color: #7a7a8a;
            }
            QPushButton:pressed {
                background-color: #2a2a3a;
            }
            QCheckBox {
                color: #e0e0e0;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                background-color: #2a2a3a;
                border: 1px solid #5a5a6a;
                border-radius: 3px;
            }
            QCheckBox::indicator:checked {
                background-color: #00bcd4;
                border-color: #00e5ff;
            }
            QLineEdit {
                background-color: #121216;
                color: #ffffff;
                border: 1px solid #3a3a4a;
                border-radius: 3px;
                padding: 4px;
            }
            QGroupBox {
                border: 1px solid #3a3a4a;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 16px;
                font-weight: bold;
                color: #00bcd4;
            }
        """)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        tabs = QTabWidget()
        layout.addWidget(tabs)

        # Tab 1: Zegar
        clock_tab = QWidget()
        clock_layout = QFormLayout(clock_tab)
        self.cb_realtime = QCheckBox("Czas rzeczywisty")
        self.cb_realtime.setChecked(self.settings.get("czas_rzeczywisty", False))
        self.spin_interval = QSpinBox()
        self.spin_interval.setRange(50, 5000)
        self.spin_interval.setSingleStep(50)
        self.spin_interval.setSuffix(" ms")
        self.spin_interval.setValue(int(self.settings.get("interval", 1000)))
        self.spin_interval.setEnabled(not self.cb_realtime.isChecked())
        self.cb_realtime.toggled.connect(lambda c: self.spin_interval.setEnabled(not c))
        clock_layout.addRow(self.cb_realtime)
        clock_layout.addRow("Interwał tykania:", self.spin_interval)
        tabs.addTab(clock_tab, "Zegar")

        # Tab 2: Opóźnienia
        delay_tab = QWidget()
        delay_layout = QFormLayout(delay_tab)
        self.spin_wyprz = QSpinBox()
        self.spin_wyprz.setRange(15, 180)
        self.spin_wyprz.setSuffix(" min")
        self.spin_wyprz.setValue(int(self.settings.get("wyprzedzenie", 45)))
        delay_layout.addRow("Wyprzedzenie losowania:", self.spin_wyprz)
        pm_defaults = self.settings.get("plusminus", [[2, 5], [5, 20], [10, 20], [10, 10], [10, 30], [15, 30]])
        cat_names = ["Podmiejski", "Osobowy", "Pośpieszny", "Kwalifikowany", "Towarowy", "Specjalny"]
        self.pm_spins = []
        for idx, cname in enumerate(cat_names):
            pair = pm_defaults[idx] if idx < len(pm_defaults) else [5, 20]
            row_l = QHBoxLayout()
            sp_min = QSpinBox(); sp_min.setRange(0, 100); sp_min.setValue(int(pair[0])); sp_min.setPrefix("Przed: "); sp_min.setSuffix("%")
            sp_max = QSpinBox(); sp_max.setRange(0, 100); sp_max.setValue(int(pair[1])); sp_max.setPrefix("Opóź: "); sp_max.setSuffix("%")
            row_l.addWidget(sp_min); row_l.addWidget(sp_max)
            delay_layout.addRow(f"{cname}:", row_l)
            self.pm_spins.append((sp_min, sp_max))
        tabs.addTab(delay_tab, "Opóźnienia")

        # Tab 3: Ogólne
        gen_tab = QWidget()
        gen_layout = QVBoxLayout(gen_tab)
        self.cb_pauza_zaznacz = QCheckBox("Pauza przy zaznaczaniu tras")
        self.cb_pauza_zaznacz.setChecked(self.settings.get("pauza_zaznaczanie", True))
        self.cb_pauza_podglad = QCheckBox("Pauza przy podglądzie składów")
        self.cb_pauza_podglad.setChecked(self.settings.get("pauza_podglad", False))
        self.cb_pauza_nieaktywne = QCheckBox("Pauza gdy okno nieaktywne")
        self.cb_pauza_nieaktywne.setChecked(self.settings.get("pauza_nieaktywne", True))
        self.cb_staly_rozmiar = QCheckBox("Stały rozmiar okna")
        self.cb_staly_rozmiar.setChecked(self.settings.get("staly_rozmiar", False))
        self.cb_caly_rozklad = QCheckBox("Wyświetlaj cały rozkład jazdy")
        self.cb_caly_rozklad.setChecked(self.settings.get("caly_rozklad", True))
        row_limit = QHBoxLayout()
        row_limit.addWidget(QLabel("Limit wyświetlanych pociągów:"))
        self.spin_limit = QSpinBox()
        self.spin_limit.setRange(5, 500)
        self.spin_limit.setValue(int(self.settings.get("ilosc_wyswietlanych", 20)))
        self.spin_limit.setEnabled(not self.cb_caly_rozklad.isChecked())
        self.cb_caly_rozklad.toggled.connect(lambda c: self.spin_limit.setEnabled(not c))
        row_limit.addWidget(self.spin_limit)
        gen_layout.addWidget(self.cb_pauza_zaznacz)
        gen_layout.addWidget(self.cb_pauza_podglad)
        gen_layout.addWidget(self.cb_pauza_nieaktywne)
        gen_layout.addWidget(self.cb_staly_rozmiar)
        gen_layout.addWidget(self.cb_caly_rozklad)
        gen_layout.addLayout(row_limit)
        gen_layout.addStretch()
        tabs.addTab(gen_tab, "Ogólne")

        # Tab 4: Kolory
        color_tab = QWidget()
        color_vlayout = QVBoxLayout(color_tab)
        self.cb_tlo = QCheckBox("Pokaż tło stacji (obraz BMP)")
        self.cb_tlo.setChecked(self.settings.get("kolor_tlo", True))
        color_vlayout.addWidget(self.cb_tlo)
        color_layout = QHBoxLayout()
        self.colors = {
            "schemat_stacji": QColor(self.settings.get("color_schemat", "#FFFFFF")),
            "przyjazdy": QColor(self.settings.get("color_przyjazdy", "#FFFFFF")),
            "odjazdy": QColor(self.settings.get("color_odjazdy", "#FFFFFF")),
            "podglad": QColor(self.settings.get("color_podglad", "#22222b"))
        }
        color_labels = [
            ("schemat_stacji", "Tło stacji"),
            ("przyjazdy", "Przyjazdy"),
            ("odjazdy", "Odjazdy"),
            ("podglad", "Podgląd")
        ]
        for key, name in color_labels:
            btn = QPushButton(name)
            btn.setStyleSheet(f"background-color: {self.colors[key].name()}; color: #000000; border: 1px solid #5a5a6a;")
            btn.clicked.connect(self.make_color_picker(key, btn))
            color_layout.addWidget(btn)
        color_vlayout.addLayout(color_layout)
        color_vlayout.addStretch()
        tabs.addTab(color_tab, "Kolory")

        # Tab 5: Dźwięki
        sound_tab = QWidget()
        sound_layout = QFormLayout(sound_tab)
        self.cb_sound = QCheckBox("Włącz dźwięki (główny)")
        self.cb_sound.setChecked(self.settings.get("dzwieki", True))
        sound_layout.addRow(self.cb_sound)

        self.sound_paths = {}
        self.sound_enabled = {}
        sound_keys = [
            ("nowy_pociag", "Nowy pociąg:"),
            ("opoznienie", "Opóźnienie:"),
            ("mijanka", "Mijanka:"),
            ("odjazd", "Odjazd pociągu:"),
            ("pkt_karne", "Punkty karne:"),
            ("blad", "Błąd:")
        ]
        for key, label in sound_keys:
            row_layout = QHBoxLayout()
            cb = QCheckBox()
            cb.setChecked(self.settings.get(key, True))
            le = QLineEdit(self.settings.get(f"{key}_plik", ""))
            btn = QPushButton("...")
            btn.setMaximumWidth(34)
            btn.clicked.connect(self.make_sound_browser(key, le))
            row_layout.addWidget(cb)
            row_layout.addWidget(le)
            row_layout.addWidget(btn)
            sound_layout.addRow(label, row_layout)
            self.sound_paths[key] = le
            self.sound_enabled[key] = cb
        tabs.addTab(sound_tab, "Dźwięki")

        # Buttons
        btn_layout = QHBoxLayout()
        btn_save = QPushButton("Zapisz")
        btn_save.clicked.connect(self.accept)
        btn_cancel = QPushButton("Anuluj")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)

    def make_sound_browser(self, key, line_edit):
        def browse():
            filepath, _ = QFileDialog.getOpenFileName(
                self, "Wybierz plik dźwiękowy", "", "Pliki dźwiękowe (*.wav)"
            )
            if filepath:
                line_edit.setText(filepath)
        return browse

    def make_color_picker(self, key, button):
        def pick():
            color = QColorDialog.getColor(self.colors[key], self, "Wybierz kolor")
            if color.isValid():
                self.colors[key] = color
                button.setStyleSheet(f"background-color: {color.name()}; color: #000000; border: 1px solid #5a5a6a;")
        return pick

    def get_settings(self):
        new_settings = dict(self.settings)
        new_settings.update({
            "interval": self.spin_interval.value(),
            "czas_rzeczywisty": self.cb_realtime.isChecked(),
            "wyprzedzenie": self.spin_wyprz.value(),
            "plusminus": [[sp_min.value(), sp_max.value()] for sp_min, sp_max in self.pm_spins],
            "pauza_zaznaczanie": self.cb_pauza_zaznacz.isChecked(),
            "pauza_podglad": self.cb_pauza_podglad.isChecked(),
            "pauza_nieaktywne": self.cb_pauza_nieaktywne.isChecked(),
            "staly_rozmiar": self.cb_staly_rozmiar.isChecked(),
            "caly_rozklad": self.cb_caly_rozklad.isChecked(),
            "ilosc_wyswietlanych": self.spin_limit.value(),
            "kolor_tlo": self.cb_tlo.isChecked(),
            "dzwieki": self.cb_sound.isChecked(),
            "color_schemat": self.colors["schemat_stacji"].name(),
            "color_przyjazdy": self.colors["przyjazdy"].name(),
            "color_odjazdy": self.colors["odjazdy"].name(),
            "color_podglad": self.colors["podglad"].name(),
        })
        for key in self.sound_paths:
            new_settings[f"{key}_plik"] = self.sound_paths[key].text()
            new_settings[key] = self.sound_enabled[key].isChecked()
        return new_settings


class LocomotiveShedDialog(QDialog):
    def __init__(self, station, parent=None):
        super().__init__(parent)
        self.station = station
        self.tabor_cache = {}
        self.setWindowTitle("Lokomotywownia")
        self.resize(760, 480)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1e24;
                color: #ffffff;
            }
            QLabel {
                color: #e0e0e0;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QPushButton {
                background-color: #3a3a4a;
                color: #ffffff;
                border: 1px solid #5a5a6a;
                border-radius: 4px;
                padding: 6px 12px;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #4a4a5a;
                border-color: #7a7a8a;
            }
            QPushButton:disabled {
                background-color: #1a1a20;
                color: #6a6a7a;
                border-color: #2a2a30;
            }
            QTableWidget {
                background-color: #121216;
                color: #ffffff;
                border: 1px solid #3a3a4a;
                gridline-color: #2a2a35;
            }
            QHeaderView::section {
                background-color: #2a2a35;
                color: #00bcd4;
                padding: 4px;
                border: 1px solid #3a3a4a;
                font-weight: bold;
            }
        """)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Info labels
        self.lbl_repairs = QLabel("W naprawie: 0 / 0")
        self.lbl_reserve = QLabel("Rezerwa: 0")
        self.lbl_origin_mode = QLabel("")
        layout.addWidget(self.lbl_repairs)
        layout.addWidget(self.lbl_reserve)
        layout.addWidget(self.lbl_origin_mode)
        
        # Locomotives list table (with BMP graphic column)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Grafika", "Typ", "Pochodzenie (Szopa)", "Status", "Czas oczekiwania"])
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(48)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        layout.addWidget(self.table)
        
        # Action buttons
        btn_layout = QHBoxLayout()
        self.btn_order = QPushButton("Zamów lokomotywę")
        self.btn_order.clicked.connect(self.order_locomotive)
        
        btn_close = QPushButton("Zamknij")
        btn_close.clicked.connect(self.accept)
        
        btn_layout.addWidget(self.btn_order)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_close)
        layout.addLayout(btn_layout)
        
        self.refresh_info()

    def _get_loco_pixmap(self, typ_loka: int) -> QPixmap:
        if typ_loka <= 0:
            return QPixmap()
        if typ_loka in self.tabor_cache:
            return self.tabor_cache[typ_loka]
        roz = self.station.get_Rozklad()
        fname = ""
        if 0 <= typ_loka < len(self.station.nazwy_rysunkow) and self.station.nazwy_rysunkow[typ_loka]:
            fname = self.station.nazwy_rysunkow[typ_loka]
        elif 0 <= typ_loka < len(roz.nazwy_rysunkow) and roz.nazwy_rysunkow[typ_loka]:
            fname = roz.nazwy_rysunkow[typ_loka]
        if not fname:
            return QPixmap()
        tabor_dir = os.path.join(_DIALOGS_BASE_DIR, "assets", "tabor")
        for cand in (f"{fname}.bmp", f"{fname.lower()}.bmp", f"{fname}.png"):
            path = os.path.join(tabor_dir, cand)
            if os.path.exists(path):
                img = QImage(path)
                if not img.isNull():
                    img = img.convertToFormat(QImage.Format_ARGB32)
                    bg = img.pixelColor(0, 0)
                    pix = QPixmap.fromImage(img)
                    pix.setMask(pix.createMaskFromColor(bg, Qt.MaskInColor))
                    if pix.height() > 40:
                        pix = pix.scaledToHeight(40, Qt.FastTransformation)
                    self.tabor_cache[typ_loka] = pix
                    return pix
        return QPixmap()

    def refresh_info(self):
        shed = self.station.get_Lokomotywownia()
        
        # Get counts
        w_naprawie = shed.w_naprawie()
        naprawianych_maks = shed.parametry(1) # NAPRAWIANYCH_JEDNOCZESNIE
        rezerwa = shed.rezerwa()
        
        self.lbl_repairs.setText(f"W naprawie: {w_naprawie} / {naprawianych_maks} lokomotyw")
        self.lbl_reserve.setText(f"Dostępne w rezerwie: {rezerwa} lokomotyw")
        przejscia_on = self.station.Przejscia()
        self.lbl_origin_mode.setText(
            "Pochodzenie lokomotyw (Szopa): UWZGLĘDNIANE — wybierz lokomotywę z właściwej szopy"
            if przejscia_on
            else "Pochodzenie lokomotyw (Szopa): nieaktywne (dowolna szopa)"
        )
        
        # Enable/disable order button
        self.btn_order.setEnabled(shed.czy_mozna_zamowic())
        
        # Load locomotives
        count = shed.ilosc()
        self.table.setRowCount(count)
        
        for idx in range(count):
            typ_loka = shed.typ(idx)
            nazwa_typu = self.station.get_Rozklad().NazwaTypu(typ_loka)
            
            numer = shed.numer(idx)
            if shed.czy_w_naprawie(idx):
                status = "W naprawie"
            elif shed.czy_zamowiona(idx):
                status = "Zamówiona"
            elif shed.czy_sprawna(idx):
                status = "W rezerwie"
            else:
                status = "Oczekuje na naprawę"
                
            czas_oczek = shed.czas(idx)
            czas_str = f"{czas_oczek} min" if czas_oczek > 0 else "-"
            
            pix = self._get_loco_pixmap(typ_loka)
            lbl_img = QLabel()
            lbl_img.setAlignment(Qt.AlignCenter)
            if not pix.isNull():
                lbl_img.setPixmap(pix)
                lbl_img.setMinimumWidth(pix.width() + 12)
            self.table.setCellWidget(idx, 0, lbl_img)

            self.table.setItem(idx, 1, QTableWidgetItem(nazwa_typu))
            if przejscia_on:
                szopa_name = self.station.get_Rozklad().Szopa(numer) if numer >= 0 else ""
                origin_str = szopa_name if szopa_name else ("(baza)" if numer == 0 else str(numer))
            else:
                origin_str = "(dowolna)"
            self.table.setItem(idx, 2, QTableWidgetItem(origin_str))
            self.table.setItem(idx, 3, QTableWidgetItem(status))
            self.table.setItem(idx, 4, QTableWidgetItem(czas_str))
        self.table.resizeColumnToContents(0)

    def order_locomotive(self):
        # Trigger ordering in logic
        shed = self.station.get_Lokomotywownia()
        row = self.table.currentRow()
        
        # If no row is selected, find the first available locomotive in reserve
        if row < 0:
            for idx in range(shed.ilosc()):
                if shed.czy_sprawna(idx):
                    row = idx
                    break
                    
        if row >= 0 and shed.czy_sprawna(row):
            typ_loka = shed.typ(row)
            numer = shed.numer(row)
            res = shed.zamow(typ_loka, numer)
            if res == 0:
                self.refresh_info()
                return



class SidingCanvas(QWidget):
    """Graphical port of C++ OBocznica.cpp (PBBocznica): semaphore dispatch,
    transparent tabor BMP sprites, coupling/uncoupling (LPM/PPM), tooltips."""

    ROW_HEIGHT = 66
    SEMAPHORE_W = 32
    dispatch_requested = Signal(int, int)   # (siding_wsp, abs_track_idx)
    track_selected = Signal(int)            # (abs_track_idx)
    status_message = Signal(str)

    def __init__(self, station, siding_point_idx: int, wsp: int,
                 selection_mode: bool = False, debug_mode: bool = False, parent=None):
        super().__init__(parent)
        self.station = station
        self.pozycja = siding_point_idx
        self.wsp = wsp
        self.selection_mode = selection_mode
        self.debug_mode = debug_mode

        ppt = station.get_pkt_postojowe()[siding_point_idx]
        self.capacity = ppt[1]
        self.poczatek = station.get_ilosc_postojowych() + ppt[5]
        self.koniec = self.poczatek + self.capacity - 1

        self.tabor_cache = {}
        self.wagons_geometry = []  # per row: list of (x1, x2, wagon_idx)
        self.hover_row = -1

        self.setMouseTracking(True)
        self.setMinimumSize(680, max(1, self.capacity) * self.ROW_HEIGHT + 10)

    def _coord_to_line_num(self, coord: int) -> int:
        if not coord or coord <= 0:
            return 0
        nr = self.station.NrPunktu(coord)
        if nr >= 0:
            return self.station.get_pkt_postojowe()[nr][5] // 10
        return 0

    def _get_origin_name(self, szopa_id: int) -> str:
        if szopa_id < 0:
            return ""
        name = self.station.get_Rozklad().Szopa(szopa_id)
        if name:
            return name
        return "(baza)" if szopa_id == 0 else f"#{szopa_id}"

    def _get_sprite_filename(self, nazwa_idx: int) -> str:
        if nazwa_idx <= 0:
            return ""
        roz = self.station.get_Rozklad()
        if 0 <= nazwa_idx < len(self.station.nazwy_rysunkow) and self.station.nazwy_rysunkow[nazwa_idx]:
            return self.station.nazwy_rysunkow[nazwa_idx]
        if 0 <= nazwa_idx < len(roz.nazwy_rysunkow) and roz.nazwy_rysunkow[nazwa_idx]:
            return roz.nazwy_rysunkow[nazwa_idx]
        return ""

    def _get_tabor_pixmap(self, name: str) -> QPixmap:
        if not name:
            return QPixmap()
        if name in self.tabor_cache:
            return self.tabor_cache[name]
        tabor_dir = os.path.join(_DIALOGS_BASE_DIR, "assets", "tabor")
        for cand in (f"{name}.bmp", f"{name.lower()}.bmp", f"{name}.png"):
            p = os.path.join(tabor_dir, cand)
            if os.path.exists(p):
                img = QImage(p)
                if not img.isNull():
                    img = img.convertToFormat(QImage.Format_ARGB32)
                    bg = img.pixelColor(0, 0)
                    pix = QPixmap.fromImage(img)
                    pix.setMask(pix.createMaskFromColor(bg, Qt.MaskInColor))
                    self.tabor_cache[name] = pix
                    return pix
        return QPixmap()

    def _draw_semaphore(self, painter: QPainter, x: int, y: int, green: bool, enabled: bool):
        # Post
        painter.setPen(QPen(QColor("#78909c"), 2))
        painter.drawLine(x + 12, y + 8, x + 12, y + 40)
        # Head box
        painter.setBrush(QBrush(QColor("#263238")))
        painter.setPen(QPen(QColor("#b0bec5") if enabled else QColor("#455a64"), 1))
        painter.drawRoundedRect(x + 5, y + 6, 14, 26, 3, 3)
        # Top lamp (green = go / moving)
        painter.setBrush(QBrush(QColor("#00e676") if green else QColor("#1b5e20")))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(x + 8, y + 9, 8, 8)
        # Bottom lamp (red/amber = stop / click to dispatch)
        if not enabled:
            bottom_col = QColor("#37474f")
        elif green:
            bottom_col = QColor("#4a0e0e")
        else:
            bottom_col = QColor("#ff5252")
        painter.setBrush(QBrush(bottom_col))
        painter.drawEllipse(x + 8, y + 20, 8, 8)

    def _get_part_number(self, abs_track: int, idx: int, p_idx: int) -> int:
        from core.timetable import PRZYJAZD, ODJAZD
        roz = self.station.get_Rozklad()
        if self.station.CzyZjechac(abs_track, idx):
            return roz.NumerCzesci(p_idx, ODJAZD)
        return roz.NumerCzesci(p_idx, PRZYJAZD)

    def _build_tooltip(self, abs_track: int, idx: int) -> str:
        from core.timetable import NIEOKRESLONA, PRZYJAZD, ODJAZD
        obj = self.station.get_stan_postojowych()[abs_track][idx]
        roz = self.station.get_Rozklad()
        nazwa_idx = obj.Rodzaj()
        fname = self._get_sprite_filename(nazwa_idx)
        przejscia_on = self.station.Przejscia()

        lines = []
        if obj.Typ() >= 3:
            name = roz.NazwaTypu(nazwa_idx) if nazwa_idx > 0 else "Lokomotywa"
            lines.append(f"<b>{name or 'Lokomotywa'}</b>")
            if przejscia_on:
                szopa = self._get_origin_name(obj.Numer())
                if szopa:
                    lines.append(f"Pochodzenie (Szopa): {szopa}")
            lines.append("Stan: sprawna" if obj.Sprawnosc() else "Stan: uszkodzona")
        else:
            p_idx = obj.Rozklad()
            if 0 <= p_idx < roz.get_ilosc_pociagow():
                rodz = roz.Rodzaj(p_idx, NIEOKRESLONA)
                num = roz.Numer(p_idx, NIEOKRESLONA, ODJAZD)
                czesc = self._get_part_number(abs_track, idx, p_idx)
                title = f"{rodz} {num}".strip() or ("EZT" if obj.Typ() in (1, 2) else "Wagon")
                if czesc > 0:
                    title = f"{title} ({czesc})"
                if obj.Typ() in (1, 2):
                    un = roz.NazwaTypu(nazwa_idx)
                    if un:
                        title = f"{un} — {title}"
                lines.append(f"<b>{title}</b>")
                if obj.Typ() in (1, 2) and przejscia_on:
                    szopa = self._get_origin_name(obj.Numer())
                    if szopa:
                        lines.append(f"Pochodzenie (Szopa): {szopa}")
                if czesc > 0:
                    lines.append(f"Kolejność w składzie (od czoła): {czesc}")
                in_l = self._coord_to_line_num(roz.Wjazd(p_idx, NIEOKRESLONA))
                out_l = self._coord_to_line_num(roz.Wyjazd(p_idx, NIEOKRESLONA))
                lines.append(f"Droga wjazdu: {in_l or '-'} | Droga wyjazdu: {out_l or '-'}")
                dep_v = roz.GodzinaRzeczywista(p_idx, NIEOKRESLONA, ODJAZD)
                dep_s = f"{abs(dep_v)//100:02d}:{abs(dep_v)%100:02d}" if dep_v != NIEOKRESLONA else "-"
                arr_v = roz.Godzina(p_idx, NIEOKRESLONA, PRZYJAZD)
                arr_s = f"{abs(arr_v)//100:02d}:{abs(arr_v)%100:02d}" if arr_v != NIEOKRESLONA else "-"
                lines.append(f"Przyjazd: {arr_s} | Odjazd: {dep_s}")
                skad = roz.Skad(p_idx, NIEOKRESLONA)
                dokad = roz.Dokad(p_idx, NIEOKRESLONA)
                if skad or dokad:
                    lines.append(f"Relacja: {skad or '-'} -> {dokad or '-'}")
                delay = roz.Opoznienie(p_idx, NIEOKRESLONA, 0, ODJAZD)
                if delay:
                    lines.append(f"Opóźnienie: {delay:+d} min")
            else:
                lines.append(f"<b>{roz.NazwaTypu(nazwa_idx) or 'Wagon'}</b>")
        if self.debug_mode and fname:
            lines.append(f"Plik: {fname}")
        return "<br>".join(lines)

    def paintEvent(self, event):
        from core.timetable import NIEOKRESLONA, ODJAZD
        painter = QPainter(self)
        try:
            painter.fillRect(self.rect(), QColor("#181820"))
            roz = self.station.get_Rozklad()
            przejscia_on = self.station.Przejscia()
            self.wagons_geometry = [[] for _ in range(self.capacity)]
            max_x = 680

            for row in range(self.capacity):
                abs_track = self.poczatek + row
                y_row = row * self.ROW_HEIGHT + 4

                # Row background & hover highlight
                if self.selection_mode and row == self.hover_row:
                    painter.fillRect(0, y_row, self.width(), self.ROW_HEIGHT - 2, QColor("#263848"))
                elif row % 2 == 1:
                    painter.fillRect(0, y_row, self.width(), self.ROW_HEIGHT - 2, QColor("#1e1e28"))

                # Subtle rail line
                painter.setPen(QPen(QColor("#3a3a4a"), 1))
                painter.drawLine(34, y_row + 43, self.width(), y_row + 43)

                # Track number label
                painter.setPen(QPen(QColor("#78909c"), 1))
                painter.setFont(QFont("Consolas", 8, QFont.Bold))
                painter.drawText(2, y_row + 47, 30, 14, Qt.AlignCenter, f"T{row + 1}")

                # Semaphore icon on left (matching OBocznica.cpp)
                has_train = self.station.get_stan_postojowych()[abs_track][0].Rodzaj() > 0
                is_moving = self.station.CzyRuch(abs_track, 0) if has_train else False
                self._draw_semaphore(painter, 4, y_row, green=is_moving, enabled=has_train)

                x = 36
                if not has_train:
                    painter.setPen(QPen(QColor("#607d8b"), 1))
                    painter.setFont(QFont("Segoe UI", 9))
                    painter.drawText(x + 6, y_row + 18, 120, 20, Qt.AlignLeft, "(tor pusty)")
                    continue

                for i in range(10):  # DLUGOSC_POSTOJOWYCH
                    obj = self.station.get_stan_postojowych()[abs_track][i]
                    nazwa_idx = obj.Rodzaj()
                    if nazwa_idx <= 0:
                        break
                    fname = self._get_sprite_filename(nazwa_idx)
                    pix = self._get_tabor_pixmap(fname)
                    if pix.isNull():
                        w, h = 60, 28
                        painter.setBrush(QBrush(QColor("#5a5a6a")))
                        painter.setPen(QPen(QColor("#90a4ae"), 1))
                        painter.drawRect(x, y_row + 12, w, h)
                    else:
                        w, h = pix.width(), pix.height()
                        painter.drawPixmap(x, y_row + 4, pix)

                    self.wagons_geometry[row].append((x, x + max(w, 24), i))

                    # Text under sprite (y_row + 47 avoids overlapping 41px BMPs)
                    font = QFont("Segoe UI", 8)
                    if not obj.Sprawnosc():
                        painter.setPen(QPen(QColor("#ff5252"), 1))
                    else:
                        painter.setPen(QPen(QColor("#e0e0e0"), 1))
                    if self.station.CzyRuch(abs_track, i):
                        font.setItalic(True)
                    elif obj.Czas():
                        font.setBold(True)
                    painter.setFont(font)

                    if obj.Typ() >= 3:
                        lbl = roz.NazwaTypu(nazwa_idx) or "Lokomotywa"
                        if przejscia_on:
                            sz = self._get_origin_name(obj.Numer())
                            if sz:
                                lbl = f"{lbl} ({sz})"
                    else:
                        p_idx = obj.Rozklad()
                        if 0 <= p_idx < roz.get_ilosc_pociagow():
                            per_c = roz.Peron(p_idx, NIEOKRESLONA, ODJAZD)
                            per_s = f"P{self.station.Peron(per_c)}" if per_c > 0 else "-"
                            num_s = roz.Numer(p_idx, NIEOKRESLONA, ODJAZD)
                            czesc = self._get_part_number(abs_track, i, p_idx)
                            if czesc > 0:
                                num_s = f"{num_s} ({czesc})" if num_s else f"({czesc})"
                            out_l = self._coord_to_line_num(roz.Wyjazd(p_idx, NIEOKRESLONA))
                            g_val = roz.Godzina(p_idx, NIEOKRESLONA, ODJAZD)
                            g_s = f"{abs(g_val)//100:02d}:{abs(g_val)%100:02d}" if g_val != NIEOKRESLONA else ""
                            del_v = roz.Opoznienie(p_idx, NIEOKRESLONA, 0, ODJAZD)
                            del_s = f"+{del_v}" if del_v > 0 else (str(del_v) if del_v < 0 else "")
                            lbl = f"{per_s} {num_s} Wyj:{out_l or '-'} {g_s} {del_s}".strip()
                            if obj.Typ() in (1, 2) and przejscia_on:
                                sz = self._get_origin_name(obj.Numer())
                                if sz:
                                    lbl += f" [{sz}]"
                        else:
                            lbl = roz.NazwaTypu(nazwa_idx) or "Wagon"

                    painter.drawText(x, y_row + 46, max(w + 16, 130), 16, Qt.AlignLeft, lbl)
                    x += max(w, 60)
                    if not obj.Polaczenie():
                        x += 10
                max_x = max(max_x, x + 20)

            if max_x > self.minimumWidth():
                self.setMinimumWidth(max_x)
        finally:
            painter.end()

    def mouseMoveEvent(self, event: QMouseEvent):
        x = int(event.position().x())
        y = int(event.position().y())
        row = (y - 4) // self.ROW_HEIGHT
        if row != self.hover_row:
            self.hover_row = row if 0 <= row < self.capacity else -1
            if self.selection_mode:
                self.update()
        if 0 <= row < self.capacity:
            abs_track = self.poczatek + row
            has_train = self.station.get_stan_postojowych()[abs_track][0].Rodzaj() > 0
            if not self.selection_mode and 0 <= x <= self.SEMAPHORE_W and has_train:
                self.setCursor(Qt.PointingHandCursor)
                QToolTip.showText(
                    event.globalPosition().toPoint(),
                    "Kliknij semafor, aby wybrać skład do wyjazdu z bocznicy",
                    self,
                )
                return
            self.setCursor(Qt.PointingHandCursor if self.selection_mode else Qt.ArrowCursor)
            if row < len(self.wagons_geometry):
                for x1, x2, idx in self.wagons_geometry[row]:
                    if x1 <= x <= x2:
                        QToolTip.showText(event.globalPosition().toPoint(), self._build_tooltip(abs_track, idx), self)
                        return
        else:
            self.setCursor(Qt.ArrowCursor)
        QToolTip.hideText()

    def mousePressEvent(self, event: QMouseEvent):
        x = int(event.position().x())
        y = int(event.position().y())
        row = (y - 4) // self.ROW_HEIGHT
        if not (0 <= row < self.capacity):
            return
        abs_track = self.poczatek + row

        if self.selection_mode:
            self.track_selected.emit(abs_track)
            return

        # Clicking semaphore column dispatches train from this siding track (OBocznica.cpp:139-146)
        if 0 <= x <= self.SEMAPHORE_W:
            if self.station.get_stan_postojowych()[abs_track][0].Rodzaj() > 0:
                self.station.Bocznica(self.pozycja, 0, abs_track)
                self.dispatch_requested.emit(self.wsp, abs_track)
            else:
                self.status_message.emit("Ten tor bocznicy jest pusty.")
            return

        # Clicking a wagon handles coupling/uncoupling (LPM = left side, PPM = right side)
        if row >= len(self.wagons_geometry):
            return
        clicked_idx = -1
        for x1, x2, idx in self.wagons_geometry[row]:
            if x1 <= x <= x2:
                clicked_idx = idx
                break
        if clicked_idx == -1:
            return

        if event.button() == Qt.RightButton:
            msg = self.station.Laczenie(self.wsp, clicked_idx, abs_track)
        elif event.button() == Qt.LeftButton:
            if clicked_idx > 0:
                msg = self.station.Laczenie(self.wsp, clicked_idx - 1, abs_track)
            else:
                msg = "Po lewej stronie nic nie stoi."
        else:
            return
        if msg:
            self.status_message.emit(msg)
        self.update()


class SidingsDialog(QDialog):
    """Graphical port of C++ OBocznica.cpp (TFBocznica)."""

    def __init__(self, station, parent=None, siding_point_idx=None, siding_wsp=None,
                 selection_mode: bool = False, debug_mode: bool = False):
        super().__init__(parent)
        self.station = station
        self.siding_point_idx = siding_point_idx
        self.siding_wsp = siding_wsp
        self.selection_mode = selection_mode
        self.debug_mode = debug_mode
        self.selected_track_idx = -1
        self.dispatched_siding = None  # (wsp, abs_track_idx)
        self.setWindowTitle("Wybór toru docelowego na bocznicy" if selection_mode else "Bocznica — składy i wyjazd")
        self.resize(780, 420)
        self.setStyleSheet("""
            QDialog { background-color: #1e1e24; color: #ffffff; }
            QLabel { color: #b0e0e6; font-family: 'Segoe UI', Arial, sans-serif; font-size: 12px; }
            QPushButton {
                background-color: #3a3a4a; color: #ffffff;
                border: 1px solid #5a5a6a; border-radius: 4px;
                padding: 6px 14px; min-width: 80px;
            }
            QPushButton:hover { background-color: #4a4a5a; border-color: #7a7a8a; }
        """)
        self.init_ui()

    def _make_siding_view(self, b_idx: int, wsp: int) -> QScrollArea:
        canvas = SidingCanvas(
            self.station, b_idx, wsp,
            selection_mode=self.selection_mode,
            debug_mode=self.debug_mode,
            parent=self,
        )
        canvas.dispatch_requested.connect(self._on_dispatch)
        canvas.track_selected.connect(self._on_track_selected)
        canvas.status_message.connect(lambda msg: self.lbl_status.setText(msg))
        scroll = QScrollArea()
        scroll.setWidget(canvas)
        scroll.setWidgetResizable(True)
        return scroll

    def _on_dispatch(self, wsp: int, abs_track: int):
        self.dispatched_siding = (wsp, abs_track)
        self.accept()

    def _on_track_selected(self, abs_track: int):
        self.selected_track_idx = abs_track
        self.accept()

    def init_ui(self):
        layout = QVBoxLayout(self)
        hint = (
            "Kliknij tor docelowy na bocznicy:"
            if self.selection_mode
            else "Kliknij semafor po lewej, aby wybrać skład do wyjazdu. LPM/PPM na wagonie: łączenie/rozłączanie."
        )
        layout.addWidget(QLabel(hint))

        if self.siding_point_idx is not None and 0 <= self.siding_point_idx < len(self.station.get_pkt_postojowe()):
            wsp = self.siding_wsp if self.siding_wsp is not None else self.station.get_pkt_postojowe()[self.siding_point_idx][2]
            layout.addWidget(self._make_siding_view(self.siding_point_idx, wsp))
        else:
            tabs = QTabWidget()
            for i in range(self.station.get_ilosc_postojowych()):
                pkt = self.station.get_pkt_postojowe()[i]
                if pkt[0] == 5:  # BOCZNICA
                    wsp = pkt[2]
                    tabs.addTab(self._make_siding_view(i, wsp), f"Bocznica {pkt[5]}")
            layout.addWidget(tabs)

        self.lbl_status = QLabel("")
        layout.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_close = QPushButton("Anuluj" if self.selection_mode else "Zamknij")
        btn_close.clicked.connect(self.reject if self.selection_mode else self.accept)
        btn_layout.addWidget(btn_close)
        layout.addLayout(btn_layout)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.reject() if self.selection_mode else self.accept()
        else:
            super().keyPressEvent(event)


class NotesDialog(QDialog):
    def __init__(self, notes_text, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Uwagi do stacji i rozkładu")
        self.resize(600, 450)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1e24;
                color: #ffffff;
            }
            QPushButton {
                background-color: #3a3a4a;
                color: #ffffff;
                border: 1px solid #5a5a6a;
                border-radius: 4px;
                padding: 6px 12px;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #4a4a5a;
                border-color: #7a7a8a;
            }
            QTextEdit {
                background-color: #121216;
                color: #e0e0e0;
                border: 1px solid #3a3a4a;
                font-family: Consolas, 'Courier New', monospace;
                font-size: 13px;
                padding: 8px;
            }
        """)
        
        layout = QVBoxLayout(self)
        
        self.text_area = QTextEdit()
        self.text_area.setReadOnly(True)
        self.text_area.setPlainText(notes_text)
        layout.addWidget(self.text_area)
        
        btn_layout = QHBoxLayout()
        btn_close = QPushButton("Zamknij")
        btn_close.clicked.connect(self.accept)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_close)
        layout.addLayout(btn_layout)


class MijankaPermissionDialog(QDialog):
    def __init__(self, train_number, entry_number, entry_wsp, parent=None, is_info_only=False):
        super().__init__(parent)
        self.is_info_only = is_info_only
        self.setWindowTitle("Pozwolenie zajęcia odcinka" if not is_info_only else "Informacja o odcinku")
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        self.resize(650, 400)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1e24;
                color: #ffffff;
            }
            QLabel {
                color: #e0e0e0;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 14px;
            }
            QPushButton {
                color: #ffffff;
                border-radius: 4px;
                padding: 8px 16px;
                font-weight: bold;
                font-size: 13px;
                min-width: 100px;
            }
            QPushButton#allow {
                background-color: #2e7d32;
                border: 1px solid #4caf50;
            }
            QPushButton#allow:hover {
                background-color: #388e3c;
            }
            QPushButton#wait {
                background-color: #c62828;
                border: 1px solid #f44336;
            }
            QPushButton#wait:hover {
                background-color: #d32f2f;
            }
        """)
        
        self.decision = 0 # 0 = wait, 1 = allow (Czekaj/Zezwalam)
        
        layout = QVBoxLayout(self)
        layout.addSpacing(10)
        
        if is_info_only:
            msg = f"<b>Odcinek wjazdowy/wyjazdowy nr {entry_number}</b>"
        else:
            msg = f"Pociąg numer <b>{train_number}</b> czeka na pozwolenie zajęcia odcinka jednotorowego (Wjazd {entry_number})."
            
        lbl = QLabel(msg)
        lbl.setWordWrap(True)
        lbl.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl)
        
        layout.addSpacing(10)
        
        # Table widget to show list of trains
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["Lp.", "Godz", "Rodzaj", "Numer", "Relacja", "Rzeczywista"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setStyleSheet("""
            QTableWidget {
                background-color: #121216;
                color: #ffffff;
                border: 1px solid #3a3a4a;
                gridline-color: #2a2a35;
            }
            QHeaderView::section {
                background-color: #2a2a35;
                color: #00bcd4;
                padding: 4px;
                border: 1px solid #3a3a4a;
                font-weight: bold;
            }
        """)
        layout.addWidget(self.table)
        
        # Populate table using parent.station
        from PySide6.QtWidgets import QSpinBox
        from core.timetable import NIEOKRESLONA, PRZYJAZD, ODJAZD, POWROT_LOKA
        if parent and hasattr(parent, "station"):
            station = parent.station
            punkt = station.NrPunktu(entry_wsp)
            if punkt >= 0:
                ilosc = station.Mijanka(punkt, 0)
                is_wyjazd = (ilosc == -4) # WYJEZDZA = -4
                
                if is_info_only:
                    if is_wyjazd:
                        lbl.setText(f"<b>Odcinek wyjazdowy od wyjazdu nr: {entry_number}</b>")
                    else:
                        lbl.setText(f"<b>Odcinek dojazdowy do wjazdu nr: {entry_number}</b>")
                
                def _fmt_hhmm(val):
                    if isinstance(val, str):
                        return val
                    if val is None or val == NIEOKRESLONA or val < 0:
                        return ""
                    return f"{val // 100:02d}:{val % 100:02d}"

                entries = []
                for i in range(1, 11):  # ROZMIAR_MIJANKI // 3 = 10 segments
                    r = station.Mijanka(punkt, i)
                    if r > -1 and r < station.get_Rozklad().get_ilosc_pociagow():
                        entries.append((i, r))
                self.table.setRowCount(len(entries))
                
                for curr_row, (seg_num, r) in enumerate(entries):
                    self.table.setItem(curr_row, 0, QTableWidgetItem(f"{seg_num}."))
                    if is_wyjazd:
                        godz = _fmt_hhmm(station.get_Rozklad().Godzina(r, NIEOKRESLONA, ODJAZD))
                        num = station.get_Rozklad().Numer(r, NIEOKRESLONA, ODJAZD)
                        self.table.setItem(curr_row, 1, QTableWidgetItem(godz))
                        self.table.setItem(curr_row, 2, QTableWidgetItem("Odjazd"))
                        self.table.setItem(curr_row, 3, QTableWidgetItem(str(num)))
                        self.table.setItem(curr_row, 4, QTableWidgetItem("-"))
                        self.table.setItem(curr_row, 5, QTableWidgetItem(godz))
                    else:
                        godz = _fmt_hhmm(station.get_Rozklad().Godzina(r, NIEOKRESLONA, PRZYJAZD))
                        rodz = station.get_Rozklad().Rodzaj(r, NIEOKRESLONA)
                        num = station.get_Rozklad().Numer(r, NIEOKRESLONA, PRZYJAZD)
                        
                        skad = ""
                        dokad = ""
                        if station.get_Rozklad().TypPociagu(r, NIEOKRESLONA) != POWROT_LOKA:
                            skad = station.get_Rozklad().Skad(r, NIEOKRESLONA)
                            dokad = station.get_Rozklad().Dokad(r, NIEOKRESLONA)
                            
                        relacja = f"{skad} -> {dokad}" if (skad or dokad) else "-"
                        godz_rzecz = _fmt_hhmm(station.get_Rozklad().GodzinaRzeczywista(r, NIEOKRESLONA, PRZYJAZD))
                        
                        self.table.setItem(curr_row, 1, QTableWidgetItem(godz))
                        self.table.setItem(curr_row, 2, QTableWidgetItem(str(rodz)))
                        self.table.setItem(curr_row, 3, QTableWidgetItem(str(num)))
                        self.table.setItem(curr_row, 4, QTableWidgetItem(relacja))
                        self.table.setItem(curr_row, 5, QTableWidgetItem(godz_rzecz))
        
        layout.addSpacing(10)
        
        btn_layout = QHBoxLayout()
        if is_info_only:
            btn_close = QPushButton("Zamknij")
            btn_close.setObjectName("allow")
            btn_close.clicked.connect(self.accept)
            btn_layout.addStretch()
            btn_layout.addWidget(btn_close)
            btn_layout.addStretch()
        else:
            btn_allow = QPushButton("Zezwalam")
            btn_allow.setObjectName("allow")
            btn_allow.clicked.connect(self.allow_entry)
            
            btn_wait = QPushButton("Czekaj")
            btn_wait.setObjectName("wait")
            btn_wait.clicked.connect(self.wait_entry)

            self.spin_wait = QSpinBox()
            self.spin_wait.setRange(1, 99)
            self.spin_wait.setValue(1)
            self.spin_wait.setSuffix(" min")
            self.spin_wait.setStyleSheet("background-color: #121216; color: #ffffff; padding: 6px; border: 1px solid #5a5a6a;")
            
            btn_layout.addStretch()
            btn_layout.addWidget(btn_allow)
            btn_layout.addSpacing(12)
            btn_layout.addWidget(btn_wait)
            btn_layout.addWidget(self.spin_wait)
            btn_layout.addStretch()
            
        layout.addLayout(btn_layout)
        layout.addSpacing(10)

    def allow_entry(self):
        self.decision = 0 # In logic: 0 = Zezwalam (wjazd)
        self.accept()

    def wait_entry(self):
        self.decision = self.spin_wait.value() if hasattr(self, "spin_wait") else 1
        self.accept()


class SidingTrackSelectionDialog(SidingsDialog):
    """Graphical siding target track picker (compatibility wrapper over SidingsDialog)."""

    def __init__(self, station, siding_point_idx, parent=None, debug_mode: bool = False):
        super().__init__(
            station,
            parent=parent,
            siding_point_idx=siding_point_idx,
            selection_mode=True,
            debug_mode=debug_mode,
        )

