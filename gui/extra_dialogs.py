import os
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QCheckBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QScrollArea, QWidget,
    QFileDialog
)
from PySide6.QtGui import QColor, QFont, QPixmap, QImage
from PySide6.QtCore import Qt

from core.station import WJAZD, WYJAZD, WJAZD_WYJAZD
from core.timetable import NIEOKRESLONA, PRZYJAZD, ODJAZD, POWROT_LOKA

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DIALOG_STYLE = """
    QDialog { background-color: #1e1e24; color: #ffffff; }
    QLabel { color: #e0e0e0; font-family: 'Segoe UI', Arial, sans-serif; }
    QCheckBox { color: #e0e0e0; spacing: 8px; }
    QPushButton {
        background-color: #3a3a4a; color: #ffffff;
        border: 1px solid #5a5a6a; border-radius: 4px;
        padding: 6px 14px; min-width: 80px;
    }
    QPushButton:hover { background-color: #4a4a5a; border-color: #7a7a8a; }
    QTableWidget {
        background-color: #121216; color: #ffffff;
        border: 1px solid #3a3a4a; gridline-color: #2a2a35;
    }
    QHeaderView::section {
        background-color: #2a2a35; color: #00e5ff;
        padding: 4px; border: 1px solid #3a3a4a; font-weight: bold;
    }
"""


def _fmt_hhmm(val) -> str:
    if isinstance(val, str):
        return val
    if val is None or val == NIEOKRESLONA:
        return ""
    sign = "-" if val < 0 else ""
    v = abs(int(val))
    return f"{sign}{v // 100:02d}:{v % 100:02d}"


def _coord_to_line(station, coord: int) -> str:
    if not coord or coord <= 0:
        return ""
    nr = station.NrPunktu(coord)
    if nr >= 0:
        return str(station.get_pkt_postojowe()[nr][5] // 10)
    return ""


class StartGameDialog(QDialog):
    """Port of C++ Poczatek.cpp (welcome / game mode selection dialog)."""

    def __init__(self, station, has_notes: bool = False, on_notes=None, parent=None):
        super().__init__(parent)
        self.station = station
        self.on_notes = on_notes
        self.setWindowTitle("Rozpoczęcie gry")
        self.resize(420, 230)
        self.setStyleSheet(DIALOG_STYLE)

        layout = QVBoxLayout(self)
        st_name = station.get_Rozklad().Skad(NIEOKRESLONA, NIEOKRESLONA) or station.nazwa_pliku_stacji
        lbl = QLabel(f"<b>Stacja:</b> {st_name}")
        lbl.setFont(QFont("Segoe UI", 12))
        layout.addWidget(lbl)

        self.cb_szopa = QCheckBox("Uwzględniaj pochodzenie lokomotyw")
        self.cb_szopa.setChecked(station.Przejscia())
        layout.addWidget(self.cb_szopa)

        self.cb_testowa = QCheckBox("Gra testowa (bez punktów karnych i opóźnień)")
        self.cb_testowa.setChecked(station.CzyGraTestowa())
        layout.addWidget(self.cb_testowa)

        self.cb_podglad = QCheckBox("Podgląd całych składów dostępny")
        self.cb_podglad.setChecked(station.get_Rozklad().czy_podglad())
        self.cb_podglad.setEnabled(False)
        layout.addWidget(self.cb_podglad)

        layout.addStretch()
        btn_layout = QHBoxLayout()
        btn_notes = QPushButton("Uwagi")
        btn_notes.setEnabled(has_notes)
        if on_notes:
            btn_notes.clicked.connect(on_notes)
        btn_ok = QPushButton("Rozpocznij")
        btn_ok.clicked.connect(self._apply_and_accept)
        btn_layout.addWidget(btn_notes)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_ok)
        layout.addLayout(btn_layout)

    def _apply_and_accept(self):
        self.station.Przejscia(1 if self.cb_szopa.isChecked() else 0)
        self.station.GraTestowa(self.cb_testowa.isChecked())
        self.accept()


