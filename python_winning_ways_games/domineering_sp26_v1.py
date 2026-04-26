"""
Domineering  —  Combinatorial Game Theory Analyzer
===================================================
From Winning Ways for your Mathematical Plays.

Rules:
  - LEFT  places dominoes VERTICALLY   (two cells in the same column, adjacent rows)
  - RIGHT places dominoes HORIZONTALLY (two cells in the same row, adjacent columns)
  - Normal play convention: last player to move wins

Controls (Play mode):
  Left's turn:  click the TOP  cell of a valid vertical pair
  Right's turn: click the LEFT cell of a valid horizontal pair
  Hover over empty cells to preview valid placements (highlighted in yellow).

Controls (Edit mode):
  Click cells to toggle occupied/empty.
  Change board size with the spinboxes and press Resize.

Requires Python 3.x with tkinter (standard library).
Run with:  python domineering_sp26_v1.py
"""

import tkinter as tk
from fractions import Fraction
from functools import lru_cache


# ============================================================
# CGT core
# ============================================================

def empty_board(rows: int, cols: int) -> tuple:
    return tuple('.' for _ in range(rows * cols))


def get_moves_left(board: tuple, rows: int, cols: int) -> list:
    """Left places vertical dominoes: click the top cell of a free pair."""
    moves = []
    for r in range(rows - 1):
        for c in range(cols):
            i = r * cols + c
            j = (r + 1) * cols + c
            if board[i] == '.' and board[j] == '.':
                b = list(board)
                b[i] = b[j] = 'X'
                moves.append(tuple(b))
    return moves


def get_moves_right(board: tuple, rows: int, cols: int) -> list:
    """Right places horizontal dominoes: click the left cell of a free pair."""
    moves = []
    for r in range(rows):
        for c in range(cols - 1):
            i = r * cols + c
            j = r * cols + c + 1
            if board[i] == '.' and board[j] == '.':
                b = list(board)
                b[i] = b[j] = 'X'
                moves.append(tuple(b))
    return moves


# ── Non-number game types ─────────────────────────────────────

class StarGame:
    """* = {0|0}: canonical first-player-wins game."""
    def __repr__(self): return "*"
    def __eq__(self, other): return isinstance(other, StarGame)
    def __hash__(self): return hash("StarGame")
    def __lt__(self, other): return NotImplemented
    def __gt__(self, other): return NotImplemented
    def __le__(self, other): return NotImplemented
    def __ge__(self, other): return NotImplemented


class HotGame:
    """
    A hot game {lo|hi} where lo > hi (Left's best option > Right's best option).
    The first player to move gains a strict advantage.
    Mean = (lo+hi)/2, Temperature = (lo-hi)/2.
    """
    def __init__(self, lo: Fraction, hi: Fraction):
        self.lo = lo
        self.hi = hi

    @property
    def mean(self) -> Fraction:
        return (self.lo + self.hi) / 2

    @property
    def temperature(self) -> Fraction:
        return (self.lo - self.hi) / 2

    def __repr__(self):
        return f"{{{_fmt(self.lo)}|{_fmt(self.hi)}}}"

    def __eq__(self, other):
        return isinstance(other, HotGame) and self.lo == other.lo and self.hi == other.hi

    def __hash__(self):
        return hash((self.lo, self.hi))

    def __lt__(self, other): return NotImplemented
    def __gt__(self, other): return NotImplemented
    def __le__(self, other): return NotImplemented
    def __ge__(self, other): return NotImplemented


STAR = StarGame()


def safe_max(vals):
    """max() over Fraction values only; skips StarGame and HotGame."""
    result = None
    for x in vals:
        if not isinstance(x, Fraction):
            continue
        result = x if result is None else (x if x > result else result)
    return result


def safe_min(vals):
    """min() over Fraction values only; skips StarGame and HotGame."""
    result = None
    for x in vals:
        if not isinstance(x, Fraction):
            continue
        result = x if result is None else (x if x < result else result)
    return result


