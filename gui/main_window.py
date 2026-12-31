import os
import sys
import logging
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QTableWidget, QTableWidgetItem, QHeaderView, QPushButton,
    QLabel, QStatusBar, QFileDialog, QMessageBox, QGroupBox,
    QScrollArea
)
from PySide6.QtGui import QAction, QActionGroup, QColor, QFont, QIcon
from PySide6.QtCore import QTimer, Qt, QUrl, QEvent
from PySide6.QtMultimedia import QSoundEffect

from core.config import load_config, save_config
from core.station import (
    Station, POLE_WOLNE, WJAZD, WYJAZD, WJAZD_WYJAZD,
    PERON, PERON_TOWAROWY, BOCZNICA, LOKOWNIA
)
from core.timetable import (
    NIEOKRESLONA, PRZYJAZD, ODJAZD, JEST, BEDZIE, CZEKA_NA_WJAZD,
    CZEKA_NA_WYJAZD, WJEZDZA, POWROT_LOKA, POCIAG_BEZ_ZATRZYMANIA,
    POCIAG_ROZLACZANY, POCIAG_DOCELOWY_ROZLACZANY, POCIAG_ZE_STACJI_LACZONY,
    POCIAG_DOCELOWY, POCIAG_ZE_STACJI
)
from gui.station_canvas import StationCanvas
from gui.consist_widget import TrainConsistWidget
from gui.dialogs import (
    OptionsDialog, LocomotiveShedDialog, SidingsDialog, NotesDialog,
    MijankaPermissionDialog, SidingTrackSelectionDialog
)
from gui.extra_dialogs import (
    StartGameDialog, FullTimetableDialog, EntriesExitsDialog,
    FullConsistPreviewDialog, AboutDialog
)