class FullTimetableDialog(QDialog):
    """Port of C++ ORozklad.cpp (full scrollable arrival/departure timetable)."""

    def __init__(self, station, mode: int, max_rows: int = 0, parent=None):
        super().__init__(parent)
        self.station = station
        self.mode = mode
        self.max_rows = max_rows
        is_arr = (mode == PRZYJAZD)
        self.setWindowTitle("Pełny rozkład jazdy — Przyjazdy" if is_arr else "Pełny rozkład jazdy — Odjazdy")
        self.resize(980, 600)
        self.setStyleSheet(DIALOG_STYLE)

        layout = QVBoxLayout(self)
        headers = (
            ["Wj.", "Godz.", "+/-", "Pr.", "Rodz.", "Numer", "Nazwa", "Skąd", "Dokąd", "Odj.", "W.", "Lok. (Szopa)"]
            if is_arr
            else ["W.", "Godz.", "+/-", "Pr.", "Rodz.", "Numer", "Nazwa", "Skąd", "Dokąd", "Lok. (Szopa)"]
        )
        self.table = QTableWidget(0, len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.verticalHeader().setDefaultSectionSize(20)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)

        btn_layout = QHBoxLayout()
        btn_save = QPushButton("Zapisz BMP (D)")
        btn_save.clicked.connect(self._export_bmp)
        btn_close = QPushButton("Zamknij (ESC)")
        btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(btn_save)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_close)
        layout.addLayout(btn_layout)

        self._populate()

    def _populate(self):
        roz = self.station.get_Rozklad()
        is_arr = (self.mode == PRZYJAZD)
        count = roz.get_ilosc_pociagow()
        if self.max_rows > 0:
            count = min(count, self.max_rows)
        przejscia_on = self.station.Przejscia()

        row = 0
        for i in range(count):
            if not is_arr and roz.TypPociagu(i, ODJAZD) == POWROT_LOKA:
                continue

            self.table.insertRow(row)
            loco_str = self.station.Lok(i, self.mode)
            szopa_idx = roz.Szopa(i, self.mode)
            if isinstance(szopa_idx, int) and szopa_idx >= 0:
                szopa_name = roz.Szopa(szopa_idx)
                if szopa_name:
                    loco_str = f"{loco_str} ({szopa_name})"
            elif isinstance(szopa_idx, int) and szopa_idx < -1000:
                s1 = roz.Szopa((-szopa_idx) // 1000)
                s2 = roz.Szopa((-szopa_idx) % 1000)
                if s1 or s2:
                    loco_str = f"{loco_str} ({s1}+{s2})"

            delay = roz.Opoznienie(i, self.mode)
            delay_str = f"+{delay}" if delay > 0 else (str(delay) if delay < 0 else "")
            peron_code = roz.Peron(i, self.mode, self.mode)
            peron = self.station.Peron(peron_code) if peron_code > 0 else "-"

            if is_arr:
                vals = [
                    _coord_to_line(self.station, roz.Wjazd(i, PRZYJAZD)),
                    _fmt_hhmm(roz.Godzina(i, PRZYJAZD, PRZYJAZD)),
                    delay_str,
                    peron,
                    roz.Rodzaj(i, PRZYJAZD),
                    roz.Numer(i, PRZYJAZD, PRZYJAZD),
                    roz.get_nazwa_pociagu(i, PRZYJAZD, PRZYJAZD),
                    roz.Skad(i, PRZYJAZD),
                    roz.Dokad(i, PRZYJAZD),
                    _fmt_hhmm(roz.Godzina(i, PRZYJAZD, ODJAZD)),
                    _coord_to_line(self.station, roz.Wyjazd(i, PRZYJAZD)),
                    loco_str,
                ]
            else:
                vals = [
                    _coord_to_line(self.station, roz.Wyjazd(i, ODJAZD)),
                    _fmt_hhmm(roz.Godzina(i, ODJAZD, ODJAZD)),
                    delay_str,
                    peron,
                    roz.Rodzaj(i, ODJAZD),
                    roz.Numer(i, ODJAZD, ODJAZD),
                    roz.get_nazwa_pociagu(i, ODJAZD, ODJAZD),
                    roz.Skad(i, ODJAZD),
                    roz.Dokad(i, ODJAZD),
                    loco_str,
                ]

            loco_change = False
            try:
                loco_change = roz.czy_zmiana_loka(i, self.mode, przejscia_on)
            except Exception:
                pass
            fg = QColor("#00e676") if loco_change else QColor("#ffffff")

            for c, val in enumerate(vals):
                item = QTableWidgetItem(str(val))
                item.setForeground(fg)
                self.table.setItem(row, c, item)
            row += 1

    def _export_bmp(self):
        default_name = f"{self.windowTitle()}.bmp"
        path, _ = QFileDialog.getSaveFileName(self, "Zapisz rozkład jako BMP", default_name, "BMP (*.bmp)")
        if path:
            self.table.grab().save(path, "BMP")

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Escape, Qt.Key_Space):
            self.accept()
        elif event.key() == Qt.Key_D:
            self._export_bmp()
        else:
            super().keyPressEvent(event)


