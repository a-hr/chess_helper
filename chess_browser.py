from CHlogger import get_logger

from PyQt5.QtWidgets import (
    QMainWindow,
    QDockWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QPushButton,
    QLabel,
    QComboBox,
    QHBoxLayout,
)
from PyQt5.QtCore import Qt, QUrl, QTimer, pyqtSignal, QThread
from PyQt5.QtGui import QCloseEvent
from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEnginePage

from bs4 import BeautifulSoup

from utils import read_FEN, read_turn
from utils import Engine

# use global logger
logger = get_logger(__name__)


class StockfishWorker(QThread):
    result_ready = pyqtSignal(list)
    error = pyqtSignal(str)

    def __init__(self, position: str):
        super().__init__()
        self.position = position

    def run(self):
        try:
            moves = Engine.best_moves(self.position)
            self.result_ready.emit(moves)
        except Exception as e:
            self.error.emit(str(e))


class ChessBrowserWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Chess Helper")

        # State
        self.LAST_POSITION = ""
        self.player_color = "white"

        # Web view
        self.web_view = QWebEngineView()
        self.web_view.setUrl(QUrl("https://www.chess.com"))
        self.setCentralWidget(self.web_view)

        # Sidebar
        self.sidebar = QDockWidget("Helper Panel", self)
        self.sidebar.setAllowedAreas(Qt.RightDockWidgetArea | Qt.LeftDockWidgetArea)

        self.sidebar_widget = QWidget()
        self.sidebar_layout = QVBoxLayout()
        self.sidebar_widget.setLayout(self.sidebar_layout)
        self.sidebar.setWidget(self.sidebar_widget)
        self.addDockWidget(Qt.RightDockWidgetArea, self.sidebar)

        # Text edit for displaying moves
        self.top_movements_textedit = QTextEdit()
        self.top_movements_textedit.setReadOnly(True)
        font = self.top_movements_textedit.font()
        font.setPointSize(15)  # Set to desired size
        self.sidebar.setFont(font)
        self.sidebar_layout.addWidget(self.top_movements_textedit)

        # Controls
        controls_layout = QHBoxLayout()
        self.predict_button = QPushButton("Predict Best Moves")
        self.predict_button.clicked.connect(self.get_html)
        controls_layout.addWidget(self.predict_button)

        self.color_selector = QComboBox()
        self.color_selector.addItems(["white", "black"])
        self.color_selector.currentTextChanged.connect(self.set_player_color)
        controls_layout.addWidget(QLabel("Play as:"))
        controls_layout.addWidget(self.color_selector)

        self.sidebar_layout.addLayout(controls_layout)

        # Status Label
        self.status_label = QLabel("")
        self.sidebar_layout.addWidget(self.status_label)

        # Timer (disabled by default, optional)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.get_html)
        self.timer.setInterval(1000)  # ms
        self.timer.start()

        # Signals
        self.web_view.loadFinished.connect(self.update_title)

        logger.info("GUI started!")
        self._STATUS = ""

    def set_player_color(self, color_label: str):
        self.player_color = color_label.lower()
        logger.info(f"Player color set to: {self.player_color}")

    def update_title(self):
        self.web_view.page().runJavaScript("console.warn = () => {};")
        self.web_view.page().runJavaScript("document.title", self.setWindowTitle)

    def get_html(self):
        self.status_label.setText("Reading board...")
        current_url = self.web_view.url().toString()

        if "game" in current_url:
            logger.info("Game page detected, fetching HTML.")

            if self._STATUS != "Game page detected, fetching HTML.":
                self._STATUS = "Game page detected, fetching HTML."
                QTimer.singleShot(5000, lambda: self.setGeometry(100, 100, 1920, 1080))

            self.web_view.page().runJavaScript(
                "document.documentElement.outerHTML", self.process_html
            )

        else:
            if not self._STATUS == "Not a game page, skipping HTML fetch.":
                self._STATUS = "Not a game page, skipping HTML fetch."
                logger.info("Not a game page, skipping HTML fetch.")
            return

    def process_html(self, html: str):
        if not html:
            logger.error("Received empty HTML.")
            self.status_label.setText("Empty HTML.")
            return

        soup = BeautifulSoup(html, "html.parser")

        try:
            player, turn_color = read_turn(soup)

            if player != turn_color:
                logger.debug("Turn of the rival")
                self.status_label.setText(f"Waiting for {turn_color}'s turn...")
                return

            logger.info(f"Player: {player}, Turn color: {turn_color}")
            position = read_FEN(soup, turn_color)

        except Exception as e:
            logger.error(f"Parsing error: {e}")
            self.status_label.setText("Error parsing board.")
            return

        logger.info(f"Detected position: {position}, turn: {turn_color}")

        if position == self.LAST_POSITION:
            self.status_label.setText("Position unchanged.")
            return

        self.LAST_POSITION = position
        self.PLAYER_COLOR = player
        self.status_label.setText("Analyzing position...")

        self.worker = StockfishWorker(position)
        self.worker.result_ready.connect(self.show_moves)
        self.worker.error.connect(self.on_engine_error)
        self.worker.start()

    def show_moves(self, moves: list):
        self.clear_sidebar()
        for ii, move in enumerate(moves):
            self.write_to_sidebar(move)
        self.status_label.setText("Top moves updated.")

    def on_engine_error(self, error_msg: str):
        logger.error(f"Engine error: {error_msg}")
        self.status_label.setText("Stockfish error.")

    def write_to_sidebar(self, text: str):
        self.top_movements_textedit.append(text)

    def clear_sidebar(self):
        self.top_movements_textedit.clear()

    def closeEvent(self, event: QCloseEvent):
        if self.timer.isActive():
            self.timer.stop()
        super().closeEvent(event)
