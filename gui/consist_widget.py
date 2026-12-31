import os
from typing import Optional
from PySide6.QtWidgets import QWidget, QToolTip
from PySide6.QtGui import QPainter, QPixmap, QColor, QFont, QPen, QBrush, QImage, QMouseEvent
from PySide6.QtCore import Qt, QRect, QPoint, Signal

from core.station import Station, WJAZD, WJAZD_WYJAZD
from core.timetable import (
    NIEOKRESLONA, PRZYJAZD, ODJAZD, JEST, WJEZDZA, CZEKA_NA_WJAZD, CZEKA_NA_WYJAZD
)
from core.train_object import TrainObject

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def format_hhmm(val: int) -> str:
    if isinstance(val, str):
        return val
    if val is None or val == NIEOKRESLONA:
        return ""
    sign = "-" if val < 0 else ""
    v = abs(int(val))
    return f"{sign}{v // 100:02d}:{v % 100:02d}"


class TrainConsistWidget(QWidget):
    # Signals for coupling changes
    consist_changed = Signal()
    status_message = Signal(str)

    def __init__(self, station: Station, parent=None, debug_mode: bool = False):
        super().__init__(parent)
        self.station = station
        self.debug_mode = debug_mode
        self.selected_point: Optional[int] = None  # Coordinate (y*100 + x) of selected track cell

        self.tabor_cache = {}
        self.wagons_geometry = []  # List of tuples: (start_x, end_x, wagon_idx)

        # Color styling
        self.color_bg = QColor("#22222b")
        self.color_text = QColor("#e0e0e0")

        self.setFixedHeight(155)
        self.setMouseTracking(True)

    def select_point(self, point: Optional[int]):
        self.selected_point = point
        self.wagons_geometry = []
        self.update()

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
        rozklad = self.station.get_Rozklad()
        name = rozklad.Szopa(szopa_id)
        if name:
            return name
        return "(baza)" if szopa_id == 0 else f"#{szopa_id}"

    def _get_sprite_filename(self, nazwa_idx: int) -> str:
        if nazwa_idx <= 0:
            return ""
        rozklad = self.station.get_Rozklad()
        if 0 <= nazwa_idx < len(self.station.nazwy_rysunkow) and self.station.nazwy_rysunkow[nazwa_idx]:
            return self.station.nazwy_rysunkow[nazwa_idx]
        if 0 <= nazwa_idx < len(rozklad.nazwy_rysunkow) and rozklad.nazwy_rysunkow[nazwa_idx]:
            return rozklad.nazwy_rysunkow[nazwa_idx]
        return ""

    def get_transparent_tabor(self, name: str) -> QPixmap:
        if not name:
            return QPixmap()

        if name in self.tabor_cache:
            return self.tabor_cache[name]

        tabor_dir = os.path.join(BASE_DIR, "assets", "tabor")
        candidates = [
            os.path.join(tabor_dir, name + ".bmp"),
            os.path.join(tabor_dir, name.lower() + ".bmp"),
            os.path.join(tabor_dir, name + ".png"),
        ]
        bmp_path = next((p for p in candidates if os.path.exists(p)), None)
        if not bmp_path:
            return QPixmap()

        image = QImage(bmp_path)
        if image.isNull():
            return QPixmap()

        image = image.convertToFormat(QImage.Format_ARGB32)
        bg = image.pixelColor(0, 0)
        pixmap = QPixmap.fromImage(image)
        mask = pixmap.createMaskFromColor(bg, Qt.MaskInColor)
        pixmap.setMask(mask)

        self.tabor_cache[name] = pixmap
        return pixmap

    def _get_part_number(self, nr: int, idx: int, p_idx: int, czy_wjezdza: bool) -> int:
        rozklad = self.station.get_Rozklad()
        if self.station.CzyZjechac(nr, idx):
            return rozklad.NumerCzesci(p_idx, PRZYJAZD if czy_wjezdza else ODJAZD)
        return rozklad.NumerCzesci(p_idx, PRZYJAZD)

    def _build_tooltip(self, nr: int, idx: int) -> str:
        obj = self.station.stan_postojowych[nr][idx]
        rozklad = self.station.get_Rozklad()
        nazwa_idx = obj.Rodzaj()
        filename = self._get_sprite_filename(nazwa_idx)
        przejscia_on = self.station.Przejscia()
        p_type = self.station.CzyPunkt(self.selected_point) if self.selected_point is not None else 0

        lines = []
        if obj.Typ() >= 3:
            loco_name = rozklad.NazwaTypu(nazwa_idx) if nazwa_idx > 0 else "Lokomotywa"
            lines.append(f"<b>{loco_name or 'Lokomotywa'}</b>")
            if przejscia_on:
                szopa = self._get_origin_name(obj.Numer())
                if szopa:
                    lines.append(f"Pochodzenie (Szopa): {szopa}")
            lines.append("Stan: sprawna" if obj.Sprawnosc() else "Stan: uszkodzona")
        else:
            p_idx = obj.Rozklad()
            if 0 <= p_idx < rozklad.get_ilosc_pociagow():
                status = rozklad.Stan(p_idx, NIEOKRESLONA)
                czy_wjezdza = (p_type in (WJAZD, WJAZD_WYJAZD)) and (status in (WJEZDZA, JEST))
                dir_flag = PRZYJAZD if czy_wjezdza else ODJAZD

                rodz = rozklad.Rodzaj(p_idx, NIEOKRESLONA)
                num = rozklad.Numer(p_idx, NIEOKRESLONA, dir_flag)
                czesc = self._get_part_number(nr, idx, p_idx, czy_wjezdza)
                title = f"{rodz} {num}".strip() or ("EZT" if obj.Typ() in (1, 2) else "Wagon")
                if czesc > 0:
                    title = f"{title} ({czesc})"
                if obj.Typ() in (1, 2):
                    unit_name = rozklad.NazwaTypu(nazwa_idx)
                    if unit_name:
                        title = f"{unit_name} — {title}"
                lines.append(f"<b>{title}</b>")

                if obj.Typ() in (1, 2) and przejscia_on:
                    szopa = self._get_origin_name(obj.Numer())
                    if szopa:
                        lines.append(f"Pochodzenie (Szopa): {szopa}")

                if czesc > 0:
                    lines.append(f"Kolejność w składzie (od czoła): {czesc}")

                in_line = self._coord_to_line_num(rozklad.Wjazd(p_idx, NIEOKRESLONA))
                out_line = self._coord_to_line_num(rozklad.Wyjazd(p_idx, NIEOKRESLONA))
                lines.append(f"Droga wjazdu: {in_line or '-'} | Droga wyjazdu: {out_line or '-'}")

                arr_t = format_hhmm(rozklad.Godzina(p_idx, NIEOKRESLONA, PRZYJAZD))
                dep_t = format_hhmm(rozklad.Godzina(p_idx, NIEOKRESLONA, ODJAZD))
                lines.append(f"Przyjazd: {arr_t or '-'} | Odjazd: {dep_t or '-'}")

                skad = rozklad.Skad(p_idx, NIEOKRESLONA)
                dokad = rozklad.Dokad(p_idx, NIEOKRESLONA)
                if skad or dokad:
                    lines.append(f"Relacja: {skad or '-'} -> {dokad or '-'}")

                delay = rozklad.Opoznienie(p_idx, NIEOKRESLONA, 0, PRZYJAZD)
                if delay:
                    lines.append(f"Opóźnienie: {delay:+d} min")
            else:
                type_name = rozklad.NazwaTypu(nazwa_idx) if nazwa_idx > 0 else "Wagon"
                lines.append(f"<b>{type_name or 'Wagon'}</b>")

        if self.debug_mode and filename:
            lines.append(f"Plik: {filename}")
        return "<br>".join(lines)

    def mouseMoveEvent(self, event: QMouseEvent):
        if not self.selected_point:
            return
        nr = self.station.NrPunktu(self.selected_point)
        if nr == -1:
            return
        x = int(event.position().x())
        y = int(event.position().y())
        if 0 <= y <= 145:
            for start_x, end_x, idx in self.wagons_geometry:
                if start_x <= x <= end_x:
                    QToolTip.showText(event.globalPosition().toPoint(), self._build_tooltip(nr, idx), self)
                    return
        QToolTip.hideText()

    def mousePressEvent(self, event: QMouseEvent):
        if not self.selected_point:
            return

        nr = self.station.NrPunktu(self.selected_point)
        if nr == -1:
            return

        x = int(event.position().x())
        y = int(event.position().y())

        # Handle clicks in the wagon graphic area (top 48 pixels, covering 41px sprites at y=5)
        if not (0 < y < 48):
            return

        clicked_idx = -1
        for start_x, end_x, idx in self.wagons_geometry:
            if start_x <= x <= end_x:
                clicked_idx = idx
                break

        if clicked_idx == -1:
            return

        decision_str = ""
        if event.button() == Qt.LeftButton:
            if clicked_idx > 0:
                decision_str = self.station.Laczenie(self.selected_point, clicked_idx - 1)
            else:
                decision_str = "Po lewej stronie nic nie stoi."
        elif event.button() == Qt.RightButton:
            decision_str = self.station.Laczenie(self.selected_point, clicked_idx)

        if decision_str:
            self.status_message.emit(decision_str)

        self.consist_changed.emit()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        try:
            painter.fillRect(self.rect(), self.color_bg)

            if not self.selected_point:
                painter.setPen(QPen(QColor("#888899"), 1))
                painter.setFont(QFont("Segoe UI", 11, QFont.Bold))
                painter.drawText(self.rect(), Qt.AlignCenter, "Wybierz tor z pociągiem na planszy (PPM), aby zobaczyć skład")
                return

            nr = self.station.NrPunktu(self.selected_point)
            if nr == -1:
                return

            p_type = self.station.CzyPunkt(self.selected_point)
            rozklad = self.station.get_Rozklad()
            przejscia_on = self.station.Przejscia()

            self.wagons_geometry = []
            poz = 10

            for i in range(10):  # DLUGOSC_POSTOJOWYCH
                obj = self.station.stan_postojowych[nr][i]
                nazwa_idx = obj.Rodzaj()
                if nazwa_idx <= 0:
                    break

                filename = self._get_sprite_filename(nazwa_idx)
                pix = self.get_transparent_tabor(filename)
                if pix.isNull():
                    w, h = 60, 24
                    painter.setBrush(QBrush(QColor("#5a5a6a")))
                    painter.setPen(QPen(QColor("#8a8a9a"), 1))
                    painter.drawRect(poz, 5, w, h)
                    if self.debug_mode:
                        painter.setPen(QPen(QColor("#ffffff"), 1))
                        painter.setFont(QFont("Consolas", 7))
                        painter.drawText(poz, 5, w, h, Qt.AlignCenter, filename or "Wagon")
                else:
                    w, h = pix.width(), pix.height()
                    painter.drawPixmap(poz, 5, pix)

                draw_w = max(w, 60)
                self.wagons_geometry.append((poz, poz + draw_w, i))

                font = QFont("Segoe UI", 8)
                is_functional = obj.Sprawnosc()
                is_ruch = self.station.CzyRuch(nr, i)
                is_czas = obj.Czas()

                if not is_functional:
                    painter.setPen(QPen(QColor("#f44336"), 1))
                elif not self.station.CzyZjechac(nr, i):
                    painter.setPen(QPen(QColor("#4caf50"), 1))
                else:
                    painter.setPen(QPen(self.color_text, 1))

                if is_ruch:
                    font.setItalic(True)
                elif is_czas:
                    font.setBold(True)
                painter.setFont(font)

                rodzaj_skladu = obj.Typ()
                lbl_top = ""
                lbl_sched = ""
                lbl_from = ""
                lbl_to = ""
                lbl_origin = ""

                if rodzaj_skladu >= 3:
                    lbl_top = rozklad.NazwaTypu(nazwa_idx) or "Lokomotywa"
                    if przejscia_on:
                        szopa = self._get_origin_name(obj.Numer())
                        if szopa:
                            lbl_origin = f"Szopa: {szopa}"
                else:
                    p_idx = obj.Rozklad()
                    if 0 <= p_idx < rozklad.get_ilosc_pociagow():
                        status = rozklad.Stan(p_idx, NIEOKRESLONA)
                        czy_wjezdza = (p_type in (WJAZD, WJAZD_WYJAZD)) and (status in (WJEZDZA, JEST))
                        dir_flag = PRZYJAZD if czy_wjezdza else ODJAZD

                        peron_code = rozklad.Peron(p_idx, NIEOKRESLONA, dir_flag)
                        peron_str = f"P{self.station.Peron(peron_code)}" if peron_code > 0 else "-"
                        train_num = rozklad.Numer(p_idx, NIEOKRESLONA, dir_flag)
                        czesc = self._get_part_number(nr, i, p_idx, czy_wjezdza)
                        lbl_top = f"{peron_str} {train_num}".strip()
                        if czesc > 0:
                            lbl_top += f" ({czesc})"

                        in_line = self._coord_to_line_num(rozklad.Wjazd(p_idx, NIEOKRESLONA))
                        out_line = self._coord_to_line_num(rozklad.Wyjazd(p_idx, NIEOKRESLONA))
                        sched_time = format_hhmm(rozklad.Godzina(p_idx, NIEOKRESLONA, dir_flag))
                        lbl_sched = f"Wj:{in_line or '-'} Wyj:{out_line or '-'} {sched_time}"

                        # Use 4-arg GETTER (never 3-arg setter!)
                        delay_mins = rozklad.Opoznienie(p_idx, NIEOKRESLONA, 0, dir_flag)
                        if delay_mins > 0:
                            lbl_sched += f" (+{delay_mins})"

                        from_st = rozklad.Skad(p_idx, NIEOKRESLONA)
                        to_st = rozklad.Dokad(p_idx, NIEOKRESLONA)
                        lbl_from = f"z: {from_st}" if from_st else ""
                        lbl_to = f"do: {to_st}" if to_st else ""

                        if rodzaj_skladu in (1, 2) and przejscia_on:
                            szopa = self._get_origin_name(obj.Numer())
                            if szopa:
                                lbl_origin = f"Szopa: {szopa}"

                text_w = max(w + 8, 130)
                if lbl_top:
                    painter.drawText(poz, 49, text_w, 15, Qt.AlignLeft, lbl_top)
                if lbl_sched:
                    painter.drawText(poz, 64, text_w, 15, Qt.AlignLeft, lbl_sched)
                if lbl_from:
                    painter.drawText(poz, 79, text_w, 15, Qt.AlignLeft, lbl_from)
                if lbl_to:
                    painter.drawText(poz, 94, text_w, 15, Qt.AlignLeft, lbl_to)
                if lbl_origin:
                    painter.drawText(poz, 109, text_w, 15, Qt.AlignLeft, lbl_origin)
                if self.debug_mode and filename:
                    painter.setPen(QPen(QColor("#90a4ae"), 1))
                    painter.setFont(QFont("Consolas", 7))
                    painter.drawText(poz, 124, text_w, 15, Qt.AlignLeft, filename)

                poz += draw_w
                if not obj.Polaczenie():
                    poz += 10  # C++ uncoupled gap
        finally:
            painter.end()