class EntriesExitsDialog(QDialog):
    """Port of C++ WjazdWyjazd.cpp."""

    def __init__(self, station, parent=None):
        super().__init__(parent)
        self.station = station
        self.setWindowTitle("Wjazdy i wyjazdy")
        self.resize(540, 380)
        self.setStyleSheet(DIALOG_STYLE)

        layout = QVBoxLayout(self)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Nr", "Typ", "Wyprzedzenie (min)", "Odstęp (min)", "Mijanka (min)"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table)

        type_names = {WJAZD: "Wjazd", WYJAZD: "Wyjazd", WJAZD_WYJAZD: "Wjazd / Wyjazd"}
        row = 0
        for i in range(station.get_ilosc_postojowych()):
            pkt = station.get_pkt_postojowe()[i]
            if pkt[0] in type_names:
                self.table.insertRow(row)
                self.table.setItem(row, 0, QTableWidgetItem(str(pkt[5] // 10)))
                self.table.setItem(row, 1, QTableWidgetItem(type_names[pkt[0]]))
                self.table.setItem(row, 2, QTableWidgetItem(str(pkt[1] // 100)))
                self.table.setItem(row, 3, QTableWidgetItem(str(pkt[1] % 100)))
                self.table.setItem(row, 4, QTableWidgetItem(str(pkt[3])))
                row += 1

        btn_close = QPushButton("Zamknij")
        btn_close.clicked.connect(self.accept)
        btn_l = QHBoxLayout()
        btn_l.addStretch()
        btn_l.addWidget(btn_close)
        layout.addLayout(btn_l)


class FullConsistPreviewDialog(QDialog):
    """Port of C++ Podglad.cpp (full consist preview popup)."""

    def __init__(self, station, point_coord: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Podgląd pełnego składu")
        self.resize(780, 220)
        self.setStyleSheet(DIALOG_STYLE)

        layout = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        h = QHBoxLayout(content)
        h.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        nr = station.NrPunktu(point_coord)
        roz = station.get_Rozklad()
        tabor_dir = os.path.join(BASE_DIR, "assets", "tabor")

        if nr >= 0:
            for j in range(10):
                obj = station.stan_postojowych[nr][j]
                if obj.Rodzaj() <= 0:
                    break
                p_idx = obj.Rozklad()
                if obj.Typ() < 3 and 0 <= p_idx < roz.get_ilosc_pociagow():
                    sklad = roz.get_podglad(p_idx)
                    ids = [w_id for w_id in sklad if w_id > 0]
                else:
                    ids = [obj.Rodzaj()]
                for w_id in ids:
                    fname = roz.nazwy_rysunkow[w_id] if 0 <= w_id < len(roz.nazwy_rysunkow) else ""
                    lbl = QLabel()
                    path = os.path.join(tabor_dir, fname + ".bmp") if fname else ""
                    if path and os.path.exists(path):
                        img = QImage(path)
                        if not img.isNull():
                            img = img.convertToFormat(QImage.Format_ARGB32)
                            bg = img.pixelColor(0, 0)
                            pix = QPixmap.fromImage(img)
                            mask = pix.createMaskFromColor(bg, Qt.MaskInColor)
                            pix.setMask(mask)
                            lbl.setPixmap(pix)
                        else:
                            lbl.setText(roz.NazwaTypu(w_id) or "Wagon")
                            lbl.setStyleSheet("border: 1px solid #5a5a6a; padding: 6px;")
                    else:
                        lbl.setText(roz.NazwaTypu(w_id) or fname or "Wagon")
                        lbl.setStyleSheet("border: 1px solid #5a5a6a; padding: 6px;")
                    h.addWidget(lbl)
        h.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll)

        btn_close = QPushButton("Zamknij (ESC/Spacja)")
        btn_close.clicked.connect(self.accept)
        btn_l = QHBoxLayout()
        btn_l.addStretch()
        btn_l.addWidget(btn_close)
        layout.addLayout(btn_l)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Escape, Qt.Key_Space):
            self.accept()
        else:
            super().keyPressEvent(event)


class AboutDialog(QDialog):
    """Port of C++ OProgramie.cpp."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("O programie")
        self.resize(420, 220)
        self.setStyleSheet(DIALOG_STYLE)

        layout = QVBoxLayout(self)
        title = QLabel("<h2>Kolejarz Python (port v1.77)</h2>")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        info = QLabel(
            "Port symulatora ruchu kolejowego <b>Kolejarz v. 1.77</b>.<br>"
            "Autorzy oryginału C++: Piotr Fulmański, Paweł Jóźwicki.<br><br>"
            "Obsługuje oryginalne pliki stacji (*.stc), rozkładów (*.roz)<br>"
            "oraz grafiki taboru i torów."
        )
        info.setAlignment(Qt.AlignCenter)
        info.setWordWrap(True)
        layout.addWidget(info)

        btn_close = QPushButton("Zamknij")
        btn_close.clicked.connect(self.accept)
        btn_l = QHBoxLayout()
        btn_l.addStretch()
        btn_l.addWidget(btn_close)
        btn_l.addStretch()
        layout.addLayout(btn_l)