def simplest_between(lo, hi) -> Fraction:
    """
    Simplest dyadic rational x with lo < x < hi.
    lo = max of Left's numeric options  (None means -inf)
    hi = min of Right's numeric options (None means +inf)
    """
    def ok(v):
        return (lo is None or v > lo) and (hi is None or v < hi)

    if ok(Fraction(0)):
        return Fraction(0)

    bound = max(abs(int(lo)) + 2 if lo is not None else 0,
                abs(int(hi)) + 2 if hi is not None else 0, 4)
    for n in range(0, bound + 1):
        for c in (Fraction(n), Fraction(-n)):
            if ok(c):
                return c

    i_lo = int(lo) - 1 if lo is not None else -512
    i_hi = int(hi) + 2 if hi is not None else 512
    den = 2
    while den <= 8192:
        n_lo = int(lo * den)     if lo is not None else i_lo * den
        n_hi = int(hi * den) + 1 if hi is not None else i_hi * den
        for num in range(n_lo, n_hi + 1):
            v = Fraction(num, den)
            if ok(v):
                return v
        den *= 2

    raise ValueError(f"simplest_between({lo}, {hi}): not found")


@lru_cache(maxsize=None)
def game_value(board: tuple, rows: int, cols: int):
    """
    CGT value of a Domineering position.
    Returns a Fraction, StarGame, or HotGame.

    Non-numeric options are filtered by safe_max/safe_min per the
    Number Avoidance Theorem, so simplest_between only sees numeric values.
    """
    lv = [game_value(b, rows, cols) for b in get_moves_left(board, rows, cols)]
    rv = [game_value(b, rows, cols) for b in get_moves_right(board, rows, cols)]
    lo = safe_max(lv)
    hi = safe_min(rv)

    if lo is None and hi is None:
        return Fraction(0)

    if lo is not None and hi is not None:
        if lo == hi:
            return STAR if lo == Fraction(0) else HotGame(lo, hi)
        if lo > hi:
            return HotGame(lo, hi)

    return simplest_between(lo, hi)


def who_wins(board: tuple, rows: int, cols: int) -> str:
    v = game_value(board, rows, cols)
    if isinstance(v, Fraction):
        if v > 0:   return "Left (vertical)"
        if v < 0:   return "Right (horizontal)"
        return "Second player"
    if isinstance(v, StarGame):
        return "First player (value = *)"
    if isinstance(v, HotGame):
        return "First player (hot game)"
    return "Unknown"


def _fmt(v) -> str:
    """Format a Fraction or game value as a short string."""
    if v is None:            return "∞"
    if isinstance(v, StarGame): return "*"
    if isinstance(v, HotGame):  return repr(v)
    if v.denominator == 1:   return str(v.numerator)
    return f"{v.numerator}/{v.denominator}"


def lr_expr(board: tuple, rows: int, cols: int) -> str:
    lv = [game_value(b, rows, cols) for b in get_moves_left(board, rows, cols)]
    rv = [game_value(b, rows, cols) for b in get_moves_right(board, rows, cols)]
    lo = safe_max(lv)
    hi = safe_min(rv)
    l = _fmt(lo) if lo is not None else "∅"
    r = _fmt(hi) if hi is not None else "∅"
    return f"{{ {l} | {r} }}"


def mean_and_temp(board: tuple, rows: int, cols: int):
    """
    Mean and temperature of a position.
    When only one player has options (a pure number position), temperature = 0
    and mean = the game value.  When both have options, use the thermograph
    formula: mean = (lo+hi)/2, temperature = |hi-lo|/2.
    """
    lv = [game_value(b, rows, cols) for b in get_moves_left(board, rows, cols)]
    rv = [game_value(b, rows, cols) for b in get_moves_right(board, rows, cols)]
    lo = safe_max(lv)
    hi = safe_min(rv)
    if lo is None and hi is None:
        return Fraction(0), Fraction(0)
    if lo is None or hi is None:
        # One-sided: pure number; temperature = 0, mean = value
        v = game_value(board, rows, cols)
        return (v, Fraction(0)) if isinstance(v, Fraction) else (Fraction(0), Fraction(0))
    if lo >= hi:
        return (lo + hi) / 2, (lo - hi) / 2   # hot game or star
    return (lo + hi) / 2, (hi - lo) / 2       # warm number position


