from bs4 import BeautifulSoup
from CHlogger import get_logger

logger = get_logger(__name__)

PIECE_MAP = {
    "wp": "P",
    "wn": "N",
    "wb": "B",
    "wr": "R",
    "wq": "Q",
    "wk": "K",
    "bp": "p",
    "bn": "n",
    "bb": "b",
    "br": "r",
    "bq": "q",
    "bk": "k",
}


def extract_piece_and_square(classes: list[str]) -> tuple[str, str]:
    """Extract piece and square from HTML class list."""
    piece_class = next((cls for cls in classes if cls in PIECE_MAP), None)
    square_class = next((cls for cls in classes if cls.startswith("square-")), None)
    square_num = square_class.replace("square-", "") if square_class else None
    return PIECE_MAP.get(piece_class, ""), square_num


def read_FEN(soup: BeautifulSoup, turn: str = "") -> str:
    """
    Parse the board position from the HTML soup and return a FEN string.

    Args:
        soup (BeautifulSoup): Parsed HTML document.
        turn (str): The side to move ("white" or "black"). Optional.

    Returns:
        str: FEN string of the current position.
    """
    piece_divs = soup.select("wc-chess-board .piece")
    board = [["" for _ in range(8)] for _ in range(8)]

    for div in piece_divs:
        classes = div.get("class", [])
        piece_code, square_num = extract_piece_and_square(classes)

        if not piece_code or not square_num or len(square_num) != 2:
            logger.warning(f"Skipping div with unexpected classes: {classes}")
            continue

        try:
            col = int(square_num[0]) - 1
            row = abs(8 - int(square_num[1]))  # 0-indexed from top
            assert 0 <= row <= 7 and 0 <= col <= 7
        except (ValueError, AssertionError):
            logger.warning(f"Invalid square index: {square_num}")
            continue

        board[row][col] = piece_code

    # Log board matrix at debug level
    if logger.level <= 10:
        for rank in board:
            logger.debug(rank)

    # Convert board matrix to FEN string
    fen_rows = []
    for row in board:
        fen_row = ""
        empty = 0
        for square in row:
            if square == "":
                empty += 1
            else:
                if empty > 0:
                    fen_row += str(empty)
                    empty = 0
                fen_row += square
        if empty > 0:
            fen_row += str(empty)
        fen_rows.append(fen_row)

    fen_position = "/".join(fen_rows)

    # Determine turn if not provided
    if not turn:
        _, turn = read_turn(soup)

    side = "w" if turn == "white" else "b"
    return f"{fen_position} {side} - - 0 1"


def read_turn(soup: BeautifulSoup) -> tuple[str, str]:
    """
    Detect the player's side and current turn from HTML.

    Returns:
        tuple: (player_side, turn_side)
    """
    clock_divs = soup.select(".clock-component")
    player = ""
    turn = ""

    for div in clock_divs:
        classes = div.get("class", [])
        if len(classes) < 3:
            continue

        color = classes[2].replace("clock-", "")
        if "clock-bottom" in classes:
            player = color
        if len(classes) > 3:
            turn = color

    return player, turn


def get_fen(soup: BeautifulSoup) -> str:
    """Convenience function to get FEN from HTML soup."""
    _, turn = read_turn(soup)
    return read_FEN(soup, turn)


if __name__ == "__main__":
    import sys
    from pathlib import Path

    if len(sys.argv) < 2:
        print("Usage: python board_parser.py <path_to_html_file>")
        exit(1)

    html_path = Path(sys.argv[1])
    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()

    soup = BeautifulSoup(html, "html.parser")
    fen = get_fen(soup)
    print("Detected FEN:", fen)

    player, turn = read_turn(soup)
    print("Player side:", player)
    print("Turn:", turn)