logger = logging.getLogger("kolejarz")
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class MainWindow(QMainWindow):
    def __init__(self, debug_mode=False):
        super().__init__()
        self.debug_mode = debug_mode
        self.station = Station()
        self.czy_gra = False
        self.pauza = False
        self.speed_mult = 1
        self._paused_by_focus = False
        self._paused_by_route = False
        self._last_timetable_key = None
        self._odjazd_sound_trains = set()

        # Load settings from kolejarz.ini
        self.settings = load_config()

        self.default_sounds = {
            "nowy_pociag": "01.wav",
            "opoznienie": "02.wav",
            "mijanka": "03.wav",
            "odjazd": "04.wav",
            "pkt_karne": "05.wav",
            "blad": "06.wav",
        }

        self.sound_effects = {}
        self.selected_point = None
        self.czy_zaznaczanie = False
        self.route_etap = 0
        self.current_station_file = ""
        self.current_timetable_file = ""
        self.notes_text = ""
        self.has_notes = False

        self.setWindowTitle("Kolejarz Python")
        self.resize(1200, 780)
        self.setStyleSheet("""
            QMainWindow { background-color: #1a1a1e; color: #ffffff; }
            QMenuBar { background-color: #2a2a35; color: #ffffff; }
            QMenuBar::item:selected { background-color: #3e3e4f; }
            QMenu { background-color: #2a2a35; color: #ffffff; border: 1px solid #3a3a4a; }
            QMenu::item:selected { background-color: #00bcd4; color: #000000; }
            QStatusBar { background-color: #121216; color: #b0b0c0; border-top: 1px solid #2a2a35; }
            QSplitter::handle { background-color: #2a2a35; }
            QTableWidget {
                background-color: #121216; color: #ffffff;
                border: 1px solid #2a2a35; gridline-color: #1e1e24;
            }
            QHeaderView::section {
                background-color: #22222b; color: #00e5ff;
                padding: 3px; border: 1px solid #2a2a35;
                font-weight: bold; font-size: 11px;
            }
            QGroupBox {
                border: 1px solid #2a2a35; margin-top: 10px;
                padding-top: 8px; color: #00e5ff; font-weight: bold;
            }
        """)

        self.init_ui()
        self.init_timers()
        self.apply_settings()

    def _coord_to_line_str(self, coord: int) -> str:
        if not coord or coord <= 0:
            return ""
        nr = self.station.NrPunktu(coord)
        if nr >= 0:
            return str(self.station.get_pkt_postojowe()[nr][5] // 10)
        return str(coord)

    def _load_notes_for_timetable(self, roz_filepath: str) -> None:
        txt_path = os.path.splitext(roz_filepath)[0] + ".txt"
        if os.path.exists(txt_path):
            try:
                with open(txt_path, "rb") as f:
                    raw_data = f.read()
                try:
                    text = raw_data.decode("utf-8")
                except UnicodeDecodeError:
                    text = raw_data.decode("windows-1250", errors="replace")
                # Normalize double CRLF (\r\r\n) present in 520/527 legacy .txt files
                self.notes_text = text.replace("\r\r\n", "\n").replace("\r\n", "\n").replace("\r", "\n")
                self.has_notes = bool(self.notes_text.strip())
            except Exception as e:
                self.notes_text = f"Błąd wczytywania uwag: {e}"
                self.has_notes = True
        else:
            self.notes_text = ""
            self.has_notes = False

    def init_ui(self):
        # 1. Menu Bar
        menu = self.menuBar()
        file_menu = menu.addMenu("Plik")

        new_act = QAction("Nowa gra / Wczytaj Rozkład...", self)
        new_act.triggered.connect(self.load_new_game)
        file_menu.addAction(new_act)

        load_state_act = QAction("Wczytaj stan gry...", self)
        load_state_act.triggered.connect(self.load_state)
        file_menu.addAction(load_state_act)

        save_state_act = QAction("Zapisz stan gry...", self)
        save_state_act.triggered.connect(self.save_state)
        file_menu.addAction(save_state_act)

        file_menu.addSeparator()
        exit_act = QAction("Wyjście", self)
        exit_act.triggered.connect(self.close)
        file_menu.addAction(exit_act)

        # Rozkład menu (matching C++)
        tt_menu = menu.addMenu("Rozkład")
        full_arr_act = QAction("Przyjazdy (pełny)...", self)
        full_arr_act.triggered.connect(lambda: self.open_full_timetable(PRZYJAZD))
        tt_menu.addAction(full_arr_act)

        full_dep_act = QAction("Odjazdy (pełny)...", self)
        full_dep_act.triggered.connect(lambda: self.open_full_timetable(ODJAZD))
        tt_menu.addAction(full_dep_act)

        tt_menu.addSeparator()
        shed_act = QAction("Lokomotywownia...", self)
        shed_act.triggered.connect(self.open_shed)
        tt_menu.addAction(shed_act)

        ee_act = QAction("Wjazdy i wyjazdy...", self)
        ee_act.triggered.connect(self.open_entries_exits)
        tt_menu.addAction(ee_act)

        siding_act = QAction("Bocznice...", self)
        siding_act.triggered.connect(self.open_sidings)
        tt_menu.addAction(siding_act)

        notes_act = QAction("Uwagi...", self)
        notes_act.triggered.connect(self.open_notes)
        tt_menu.addAction(notes_act)

        # Prędkość menu
        speed_menu = menu.addMenu("Prędkość")
        self.speed_group = QActionGroup(self)
        self.speed_group.setExclusive(True)
        self.speed_actions = []
        speeds = [("Pauza", 0), ("Normalna (1x)", 1), ("Przyspieszona (2x)", 2), ("Szybka (5x)", 5)]
        for label, mult in speeds:
            act = QAction(label, self)
            act.setCheckable(True)
            act.triggered.connect(self.make_speed_setter(mult))
            self.speed_group.addAction(act)
            speed_menu.addAction(act)
            self.speed_actions.append((mult, act))
        self.speed_actions[1][1].setChecked(True)

        # Widok / Zoom menu
        view_menu = menu.addMenu("Widok")
        for label, zoom in [("100% (14px natywnie)", 1.0), ("150%", 1.5), ("200%", 2.0)]:
            act = QAction(label, self)
            act.triggered.connect(lambda _=False, z=zoom: self.canvas.set_zoom(z))
            view_menu.addAction(act)
        fit_act = QAction("Dopasuj do okna", self)
        fit_act.triggered.connect(lambda: self.canvas.set_fit_mode(True))
        view_menu.addAction(fit_act)

        # Opcje / Pomoc menu
        opt_menu = menu.addMenu("Opcje")
        options_act = QAction("Ustawienia...", self)
        options_act.triggered.connect(self.open_options)
        opt_menu.addAction(options_act)

        help_menu = menu.addMenu("Pomoc")
        about_act = QAction("O programie...", self)
        about_act.triggered.connect(self.open_about)
        help_menu.addAction(about_act)

        # 2. Main layout splitters
        main_splitter = QSplitter(Qt.Horizontal)
        self.setCentralWidget(main_splitter)

        # Left Panel (Arrivals/Departures tables)
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(4, 4, 4, 4)

        arr_group = QGroupBox("Przyjazdy (dwuklik = pełny)")
        arr_layout = QVBoxLayout(arr_group)
        self.arr_table = QTableWidget(0, 6)
        self.arr_table.setHorizontalHeaderLabels(["Wj", "Godz", "Op", "R", "Numer", "Pr"])
        self.arr_table.verticalHeader().setVisible(False)
        self.arr_table.verticalHeader().setDefaultSectionSize(18)
        self.arr_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.arr_table.horizontalHeader().setStretchLastSection(True)
        self.arr_table.cellDoubleClicked.connect(lambda _r, _c: self.open_full_timetable(PRZYJAZD))
        arr_layout.addWidget(self.arr_table)
        left_layout.addWidget(arr_group)

        dep_group = QGroupBox("Odjazdy (dwuklik = pełny)")
        dep_layout = QVBoxLayout(dep_group)
        self.dep_table = QTableWidget(0, 6)
        self.dep_table.setHorizontalHeaderLabels(["Wyj", "Godz", "Op", "R", "Numer", "Pr"])
        self.dep_table.verticalHeader().setVisible(False)
        self.dep_table.verticalHeader().setDefaultSectionSize(18)
        self.dep_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.dep_table.horizontalHeader().setStretchLastSection(True)
        self.dep_table.cellDoubleClicked.connect(lambda _r, _c: self.open_full_timetable(ODJAZD))
        dep_layout.addWidget(self.dep_table)
        left_layout.addWidget(dep_group)

        main_splitter.addWidget(left_widget)

        # Right Panel (Scrollable Station View & Consist Details)
        right_splitter = QSplitter(Qt.Vertical)

        self.canvas = StationCanvas(self.station, self)
        self.canvas.cell_clicked.connect(self.handle_cell_click)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidget(self.canvas)
        self.scroll_area.setWidgetResizable(False)
        self.scroll_area.setAlignment(Qt.AlignCenter)
        right_splitter.addWidget(self.scroll_area)

        self.consist_widget = TrainConsistWidget(self.station, self, debug_mode=self.debug_mode)
        self.consist_widget.status_message.connect(self.show_status_msg)
        self.consist_widget.consist_changed.connect(self.handle_consist_change)
        right_splitter.addWidget(self.consist_widget)

        right_splitter.setSizes([580, 165])
        main_splitter.addWidget(right_splitter)
        main_splitter.setSizes([340, 860])

        # 3. Status Bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        self.lbl_points = QLabel("Punkty: 0")
        self.lbl_points.setContentsMargins(10, 0, 10, 0)
        self.status_bar.addPermanentWidget(self.lbl_points)

        self.lbl_time = QLabel("Czas: 00:00:00")
        self.lbl_time.setContentsMargins(10, 0, 10, 0)
        self.lbl_time.setFont(QFont("Consolas", 11, QFont.Bold))
        self.lbl_time.setStyleSheet("color: #00bcd4;")
        self.status_bar.addPermanentWidget(self.lbl_time)

        self.status_bar.showMessage("Wczytaj stację i rozkład, aby rozpocząć grę.")

    def _base_interval_ms(self) -> int:
        if self.settings.get("czas_rzeczywisty", False):
            return max(1, self.station.get_Zegar().unit()) * 1000
        return max(50, int(self.settings.get("interval", 1000)))

    def _update_timer_interval(self, restart: bool = False) -> None:
        if self.speed_mult <= 0:
            return
        self.timer_interval = max(20, int(round(self._base_interval_ms() / self.speed_mult)))
        if restart and self.czy_gra and not self.pauza and not self._paused_by_route and not self._paused_by_focus:
            self.timer.stop()
            self.timer.start(self.timer_interval)
        else:
            self.timer.setInterval(self.timer_interval)

    def init_timers(self):
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.simulation_tick)
        self._update_timer_interval(restart=False)

        # Only repaint smoothly when simulation is active and unpaused
        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self._anim_tick)
        self.anim_timer.start(33)

    def _anim_tick(self):
        if self.czy_gra and not self.pauza and self.canvas.train_transitions:
            self.canvas.update()

    def apply_settings(self):
        self.canvas.set_color_schemat(self.settings.get("color_schemat", "#FFFFFF"))
        self.canvas.set_show_background(self.settings.get("kolor_tlo", True))
        self.consist_widget.color_bg = QColor(self.settings.get("color_podglad", "#22222b"))
        self.consist_widget.update()
        arr_bg = self.settings.get("color_przyjazdy", "#FFFFFF")
        dep_bg = self.settings.get("color_odjazdy", "#FFFFFF")
        self.arr_table.setStyleSheet(f"QTableWidget {{ background-color: {arr_bg}; }}")
        self.dep_table.setStyleSheet(f"QTableWidget {{ background-color: {dep_bg}; }}")
        roz = self.station.get_Rozklad()
        roz.Wyprzedzenie(int(self.settings.get("wyprzedzenie", 45)))
        pm = self.settings.get("plusminus", [])
        for idx, pair in enumerate(pm[:6]):
            roz.get_plusminus(idx, 0, int(pair[0]))
            roz.get_plusminus(idx, 1, int(pair[1]))
        if self.settings.get("staly_rozmiar", False):
            self.setFixedSize(self.size())
        else:
            self.setMinimumSize(640, 480)
            self.setMaximumSize(16777215, 16777215)
        self._update_timer_interval(restart=self.timer.isActive())
        self.sound_effects.clear()

    def changeEvent(self, event):
        if event.type() == QEvent.WindowDeactivate:
            if self.czy_gra and self.settings.get("pauza_nieaktywne", True) and not self.pauza:
                self._paused_by_focus = True
                self.timer.stop()
        elif event.type() == QEvent.WindowActivate:
            if self._paused_by_focus:
                self._paused_by_focus = False
                if self.czy_gra and not self.pauza and not self._paused_by_route:
                    self.timer.start(self.timer_interval)
        super().changeEvent(event)

    def keyPressEvent(self, event):
        if self.czy_gra:
            key = event.key()
            if key == Qt.Key_Space and self.selected_point is not None:
                self._open_modal(lambda: FullConsistPreviewDialog(self.station, self.selected_point, self))
                return
            elif Qt.Key_1 <= key <= Qt.Key_9:
                entry_num = key - Qt.Key_0
                wsp = self.station.WspWjazd(entry_num)
                if wsp >= 0:
                    self._open_modal(
                        lambda: MijankaPermissionDialog("", entry_num, wsp, self, is_info_only=True)
                    )
                    return
        super().keyPressEvent(event)

    def _open_modal(self, dialog_factory):
        was_running = self.timer.isActive()
        if was_running:
            self.timer.stop()
        try:
            dlg = dialog_factory()
            dlg.exec()
        finally:
            if was_running and self.czy_gra and not self.pauza and not self._paused_by_route:
                self.timer.start(self.timer_interval)

    def play_sound(self, key):
        if not self.settings.get("dzwieki", True):
            return
        if not self.settings.get(key, True):
            return

        path = self.settings.get(f"{key}_plik", "")
        if path and not os.path.isabs(path):
            path = os.path.join(BASE_DIR, path)
        if not path or not os.path.exists(path):
            path = os.path.join(BASE_DIR, "assets", "audio", self.default_sounds[key])

        if os.path.exists(path):
            try:
                if key not in self.sound_effects:
                    effect = QSoundEffect(self)
                    effect.setSource(QUrl.fromLocalFile(os.path.abspath(path)))
                    effect.setVolume(1.0)
                    self.sound_effects[key] = effect
                self.sound_effects[key].play()
                if self.debug_mode:
                    logger.debug(f"Played sound: {key} ({path})")
            except Exception as e:
                logger.error(f"Error playing sound {key}: {e}")

    def make_speed_setter(self, mult):
        def set_speed(_checked=False):
            self.speed_mult = mult
            for m, act in self.speed_actions:
                act.setChecked(m == mult)

            if mult == 0:
                self.pauza = True
                self.timer.stop()
                self.status_bar.showMessage("Gra wstrzymana.")
            else:
                self.pauza = False
                self._update_timer_interval(restart=True)
                self.status_bar.showMessage(f"Prędkość symulacji: {mult}x ({self.timer_interval} ms)")
        return set_speed

    def _set_route_pause(self, active: bool):
        if active and self.settings.get("pauza_zaznaczanie", True):
            self._paused_by_route = True
            self.timer.stop()
        elif not active and self._paused_by_route:
            self._paused_by_route = False
            if self.czy_gra and not self.pauza:
                self.timer.start(self.timer_interval)

    def handle_cell_click(self, row, col, button=Qt.LeftButton):
        if not self.czy_gra:
            return

        coord = row * 100 + col
        punkt_type = self.station.CzyPunkt(coord)

        if button == Qt.RightButton:
            if self.czy_zaznaczanie:
                self.station.Zaznacz()
                self.czy_zaznaczanie = False
                self.route_etap = 0
                self.selected_point = None
                self.consist_widget.select_point(None)
                self._set_route_pause(False)
                self.status_bar.showMessage("Anulowano układanie drogi przebiegu.")
                self.canvas.update()
            else:
                if punkt_type == BOCZNICA:
                    self.open_sidings(siding_point_idx=self.station.NrPunktu(coord), siding_wsp=coord)
                elif punkt_type == LOKOWNIA:
                    if self.station.stan[row][col] != POLE_WOLNE and self.station.CzyStoiPociag(coord):
                        self.selected_point = coord
                        self.consist_widget.select_point(coord)
                        self._set_route_pause(True)
                        self.status_bar.showMessage(f"Wybrano lokomotywę na wyjeździe z szopy: {coord}")
                        self.canvas.update()
                    else:
                        self.open_shed()
                elif punkt_type > 0 and self.station.CzyStoiPociag(coord):
                    self.selected_point = coord
                    self.consist_widget.select_point(coord)
                    self.czy_zaznaczanie = False
                    self.route_etap = 0
                    self.station.Zaznacz()
                    self._set_route_pause(True)
                    self.status_bar.showMessage(f"Wybrano pociąg na pozycji: {coord}")
                    self.canvas.update()
                else:
                    self.selected_point = None
                    self.consist_widget.select_point(None)
                    self._set_route_pause(False)
                    self.canvas.update()
        elif button == Qt.LeftButton:
            if self.selected_point is not None:
                if self.route_etap == 1:
                    obiekt = self.station.Obiekt(self.selected_point, coord)
                    if not obiekt:
                        self.status_bar.showMessage("Błąd: Brak obiektu pociągu.")
                        self._set_route_pause(False)
                        return
                    res = self.station.Zaznacz(obiekt, coord, obiekt.TypLoka())
                    if res == 0:
                        self.czy_zaznaczanie = False
                        self.route_etap = 0
                        self.selected_point = None
                        self.consist_widget.select_point(None)
                        self._set_route_pause(False)
                        self.status_bar.showMessage("Droga przebiegu ułożona pomyślnie.")
                        self.canvas.update()
                    else:
                        self.play_sound("blad")
                        if res == 3:
                            self.status_bar.showMessage("Błąd: Wskazany punkt nie identyfikuje jednoznacznie trasy.")
                        elif res == 2:
                            self.status_bar.showMessage("Błąd: Wskazany punkt nie znajduje się na zaznaczanej trasie.")
                        else:
                            self.status_bar.showMessage(f"Błąd układania trasy: kod {res}")
                else:
                    if punkt_type > 0:
                        if punkt_type in (PERON, PERON_TOWAROWY):
                            col_adj = self.station.Wspolrzedna(self.selected_point, coord)
                            coord = (coord // 100) * 100 + col_adj
                        if self.station.CzyPunkt(self.selected_point) in (PERON, PERON_TOWAROWY):
                            p = self.selected_point
                            col_adj = self.station.Wspolrzedna(coord, p)
                            self.selected_point = (p // 100) * 100 + col_adj

                        p_k = -1
                        if punkt_type == BOCZNICA:
                            siding_idx = self.station.NrPunktu(coord)
                            dlg = SidingTrackSelectionDialog(self.station, siding_idx, self)
                            if dlg.exec():
                                p_k = dlg.selected_track_idx
                            else:
                                return

                        napis = self.station.Zaznaczanie(self.selected_point, coord, p_k)
                        if napis:
                            self.play_sound("blad")
                            self.status_bar.showMessage(f"Błąd: {napis}")
                            return

                        obiekt = self.station.Obiekt(self.selected_point, coord)
                        if not obiekt:
                            self.status_bar.showMessage("Błąd: Brak wybranego składu.")
                            return

                        res = self.station.Zaznacz(self.selected_point, coord, obiekt.TypLoka())
                        if self.debug_mode:
                            logger.debug(f"Highlighting paths from {self.selected_point} to {coord}. Result: {res}")

                        if res == 0:
                            self.czy_zaznaczanie = True
                            self.route_etap = 1
                            self.status_bar.showMessage("Zaznaczono koniec drogi. Kliknij na wyróżniony tor, aby potwierdzić.")
                            self.canvas.update()
                        else:
                            self.play_sound("blad")
                            self.status_bar.showMessage("Błąd: Brak wolnej trasy między wskazanymi punktami.")
                            self.czy_zaznaczanie = False
                            self.route_etap = 0
                            self._set_route_pause(False)
            else:
                if punkt_type == WJAZD_WYJAZD:
                    nr = self.station.NrPunktu(coord)
                    entry_num = self.station.get_pkt_postojowe()[nr][5] // 10 if nr >= 0 else 0
                    self._open_modal(
                        lambda: MijankaPermissionDialog("", entry_num, coord, self, is_info_only=True)
                    )
                elif self.station.CzyStoiPociag(coord):
                    self.selected_point = coord
                    self.consist_widget.select_point(coord)
                    self.status_bar.showMessage(f"Wybrano pociąg na pozycji: {coord}")
                    self.canvas.update()

    def show_status_msg(self, msg):
        self.status_bar.showMessage(msg)
        if "błąd" in msg.lower() or "niepoprawne" in msg.lower() or "nic nie stoi" in msg.lower():
            self.play_sound("blad")

    def handle_consist_change(self):
        self.canvas.update()
        self.station.Aktualizuj()

    def simulation_tick(self):
        if not self.czy_gra or self.pauza or self._paused_by_route:
            return

        try:
            w = self.station.Odmierz()
            if w % 10 != 0:
                self.play_sound("nowy_pociag")
            if w // 10 != 0:
                self.play_sound("opoznienie")

            # Single-track permission prompts (mijanka)
            m = self.station.TworzPociagi(-1)
            loop_guard = 0
            while m >= 0 and loop_guard < 10:
                loop_guard += 1
                self.timer.stop()
                p_idx = m
                roz = self.station.get_Rozklad()
                napis = roz.Numer(p_idx, PRZYJAZD, PRZYJAZD)
                wsp_val = roz.Wjazd(p_idx, PRZYJAZD)
                entry_num_str = self._coord_to_line_str(wsp_val)

                if self.debug_mode:
                    logger.info(f"Train {napis} waiting at single-track entrance {entry_num_str} (coord={wsp_val}). Prompting user.")

                self.play_sound("mijanka")
                dlg = MijankaPermissionDialog(napis, entry_num_str, wsp_val, self)
                dlg.exec()

                m = self.station.TworzPociagi(m, dlg.decision)
                if not self.pauza and not self._paused_by_route:
                    self.timer.start(self.timer_interval)

            # Departure alert (play only once per train entering CZEKA_NA_WYJAZD)
            roz = self.station.get_Rozklad()
            current_waiting = set()
            for i in range(roz.get_ilosc_pociagow()):
                if roz.Stan(i, ODJAZD) == CZEKA_NA_WYJAZD:
                    current_waiting.add(i)
            new_waiting = current_waiting - self._odjazd_sound_trains
            if new_waiting:
                self.play_sound("odjazd")
            self._odjazd_sound_trains = current_waiting

            self.station.Aktualizuj()
            self.canvas.tick_triggered(self.timer_interval)
            self.update_clocks_and_timetable()
        except Exception as e:
            logger.error(f"Error in simulation tick: {e}", exc_info=True)

    def update_clocks_and_timetable(self, force: bool = False):
        time_int = self.station.get_Zegar().get_time_int()
        h = time_int // 100
        m = time_int % 100
        s = self.station.get_Zegar().second
        self.lbl_time.setText(f"Czas: {h:02d}:{m:02d}:{s:02d}")

        points = getattr(self.station, "punkty", 0)
        mode_lbl = "Gra testowa" if self.station.CzyGraTestowa() else f"Punkty: {points}"
        self.lbl_points.setText(mode_lbl)

        key = (time_int, self.station.get_Rozklad().get_ilosc_pociagow())
        if force or key != self._last_timetable_key:
            self._last_timetable_key = key
            self.refresh_timetable_tables()

    def refresh_timetable_tables(self):
        roz = self.station.get_Rozklad()
        limit = 0 if self.settings.get("caly_rozklad", True) else int(self.settings.get("ilosc_wyswietlanych", 20))

        # 1. Arrivals Table
        self.arr_table.setRowCount(0)
        arr_idx = 0
        for i in range(roz.get_ilosc_pociagow()):
            if limit > 0 and arr_idx >= limit:
                break
            typ = roz.TypPociagu(i, PRZYJAZD)
            if typ in (POCIAG_ROZLACZANY, POCIAG_DOCELOWY_ROZLACZANY, POCIAG_ZE_STACJI_LACZONY):
                continue

            status = roz.Stan(i, PRZYJAZD)
            if status in (JEST, CZEKA_NA_WYJAZD):
                row_color = QColor("#1565c0")
            elif status == BEDZIE or typ == POCIAG_ZE_STACJI:
                row_color = QColor("#666677")
            elif status == CZEKA_NA_WJAZD:
                row_color = QColor("#d50000")
            elif status == WJEZDZA:
                row_color = QColor("#2e7d32")
            else:
                continue

            self.arr_table.insertRow(arr_idx)
            wjazd = self._coord_to_line_str(roz.Wjazd(i, PRZYJAZD))
            godz_int = roz.Godzina(i, PRZYJAZD, PRZYJAZD)
            godz = f"{abs(godz_int) // 100:02d}:{abs(godz_int) % 100:02d}"
            delay = roz.Opoznienie(i, PRZYJAZD)
            delay_str = f"+{delay}" if delay > 0 else (str(delay) if delay < 0 else "")
            cat_char = roz.NazwaRodzajTyp(i, PRZYJAZD)
            if typ in (POCIAG_DOCELOWY, POCIAG_DOCELOWY_ROZLACZANY):
                cat_char += "#"
            if roz.czy_zmiana_loka(i, PRZYJAZD, self.station.Przejscia()):
                cat_char += ">"
            num = roz.Numer(i, PRZYJAZD, PRZYJAZD)
            peron_code = roz.Peron(i, PRZYJAZD, PRZYJAZD)
            peron = self.station.Peron(peron_code) if peron_code > 0 else "-"

            for c_idx, text in enumerate([wjazd, godz, delay_str, cat_char, num, peron]):
                item = QTableWidgetItem(str(text))
                item.setForeground(row_color)
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                if typ == POCIAG_BEZ_ZATRZYMANIA:
                    f = item.font()
                    f.setItalic(True)
                    item.setFont(f)
                self.arr_table.setItem(arr_idx, c_idx, item)
            arr_idx += 1

        # 2. Departures Table (with Wyjazd column)
        self.dep_table.setRowCount(0)
        dep_idx = 0
        for i in range(roz.get_ilosc_pociagow()):
            if limit > 0 and dep_idx >= limit:
                break
            typ = roz.TypPociagu(i, ODJAZD)
            if typ == POWROT_LOKA:
                continue
            l = roz.CzyLaczenie(i, ODJAZD)
            if l > 0 and (l % 10) != 1:
                continue

            status = roz.Stan(i, ODJAZD)
            if status == JEST:
                row_color = QColor("#1565c0")
            elif status in (BEDZIE, CZEKA_NA_WJAZD, WJEZDZA):
                row_color = QColor("#666677")
            elif status == CZEKA_NA_WYJAZD:
                row_color = QColor("#d50000")
            else:
                continue

            self.dep_table.insertRow(dep_idx)
            wyjazd = self._coord_to_line_str(roz.Wyjazd(i, ODJAZD))
            godz_int = roz.Godzina(i, ODJAZD, ODJAZD)
            godz = f"{abs(godz_int) // 100:02d}:{abs(godz_int) % 100:02d}"
            delay = roz.Opoznienie(i, ODJAZD)
            delay_str = f"+{delay}" if delay > 0 else (str(delay) if delay < 0 else "")
            cat_char = roz.NazwaRodzajTyp(i, ODJAZD)
            if typ in (POCIAG_ZE_STACJI, POCIAG_ZE_STACJI_LACZONY):
                cat_char += "#"
            if roz.czy_zmiana_loka(i, ODJAZD, self.station.Przejscia()):
                cat_char += ">"
            num = roz.Numer(i, ODJAZD, ODJAZD)
            peron_code = roz.Peron(i, ODJAZD, ODJAZD)
            peron = self.station.Peron(peron_code) if peron_code > 0 else "-"

            for c_idx, text in enumerate([wyjazd, godz, delay_str, cat_char, num, peron]):
                item = QTableWidgetItem(str(text))
                item.setForeground(row_color)
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                if typ == POCIAG_BEZ_ZATRZYMANIA:
                    f = item.font()
                    f.setItalic(True)
                    item.setFont(f)
                self.dep_table.setItem(dep_idx, c_idx, item)
            dep_idx += 1

    def load_new_game(self):
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Wybierz rozkład jazdy", os.path.join(BASE_DIR, "Stacje"), "Pliki rozkładu (*.roz)"
        )
        if not filepath:
            return

        res = self.station.WczytajRozklad(filepath)
        if res == 0:
            self.current_timetable_file = filepath
            self.current_station_file = os.path.join(os.path.dirname(filepath), self.station.nazwa_pliku_stacji)
            self._load_notes_for_timetable(filepath)
            self.canvas.load_background()
            self.canvas.resize(self.canvas.sizeHint())

            self.czy_gra = True
            self.selected_point = None
            self._odjazd_sound_trains.clear()
            self.consist_widget.select_point(None)

            self.apply_settings()
            self.update_clocks_and_timetable(force=True)
            self.status_bar.showMessage(f"Rozpoczęto grę: {os.path.basename(filepath)}")

            # Show C++ StartGameDialog (Poczatek.cpp)
            start_dlg = StartGameDialog(self.station, has_notes=self.has_notes, on_notes=self.open_notes, parent=self)
            start_dlg.exec()

            self.update_clocks_and_timetable(force=True)
            if not self.pauza:
                self.timer.start(self.timer_interval)
        else:
            QMessageBox.critical(self, "Błąd", f"Niepoprawny plik rozkładu jazdy! Kod błędu: {res}")
            logger.error(f"Error loading timetable: {filepath}. Code: {res}")

    def load_state(self):
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Wczytaj stan gry", os.path.join(BASE_DIR, "Stacje"), "Pliki stanu (*.sav)"
        )
        if not filepath:
            return

        res = self.station.WczytajStan(filepath)
        if res == 0:
            self.czy_gra = True
            self.canvas.load_background()
            self.canvas.resize(self.canvas.sizeHint())
            self.canvas.update()
            self.update_clocks_and_timetable(force=True)
            self.status_bar.showMessage("Wczytano stan gry.")
            if not self.pauza:
                self.timer.start(self.timer_interval)
        else:
            QMessageBox.critical(self, "Błąd", f"Niepoprawny plik stanu gry! Kod błędu: {res}")

    def save_state(self):
        if not self.czy_gra:
            QMessageBox.information(self, "Informacja", "Najpierw rozpocznij grę.")
            return

        filepath, _ = QFileDialog.getSaveFileName(
            self, "Zapisz stan gry", os.path.join(BASE_DIR, "Stacje"), "Pliki stanu (*.sav)"
        )
        if not filepath:
            return

        res = self.station.ZapiszStan(filepath)
        if res == 0:
            self.status_bar.showMessage("Zapisano stan gry.")
        else:
            QMessageBox.critical(self, "Błąd", f"Nie udało się zapisać stanu gry! Kod błędu: {res}")

    def open_options(self):
        def _run():
            dlg = OptionsDialog(self.settings, self)
            if dlg.exec():
                self.settings = dlg.get_settings()
                save_config(self.settings)
                self.apply_settings()
                self.update_clocks_and_timetable(force=True)
                self.status_bar.showMessage("Zapisano ustawienia do kolejarz.ini.")
        self._open_modal(lambda: None) if False else _run()

    def open_shed(self):
        if not self.czy_gra:
            return
        self._open_modal(lambda: LocomotiveShedDialog(self.station, self))
        self.canvas.update()

    def open_sidings(self, siding_point_idx=None, siding_wsp=None):
        if not self.czy_gra:
            return
        dispatched = [None]
        def _run():
            dlg = SidingsDialog(
                self.station,
                self,
                siding_point_idx=siding_point_idx,
                siding_wsp=siding_wsp,
                debug_mode=self.debug_mode,
            )
            dlg.exec()
            dispatched[0] = dlg.dispatched_siding
        was_running = self.timer.isActive()
        if was_running:
            self.timer.stop()
        try:
            _run()
        finally:
            if was_running and self.czy_gra and not self.pauza and not self._paused_by_route and not dispatched[0]:
                self.timer.start(self.timer_interval)
        if dispatched[0]:
            wsp_s, abs_track = dispatched[0]
            self.selected_point = wsp_s
            self.czy_zaznaczanie = False
            self.route_etap = 0
            self.station.Zaznacz()
            self._set_route_pause(True)
            self.status_bar.showMessage(f"Wybrano skład z bocznicy (tor {abs_track}). Kliknij cel trasy (LPM).")
            self.canvas.update()

    def open_notes(self):
        if not self.has_notes:
            return
        self._open_modal(lambda: NotesDialog(self.notes_text, self))

    def open_full_timetable(self, mode: int):
        if not self.czy_gra:
            return
        limit = 0 if self.settings.get("caly_rozklad", True) else int(self.settings.get("ilosc_wyswietlanych", 20))
        self._open_modal(lambda: FullTimetableDialog(self.station, mode, max_rows=limit, parent=self))

    def open_entries_exits(self):
        if not self.czy_gra:
            return
        self._open_modal(lambda: EntriesExitsDialog(self.station, self))

    def open_about(self):
        self._open_modal(lambda: AboutDialog(self))

    def closeEvent(self, event):
        try:
            save_config(self.settings)
        except Exception:
            pass
        if self.czy_gra:
            reply = QMessageBox.question(
                self,
                "Zakończenie gry",
                "Czy na pewno chcesz zakończyć grę?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if reply == QMessageBox.No:
                event.ignore()
                return
            save_reply = QMessageBox.question(
                self,
                "Zapis gry",
                "Czy chcesz zapisać aktualny stan gry?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if save_reply == QMessageBox.Yes:
                self.save_state()
        event.accept()
