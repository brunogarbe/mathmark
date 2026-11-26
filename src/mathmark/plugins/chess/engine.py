"""A small, dependency-free chess rules engine.

It supports exactly what the chess plugin needs: FEN parsing and serialisation, legal move
generation (castling, en passant, promotion, pins), SAN/UCI move parsing, SAN generation with
check/mate suffixes, and a tolerant PGN reader. Standard chess only (no Chess960 castling).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

FILES = "abcdefgh"
START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
EMPTY_FEN = "8/8/8/8/8/8/8/8 w - - 0 1"

_KNIGHT = ((1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2))
_KING = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))
_ROOK = ((1, 0), (-1, 0), (0, 1), (0, -1))
_BISHOP = ((1, 1), (1, -1), (-1, 1), (-1, -1))
_PIECES = "PNBRQKpnbrqk"


class ChessError(ValueError):
    """Raised for invalid FEN, squares, moves or PGN."""


def square_name(index: int) -> str:
    """Return the algebraic name (`e4`) of a 0-63 square index (a1 = 0, h8 = 63)."""
    return FILES[index % 8] + str(index // 8 + 1)


def square_index(name: str) -> int:
    """Return the 0-63 index of an algebraic square name such as `e4`."""
    if len(name) != 2 or name[0] not in FILES or name[1] not in "12345678":
        raise ChessError(f"Invalid square {name!r}")
    return (int(name[1]) - 1) * 8 + FILES.index(name[0])


@dataclass(frozen=True)
class Move:
    """A move between two squares; *promo* is a lowercase piece letter or ''."""

    frm: int
    to: int
    promo: str = ""

    def uci(self) -> str:
        return square_name(self.frm) + square_name(self.to) + self.promo


def _color(piece: str) -> str:
    return "w" if piece.isupper() else "b"


@dataclass
class Position:
    """A chess position (board, side to move, castling rights, en-passant square, clocks)."""

    board: list[str] = field(default_factory=lambda: [""] * 64)
    turn: str = "w"
    castling: str = ""
    ep: int | None = None
    halfmove: int = 0
    fullmove: int = 1

    # ------------------------------------------------------------------ FEN
    @classmethod
    def from_fen(cls, fen: str) -> Position:
        """Parse *fen* (the last two fields are optional) or raise `ChessError`."""
        parts = fen.split()
        if len(parts) < 4 and len(parts) != 1 and len(parts) != 2:
            raise ChessError(f"Invalid FEN {fen!r}: expected at least 4 fields")
        if len(parts) > 6:
            raise ChessError(f"Invalid FEN {fen!r}: too many fields")
        placement = parts[0]
        turn = parts[1] if len(parts) > 1 else "w"
        castling = parts[2] if len(parts) > 2 else "-"
        ep_text = parts[3] if len(parts) > 3 else "-"
        ranks = placement.split("/")
        if len(ranks) != 8:
            raise ChessError(f"Invalid FEN {fen!r}: piece placement needs 8 ranks")
        board = [""] * 64
        for row, rank_text in enumerate(ranks):
            file = 0
            for ch in rank_text:
                if ch.isdigit() and ch != "0":
                    file += int(ch)
                elif ch in _PIECES:
                    if file > 7:
                        raise ChessError(f"Invalid FEN {fen!r}: rank {8 - row} is too long")
                    board[(7 - row) * 8 + file] = ch
                    file += 1
                else:
                    raise ChessError(f"Invalid FEN {fen!r}: unknown character {ch!r}")
            if file != 8:
                raise ChessError(f"Invalid FEN {fen!r}: rank {8 - row} does not have 8 squares")
        if turn not in ("w", "b"):
            raise ChessError(f"Invalid FEN {fen!r}: side to move must be 'w' or 'b'")
        if castling != "-" and (not castling or any(c not in "KQkq" for c in castling)):
            raise ChessError(f"Invalid FEN {fen!r}: bad castling field {castling!r}")
        ep: int | None = None
        if ep_text != "-":
            try:
                ep = square_index(ep_text)
            except ChessError:
                raise ChessError(f"Invalid FEN {fen!r}: bad en-passant square") from None
        try:
            half = int(parts[4]) if len(parts) > 4 else 0
            full = int(parts[5]) if len(parts) > 5 else 1
        except ValueError:
            raise ChessError(f"Invalid FEN {fen!r}: move counters must be numbers") from None
        pos = cls(board, turn, "" if castling == "-" else castling, ep, half, max(full, 1))
        for king, name in (("K", "white"), ("k", "black")):
            if board.count(king) > 1:
                raise ChessError(f"Invalid FEN {fen!r}: more than one {name} king")
        return pos

    def fen(self) -> str:
        """Serialise the position to a FEN string."""
        rows = []
        for rank in range(7, -1, -1):
            row, empty = "", 0
            for file in range(8):
                piece = self.board[rank * 8 + file]
                if piece:
                    row += (str(empty) if empty else "") + piece
                    empty = 0
                else:
                    empty += 1
            rows.append(row + (str(empty) if empty else ""))
        ep = square_name(self.ep) if self.ep is not None else "-"
        return (
            f"{'/'.join(rows)} {self.turn} {self.castling or '-'} {ep} "
            f"{self.halfmove} {self.fullmove}"
        )

    def copy(self) -> Position:
        return Position(
            list(self.board), self.turn, self.castling, self.ep, self.halfmove, self.fullmove
        )

    # --------------------------------------------------------------- attacks
    def king_square(self, color: str) -> int | None:
        king = "K" if color == "w" else "k"
        return self.board.index(king) if king in self.board else None

    def attacked(self, sq: int, by: str) -> bool:
        """Return True if colour *by* attacks square *sq*."""
        board = self.board
        f, r = sq % 8, sq // 8

        def at(df: int, dr: int) -> str:
            nf, nr = f + df, r + dr
            return board[nr * 8 + nf] if 0 <= nf < 8 and 0 <= nr < 8 else ""

        pawn = "P" if by == "w" else "p"
        pr = -1 if by == "w" else 1  # a white pawn attacks upward, so it sits below sq
        if at(-1, pr) == pawn or at(1, pr) == pawn:
            return True
        knight, king = ("N", "K") if by == "w" else ("n", "k")
        if any(at(df, dr) == knight for df, dr in _KNIGHT):
            return True
        if any(at(df, dr) == king for df, dr in _KING):
            return True
        rook_like, bishop_like = ("RQ", "BQ") if by == "w" else ("rq", "bq")
        for dirs, kinds in ((_ROOK, rook_like), (_BISHOP, bishop_like)):
            for df, dr in dirs:
                nf, nr = f + df, r + dr
                while 0 <= nf < 8 and 0 <= nr < 8:
                    piece = board[nr * 8 + nf]
                    if piece:
                        if piece in kinds:
                            return True
                        break
                    nf, nr = nf + df, nr + dr
        return False

    def in_check(self, color: str | None = None) -> bool:
        color = color or self.turn
        king = self.king_square(color)
        return king is not None and self.attacked(king, "b" if color == "w" else "w")

    # ------------------------------------------------------------ generation
    def _pseudo_moves(self) -> list[Move]:
        board, turn = self.board, self.turn
        white = turn == "w"
        moves: list[Move] = []

        def add_pawn(frm: int, to: int, last_rank: bool) -> None:
            if last_rank:
                moves.extend(Move(frm, to, p) for p in "qrbn")
            else:
                moves.append(Move(frm, to))

        for sq, piece in enumerate(board):
            if not piece or _color(piece) != turn:
                continue
            kind = piece.upper()
            f, r = sq % 8, sq // 8
            if kind == "P":
                d = 1 if white else -1
                nr = r + d
                if not 0 <= nr < 8:
                    continue
                last = nr == (7 if white else 0)
                if not board[nr * 8 + f]:
                    add_pawn(sq, nr * 8 + f, last)
                    if r == (1 if white else 6) and not board[(r + 2 * d) * 8 + f]:
                        moves.append(Move(sq, (r + 2 * d) * 8 + f))
                for df in (-1, 1):
                    nf = f + df
                    if not 0 <= nf < 8:
                        continue
                    to = nr * 8 + nf
                    target = board[to]
                    if target and _color(target) != turn:
                        add_pawn(sq, to, last)
                    elif not target and to == self.ep:
                        victim = board[r * 8 + nf]
                        if victim == ("p" if white else "P"):
                            moves.append(Move(sq, to))
            elif kind in "NK":
                for df, dr in _KNIGHT if kind == "N" else _KING:
                    nf, nr = f + df, r + dr
                    if 0 <= nf < 8 and 0 <= nr < 8:
                        target = board[nr * 8 + nf]
                        if not target or _color(target) != turn:
                            moves.append(Move(sq, nr * 8 + nf))
            else:
                dirs = _ROOK if kind == "R" else _BISHOP if kind == "B" else _ROOK + _BISHOP
                for df, dr in dirs:
                    nf, nr = f + df, r + dr
                    while 0 <= nf < 8 and 0 <= nr < 8:
                        target = board[nr * 8 + nf]
                        if not target:
                            moves.append(Move(sq, nr * 8 + nf))
                        else:
                            if _color(target) != turn:
                                moves.append(Move(sq, nr * 8 + nf))
                            break
                        nf, nr = nf + df, nr + dr
        moves.extend(self._castling_moves())
        return moves

    def _castling_moves(self) -> list[Move]:
        white = self.turn == "w"
        base = 0 if white else 56
        king, rook = ("K", "R") if white else ("k", "r")
        enemy = "b" if white else "w"
        rights = self.castling.upper() if white else self.castling.lower()
        out: list[Move] = []
        if self.board[base + 4] != king or self.attacked(base + 4, enemy):
            return out
        side = "K" if white else "k"
        if (
            side in rights
            and self.board[base + 7] == rook
            and not self.board[base + 5]
            and not self.board[base + 6]
            and not self.attacked(base + 5, enemy)
            and not self.attacked(base + 6, enemy)
        ):
            out.append(Move(base + 4, base + 6))
        side = "Q" if white else "q"
        if (
            side in rights
            and self.board[base] == rook
            and not self.board[base + 1]
            and not self.board[base + 2]
            and not self.board[base + 3]
            and not self.attacked(base + 3, enemy)
            and not self.attacked(base + 2, enemy)
        ):
            out.append(Move(base + 4, base + 2))
        return out

    def legal_moves(self) -> list[Move]:
        """All legal moves for the side to move."""
        mover = self.turn
        enemy = "b" if mover == "w" else "w"
        legal = []
        for move in self._pseudo_moves():
            after = self.make(move)
            king = after.king_square(mover)
            if king is None or not after.attacked(king, enemy):
                legal.append(move)
        return legal

    # ------------------------------------------------------------------ play
    def make(self, move: Move) -> Position:
        """Return the position after *move* (assumed legal)."""
        board = list(self.board)
        piece = board[move.frm]
        captured = board[move.to]
        white = self.turn == "w"
        kind = piece.upper()
        castling = self.castling
        ep: int | None = None

        if kind == "P" and not captured and move.to == self.ep and move.frm % 8 != move.to % 8:
            board[move.to + (-8 if white else 8)] = ""
        board[move.to] = piece
        board[move.frm] = ""
        if move.promo:
            board[move.to] = move.promo.upper() if white else move.promo.lower()
        if kind == "K" and abs(move.to - move.frm) == 2:
            if move.to > move.frm:
                board[move.frm + 1], board[move.frm + 3] = board[move.frm + 3], ""
            else:
                board[move.frm - 1], board[move.frm - 4] = board[move.frm - 4], ""
        if kind == "P" and abs(move.to - move.frm) == 16:
            ep = (move.frm + move.to) // 2
        if kind == "K":
            castling = (
                castling.replace("K", "").replace("Q", "")
                if white
                else (castling.replace("k", "").replace("q", ""))
            )
        for sq, right in ((0, "Q"), (7, "K"), (56, "q"), (63, "k")):
            if sq in (move.frm, move.to):
                castling = castling.replace(right, "")
        return Position(
            board,
            "b" if white else "w",
            castling,
            ep,
            0 if kind == "P" or captured else self.halfmove + 1,
            self.fullmove + (0 if white else 1),
        )

    # ------------------------------------------------------------------- SAN
    def san(self, move: Move, legal: list[Move] | None = None) -> str:
        """Return the standard algebraic notation of a legal *move*."""
        legal = self.legal_moves() if legal is None else legal
        piece = self.board[move.frm]
        kind = piece.upper()
        f = move.frm % 8
        if kind == "K" and abs(move.to - move.frm) == 2:
            text = "O-O" if move.to > move.frm else "O-O-O"
        else:
            capture = bool(self.board[move.to]) or (
                kind == "P" and move.to == self.ep and f != move.to % 8
            )
            if kind == "P":
                text = (FILES[f] + "x" if capture else "") + square_name(move.to)
                if move.promo:
                    text += "=" + move.promo.upper()
            else:
                others = [
                    o for o in legal if o != move and o.to == move.to and self.board[o.frm] == piece
                ]
                dis = ""
                if others:
                    if all(o.frm % 8 != f for o in others):
                        dis = FILES[f]
                    elif all(o.frm // 8 != move.frm // 8 for o in others):
                        dis = str(move.frm // 8 + 1)
                    else:
                        dis = square_name(move.frm)
                text = kind + dis + ("x" if capture else "") + square_name(move.to)
        after = self.make(move)
        if after.in_check():
            text += "#" if not after.legal_moves() else "+"
        return text

    def parse_move(self, text: str) -> Move:
        """Parse SAN (`Nf3`, `exd5`, `O-O`, `e8=Q`) or UCI (`e2e4`) into a legal `Move`."""
        raw = text.strip()
        clean = re.sub(r"(e\.p\.)|[+#!?]+$", "", raw).strip()
        legal = self.legal_moves()
        castle = clean.replace("0", "O")
        if castle in ("O-O", "O-O-O"):
            want = 2 if castle == "O-O" else -2
            for move in legal:
                if self.board[move.frm].upper() == "K" and move.to - move.frm == want:
                    return move
            raise ChessError(f"Illegal move {raw!r}")

        uci = re.fullmatch(r"([a-h][1-8])([a-h][1-8])([qrbnQRBN])?", clean)
        if uci:
            wanted = Move(
                square_index(uci.group(1)), square_index(uci.group(2)), (uci.group(3) or "").lower()
            )
            if wanted in legal:
                return wanted
            raise ChessError(f"Illegal move {raw!r}")

        m = re.fullmatch(r"([NBRQK])?([a-h])?([1-8])?[x:-]?([a-h][1-8])(?:=?([NBRQnbrq]))?", clean)
        if not m:
            raise ChessError(f"Cannot read move {raw!r}")
        piece, ffile, frank, dest, promo = m.groups()
        to = square_index(dest)
        kind = piece or "P"
        matches = []
        for move in legal:
            if move.to != to or self.board[move.frm].upper() != kind:
                continue
            if ffile and FILES[move.frm % 8] != ffile:
                continue
            if frank and str(move.frm // 8 + 1) != frank:
                continue
            if (promo or "").lower() != move.promo:
                continue
            matches.append(move)
        if not matches:
            raise ChessError(f"Illegal move {raw!r}")
        if len(matches) > 1:
            raise ChessError(f"Ambiguous move {raw!r}")
        return matches[0]


# ---------------------------------------------------------------------- PGN
@dataclass
class Game:
    """A parsed game: headers, the played moves and every position along the way."""

    headers: dict[str, str]
    positions: list[Position]  # positions[i] is the position after i plies
    moves: list[Move]
    sans: list[str]
    result: str = ""
    movetext: str = ""  # the movetext as written, with comments, NAGs and variations

    @property
    def start(self) -> Position:
        return self.positions[0]


def play_moves(start: Position, texts: list[str]) -> tuple[list[Position], list[Move], list[str]]:
    """Play SAN/UCI *texts* from *start*; returns (positions, moves, normalised SAN)."""
    positions = [start]
    moves: list[Move] = []
    sans: list[str] = []
    pos = start
    for ply, text in enumerate(texts, 1):
        try:
            move = pos.parse_move(text)
        except ChessError as exc:
            side = "White" if pos.turn == "w" else "Black"
            raise ChessError(f"{exc} (ply {ply}, {side} to move)") from None
        sans.append(pos.san(move))
        moves.append(move)
        pos = pos.make(move)
        positions.append(pos)
    return positions, moves, sans


_TAG_RE = re.compile(r'^\s*\[(\w+)\s+"((?:[^"\\]|\\.)*)"\s*\]\s*$')
_RESULTS = {"1-0", "0-1", "1/2-1/2", "*"}


def _strip_variations(text: str) -> str:
    out, depth = [], 0
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(depth - 1, 0)
        elif depth == 0:
            out.append(ch)
    return "".join(out)


def parse_pgn(text: str) -> Game:
    """Parse a single PGN game (tags + movetext); comments, NAGs and variations are skipped."""
    headers: dict[str, str] = {}
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        if not lines[i].strip():
            i += 1
            continue
        m = _TAG_RE.match(lines[i])
        if not m:
            break
        headers[m.group(1)] = m.group(2).replace('\\"', '"').replace("\\\\", "\\")
        i += 1
    movetext = "\n".join(lines[i:])
    raw_movetext = movetext.strip()
    movetext = re.sub(r"\{[^}]*\}", " ", movetext)
    movetext = re.sub(r";[^\n]*", " ", movetext)
    movetext = _strip_variations(movetext)
    movetext = re.sub(r"\$\d+", " ", movetext)

    texts: list[str] = []
    result = headers.get("Result", "")
    for token in movetext.split():
        if token in _RESULTS:
            result = token
            break
        token = re.sub(r"^\d+\.+", "", token)
        if token:
            texts.append(token)

    start_fen = headers.get("FEN")
    start = Position.from_fen(start_fen) if start_fen else Position.from_fen(START_FEN)
    positions, moves, sans = play_moves(start, texts)
    return Game(headers, positions, moves, sans, result, raw_movetext)


def move_list(start: Position, sans: list[str]) -> list[tuple[str, str, int]]:
    """Return `(number_label, san, ply)` triples; the label is '' for black moves."""
    out: list[tuple[str, str, int]] = []
    number = start.fullmove
    black_to_move = start.turn == "b"
    for ply, san in enumerate(sans, 1):
        if black_to_move:
            out.append((f"{number}..." if ply == 1 else "", san, ply))
            number += 1
        else:
            out.append((f"{number}.", san, ply))
        black_to_move = not black_to_move
    return out
