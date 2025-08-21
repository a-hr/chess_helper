import sys
from CHlogger import get_logger
from PyQt5.QtWidgets import QApplication
from chess_browser import ChessBrowserWindow

# Set up global logging
logger = get_logger()
logger.info("Chess Browser started")


def main():
    app = QApplication(sys.argv)
    window = ChessBrowserWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
