import os
import time
from typing import Tuple, Optional, Dict
from PySide6.QtWidgets import QWidget
from PySide6.QtGui import (
    QPainter, QPixmap, QColor, QFont, QPen, QBrush, QImage, QMouseEvent
)
from PySide6.QtCore import Qt, QRect, QPoint, QSize, Signal

from core.station import (
    Station, POLE_WOLNE, POLE_ZAREZERWOWANE, POLE_ZAJETE, WYBOR_TRASY, WYBOR_TRASY_POCIAG
)
from core.timetable import (
    PODMIEJSKI, OSOBOWY, POSPIESZNY, KWALIFIKOWANY, TOWAROWY, SPECJALNY
)

POLISH_ALPHABET = [
    "", # 0-indexed padding
    "A", "Ą", "B", "C", "Ć", "D", "E", "Ę", "F", "G", "H", "I", "J", "K", "L", "Ł", 
    "M", "N", "Ń", "O", "Ó", "P", "Q", "R", "S", "Ś", "T", "U", "V", "W", "X", "Y", 
    "Z", "Ź", "Ż"
]

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class StationCanvas(QWidget):
    # Signal emitted when a cell is clicked: (row, col, button)
    cell_clicked = Signal(int, int, Qt.MouseButton)

    def __init__(self, station: Station, parent=None):
        super().__init__(parent)
        self.station = station
        self.main_window = parent
        self.zoom_factor = 1.0  # Cell size will be 14 * zoom_factor (native 1:1 pixel art)
        self.cell_size = int(14 * self.zoom_factor)
        self.fit_mode = False
        
        self.tiles_cache: Dict[str, QPixmap] = {}
        self.scaled_tiles_cache: Dict[Tuple[str, int], QPixmap] = {}
        self.background_image: Optional[QPixmap] = None
        self.show_background = True
        
        # Colors (can be overridden by options) - C++ default is clWhite (#FFFFFF)
        self.color_schemat = QColor("#FFFFFF")
        
        # Smooth transition tracking for trains
        # Key: (postojowe_idx, slot_idx) -> Dict of transition details
        # Value: { "prev_coord": int, "curr_coord": int, "start_time": float }
        self.train_transitions: Dict[Tuple[int, int], dict] = {}
        self.offset_x = 0
        self.offset_y = 0
        self.tick_duration = 0.1  # default 100ms, updated on each tick
        self.last_tick_time = 0.0
        
        self.load_resources()
        self.setMouseTracking(True)

    def recalc_cell_size(self):
        width = self.station.get_szerokosc()
        height = self.station.get_wysokosc()
        if width > 0 and height > 0:
            if self.fit_mode:
                parent_w = self.parent().width() if self.parent() else self.width()
                parent_h = self.parent().height() if self.parent() else self.height()
                cell_w = max(1, parent_w - 20) / width
                cell_h = max(1, parent_h - 20) / height
                new_size = int(max(8, min(cell_w, cell_h)))
                if new_size != self.cell_size:
                    self.cell_size = new_size
                    self.scaled_tiles_cache.clear()
            else:
                new_size = int(max(14, round(14 * self.zoom_factor)))
                if new_size != self.cell_size:
                    self.cell_size = new_size
                    self.scaled_tiles_cache.clear()
            self.offset_x = max(0, (self.width() - width * self.cell_size) // 2)
            self.offset_y = max(0, (self.height() - height * self.cell_size) // 2)
        else:
            self.cell_size = int(14 * self.zoom_factor)
            self.offset_x = 0
            self.offset_y = 0

    def set_zoom(self, zoom: float):
        self.fit_mode = False
        self.zoom_factor = zoom
        self.cell_size = int(max(14, round(14 * self.zoom_factor)))
        self.scaled_tiles_cache.clear()
        self.resize(self.sizeHint())
        self.updateGeometry()
        self.update()

    def set_fit_mode(self, fit: bool):
        self.fit_mode = fit
        self.recalc_cell_size()
        self.updateGeometry()
        self.update()

    def set_show_background(self, show: bool):
        self.show_background = show
        self.update()

    def set_color_schemat(self, color_str: str):
        self.color_schemat = QColor(color_str)
        self.update()

    def load_resources(self):
        # Load tiles using absolute path relative to project root
        tiles_dir = os.path.join(BASE_DIR, "assets", "tiles")
        if os.path.exists(tiles_dir):
            for filename in os.listdir(tiles_dir):
                if filename.endswith(".png"):
                    name = os.path.splitext(filename)[0]
                    path = os.path.join(tiles_dir, filename)
                    image = QImage(path)
                    if image.isNull():
                        continue
                    pixmap = QPixmap.fromImage(image)
                    # C++ special-cases platform tiles (431..438, tile_idx // 10 == 43):
                    # use corner pixel (0,0) (silver 192,192,192) as transparent mask so white platform stays opaque!
                    is_platform = False
                    if name.isdigit():
                        tile_num = int(name)
                        if tile_num // 10 == 43:
                            is_platform = True
                    if is_platform:
                        trans_color = image.pixelColor(0, 0)
                        mask = pixmap.createMaskFromColor(trans_color, Qt.MaskInColor)
                    else:
                        mask = pixmap.createMaskFromColor(Qt.white, Qt.MaskInColor)
                    pixmap.setMask(mask)
                    self.tiles_cache[name] = pixmap
                    
        # Load background image (tlo) if present in station rozklad directory
        self.load_background()

    def load_background(self):
        # Resolve bmp path relative to the active station file (.stc)
        if hasattr(self.main_window, "current_station_file") and self.main_window.current_station_file:
            stc_path = self.main_window.current_station_file
            bmp_path = os.path.splitext(stc_path)[0] + ".bmp"
            if os.path.exists(bmp_path):
                self.background_image = QPixmap(bmp_path)
                return

        if not self.station.nazwa_pliku_stacji:
            self.background_image = None
            return
            
        # Fallback to searching directly in the "Stacje" root folder
        stc_base = os.path.splitext(self.station.nazwa_pliku_stacji)[0]
        bmp_path = os.path.join(BASE_DIR, "Stacje", stc_base + ".bmp")
        if os.path.exists(bmp_path):
            self.background_image = QPixmap(bmp_path)
        else:
            self.background_image = None

    def get_scaled_tile(self, name: str, size: int) -> QPixmap:
        key = (name, size)
        if key in self.scaled_tiles_cache:
            return self.scaled_tiles_cache[key]
            
        raw_pix = self.tiles_cache.get(name)
        if not raw_pix:
            # Try leading zero format
            try:
                num = int(name)
                formatted_name = f"{num:02d}"
                raw_pix = self.tiles_cache.get(formatted_name)
            except ValueError:
                pass
                
        if raw_pix:
            if raw_pix.width() == size and raw_pix.height() == size:
                scaled = raw_pix
            else:
                scaled = raw_pix.scaled(size, size, Qt.KeepAspectRatio, Qt.FastTransformation)
            self.scaled_tiles_cache[key] = scaled
            return scaled
        return QPixmap()

    def minimumSizeHint(self):
        w = max(200, self.station.get_szerokosc() * int(14 * self.zoom_factor)) if not self.fit_mode else 200
        h = max(150, self.station.get_wysokosc() * int(14 * self.zoom_factor)) if not self.fit_mode else 150
        return QSize(w, h)

    def sizeHint(self):
        w = max(400, self.station.get_szerokosc() * int(14 * self.zoom_factor))
        h = max(300, self.station.get_wysokosc() * int(14 * self.zoom_factor))
        return QSize(w, h)

    def tick_triggered(self, tick_duration_ms: int):
        self.tick_duration = tick_duration_ms / 1000.0
        self.last_tick_time = time.time()
        
        # Scan for moving trains to update transitions
        current_trains = {}
        for i in range(self.station.get_ilosc_postojowych() + self.station.dlugosc_bocznic):
            for j in range(10): # DLUGOSC_POSTOJOWYCH
                train = self.station.get_stan_postojowych()[i][j]
                if train.Rodzaj() > 0 and train.Ruch() == 1: # JEDZIE
                    current_trains[(i, j)] = train.Pozycja()
                    
        # Update or create transitions
        new_transitions = {}
        now = time.time()
        for key, curr_pos in current_trains.items():
            if key in self.train_transitions:
                trans = self.train_transitions[key]
                if trans["curr_coord"] != curr_pos:
                    # Position changed: transition from old to new
                    new_transitions[key] = {
                        "prev_coord": trans["curr_coord"],
                        "curr_coord": curr_pos,
                        "start_time": now
                    }
                else:
                    # Kept same target position (waiting or slow)
                    new_transitions[key] = trans
            else:
                # New transition
                new_transitions[key] = {
                    "prev_coord": curr_pos,
                    "curr_coord": curr_pos,
                    "start_time": now
                }
        self.train_transitions = new_transitions
        self.update()

    def mousePressEvent(self, event: QMouseEvent):
        pos = event.position()
        x = int(pos.x()) - self.offset_x
        y = int(pos.y()) - self.offset_y
        if self.cell_size <= 0:
            return
        col = x // self.cell_size
        row = y // self.cell_size
        
        if 0 <= row < self.station.get_wysokosc() and 0 <= col < self.station.get_szerokosc():
            self.cell_clicked.emit(row, col, event.button())
            self.update()

    def paintEvent(self, event):
        self.recalc_cell_size()

        painter = QPainter(self)
        try:
            width = self.station.get_szerokosc()
            height = self.station.get_wysokosc()

            if width == 0 or height == 0:
                painter.fillRect(self.rect(), self.color_schemat)
                return

            # 1. Clear background
            painter.fillRect(self.rect(), self.color_schemat)
            
            # Translate painter to center the map
            painter.save()
            painter.translate(self.offset_x, self.offset_y)
            
            # 2. Draw background BMP image if enabled
            if self.show_background and self.background_image:
                target_rect = QRect(0, 0, width * self.cell_size, height * self.cell_size)
                painter.drawPixmap(target_rect, self.background_image)

            # 3. Draw grid cells
            czy_zaznaczanie = self.main_window.czy_zaznaczanie if hasattr(self, "main_window") and self.main_window else False
            zaznaczanie_val = 3 if czy_zaznaczanie else 0
            
            for r in range(height):
                for c in range(width):
                    obraz_val = self.station.obraz[r][c]
                    stan_val = self.station.stan[r][c]
                    
                    if obraz_val == 0:
                        continue
                        
                    cell_rect = QRect(c * self.cell_size, r * self.cell_size, self.cell_size, self.cell_size)
                    
                    # Check for positive numbers 1-9 (platform/track number labels)
                    if 1 <= obraz_val <= 9:
                        painter.setPen(QPen(QColor("#0055cc"), 2))
                        painter.setFont(QFont("Consolas", max(7, int(self.cell_size * 0.7)), QFont.Bold))
                        painter.drawText(cell_rect, Qt.AlignCenter, str(obraz_val))
                        continue
                        
                    # Check for special icons -36 (loco shed L36) and -37 (siding/crane L37)
                    if obraz_val in (-36, -37):
                        icon_name = f"_{abs(obraz_val)}"
                        pix = self.get_scaled_tile(icon_name, self.cell_size)
                        if not pix.isNull():
                            painter.drawPixmap(cell_rect.topLeft(), pix)
                        continue
                        
                    # Check for letter labels -1 to -99 (letters in Polish alphabet)
                    if -99 <= obraz_val <= -1:
                        char_idx = -obraz_val
                        if char_idx < len(POLISH_ALPHABET):
                            char = POLISH_ALPHABET[char_idx]
                            painter.setPen(QPen(QColor("#111111"), 1))
                            painter.setFont(QFont("Consolas", max(6, int(self.cell_size * 0.65)), QFont.Bold))
                            painter.drawText(cell_rect, Qt.AlignCenter, char)
                        continue
                    
                    if obraz_val < 10:
                        continue
                        
                    # Track tile mapping matching C++ FKolejarz.cpp:473-558
                    if obraz_val >= 100:
                        # Non-electrified track
                        s = obraz_val // 10
                        if stan_val == POLE_WOLNE:
                            s = s * 10 + 7 + (1 if czy_zaznaczanie else 0)
                        elif stan_val == POLE_ZAREZERWOWANE:
                            s = s * 10 + 1 + zaznaczanie_val
                        elif stan_val == POLE_ZAJETE:
                            s = s * 10 + 3 + zaznaczanie_val
                        elif stan_val == WYBOR_TRASY:
                            s = s * 10 + 1
                        elif stan_val == WYBOR_TRASY_POCIAG:
                            s = s * 10 + 3
                        else:
                            s = s * 10 + 7
                    else:
                        # Electrified track (10 <= obraz < 100)
                        s = obraz_val
                        if stan_val == POLE_WOLNE:
                            s = s * 10 + 2 + zaznaczanie_val
                        elif stan_val == POLE_ZAREZERWOWANE:
                            s = s * 10 + 1 + zaznaczanie_val
                        elif stan_val == POLE_ZAJETE:
                            s = s * 10 + 3 + zaznaczanie_val
                        elif stan_val == WYBOR_TRASY:
                            s = s * 10 + 1
                        elif stan_val == WYBOR_TRASY_POCIAG:
                            s = s * 10 + 3
                        else:
                            s = s * 10 + 2
                            
                    tile_idx = s - 100
                    tile_name = f"{tile_idx:02d}"
                    pix = self.get_scaled_tile(tile_name, self.cell_size)
                    
                    if not pix.isNull():
                        painter.drawPixmap(cell_rect.topLeft(), pix)
                    else:
                        painter.setPen(QPen(QColor("#888888"), 1))
                        painter.drawRect(cell_rect)

            # 4. Render moving trains smoothly with position interpolation
            now = time.time()
            any_transition_active = False
            rozklad = self.station.get_Rozklad()
            for (i, j), trans in list(self.train_transitions.items()):
                train = self.station.get_stan_postojowych()[i][j]
                if train.Rodzaj() <= 0 or train.Ruch() != 1:
                    continue
                    
                prev_coord = trans["prev_coord"]
                curr_coord = trans["curr_coord"]
                start_time = trans["start_time"]
                
                dt = now - start_time
                fraction = min(1.0, max(0.0, dt / max(self.tick_duration, 0.01)))
                if fraction < 1.0:
                    any_transition_active = True
                
                p_row, p_col = prev_coord // 100, prev_coord % 100
                c_row, c_col = curr_coord // 100, curr_coord % 100
                interp_row = p_row + (c_row - p_row) * fraction
                interp_col = p_col + (c_col - p_col) * fraction
                
                x = int(interp_col * self.cell_size + self.cell_size * 0.15)
                y = int(interp_row * self.cell_size + self.cell_size * 0.15)
                w = max(4, int(self.cell_size * 0.7))
                h = max(4, int(self.cell_size * 0.7))
                
                train_idx = train.Rozklad()
                train_color = QColor("#00897b")  # Default loco / special
                train_num = ""
                if train_idx >= 0 and train_idx < rozklad.get_ilosc_pociagow():
                    from core.timetable import NIEOKRESLONA, PRZYJAZD
                    cat_num = rozklad.get_rodzaj_numer(train_idx, NIEOKRESLONA)
                    category = rozklad.rodzaj_typ(cat_num)
                    train_color = QColor("#00bcd4")
                    if category == POSPIESZNY:
                        train_color = QColor("#ffc107")
                    elif category == KWALIFIKOWANY:
                        train_color = QColor("#ff5722")
                    elif category == TOWAROWY:
                        train_color = QColor("#795548")
                    elif category == SPECJALNY:
                        train_color = QColor("#4caf50")
                    train_num = rozklad.Numer(train_idx, NIEOKRESLONA, PRZYJAZD)
                    
                painter.setBrush(QBrush(train_color))
                painter.setPen(QPen(QColor("#111111"), 1))
                painter.drawRoundedRect(x, y, w, h, w // 2, h // 2)
                
                if c_col > p_col:
                    painter.drawLine(x + w//2, y + h//2, x + w - 2, y + h//2)
                elif c_col < p_col:
                    painter.drawLine(x + w//2, y + h//2, x + 2, y + h//2)
                elif c_row > p_row:
                    painter.drawLine(x + w//2, y + h//2, x + w//2, y + h - 2)
                elif c_row < p_row:
                    painter.drawLine(x + w//2, y + h//2, x + w//2, y + 2)
                    
                if train_num:
                    painter.setPen(QPen(QColor("#000000"), 1))
                    painter.setFont(QFont("Consolas", max(6, int(self.cell_size * 0.45)), QFont.Bold))
                    painter.drawText(x - 14, y - 10, w + 28, 12, Qt.AlignCenter, str(train_num))
                    
            painter.restore()
            
            if any_transition_active:
                self.update()
        finally:
            painter.end()
