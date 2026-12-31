import sys
import logging
import argparse
from PySide6.QtWidgets import QApplication
from gui.main_window import MainWindow

def setup_logging(debug_mode):
    level = logging.DEBUG if debug_mode else logging.INFO
    log_format = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    
    # Configure root logger
    # Force UTF-8 for stream output on Windows (avoids garbled Polish chars)
    import io
    utf8_stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace') if hasattr(sys.stdout, 'buffer') else sys.stdout
    logging.basicConfig(
        level=level,
        format=log_format,
        handlers=[
            logging.StreamHandler(utf8_stdout),
            logging.FileHandler("kolejarz.log", encoding="utf-8")
        ]
    )
    
    logger = logging.getLogger("kolejarz")
    logger.info("Logging initialized.")
    if debug_mode:
        logger.info("Debug mode enabled.")

def main():
    parser = argparse.ArgumentParser(description="Kolejarz w Pythonie")
    parser.add_argument("--debug", action="store_true", help="Uruchom w trybie debugowania (logowanie szczegółowe)")
    args, unknown = parser.parse_known_args()
    
    setup_logging(args.debug)
    
    # Enable High DPI scaling attributes (default in Qt6, but safe to set)
    app = QApplication(sys.argv)
    app.setStyle("Fusion") # Fusion style looks very clean and dark-mode friendly
    
    window = MainWindow(debug_mode=args.debug)
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
