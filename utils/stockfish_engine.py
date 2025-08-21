import chess
import chess.engine
from typing import List


def friendly_move_description(board: chess.Board, san: str) -> str:
    """
    Convert a SAN move into a human-readable description like 'Knight g1 → f3'.

    Args:
        board (chess.Board): Current board position.
        san (str): Move in SAN format.

    Returns:
        str: Human-readable move description.
    """
    piece_names = {
        chess.PAWN: "Pawn",
        chess.KNIGHT: "Knight",
        chess.BISHOP: "Bishop",
        chess.ROOK: "Rook",
        chess.QUEEN: "Queen",
        chess.KING: "King",
    }
    board = board.copy()
    try:
        move = board.parse_san(san)
    except Exception as e:
        return f"(Invalid move: {san})"

    piece_type = board.piece_type_at(move.from_square)
    piece_name = piece_names.get(piece_type, "Piece")

    from_square = chess.square_name(move.from_square)
    to_square = chess.square_name(move.to_square)

    return f"{piece_name} {from_square} → {to_square}"


class Engine:
    STOCKFISH_PATH = "/Users/varo/Downloads/stockfish/stockfish-macos-m1-apple-silicon"

    @staticmethod
    def compute_moves(
        fen: str, depth: int = 6, top_n: int = 3, friendly: bool = True
    ) -> List[str]:
        """
        Given a FEN string, returns a list of best moves from Stockfish.

        Args:
            fen (str): FEN string of current board position
            depth (int): Search depth (higher = stronger but slower)
            top_n (int): Number of moves from the principal variation to return

        Returns:
            List[str]: A list of move strings (e.g., ['e4', 'd4', 'Nf3'])
        """
        try:
            board = chess.Board(fen)

            with chess.engine.SimpleEngine.popen_uci(Engine.STOCKFISH_PATH) as sf:
                result = sf.analyse(board, chess.engine.Limit(depth=depth))
                pv = result.get("pv")  # principal variation

                if not pv:
                    return ["No moves found"]

                moves = []
                friendly_moves = []
                temp_board = board.copy()
                for move in pv[:top_n]:
                    san = temp_board.san(move)
                    moves.append(san)
                    # Convert SAN moves to human-readable format
                    friendly_moves.append(friendly_move_description(temp_board, san))
                    temp_board.push(move)

                return friendly_moves if friendly else moves

        except Exception as e:
            return [f"Error: {str(e)}"]

    @staticmethod
    def best_moves(
        fen: str, depth: int = 6, top_n: int = 3, friendly: bool = True
    ) -> str:
        """
        Computes the best move for the given FEN position.

        Args:
            fen (str): FEN string of current board position
            depth (int): Search depth (higher = stronger but slower)
            top_n (int): Number of moves from the principal variation to return
            friendly (bool): Whether to return human-readable move descriptions

        Returns:
            str: The best move in SAN format or a friendly description
        """
        with chess.engine.SimpleEngine.popen_uci(Engine.STOCKFISH_PATH) as sf:
            board = chess.Board(fen)
            info = sf.analyse(board, chess.engine.Limit(depth=depth), multipv=top_n)

        # info is a list of dicts (one per move)
        best_moves = []
        for entry in info:
            move = entry["pv"][0]  # principal variation: best move in that line
            score = entry["score"].relative  # score from current player's perspective
            san = board.san(move)
            if friendly:
                san = friendly_move_description(board, san)
            else:
                san = san
            best_moves.append(f"{san} {score}")

        return best_moves


if __name__ == "__main__":
    # Example usage
    position = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    position2 = "2kr3r/ppb3pp/4p3/2q2p2/8/4PN2/PQ4PP/5R1K b - - 0 1"

    worker = Engine()
    moves = worker.best_moves(position2)
    print(f"Best moves: {moves}")