# ============================================================
# Step-by-step solver
# ============================================================

class Step:
    def __init__(self, kind, **kw):
        self.kind = kind
        self.__dict__.update(kw)


def solve_steps(board: tuple, rows: int, cols: int) -> list:
    """
    Return a flat list of Step objects walking through the full {L|R}
    recursive computation for this position.
    """
    steps = []
    visited = set()

    def recurse(b, depth):
        if b in visited:
            return
        visited.add(b)

        lm = get_moves_left(b, rows, cols)
        rm = get_moves_right(b, rows, cols)
        steps.append(Step(kind="enter", board=b, depth=depth,
                          left_moves=lm, right_moves=rm))

        for m in lm + rm:
            recurse(m, depth + 1)

        lv = [game_value(m, rows, cols) for m in lm]
        rv = [game_value(m, rows, cols) for m in rm]
        lo = safe_max(lv)
        hi = safe_min(rv)
        value = game_value(b, rows, cols)
        mean, temp = mean_and_temp(b, rows, cols)

        steps.append(Step(kind="result", board=b, depth=depth,
                          left_moves=lm, right_moves=rm,
                          left_vals=lv, right_vals=rv,
                          lo=lo, hi=hi,
                          value=value, mean=mean, temp=temp,
                          is_empty=(not lm and not rm)))

    recurse(board, 0)
    return steps


# ============================================================
# Presets  (board dimensions and starting positions)
# ============================================================

PRESETS = [
    ("2×1  (value = 1)",        2, 1, empty_board(2, 1)),
    ("1×2  (value = −1)",       1, 2, empty_board(1, 2)),
    ("2×2  (hot {1|−1})",       2, 2, empty_board(2, 2)),
    ("4×1  (value = 2)",        4, 1, empty_board(4, 1)),
    ("1×4  (value = −2)",       1, 4, empty_board(1, 4)),
    ("2×3  (hot game)",         2, 3, empty_board(2, 3)),
    ("3×2  (hot game)",         3, 2, empty_board(3, 2)),
    ("3×3  (explore)",          3, 3, empty_board(3, 3)),
    ("4×4  (hot {½|−½}, slow)", 4, 4, empty_board(4, 4)),
]


# ============================================================
# Style
# ============================================================

BG         = "#1a1208"
PANEL_BG   = "#1e160a"
BORDER     = "#3a2e18"
FG         = "#f0e6c8"
DIM        = "#7a6a4a"
CELL_BG    = "#2a2010"
OCC_BG     = "#111008"
LEFT_COL   = "#4fc3f7"   # blue — Left (vertical)
RIGHT_COL  = "#ef5350"   # red  — Right (horizontal)
HINT_COL   = "#ffd740"   # yellow — hover hints
OCC_FG     = "#3a2e18"   # color of placed domino marks

CELL_W = 56
CELL_H = 56
PAD    = 6


# ============================================================
# Grid canvas widget
# ============================================================

class GridCanvas(tk.Frame):
    """
    Displays a Domineering board and handles interaction.

    Play mode:
      Left clicks the TOP  cell of a free vertical pair.
      Right clicks the LEFT cell of a free horizontal pair.
      Hover shows which cells would be covered (yellow).

    Edit mode:
      Click any cell to toggle occupied / empty.
    """

    def __init__(self, parent, rows, cols, board,
                 mode_getter, turn_getter,
                 on_move=None, on_edit=None,
                 dominoes=None, **kw):
        super().__init__(parent, bg=BG, **kw)
        self.rows      = rows
        self.cols      = cols
        self.board     = list(board)
        self.dominoes  = dominoes or []   # list of (player, r1, c1, r2, c2)
        self.mode_getter = mode_getter
        self.turn_getter = turn_getter
        self.on_move   = on_move or (lambda b, d: None)
        self.on_edit   = on_edit or (lambda b: None)
        self.hints: set = set()   # set of (r, c) to highlight

        self._make_canvas()
        self.draw()

    def _make_canvas(self):
        w = self.cols * (CELL_W + PAD) + PAD
        h = self.rows * (CELL_H + PAD) + PAD
        if hasattr(self, 'canvas'):
            self.canvas.destroy()
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0,
                                width=w, height=h)
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self._click)
        self.canvas.bind("<Motion>",   self._hover)
        self.canvas.bind("<Leave>",    self._leave)

    def set_board(self, board, rows=None, cols=None, dominoes=None):
        if rows is not None: self.rows = rows
        if cols is not None: self.cols = cols
        self.board    = list(board)
        self.dominoes = dominoes if dominoes is not None else []
        self.hints    = set()
        self._make_canvas()
        self.draw()

    # ── coordinate helpers ───────────────────────────────────

    def _cell_rect(self, r, c):
        x0 = PAD + c * (CELL_W + PAD)
        y0 = PAD + r * (CELL_H + PAD)
        return x0, y0, x0 + CELL_W, y0 + CELL_H

    def _cell_at(self, x, y):
        c = int((x - PAD) // (CELL_W + PAD))
        r = int((y - PAD) // (CELL_H + PAD))
        if 0 <= r < self.rows and 0 <= c < self.cols:
            x0, y0, x1, y1 = self._cell_rect(r, c)
            if x0 <= x < x1 and y0 <= y < y1:
                return r, c
        return None

    # ── valid move sets ──────────────────────────────────────

    def _left_tops(self):
        """Top cells of valid vertical placements for Left."""
        s = set()
        for r in range(self.rows - 1):
            for c in range(self.cols):
                i, j = r * self.cols + c, (r + 1) * self.cols + c
                if self.board[i] == '.' and self.board[j] == '.':
                    s.add((r, c))
        return s

    def _right_lefts(self):
        """Left cells of valid horizontal placements for Right."""
        s = set()
        for r in range(self.rows):
            for c in range(self.cols - 1):
                i, j = r * self.cols + c, r * self.cols + c + 1
                if self.board[i] == '.' and self.board[j] == '.':
                    s.add((r, c))
        return s

    # ── event handlers ───────────────────────────────────────

    def _hover(self, event):
        if self.mode_getter() != "play":
            return
        cell = self._cell_at(event.x, event.y)
        if cell is None:
            self.hints = set()
            self.draw()
            return
        r, c = cell
        if self.turn_getter() == "Left":
            valid = self._left_tops()
            self.hints = {(r, c), (r + 1, c)} if (r, c) in valid else set()
        else:
            valid = self._right_lefts()
            self.hints = {(r, c), (r, c + 1)} if (r, c) in valid else set()
        self.draw()

    def _leave(self, event):
        self.hints = set()
        self.draw()

    def _click(self, event):
        cell = self._cell_at(event.x, event.y)
        if cell is None:
            return
        r, c = cell
        mode = self.mode_getter()

        if mode == "edit":
            i = r * self.cols + c
            self.board[i] = 'X' if self.board[i] == '.' else '.'
            self.hints = set()
            self.draw()
            self.on_edit(list(self.board))
            return

        if mode != "play":
            return

        turn = self.turn_getter()
        if turn == "Left":
            if (r, c) in self._left_tops():
                i, j = r * self.cols + c, (r + 1) * self.cols + c
                self.board[i] = self.board[j] = 'X'
                self.dominoes = self.dominoes + [("L", r, c, r + 1, c)]
                self.hints = set()
                self.draw()
                self.on_move(list(self.board), list(self.dominoes))
        else:
            if (r, c) in self._right_lefts():
                i, j = r * self.cols + c, r * self.cols + c + 1
                self.board[i] = self.board[j] = 'X'
                self.dominoes = self.dominoes + [("R", r, c, r, c + 1)]
                self.hints = set()
                self.draw()
                self.on_move(list(self.board), list(self.dominoes))

    # ── drawing ──────────────────────────────────────────────

    def draw(self):
        cv = self.canvas
        cv.delete("all")

        # Build a set of cells that belong to placed dominoes
        domino_cells = {}   # (r,c) -> player ("L" or "R")
        for player, r1, c1, r2, c2 in self.dominoes:
            domino_cells[(r1, c1)] = player
            domino_cells[(r2, c2)] = player

        # Draw cell backgrounds
        for r in range(self.rows):
            for c in range(self.cols):
                x0, y0, x1, y1 = self._cell_rect(r, c)
                i = r * self.cols + c
                is_hint = (r, c) in self.hints
                player  = domino_cells.get((r, c))

                if is_hint:
                    bg = "#3a2d10"
                    ol = HINT_COL
                    ow = 3
                elif player == "L":
                    bg = "#14283a"
                    ol = LEFT_COL
                    ow = 2
                elif player == "R":
                    bg = "#3a1410"
                    ol = RIGHT_COL
                    ow = 2
                elif self.board[i] == 'X':
                    # Occupied by initial setup (edit mode)
                    bg = OCC_BG
                    ol = BORDER
                    ow = 1
                else:
                    bg = CELL_BG
                    ol = BORDER
                    ow = 1

                cv.create_rectangle(x0, y0, x1, y1,
                                    fill=bg, outline=ol, width=ow)
                # Coordinate label
                cv.create_text(x0 + 3, y1 - 3,
                               text=f"{r},{c}", fill=DIM,
                               font=("Courier", 7), anchor="sw")

        # Draw domino connectors (bridge between two cells)
        for player, r1, c1, r2, c2 in self.dominoes:
            col = LEFT_COL if player == "L" else RIGHT_COL
            x0a, y0a, x1a, y1a = self._cell_rect(r1, c1)
            x0b, y0b, x1b, y1b = self._cell_rect(r2, c2)
            # Merge the two cell rects into one domino rectangle
            mx0 = min(x0a, x0b) + 6
            my0 = min(y0a, y0b) + 6
            mx1 = max(x1a, x1b) - 6
            my1 = max(y1a, y1b) - 6
            cv.create_rectangle(mx0, my0, mx1, my1,
                                fill=col, outline=col, width=0)
            # Label: ↕ for Left (vertical), ↔ for Right (horizontal)
            symbol = "↕" if player == "L" else "↔"
            mcx = (mx0 + mx1) // 2
            mcy = (my0 + my1) // 2
            cv.create_text(mcx, mcy, text=symbol,
                           fill=BG, font=("Courier", 14, "bold"))

        # Draw hover hint symbols
        for r, c in self.hints:
            x0, y0, x1, y1 = self._cell_rect(r, c)
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            turn = self.turn_getter()
            col = LEFT_COL if turn == "Left" else RIGHT_COL
            cv.create_text(cx, cy, text="·",
                           fill=col, font=("Courier", 24))


# ============================================================
# Main application
# ============================================================

class DomineeringApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Domineering — CGT Analyzer")
        self.configure(bg=BG)
        self.resizable(True, True)

        self._rows     = 4
        self._cols     = 4
        self.rows_var  = tk.IntVar(value=self._rows)
        self.cols_var  = tk.IntVar(value=self._cols)
        self.board     = list(empty_board(self._rows, self._cols))
        self.dominoes  = []
        self.turn      = "Left"
        self._mode     = "play"
        self._game_over = False

        self._solve_steps_list = []
        self._solve_idx        = 0

        self._build_ui()
        self._refresh_info()

    def _mode_getter(self): return self._mode
    def _turn_getter(self): return self.turn

    # ── UI construction ───────────────────────────────────────

    def _build_ui(self):
        # ── Left side: board ──────────────────────────────────
        left = tk.Frame(self, bg=BG)
        left.pack(side=tk.LEFT, fill=tk.BOTH, padx=12, pady=12)

        self.grid_canvas = GridCanvas(
            left, self._rows, self._cols, self.board,
            self._mode_getter, self._turn_getter,
            on_move=self._on_move, on_edit=self._on_edit,
        )
        self.grid_canvas.pack()

        # Turn indicator
        self.turn_label = tk.Label(left, text="", bg=BG, fg=LEFT_COL,
                                   font=("Courier", 12, "bold"))
        self.turn_label.pack(pady=(6, 0))

        # Mode buttons
        btn_row = tk.Frame(left, bg=BG)
        btn_row.pack(fill=tk.X, pady=(6, 0))

        self.btn_play = tk.Button(btn_row, text="Play", width=6,
                                  bg="#3a2e18", fg=FG, relief="sunken",
                                  command=lambda: self._set_mode("play"))
        self.btn_play.pack(side=tk.LEFT, padx=2)

        self.btn_edit = tk.Button(btn_row, text="Edit", width=6,
                                  bg="#3a2e18", fg=FG, relief="flat",
                                  command=lambda: self._set_mode("edit"))
        self.btn_edit.pack(side=tk.LEFT, padx=2)

        self.btn_solve = tk.Button(btn_row, text="Solve", width=6,
                                   bg="#3a2e18", fg=FG, relief="flat",
                                   command=self._start_solve)
        self.btn_solve.pack(side=tk.LEFT, padx=2)

        self.btn_reset = tk.Button(btn_row, text="Reset", width=6,
                                   bg="#3a2e18", fg=FG, relief="flat",
                                   command=self._reset)
        self.btn_reset.pack(side=tk.LEFT, padx=2)

        # Board size controls
        size_row = tk.Frame(left, bg=BG)
        size_row.pack(fill=tk.X, pady=(8, 0))
        tk.Label(size_row, text="Rows:", bg=BG, fg=FG,
                 font=("Courier", 10)).pack(side=tk.LEFT)
        tk.Spinbox(size_row, from_=1, to=8, width=3, textvariable=self.rows_var,
                   bg=PANEL_BG, fg=FG, buttonbackground=PANEL_BG,
                   relief="flat").pack(side=tk.LEFT, padx=4)
        tk.Label(size_row, text="Cols:", bg=BG, fg=FG,
                 font=("Courier", 10)).pack(side=tk.LEFT)
        tk.Spinbox(size_row, from_=1, to=8, width=3, textvariable=self.cols_var,
                   bg=PANEL_BG, fg=FG, buttonbackground=PANEL_BG,
                   relief="flat").pack(side=tk.LEFT, padx=4)
        tk.Button(size_row, text="Resize", bg="#3a2e18", fg=FG,
                  relief="flat", padx=4,
                  command=self._resize).pack(side=tk.LEFT, padx=4)

        # Preset selector
        preset_row = tk.Frame(left, bg=BG)
        preset_row.pack(fill=tk.X, pady=(6, 0))
        tk.Label(preset_row, text="Preset:", bg=BG, fg=FG,
                 font=("Courier", 10)).pack(side=tk.LEFT)
        self._preset_var = tk.StringVar(value=PRESETS[0][0])
        menu = tk.OptionMenu(preset_row, self._preset_var,
                             *[p[0] for p in PRESETS],
                             command=self._load_preset)
        menu.config(bg=PANEL_BG, fg=FG, relief="flat",
                    highlightthickness=0, activebackground="#3a2e18")
        menu["menu"].config(bg=PANEL_BG, fg=FG)
        menu.pack(side=tk.LEFT, padx=4)

        # ── Right side: CGT info + solver ─────────────────────
        right = tk.Frame(self, bg=PANEL_BG, bd=1, relief="solid")
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True,
                   padx=(0, 12), pady=12)

        tk.Label(right, text="CGT Analysis", bg=PANEL_BG, fg=FG,
                 font=("Courier", 13, "bold")).pack(pady=(10, 4))

        self.info_text = tk.Text(right, bg=PANEL_BG, fg=FG,
                                 font=("Courier", 11), relief="flat",
                                 state="disabled", width=36, height=9)
        self.info_text.pack(padx=10, fill=tk.X)

        tk.Frame(right, bg=BORDER, height=1).pack(fill=tk.X, padx=10, pady=8)

        # Solver controls
        tk.Label(right, text="Step-by-Step Solver", bg=PANEL_BG, fg=FG,
                 font=("Courier", 11, "bold")).pack()

        nav = tk.Frame(right, bg=PANEL_BG)
        nav.pack(pady=4)
        self.btn_prev = tk.Button(nav, text="◀ Prev", bg="#3a2e18", fg=FG,
                                  relief="flat", padx=6,
                                  command=self._solve_prev)
        self.btn_prev.pack(side=tk.LEFT, padx=4)
        self._step_label = tk.Label(nav, text="", bg=PANEL_BG, fg=DIM,
                                    font=("Courier", 10))
        self._step_label.pack(side=tk.LEFT, padx=4)
        self.btn_next = tk.Button(nav, text="Next ▶", bg="#3a2e18", fg=FG,
                                  relief="flat", padx=6,
                                  command=self._solve_next)
        self.btn_next.pack(side=tk.LEFT, padx=4)

        self.solver_text = tk.Text(right, bg=PANEL_BG, fg=FG,
                                   font=("Courier", 10), relief="flat",
                                   state="disabled", width=36, height=20)
        self.solver_text.pack(padx=10, pady=(0, 10), fill=tk.BOTH, expand=True)

    # ── event handlers ────────────────────────────────────────

    def _set_mode(self, mode):
        self._mode = mode
        for btn, m in [(self.btn_play, "play"),
                       (self.btn_edit, "edit"),
                       (self.btn_solve, "solve")]:
            btn.config(relief="sunken" if mode == m else "flat")
        self._refresh_turn_label()

    def _on_move(self, new_board, new_dominoes):
        self.board    = new_board
        self.dominoes = new_dominoes
        self.turn     = "Right" if self.turn == "Left" else "Left"

        # Check for game over
        board_t = tuple(self.board)
        left_can  = bool(get_moves_left(board_t,  self._rows, self._cols))
        right_can = bool(get_moves_right(board_t, self._rows, self._cols))

        if self.turn == "Left" and not left_can:
            self._game_over = True
            self.turn_label.config(text="Right wins! (Left has no moves)",
                                   fg=RIGHT_COL)
            self._refresh_info()
            return
        if self.turn == "Right" and not right_can:
            self._game_over = True
            self.turn_label.config(text="Left wins! (Right has no moves)",
                                   fg=LEFT_COL)
            self._refresh_info()
            return

        self._game_over = False
        self._refresh_info()

    def _on_edit(self, new_board):
        self.board    = new_board
        self.dominoes = []
        self._refresh_info()

    def _reset(self):
        self.board    = list(empty_board(self._rows, self._cols))
        self.dominoes = []
        self.turn     = "Left"
        self._game_over = False
        self.grid_canvas.set_board(self.board, self._rows, self._cols,
                                   dominoes=[])
        self._set_mode("play")
        self._refresh_info()

    def _resize(self):
        r, c = self.rows_var.get(), self.cols_var.get()
        self._rows, self._cols = r, c
        self.board    = list(empty_board(r, c))
        self.dominoes = []
        self.turn     = "Left"
        self._game_over = False
        self.grid_canvas.set_board(self.board, r, c, dominoes=[])
        self._set_mode("play")
        self._refresh_info()

    def _load_preset(self, name):
        for pname, pr, pc, pboard in PRESETS:
            if pname == name:
                self._rows, self._cols = pr, pc
                self.rows_var.set(pr)
                self.cols_var.set(pc)
                self.board    = list(pboard)
                self.dominoes = []
                self.turn     = "Left"
                self._game_over = False
                self.grid_canvas.set_board(self.board, pr, pc, dominoes=[])
                self._set_mode("play")
                self._refresh_info()
                break

    def _start_solve(self):
        board_t = tuple(self.board)
        self._solve_steps_list = solve_steps(board_t, self._rows, self._cols)
        self._solve_idx = 0
        self._set_mode("solve")
        self._show_solve_step()

    def _solve_next(self):
        if self._solve_idx < len(self._solve_steps_list) - 1:
            self._solve_idx += 1
            self._show_solve_step()

    def _solve_prev(self):
        if self._solve_idx > 0:
            self._solve_idx -= 1
            self._show_solve_step()

    # ── display ───────────────────────────────────────────────

    def _refresh_info(self):
        if self._mode != "solve":
            self.grid_canvas.set_board(self.board, self._rows, self._cols,
                                       dominoes=self.dominoes)
        self._refresh_turn_label()

        board_t = tuple(self.board)
        try:
            v      = game_value(board_t, self._rows, self._cols)
            val_s  = _fmt(v)
            lr     = lr_expr(board_t, self._rows, self._cols)
            m, t   = mean_and_temp(board_t, self._rows, self._cols)
            mean_s = _fmt(m)
            temp_s = _fmt(t) if t is not None else "∞"
            win_s  = who_wins(board_t, self._rows, self._cols)
        except Exception as e:
            val_s = lr = mean_s = temp_s = win_s = f"Error: {e}"

        lines = [
            f"Board:       {self._rows} × {self._cols}",
            f"Value:       {val_s}",
            f"{lr}",
            f"Mean:        {mean_s}",
            f"Temperature: {temp_s}",
            f"",
            f"Winner:      {win_s}",
        ]
        self._set_text(self.info_text, "\n".join(lines))

    def _refresh_turn_label(self):
        if self._game_over:
            return
        if self._mode == "edit":
            self.turn_label.config(text="[Edit mode — click to toggle cells]",
                                   fg=HINT_COL)
        elif self._mode == "solve":
            self.turn_label.config(text="[Solve mode]", fg=LEFT_COL)
        else:
            col    = LEFT_COL if self.turn == "Left" else RIGHT_COL
            symbol = "↕ vertical" if self.turn == "Left" else "↔ horizontal"
            self.turn_label.config(
                text=f"{self.turn}'s turn  ({symbol})", fg=col)

    def _show_solve_step(self):
        steps = self._solve_steps_list
        if not steps:
            return
        step  = steps[self._solve_idx]
        total = len(steps)
        self._step_label.config(text=f"{self._solve_idx + 1}/{total}")

        # Show the board for this step
        self.grid_canvas.set_board(step.board, self._rows, self._cols,
                                   dominoes=[])
        lines = []
        ind   = "  " * min(step.depth, 4)   # cap indent at 4 levels

        for row in _board_lines(step.board, self._rows, self._cols):
            lines.append(f"{ind}{row}")

        if step.kind == "enter":
            nl = len(step.left_moves)
            nr = len(step.right_moves)
            lines.append(f"{ind}Left  moves: {nl}")
            lines.append(f"{ind}Right moves: {nr}")
            if nl == 0 and nr == 0:
                lines.append(f"{ind}→ no moves: value = 0")
        else:
            lv_s = [_fmt(v) for v in step.left_vals]
            rv_s = [_fmt(v) for v in step.right_vals]
            lo_s = _fmt(step.lo) if step.lo is not None else "∅"
            hi_s = _fmt(step.hi) if step.hi is not None else "∅"
            lines.append(f"{ind}L options: [{', '.join(lv_s) or '∅'}]")
            lines.append(f"{ind}R options: [{', '.join(rv_s) or '∅'}]")
            lines.append(f"{ind}Best L: {lo_s}   Best R: {hi_s}")
            lines.append(f"{ind}→ value = {_fmt(step.value)}")
            if step.mean is not None:
                m_s = _fmt(step.mean)
                t_s = _fmt(step.temp) if step.temp is not None else "∞"
                lines.append(f"{ind}  mean={m_s}, temp={t_s}")

        self._set_text(self.solver_text, "\n".join(lines))

    @staticmethod
    def _set_text(widget, text):
        widget.config(state="normal")
        widget.delete("1.0", tk.END)
        widget.insert(tk.END, text)
        widget.config(state="disabled")


# ============================================================
# Helpers
# ============================================================

def _board_lines(board: tuple, rows: int, cols: int) -> list:
    """Render board as a list of ASCII strings for the solver display."""
    lines = []
    for r in range(rows):
        row = []
        for c in range(cols):
            cell = board[r * cols + c]
            row.append("." if cell == '.' else "■")
        lines.append(" ".join(row))
    return lines


# ============================================================
# Entry point
# ============================================================

if __name__ == "__main__":
    app = DomineeringApp()
    app.mainloop()
