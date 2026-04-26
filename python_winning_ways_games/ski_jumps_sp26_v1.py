"""
Ski Jumps  —  Combinatorial Game Theory Analyzer  (v1)
=======================================================
From Winning Ways for your Mathematical Plays.

Rules:
  - LEFT  plays Blue  (B): move LEFT  — slide one square, or jump over an adjacent Red
  - RIGHT plays Red   (R): move RIGHT — slide one square, or jump over an adjacent Blue
  - No backward moves; no jumping your own kind
  - Normal play convention: last player to move wins

When Red pieces are to the LEFT of Blue pieces they move toward each other
(analogous to Frogs & Toads) and yield rich CGT values.

Features:
  - Play the game interactively
  - Live CGT analysis: value, {L|R}, mean, temperature
  - Step-by-step {L|R} solver
  - Game addition: two boards whose values sum
  - Edit mode: build any position

Requires Python 3.x with tkinter (standard library).
Run with:  python ski_jumps_sp26_v1.py
"""

import tkinter as tk
from fractions import Fraction
from functools import lru_cache


# ============================================================
# CGT core
# ============================================================

def get_moves_left(board: tuple) -> list:
    """Left moves Blue (B) pieces one step LEFT: slide or jump over adjacent Red."""
    moves, n = [], len(board)
    for i, cell in enumerate(board):
        if cell != 'B':
            continue
        # Slide left
        if i - 1 >= 0 and board[i - 1] == '.':
            b = list(board); b[i], b[i - 1] = '.', 'B'; moves.append(tuple(b))
        # Jump left over adjacent Red
        if i - 1 >= 0 and board[i - 1] == 'R' and i - 2 >= 0 and board[i - 2] == '.':
            b = list(board); b[i], b[i - 2] = '.', 'B'; moves.append(tuple(b))
    return moves


def get_moves_right(board: tuple) -> list:
    """Right moves Red (R) pieces one step RIGHT: slide or jump over adjacent Blue."""
    moves, n = [], len(board)
    for i, cell in enumerate(board):
        if cell != 'R':
            continue
        # Slide right
        if i + 1 < n and board[i + 1] == '.':
            b = list(board); b[i], b[i + 1] = '.', 'R'; moves.append(tuple(b))
        # Jump right over adjacent Blue
        if i + 1 < n and board[i + 1] == 'B' and i + 2 < n and board[i + 2] == '.':
            b = list(board); b[i], b[i + 2] = '.', 'R'; moves.append(tuple(b))
    return moves


def safe_max(vals):
    """max() over Fraction values only; returns None if no numeric values."""
    result = None
    for x in vals:
        if not isinstance(x, Fraction):
            continue
        result = x if result is None else (x if x > result else result)
    return result


def safe_min(vals):
    """min() over Fraction values only; returns None if no numeric values."""
    result = None
    for x in vals:
        if not isinstance(x, Fraction):
            continue
        result = x if result is None else (x if x < result else result)
    return result


def simplest_between(lo, hi) -> Fraction:
    """
    Simplest dyadic rational x with lo < x < hi.
    lo = max(Left options)  or None  (meaning -inf)
    hi = min(Right options) or None  (meaning +inf)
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
    i_hi = int(hi) + 2 if hi is not None else  512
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


# ── Non-number game representations ──────────────────────────

class StarGame:
    """
    Represents * = {0|0}: the canonical first-player-wins game.
    Star is its own negative: * + * = 0.
    """
    def __repr__(self):
        return "*"

    def __eq__(self, other):
        return isinstance(other, StarGame)

    def __lt__(self, other): return NotImplemented
    def __gt__(self, other): return NotImplemented
    def __le__(self, other): return NotImplemented
    def __ge__(self, other): return NotImplemented


class HotGame:
    """
    Represents a hot game {lo | hi} where lo > hi (Left's best > Right's best).
    This is NOT a number; it has mean = (lo+hi)/2 and temperature = (lo-hi)/2.
    The first player (whoever moves next) gains an advantage.
    """
    def __init__(self, lo: Fraction, hi: Fraction):
        self.lo = lo   # best Left option value
        self.hi = hi   # best Right option value

    @property
    def mean(self) -> Fraction:
        return (self.lo + self.hi) / 2

    @property
    def temperature(self) -> Fraction:
        return (self.lo - self.hi) / 2

    def __repr__(self):
        return f"{{{self.lo}|{self.hi}}}"

    def __eq__(self, other):
        return isinstance(other, HotGame) and self.lo == other.lo and self.hi == other.hi

    def __lt__(self, other): return NotImplemented
    def __gt__(self, other): return NotImplemented
    def __le__(self, other): return NotImplemented
    def __ge__(self, other): return NotImplemented


STAR = StarGame()


@lru_cache(maxsize=None)
def game_value(board: tuple):
    """
    Returns the CGT value of `board` as a Fraction, StarGame, or HotGame.
    Non-numeric options (StarGame, HotGame) are filtered by safe_max/safe_min
    per the Number Avoidance Theorem, so simplest_between only sees numbers.
    """
    lv = [game_value(b) for b in get_moves_left(board)]
    rv = [game_value(b) for b in get_moves_right(board)]
    lo = safe_max(lv)   # best numeric Left option (or None)
    hi = safe_min(rv)   # best numeric Right option (or None)

    if lo is None and hi is None:
        return Fraction(0)

    if lo is not None and hi is not None:
        if lo == hi:
            # {v|v} — for v=0 this is *, otherwise a star-like non-number
            return STAR if lo == Fraction(0) else HotGame(lo, hi)
        if lo > hi:
            # Hot game: first player gains a strict advantage
            return HotGame(lo, hi)

    return simplest_between(lo, hi)


def best_options(board: tuple):
    """Return (best_l, best_r) as Fraction|None for a position."""
    lv = [game_value(b) for b in get_moves_left(board)]
    rv = [game_value(b) for b in get_moves_right(board)]
    return safe_max(lv), safe_min(rv)


def mean_and_temp(board: tuple):
    """
    Mean and temperature of a position.
    When only one player has options (a pure number position), temperature = 0
    and mean = the game value.  When both have options, use the thermograph
    formula: mean = (lo+hi)/2, temperature = |hi-lo|/2.
    """
    best_l, best_r = best_options(board)
    if best_l is None and best_r is None:
        return Fraction(0), Fraction(0)
    if best_l is None or best_r is None:
        # One-sided: pure number; temperature = 0, mean = value
        v = game_value(board)
        return (v, Fraction(0)) if isinstance(v, Fraction) else (Fraction(0), Fraction(0))
    if best_l >= best_r:
        return (best_l + best_r) / 2, (best_l - best_r) / 2   # hot game or star
    return (best_l + best_r) / 2, (best_r - best_l) / 2       # warm number position


def who_wins(board: tuple) -> str:
    v = game_value(board)
    if isinstance(v, Fraction):
        if v > 0:
            return "Left (Blue) wins"
        elif v < 0:
            return "Right (Red) wins"
        else:
            return "Second player wins"
    elif isinstance(v, StarGame):
        return "First player wins (value = *)"
    elif isinstance(v, HotGame):
        # For {n|n} (lo == hi, n != 0): mean = n, temp = 0 → winner determined by mean
        if v.lo == v.hi:
            if v.lo > 0:
                return "Left (Blue) wins (value = n*, n>0)"
            elif v.lo < 0:
                return "Right (Red) wins (value = n*, n<0)"
        # For strictly hot games (lo > hi): first player wins
        return "First player wins (hot game)"
    return "Unknown"


def format_val(v) -> str:
    if v is None:
        return "∞"
    if isinstance(v, StarGame):
        return "*"
    if isinstance(v, HotGame):
        return repr(v)
    if isinstance(v, Fraction):
        if v.denominator == 1:
            return str(v.numerator)
        return f"{v.numerator}/{v.denominator}"
    return str(v)


def lr_expr(board: tuple) -> str:
    best_l, best_r = best_options(board)
    l = format_val(best_l) if best_l is not None else "∅"
    r = format_val(best_r) if best_r is not None else "∅"
    return f"{{ {l} | {r} }}"


# ============================================================
# Step-by-step solver
# ============================================================

class Step:
    def __init__(self, kind, **kw):
        self.kind = kind
        self.__dict__.update(kw)


def solve_steps(board: tuple) -> list:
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

        lm = get_moves_left(b)
        rm = get_moves_right(b)
        steps.append(Step(kind="enter", board=b, depth=depth,
                          left_moves=lm, right_moves=rm))

        # Recurse into sub-positions first
        for m in lm + rm:
            recurse(m, depth + 1)

        lv = [game_value(m) for m in lm]
        rv = [game_value(m) for m in rm]
        best_l = safe_max(lv)
        best_r = safe_min(rv)
        value  = game_value(b)
        mean, temp = mean_and_temp(b)

        steps.append(Step(kind="result", board=b, depth=depth,
                          left_moves=lm, right_moves=rm,
                          left_vals=lv, right_vals=rv,
                          best_l=best_l, best_r=best_r,
                          value=value, mean=mean, temp=temp,
                          is_empty=(not lm and not rm)))

    recurse(board, 0)
    return steps


# ============================================================
# Presets  (labels verified by headless computation below)
# ============================================================

# Note: Blue (B) = Left player, moves LEFT.  Red (R) = Right player, moves RIGHT.
# Pieces with room in their direction of travel can move.
# R left of B → pieces move toward each other → rich CGT values.
# B left of R → pieces move away → immediate value 0 (B.R example).
#
# All values verified by headless computation.

PRESETS = [
    # Single pieces with room to move (piece can make at least one move)
    (".B   (value=1)",            ('.', 'B')),          # Blue slides left: {0|} = 1
    ("R.   (value=-1)",           ('R', '.')),          # Red slides right: {|-0} = -1
    ("..B  (value=2)",            ('.', '.', 'B')),     # Blue slides 2 steps: value = 2
    ("R..  (value=-2)",           ('R', '.', '.')),     # Red slides 2 steps: value = -2
    # Moving apart (Blue left of Red) — value 0, no interaction
    ("B.R  (value=0)",            ('B', '.', 'R')),
    # Moving toward each other (Red left of Blue)
    ("R.B  (value=*)",            ('R', '.', 'B')),     # {0|0} = *
    ("R..B (value=0,t=1/2)",      ('R', '.', '.', 'B')),  # warm, t=1/2
    ("R.RB (value=-1/2)",         ('R', '.', 'R', 'B')),  # Right advantage
    ("RB.B (value=1/2)",          ('R', 'B', '.', 'B')),  # Left advantage
    ("RR.BB (hot,mean=0,t=1)",    ('R', 'R', '.', 'B', 'B')),  # {1|-1}, hot
    ("R.R.B (value=-1*)",         ('R', '.', 'R', '.', 'B')),  # {-1|-1}
    ("R.B.B (value=1*)",          ('R', '.', 'B', '.', 'B')),  # {1|1}
]


# ============================================================
# Style
# ============================================================

BG         = "#0a0d1a"
PANEL_BG   = "#0e1220"
PANEL2_BG  = "#080c14"
BORDER     = "#1a2a3a"
FG         = "#c8d8f0"
DIM        = "#4a6a8a"
BLUE_PIECE = "#4fc3f7"
RED_PIECE  = "#ef5350"
CELL_BG    = "#101828"
YELLOW_COL = "#ffd740"
ORANGE_COL = "#ffab40"
PURPLE_COL = "#ce93d8"
GREEN_COL  = "#69f0ae"
RED_COL    = "#ef5350"
BLUE_COL   = "#4fc3f7"
GROUND_COL = "#1a3a5a"

CELL_W = 64
CELL_H = 64
PAD    = 8


# ============================================================
# Board canvas widget  (reusable for single + addition panels)
# ============================================================

class BoardCanvas(tk.Frame):
    """
    A self-contained board widget.  Calls on_move(new_board_list) when
    a legal move is made (play mode) or on_edit(new_board_list) when
    a cell is cycled (edit mode).
    """

    def __init__(self, parent, board, mode_getter,
                 on_move=None, on_edit=None, **kw):
        super().__init__(parent, bg=CELL_BG, **kw)
        self.board       = list(board)
        self.mode_getter = mode_getter   # callable → "play" | "edit"
        self.on_move     = on_move or (lambda b: None)
        self.on_edit     = on_edit or (lambda b: None)
        self.selected    = None
        self.hints: set  = set()

        self.canvas = tk.Canvas(self, bg=CELL_BG, highlightthickness=0,
                                height=CELL_H + 2 * PAD)
        self.canvas.pack(fill=tk.X)
        self.canvas.bind("<Button-1>", self._click)
        self.draw()

    # ── drawing ──────────────────────────────────────────────

    def draw(self):
        c = self.canvas
        c.delete("all")
        n = len(self.board)
        w = n * (CELL_W + PAD) + PAD
        c.config(width=w)

        # Slope/ground line
        c.create_line(0, CELL_H + PAD + 4, w, CELL_H + PAD + 4,
                      fill=GROUND_COL, width=3)

        for i, cell in enumerate(self.board):
            x0 = PAD + i * (CELL_W + PAD)
            y0 = PAD
            x1, y1 = x0 + CELL_W, y0 + CELL_H
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2

            is_sel  = (i == self.selected)
            is_hint = (i in self.hints)
            bg = "#182030" if is_sel else ("#141c28" if is_hint else CELL_BG)
            ol = YELLOW_COL if is_sel else (GREEN_COL if is_hint else BORDER)
            ow = 3 if (is_sel or is_hint) else 1

            c.create_rectangle(x0, y0, x1, y1,
                               fill=bg, outline=ol, width=ow,
                               tags=f"cell_{i}")
            # Index label
            c.create_text(x0 + 4, y1 - 4, text=str(i),
                          fill=DIM, font=("Courier", 7), anchor="sw")

            if cell == 'B':
                self._draw_blue(c, x0, y0, x1, y1, cx, cy)
            elif cell == 'R':
                self._draw_red(c, x0, y0, x1, y1, cx, cy)
            else:
                c.create_text(cx, cy, text="·", fill=DIM,
                              font=("Courier", 22))

    def _draw_blue(self, c, x0, y0, x1, y1, cx, cy):
        """Draw a Blue (Left) ski jumper piece — moves LEFT."""
        # Body — oval
        c.create_oval(x0 + 12, y0 + 18, x1 - 12, y1 - 12,
                      fill="#0d47a1", outline=BLUE_PIECE, width=2)
        # Head
        c.create_oval(cx - 10, y0 + 8, cx + 10, y0 + 24,
                      fill="#1565c0", outline=BLUE_PIECE, width=2)
        # Arrow showing direction (LEFT)
        c.create_line(cx + 8, cy - 8, cx - 8, cy - 8,
                      fill=BLUE_PIECE, width=2, arrow=tk.LAST)
        # Skis (horizontal lines at bottom)
        c.create_line(x0 + 6, y1 - 8, cx - 2, y1 - 8,
                      fill=BLUE_PIECE, width=3)
        c.create_line(x0 + 8, y1 - 4, cx, y1 - 4,
                      fill="#0d47a1", width=2)
        # Label
        c.create_text(cx + 12, y1 - 6, text="B",
                      fill=BLUE_PIECE, font=("Courier", 9, "bold"))

    def _draw_red(self, c, x0, y0, x1, y1, cx, cy):
        """Draw a Red (Right) ski jumper piece — moves RIGHT."""
        # Body — oval
        c.create_oval(x0 + 12, y0 + 18, x1 - 12, y1 - 12,
                      fill="#b71c1c", outline=RED_PIECE, width=2)
        # Head
        c.create_oval(cx - 10, y0 + 8, cx + 10, y0 + 24,
                      fill="#c62828", outline=RED_PIECE, width=2)
        # Arrow showing direction (RIGHT)
        c.create_line(cx - 8, cy - 8, cx + 8, cy - 8,
                      fill=RED_PIECE, width=2, arrow=tk.LAST)
        # Skis (horizontal lines at bottom)
        c.create_line(cx + 2, y1 - 8, x1 - 6, y1 - 8,
                      fill=RED_PIECE, width=3)
        c.create_line(cx, y1 - 4, x1 - 8, y1 - 4,
                      fill="#b71c1c", width=2)
        # Label
        c.create_text(cx - 12, y1 - 6, text="R",
                      fill=RED_PIECE, font=("Courier", 9, "bold"))

    # ── interaction ───────────────────────────────────────────

    def _click(self, event):
        idx = self._cell_at(event.x, event.y)
        if idx is None:
            self.selected = None
            self.hints    = set()
            self.draw()
            return

        if self.mode_getter() == "edit":
            cycle = {'.': 'B', 'B': 'R', 'R': '.'}
            self.board[idx] = cycle[self.board[idx]]
            self.on_edit(list(self.board))
            self.draw()
            return

        cell = self.board[idx]
        if self.selected is None:
            if cell in ('B', 'R'):
                self.selected = idx
                self.hints    = self._valid_dests(idx, cell)
                self.draw()
        else:
            sel_cell = self.board[self.selected]
            if idx in self.hints:
                new_board = list(self.board)
                new_board[self.selected] = '.'
                new_board[idx]           = sel_cell
                self.board    = new_board
                self.selected = None
                self.hints    = set()
                self.on_move(list(self.board))
                self.draw()
            elif cell in ('B', 'R'):
                self.selected = idx
                self.hints    = self._valid_dests(idx, cell)
                self.draw()
            else:
                self.selected = None
                self.hints    = set()
                self.draw()

    def _cell_at(self, x, y):
        for i in range(len(self.board)):
            x0 = PAD + i * (CELL_W + PAD)
            if x0 <= x <= x0 + CELL_W and PAD <= y <= PAD + CELL_H:
                return i
        return None

    def _valid_dests(self, idx, piece) -> set:
        b = tuple(self.board)
        moves = get_moves_left(b) if piece == 'B' else get_moves_right(b)
        dests = set()
        for m in moves:
            if b[idx] == piece and m[idx] == '.':
                for i, (o, n) in enumerate(zip(b, m)):
                    if o != n and n == piece:
                        dests.add(i)
        return dests

    def set_board(self, board):
        self.board    = list(board)
        self.selected = None
        self.hints    = set()
        self.draw()


# ============================================================
# Main application
# ============================================================

class SkiJumpsApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Ski Jumps — CGT Analyzer")
        self.configure(bg=BG)
        self.resizable(True, True)

        self.mode      = "play"    # "play" | "edit"
        self.board     = list(PRESETS[0][1])
        self.history   = []

        # Addition mode: two separate boards
        self.board_a   = list(PRESETS[6][1])   # R..B
        self.board_b   = list(PRESETS[7][1])   # R.RB

        # Solve state
        self.solve_steps_list = []
        self.solve_idx        = 0
        self.solve_board      = None

        self._build_ui()
        self._refresh_play()

    # ── UI ────────────────────────────────────────────────────

    def _build_ui(self):
        # Title
        th = tk.Frame(self, bg=BG)
        th.pack(fill=tk.X, padx=16, pady=(12, 0))
        tk.Label(th, text="SKI  JUMPS",
                 font=("Courier", 17, "bold"), bg=BG, fg=FG).pack(side=tk.LEFT)
        tk.Label(th, text="  CGT Analyzer",
                 font=("Courier", 10), bg=BG, fg=DIM).pack(side=tk.LEFT)

        # Tab bar
        tb = tk.Frame(self, bg=BG)
        tb.pack(fill=tk.X, padx=16, pady=(6, 0))
        self.tab_btns = {}
        for tab, label in [("play",  "Play"),
                            ("add",   "Game Addition"),
                            ("solve", "Step Solver")]:
            btn = tk.Button(tb, text=label,
                            command=lambda t=tab: self._switch_tab(t),
                            font=("Courier", 10), relief="flat",
                            padx=12, pady=4)
            btn.pack(side=tk.LEFT, padx=2)
            self.tab_btns[tab] = btn
        self._style_tabs("play")

        # Legend
        leg = tk.Frame(self, bg=BG)
        leg.pack(fill=tk.X, padx=16, pady=2)
        tk.Label(leg, text="B = Blue = Left  (moves LEFT <--)",
                 font=("Courier", 9), bg=BG, fg=BLUE_PIECE).pack(side=tk.LEFT, padx=(0, 16))
        tk.Label(leg, text="R = Red = Right  (moves RIGHT -->)",
                 font=("Courier", 9), bg=BG, fg=RED_PIECE).pack(side=tk.LEFT)

        # Tab content frames
        self.frame_play  = tk.Frame(self, bg=BG)
        self.frame_add   = tk.Frame(self, bg=BG)
        self.frame_solve = tk.Frame(self, bg=BG)

        self._build_play_tab()
        self._build_add_tab()
        self._build_solve_tab()

        self.frame_play.pack(fill=tk.BOTH, expand=True, padx=16, pady=8)

    def _style_tabs(self, active):
        for tab, btn in self.tab_btns.items():
            if tab == active:
                btn.config(bg=PANEL_BG, fg=YELLOW_COL,
                           highlightbackground=BORDER, highlightthickness=1)
            else:
                btn.config(bg=BG, fg=DIM,
                           highlightbackground=BG, highlightthickness=0)

    def _switch_tab(self, tab):
        for f in (self.frame_play, self.frame_add, self.frame_solve):
            f.pack_forget()
        self._style_tabs(tab)
        if tab == "play":
            self.frame_play.pack(fill=tk.BOTH, expand=True, padx=16, pady=8)
            self._refresh_play()
        elif tab == "add":
            self.frame_add.pack(fill=tk.BOTH, expand=True, padx=16, pady=8)
            self._refresh_add()
        else:
            self.frame_solve.pack(fill=tk.BOTH, expand=True, padx=16, pady=8)

    # ── Play tab ──────────────────────────────────────────────

    def _build_play_tab(self):
        f = self.frame_play

        # Presets
        pf = tk.Frame(f, bg=BG)
        pf.pack(fill=tk.X, pady=(0, 6))
        tk.Label(pf, text="Presets:", font=("Courier", 9),
                 bg=BG, fg=DIM).pack(side=tk.LEFT, padx=(0, 4))
        for name, board in PRESETS:
            tk.Button(pf, text=name,
                      command=lambda b=board: self._load_preset(b),
                      font=("Courier", 8), bg=PANEL_BG, fg="#6a8a9a",
                      activebackground=BORDER, activeforeground=FG,
                      relief="flat", padx=4, pady=2).pack(side=tk.LEFT, padx=2)

        # Main area: board+controls left, analysis right
        main = tk.Frame(f, bg=BG)
        main.pack(fill=tk.BOTH, expand=True)

        left = tk.Frame(main, bg=BG)
        left.pack(side=tk.LEFT, fill=tk.BOTH)

        right = tk.Frame(main, bg=PANEL2_BG,
                         highlightbackground=BORDER, highlightthickness=1)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(12, 0))

        # Board
        bf = tk.Frame(left, bg=PANEL_BG,
                      highlightbackground=BORDER, highlightthickness=1)
        bf.pack(fill=tk.X)
        self.play_board = BoardCanvas(
            bf, self.board,
            mode_getter=lambda: self.mode,
            on_move=self._play_moved,
            on_edit=self._play_edited)
        self.play_board.pack(padx=PAD, pady=PAD)

        # Board string label
        bsl = tk.Frame(left, bg=BG)
        bsl.pack(fill=tk.X, pady=(4, 0))
        tk.Label(bsl, text="Position:", font=("Courier", 9),
                 bg=BG, fg=DIM).pack(side=tk.LEFT)
        self.play_pos_lbl = tk.Label(bsl, text="",
                                     font=("Courier", 12, "bold"),
                                     bg=BG, fg=FG)
        self.play_pos_lbl.pack(side=tk.LEFT, padx=6)

        # Status
        self.play_status = tk.Label(left, text="",
                                    font=("Courier", 9), bg=BG, fg=DIM,
                                    wraplength=460, justify=tk.LEFT)
        self.play_status.pack(fill=tk.X, pady=2)

        # CGT panel
        self.play_cgt = self._make_cgt_panel(left)
        self.play_cgt.pack(fill=tk.X, pady=6)

        # History
        hf = tk.Frame(left, bg=PANEL_BG,
                      highlightbackground=BORDER, highlightthickness=1)
        hf.pack(fill=tk.X, pady=4)
        tk.Label(hf, text="HISTORY", font=("Courier", 8, "bold"),
                 bg=PANEL_BG, fg=DIM).pack(pady=(4, 1))
        self.play_hist_lbl = tk.Label(hf, text="—",
                                      font=("Courier", 8), bg=PANEL_BG,
                                      fg=DIM, wraplength=460, justify=tk.LEFT)
        self.play_hist_lbl.pack(padx=8, pady=(0, 6))

        # Buttons
        btf = tk.Frame(left, bg=BG)
        btf.pack(fill=tk.X, pady=2)
        for txt, cmd, col in [
            ("Undo",       self._play_undo,    DIM),
            ("Reset",      self._play_reset,   DIM),
            ("Hint",       self._play_hint,    BLUE_COL),
            ("Edit Board", self._toggle_edit,  ORANGE_COL),
            ("Clear",      self._play_clear,   RED_COL),
        ]:
            tk.Button(btf, text=txt, command=cmd,
                      font=("Courier", 9), bg=PANEL_BG, fg=col,
                      activebackground=BORDER, relief="flat",
                      padx=8, pady=3).pack(side=tk.LEFT, padx=3)

        # Edit controls (hidden until edit mode)
        self.edit_frame = tk.Frame(left, bg=PANEL_BG,
                                   highlightbackground=BORDER,
                                   highlightthickness=1)
        tk.Label(self.edit_frame,
                 text="EDIT — click squares to cycle B -> R -> .  |  "
                      "Add/Remove squares below",
                 font=("Courier", 8), bg=PANEL_BG, fg=ORANGE_COL).pack(pady=3)
        ef2 = tk.Frame(self.edit_frame, bg=PANEL_BG)
        ef2.pack(pady=(0, 4))
        tk.Button(ef2, text="+ Square", command=self._play_add_sq,
                  font=("Courier", 9), bg=PANEL_BG, fg=GREEN_COL,
                  relief="flat", padx=6, pady=2).pack(side=tk.LEFT, padx=4)
        tk.Button(ef2, text="- Square", command=self._play_rem_sq,
                  font=("Courier", 9), bg=PANEL_BG, fg=RED_COL,
                  relief="flat", padx=6, pady=2).pack(side=tk.LEFT, padx=4)
        tk.Button(ef2, text="Done", command=self._toggle_edit,
                  font=("Courier", 9), bg=PANEL_BG, fg=ORANGE_COL,
                  relief="flat", padx=6, pady=2).pack(side=tk.LEFT, padx=4)

        # Right: analysis text
        tk.Label(right, text="POSITION  ANALYSIS",
                 font=("Courier", 9, "bold"), bg=PANEL2_BG,
                 fg=DIM).pack(pady=(8, 2))
        self.play_ana = tk.Text(right, width=42, height=32,
                                bg="#04080c", fg=FG,
                                font=("Courier", 10), relief="flat",
                                wrap=tk.WORD, state=tk.DISABLED,
                                padx=10, pady=8)
        self.play_ana.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0, 6))
        self._add_text_tags(self.play_ana)

    def _make_cgt_panel(self, parent) -> tk.Frame:
        """Build the Value / Mean / Temperature display panel, return frame."""
        vf = tk.Frame(parent, bg="#060c12",
                      highlightbackground=BORDER, highlightthickness=1)
        tk.Label(vf, text="CGT  ANALYSIS", font=("Courier", 8, "bold"),
                 bg="#060c12", fg=DIM).pack(pady=(6, 2))

        rows = tk.Frame(vf, bg="#060c12")
        rows.pack(fill=tk.X, padx=10, pady=(0, 4))

        lbls = {}
        for key, label, color in [
            ("lr",    "{ L | R }",   FG),
            ("val",   "Value",       YELLOW_COL),
            ("mean",  "Mean",        ORANGE_COL),
            ("temp",  "Temperature", PURPLE_COL),
            ("win",   "Winner",      GREEN_COL),
        ]:
            r = tk.Frame(rows, bg="#060c12")
            r.pack(fill=tk.X, pady=1)
            tk.Label(r, text=f"{label:<14}", font=("Courier", 9),
                     bg="#060c12", fg=DIM).pack(side=tk.LEFT)
            lbl = tk.Label(r, text="—", width=14, anchor="w",
                           font=("Courier", 14, "bold"),
                           bg="#060c12", fg=color)
            lbl.pack(side=tk.LEFT)
            lbls[key] = lbl

        hot = tk.Label(vf, text="", font=("Courier", 8),
                       bg="#060c12", fg=ORANGE_COL,
                       wraplength=440, justify=tk.LEFT)
        hot.pack(fill=tk.X, padx=10, pady=(0, 6))
        lbls["hot"] = hot

        # Store the dict on the frame so callers can find it
        vf._lbls = lbls
        return vf

    def _update_cgt_panel(self, panel: tk.Frame, board: tuple):
        """Update all labels in a CGT panel for the given board."""
        lbls  = panel._lbls
        val   = game_value(board)
        lr    = lr_expr(board)
        mean, temp = mean_and_temp(board)
        win   = who_wins(board)

        lbls["lr"].config(text=lr)
        lbls["val"].config(text=format_val(val))
        lbls["mean"].config(text=format_val(mean) if mean is not None else "inf")
        lbls["temp"].config(text=format_val(temp) if temp is not None else "inf")
        lbls["win"].config(text=win)

        if temp is None:
            hot, fg = "Unbounded temperature — one player has no moves", RED_COL
        elif temp == 0:
            hot, fg = "Cold (t=0) — no initiative advantage", GREEN_COL
        elif temp < Fraction(1, 2):
            hot, fg = "Cool — small initiative advantage", DIM
        elif temp < 1:
            hot, fg = "Warm — moving first is valuable", ORANGE_COL
        elif temp < 2:
            hot, fg = "Hot — high initiative; move here first!", RED_COL
        else:
            hot, fg = "Very hot — dominant component!", RED_COL

        lbls["hot"].config(text=hot, fg=fg)
        panel.update_idletasks()

    def _add_text_tags(self, widget):
        widget.tag_config("hdr",    foreground=YELLOW_COL,
                          font=("Courier", 10, "bold"))
        widget.tag_config("blue",   foreground=BLUE_PIECE)
        widget.tag_config("red",    foreground=RED_PIECE)
        widget.tag_config("green",  foreground=GREEN_COL)
        widget.tag_config("dim",    foreground=DIM)
        widget.tag_config("orange", foreground=ORANGE_COL)
        widget.tag_config("purple", foreground=PURPLE_COL)
        widget.tag_config("result", foreground=YELLOW_COL,
                          font=("Courier", 11, "bold"))
        widget.tag_config("redtxt", foreground=RED_COL)

    # ── Play tab helpers ──────────────────────────────────────

    def _refresh_play(self):
        b = tuple(self.board)
        self.play_board.set_board(self.board)
        self.play_pos_lbl.config(text="  ".join(self.board))
        self._update_cgt_panel(self.play_cgt, b)
        self._update_analysis(self.play_ana, b)
        self._update_history_lbl()

    def _play_moved(self, new_board):
        self.history.append(list(self.board))
        self.board = new_board
        tb = tuple(new_board)
        lm, rm = get_moves_left(tb), get_moves_right(tb)
        if not lm and not rm:
            self.play_status.config(text="Game over — no moves remain.", fg=YELLOW_COL)
        elif not lm:
            self.play_status.config(text="Blue has no moves.", fg=RED_PIECE)
        elif not rm:
            self.play_status.config(text="Red has no moves.", fg=BLUE_PIECE)
        else:
            self.play_status.config(text="")
        self._refresh_play()

    def _play_edited(self, new_board):
        self.board = new_board
        self._refresh_play()

    def _play_undo(self):
        if self.history:
            self.board = self.history.pop()
            self.play_status.config(text="")
            self._refresh_play()

    def _play_reset(self):
        if self.history:
            self.board = self.history[0]
        self.history = []
        self.play_status.config(text="")
        self._refresh_play()

    def _play_clear(self):
        self.board   = ['.']
        self.history = []
        self.play_status.config(text="")
        self._refresh_play()

    def _play_hint(self):
        b  = tuple(self.board)
        lm = get_moves_left(b)
        rm = get_moves_right(b)
        parts = []
        if lm:
            best = max(lm, key=lambda m: game_value(m)
                       if isinstance(game_value(m), Fraction) else Fraction(0))
            sq   = [i for i, (o, n) in enumerate(zip(b, best)) if o != n]
            parts.append(f"Best Blue move: squares {sq}")
        if rm:
            best = min(rm, key=lambda m: game_value(m)
                       if isinstance(game_value(m), Fraction) else Fraction(0))
            sq   = [i for i, (o, n) in enumerate(zip(b, best)) if o != n]
            parts.append(f"Best Red move: squares {sq}")
        self.play_status.config(
            text="Hint:  " + "   |   ".join(parts) if parts else "No moves available.",
            fg=YELLOW_COL)

    def _load_preset(self, board):
        self.board   = list(board)
        self.history = []
        self.mode    = "play"
        self.edit_frame.pack_forget()
        self.play_status.config(text="")
        self._refresh_play()

    def _toggle_edit(self):
        if self.mode == "play":
            self.mode = "edit"
            self.edit_frame.pack(fill=tk.X, pady=4)
            self.play_status.config(
                text="Edit mode: click squares to cycle B -> R -> .", fg=ORANGE_COL)
            self.play_board.draw()
        else:
            self.mode = "play"
            self.edit_frame.pack_forget()
            self.history = []
            self.play_status.config(text="")
            self._refresh_play()

    def _play_add_sq(self):
        self.board.append('.')
        self._play_edited(self.board)

    def _play_rem_sq(self):
        if len(self.board) > 1:
            self.board.pop()
            self._play_edited(self.board)

    def _update_history_lbl(self):
        if not self.history:
            self.play_hist_lbl.config(text="—")
            return
        entries = ["".join(h) for h in self.history[-5:]]
        self.play_hist_lbl.config(text=" -> ".join(entries))

    # ── Analysis text panel ───────────────────────────────────

    def _update_analysis(self, widget, board: tuple):
        def w(text, tag=None):
            widget.config(state=tk.NORMAL)
            if tag:
                widget.insert(tk.END, text, tag)
            else:
                widget.insert(tk.END, text)
            widget.config(state=tk.DISABLED)

        widget.config(state=tk.NORMAL)
        widget.delete("1.0", tk.END)
        widget.config(state=tk.DISABLED)

        w("=" * 38 + "\n", "dim")
        w("  POSITION ANALYSIS\n", "hdr")
        w("=" * 38 + "\n\n", "dim")

        w("Board:  ", "dim")
        for cell in board:
            w("B " if cell == 'B' else "R " if cell == 'R' else ". ",
              "blue" if cell == 'B' else "red" if cell == 'R' else "dim")
        w("\n\n")

        lm = get_moves_left(board)
        rm = get_moves_right(board)

        w("LEFT'S MOVES  (Blue <--):\n", "blue")
        if lm:
            for m in lm:
                v = game_value(m)
                w("  ", "dim")
                for cell in m:
                    w("B " if cell == 'B' else "R " if cell == 'R' else ". ",
                      "blue" if cell == 'B' else "red" if cell == 'R' else "dim")
                w(f"->  {format_val(v)}\n", "green")
        else:
            w("  (none)\n", "dim")

        w("\nRIGHT'S MOVES  (Red -->):\n", "red")
        if rm:
            for m in rm:
                v = game_value(m)
                w("  ", "dim")
                for cell in m:
                    w("B " if cell == 'B' else "R " if cell == 'R' else ". ",
                      "blue" if cell == 'B' else "red" if cell == 'R' else "dim")
                w(f"->  {format_val(v)}\n", "green")
        else:
            w("  (none)\n", "dim")

        w("\n")
        best_l, best_r = best_options(board)
        l_s = format_val(best_l) if best_l is not None else "empty"
        r_s = format_val(best_r) if best_r is not None else "empty"

        w("Best L (max):  ", "blue")
        w(f"{l_s}\n", "green")
        w("Best R (min):  ", "red")
        w(f"{r_s}\n\n", "green")

        w("Game   =  ", "dim")
        w(f"{{ {l_s} | {r_s} }}\n", "hdr")
        w("Value  =  ", "dim")
        w(f"{format_val(game_value(board))}\n\n", "result")

        mean, temp = mean_and_temp(board)
        if best_l is not None and best_r is not None:
            w(f"Mean   =  ({l_s} + {r_s}) / 2  =  ", "dim")
            w(f"{format_val(mean)}\n", "orange")
            w(f"Temp   =  ({r_s} - {l_s}) / 2  =  ", "dim")
            w(f"{format_val(temp)}\n\n", "purple")
        elif best_l is None and best_r is None:
            w("Temperature = 0  (empty position)\n\n", "dim")
        else:
            w("Temperature = inf  (one player has no moves)\n\n", "purple")

        w("-" * 38 + "\n", "dim")
        w("Winner:  ", "dim")
        ww = who_wins(board)
        tag = "blue" if "Blue" in ww else ("red" if "Red" in ww else "dim")
        w(f"{ww}\n\n", tag)

        # Optimal moves
        w("OPTIMAL MOVES:\n", "hdr")
        if lm:
            best = max(lm, key=lambda m: game_value(m)
                       if isinstance(game_value(m), Fraction) else Fraction(0))
            bv   = game_value(best)
            w("  Best for Blue:  ", "blue")
            for cell in best:
                w("B " if cell == 'B' else "R " if cell == 'R' else ". ",
                  "blue" if cell == 'B' else "red" if cell == 'R' else "dim")
            w(f"(-> {format_val(bv)})\n", "dim")
        if rm:
            best = min(rm, key=lambda m: game_value(m)
                       if isinstance(game_value(m), Fraction) else Fraction(0))
            bv   = game_value(best)
            w("  Best for Red:   ", "red")
            for cell in best:
                w("B " if cell == 'B' else "R " if cell == 'R' else ". ",
                  "blue" if cell == 'B' else "red" if cell == 'R' else "dim")
            w(f"(-> {format_val(bv)})\n", "dim")

    # ── Game Addition tab ─────────────────────────────────────

    def _build_add_tab(self):
        f = self.frame_add

        tk.Label(f, text="Game Addition:  place two positions side by side. "
                         "Their values add. The combined winner is determined by the sum.",
                 font=("Courier", 9), bg=BG, fg=DIM,
                 wraplength=900, justify=tk.LEFT).pack(fill=tk.X, pady=(0, 6))

        # Two board columns side by side
        cols = tk.Frame(f, bg=BG)
        cols.pack(fill=tk.X)

        for side, attr, default_idx in [("A", "a", 6), ("B", "b", 7)]:
            col = tk.Frame(cols, bg=PANEL_BG,
                           highlightbackground=BORDER, highlightthickness=1)
            col.pack(side=tk.LEFT, padx=(0, 8), fill=tk.BOTH)

            tk.Label(col, text=f"BOARD  {side}",
                     font=("Courier", 10, "bold"), bg=PANEL_BG,
                     fg=YELLOW_COL).pack(pady=(6, 2))

            board_attr = f"board_{side.lower()}"
            bc = BoardCanvas(
                col, getattr(self, board_attr),
                mode_getter=lambda: "play",
                on_move=lambda b, s=side: self._add_moved(s, b),
                on_edit=lambda b, s=side: self._add_moved(s, b))
            bc.pack(padx=PAD, pady=PAD)
            setattr(self, f"add_bc_{side.lower()}", bc)

            # Preset selector for this board
            pf2 = tk.Frame(col, bg=PANEL_BG)
            pf2.pack(fill=tk.X, padx=4, pady=(0, 4))
            tk.Label(pf2, text="Preset:", font=("Courier", 8),
                     bg=PANEL_BG, fg=DIM).pack(side=tk.LEFT)
            for name, board in PRESETS[:8]:
                tk.Button(pf2, text=name.split(" ")[0],
                          command=lambda b=board, s=side: self._add_load_preset(s, b),
                          font=("Courier", 7), bg=PANEL2_BG, fg="#6a8a9a",
                          relief="flat", padx=3, pady=1).pack(side=tk.LEFT, padx=1)

            # Edit buttons
            ef = tk.Frame(col, bg=PANEL_BG)
            ef.pack(fill=tk.X, padx=4, pady=(0, 4))
            tk.Button(ef, text="+ sq",
                      command=lambda s=side: self._add_add_sq(s),
                      font=("Courier", 8), bg=PANEL_BG, fg=GREEN_COL,
                      relief="flat", padx=4).pack(side=tk.LEFT, padx=2)
            tk.Button(ef, text="- sq",
                      command=lambda s=side: self._add_rem_sq(s),
                      font=("Courier", 8), bg=PANEL_BG, fg=RED_COL,
                      relief="flat", padx=4).pack(side=tk.LEFT, padx=2)

            cgt = self._make_cgt_panel(col)
            cgt.pack(fill=tk.X, padx=4, pady=4)
            setattr(self, f"add_cgt_{side.lower()}", cgt)

        # Sum panel
        sum_frame = tk.Frame(f, bg=PANEL2_BG,
                             highlightbackground=BORDER, highlightthickness=1)
        sum_frame.pack(fill=tk.X, pady=8)

        tk.Label(sum_frame, text="COMBINED  GAME  (A + B)",
                 font=("Courier", 11, "bold"), bg=PANEL2_BG,
                 fg=YELLOW_COL).pack(pady=(8, 4))

        sr = tk.Frame(sum_frame, bg=PANEL2_BG)
        sr.pack(fill=tk.X, padx=20, pady=(0, 8))

        def sum_row(label, attr, color):
            r = tk.Frame(sr, bg=PANEL2_BG)
            r.pack(side=tk.LEFT, padx=16)
            tk.Label(r, text=label, font=("Courier", 9),
                     bg=PANEL2_BG, fg=DIM).pack()
            lbl = tk.Label(r, text="—", font=("Courier", 18, "bold"),
                           bg=PANEL2_BG, fg=color)
            lbl.pack()
            setattr(self, attr, lbl)

        sum_row("Value A",    "add_val_a",    BLUE_PIECE)
        tk.Label(sr, text="+", font=("Courier", 22, "bold"),
                 bg=PANEL2_BG, fg=DIM).pack(side=tk.LEFT, padx=8)
        sum_row("Value B",    "add_val_b",    RED_PIECE)
        tk.Label(sr, text="=", font=("Courier", 22, "bold"),
                 bg=PANEL2_BG, fg=DIM).pack(side=tk.LEFT, padx=8)
        sum_row("Sum",        "add_val_sum",  YELLOW_COL)
        sum_row("Mean (sum)", "add_mean_sum", ORANGE_COL)
        sum_row("Temp (sum)", "add_temp_sum", PURPLE_COL)

        self.add_winner_lbl = tk.Label(sum_frame, text="",
                                       font=("Courier", 11, "bold"),
                                       bg=PANEL2_BG, fg=GREEN_COL)
        self.add_winner_lbl.pack(pady=(0, 8))

    def _refresh_add(self):
        ba = tuple(self.board_a)
        bb = tuple(self.board_b)

        self.add_bc_a.set_board(self.board_a)
        self.add_bc_b.set_board(self.board_b)
        self._update_cgt_panel(self.add_cgt_a, ba)
        self._update_cgt_panel(self.add_cgt_b, bb)

        va = game_value(ba)
        vb = game_value(bb)

        # Sum of values (works when both are Fractions)
        if isinstance(va, Fraction) and isinstance(vb, Fraction):
            vs = va + vb
        else:
            vs = None

        ma, ta = mean_and_temp(ba)
        mb, tb2 = mean_and_temp(bb)

        mean_s = None
        if ma is not None and mb is not None:
            mean_s = ma + mb

        temp_s = None
        if ta is not None and tb2 is not None:
            temp_s = max(ta, tb2)

        self.add_val_a.config(text=format_val(va))
        self.add_val_b.config(text=format_val(vb))
        self.add_val_sum.config(text=format_val(vs) if vs is not None else "?")
        self.add_mean_sum.config(
            text=format_val(mean_s) if mean_s is not None else "inf")
        self.add_temp_sum.config(
            text=format_val(temp_s) if temp_s is not None else "inf")

        if vs is not None:
            if vs > 0:
                winner, fg = "Left (Blue) wins the combined game", BLUE_PIECE
            elif vs < 0:
                winner, fg = "Right (Red) wins the combined game", RED_PIECE
            else:
                winner, fg = "Second player wins the combined game  (value = 0)", DIM
        else:
            winner, fg = "Combined value involves non-numbers — see individual values", DIM

        self.add_winner_lbl.config(text=winner, fg=fg)
        self.frame_add.update_idletasks()

    def _add_moved(self, side, new_board):
        if side == "A":
            self.board_a = new_board
        else:
            self.board_b = new_board
        self._refresh_add()

    def _add_load_preset(self, side, board):
        if side == "A":
            self.board_a = list(board)
            self.add_bc_a.set_board(self.board_a)
        else:
            self.board_b = list(board)
            self.add_bc_b.set_board(self.board_b)
        self._refresh_add()

    def _add_add_sq(self, side):
        if side == "A":
            self.board_a.append('.')
        else:
            self.board_b.append('.')
        self._refresh_add()

    def _add_rem_sq(self, side):
        board = self.board_a if side == "A" else self.board_b
        if len(board) > 1:
            board.pop()
        self._refresh_add()

    # ── Step Solver tab ───────────────────────────────────────

    def _build_solve_tab(self):
        f = self.frame_solve

        tk.Label(f, text="Choose a position to solve, then step through the "
                         "full {L|R} recursive computation.",
                 font=("Courier", 9), bg=BG, fg=DIM,
                 wraplength=900, justify=tk.LEFT).pack(fill=tk.X, pady=(0, 4))

        # Preset picker
        pf = tk.Frame(f, bg=BG)
        pf.pack(fill=tk.X, pady=(0, 4))
        tk.Label(pf, text="Preset:", font=("Courier", 9),
                 bg=BG, fg=DIM).pack(side=tk.LEFT, padx=(0, 4))
        for name, board in PRESETS:
            tk.Button(pf, text=name,
                      command=lambda b=board: self._solve_load(b),
                      font=("Courier", 8), bg=PANEL_BG, fg="#6a8a9a",
                      activebackground=BORDER, activeforeground=FG,
                      relief="flat", padx=4, pady=2).pack(side=tk.LEFT, padx=2)

        # Board display
        bf = tk.Frame(f, bg=PANEL_BG,
                      highlightbackground=BORDER, highlightthickness=1)
        bf.pack(fill=tk.X)
        self.solve_bc = BoardCanvas(
            bf, PRESETS[0][1],
            mode_getter=lambda: "play",
            on_move=lambda b: None)
        self.solve_bc.pack(padx=PAD, pady=PAD)

        self.solve_pos_lbl = tk.Label(f, text="",
                                      font=("Courier", 11, "bold"),
                                      bg=BG, fg=FG)
        self.solve_pos_lbl.pack(pady=2)

        # Nav buttons
        nb = tk.Frame(f, bg=BG)
        nb.pack(pady=4)
        self.solve_back_btn = tk.Button(
            nb, text="<< Back to Start",
            command=self._solve_restart,
            font=("Courier", 9), bg=PANEL_BG, fg=DIM,
            relief="flat", padx=8, pady=3)
        self.solve_back_btn.pack(side=tk.LEFT, padx=4)
        self.solve_next_btn = tk.Button(
            nb, text="Next Step >>",
            command=self._solve_next,
            font=("Courier", 10, "bold"), bg="#0a0a1a", fg=BLUE_COL,
            activebackground=BORDER, relief="flat",
            padx=12, pady=4)
        self.solve_next_btn.pack(side=tk.LEFT, padx=4)
        self.solve_ctr = tk.Label(nb, text="", font=("Courier", 9),
                                  bg=BG, fg=DIM)
        self.solve_ctr.pack(side=tk.LEFT, padx=8)

        # Log
        tk.Label(f, text="STEP-BY-STEP  LOG",
                 font=("Courier", 9, "bold"), bg=BG, fg=DIM).pack(pady=(4, 2))
        self.solve_log = tk.Text(f, width=90, height=22,
                                 bg="#020406", fg=FG,
                                 font=("Courier", 10), relief="flat",
                                 wrap=tk.WORD, state=tk.DISABLED,
                                 padx=10, pady=8)
        self.solve_log.pack(fill=tk.BOTH, expand=True, padx=6)
        self._add_text_tags(self.solve_log)
        self.solve_log.tag_config("board", foreground=FG,
                                  font=("Courier", 10, "bold"))

        self.bind("<Return>", lambda e: self._solve_next())
        self.bind("<space>",  lambda e: self._solve_next())

        # Load the default
        self._solve_load(PRESETS[0][1])

    def _solve_load(self, board):
        self.solve_board = tuple(board)
        self.solve_bc.set_board(list(board))
        self.solve_pos_lbl.config(text="  ".join(board))
        self.solve_steps_list = solve_steps(self.solve_board)
        self.solve_idx = 0
        self.solve_next_btn.config(state=tk.NORMAL)
        self.solve_ctr.config(text=f"0 / {len(self.solve_steps_list)}")

        self.solve_log.config(state=tk.NORMAL)
        self.solve_log.delete("1.0", tk.END)
        self.solve_log.config(state=tk.DISABLED)
        self._slog("=" * 50 + "\n", "dim")
        self._slog("   STEP-BY-STEP  { L | R }  SOLVER\n", "hdr")
        self._slog("=" * 50 + "\n\n", "dim")
        self._slog("Position:  ", "dim")
        for cell in board:
            self._slog("B " if cell == 'B' else "R " if cell == 'R' else ". ",
                       "blue" if cell == 'B' else "red" if cell == 'R' else "dim")
        self._slog(f"\nTotal steps: {len(self.solve_steps_list)}\n\n", "dim")
        self._slog("Press  Next Step  (or Enter / Space) to proceed.\n", "dim")

    def _solve_restart(self):
        if self.solve_board:
            self._solve_load(self.solve_board)

    def _solve_next(self):
        if self.solve_idx >= len(self.solve_steps_list):
            return
        step = self.solve_steps_list[self.solve_idx]
        self.solve_idx += 1
        self.solve_ctr.config(
            text=f"{self.solve_idx} / {len(self.solve_steps_list)}")

        ind = "  " * min(step.depth, 4)

        if step.kind == "enter":
            self._slog("\n" + "-" * 50 + "\n", "dim")
            if step.depth == 0:
                self._slog(f"{ind}>> Computing value of full position\n", "hdr")
            else:
                self._slog(f"{ind}   Sub-position  ", "dim")
                for cell in step.board:
                    self._slog("B " if cell == 'B' else "R " if cell == 'R' else ". ",
                               "blue" if cell == 'B' else "red" if cell == 'R' else "dim")
                self._slog("\n", "dim")

            if step.left_moves or step.right_moves:
                if step.left_moves:
                    descs = ["".join(m) for m in step.left_moves]
                    self._slog(f"{ind}  Blue moves (LEFT): {', '.join(descs)}\n", "blue")
                if step.right_moves:
                    descs = ["".join(m) for m in step.right_moves]
                    self._slog(f"{ind}  Red moves (RIGHT): {', '.join(descs)}\n", "red")
            else:
                self._slog(f"{ind}  No moves — terminal position\n", "dim")

        elif step.kind == "result":
            if step.is_empty:
                self._slog(f"{ind}  Terminal -> value = ", "dim")
                self._slog("0\n", "green")
                return

            self._slog(f"\n{ind}  +-- Left options  (Blue moves left):\n", "blue")
            if step.left_moves:
                for m, v in zip(step.left_moves, step.left_vals):
                    self._slog(f"{ind}  |  ", "blue")
                    self._slog("".join(m), "board")
                    self._slog(f"  ->  {format_val(v)}\n", "green")
            else:
                self._slog(f"{ind}  |  (none)\n", "dim")

            self._slog(f"{ind}  +-- Right options  (Red moves right):\n", "red")
            if step.right_moves:
                for m, v in zip(step.right_moves, step.right_vals):
                    self._slog(f"{ind}  |  ", "red")
                    self._slog("".join(m), "board")
                    self._slog(f"  ->  {format_val(v)}\n", "green")
            else:
                self._slog(f"{ind}  |  (none)\n", "dim")

            l_s = format_val(step.best_l) if step.best_l is not None else "empty"
            r_s = format_val(step.best_r) if step.best_r is not None else "empty"

            self._slog(f"\n{ind}  +-- Best Left  (max L) = ", "blue")
            self._slog(f"{l_s}\n",
                       "green" if step.best_l is not None else "dim")
            self._slog(f"{ind}  +-- Best Right (min R) = ", "red")
            self._slog(f"{r_s}\n",
                       "green" if step.best_r is not None else "dim")

            self._slog(f"\n{ind}  +-- Game  =  ", "dim")
            self._slog(f"{{ {l_s} | {r_s} }}\n", "hdr")
            self._slog(f"{ind}  |   Simplest in ({l_s}, {r_s})  =  ", "dim")
            self._slog(f"{format_val(step.value)}\n", "green")

            if step.best_l is not None and step.best_r is not None:
                self._slog(f"{ind}  +-- Mean  = ({l_s}+{r_s})/2  =  ", "dim")
                self._slog(f"{format_val(step.mean)}\n", "orange")
                self._slog(f"{ind}  +-- Temp  = ({r_s}-{l_s})/2  =  ", "dim")
                self._slog(f"{format_val(step.temp)}\n", "purple")

            if step.depth == 0:
                self._slog("\n" + "=" * 50 + "\n", "dim")
                self._slog(f"  FINAL VALUE       =  {format_val(step.value)}\n",
                           "result")
                if step.best_l is not None and step.best_r is not None:
                    self._slog(f"  MEAN VALUE        =  {format_val(step.mean)}\n",
                               "orange")
                    self._slog(f"  TEMPERATURE       =  {format_val(step.temp)}\n",
                               "purple")
                self._slog("=" * 50 + "\n", "dim")
                self.solve_next_btn.config(state=tk.DISABLED)
                self.solve_ctr.config(text="Done!")

    def _slog(self, text, tag=None):
        self.solve_log.config(state=tk.NORMAL)
        if tag:
            self.solve_log.insert(tk.END, text, tag)
        else:
            self.solve_log.insert(tk.END, text)
        self.solve_log.see(tk.END)
        self.solve_log.config(state=tk.DISABLED)


# ============================================================
# Headless verification (run automatically on import/exec)
# ============================================================

def verify_presets():
    """Compute and print actual game values for all presets."""
    print("\n" + "=" * 60)
    print("  SKI JUMPS — Preset Value Verification")
    print("=" * 60)
    print(f"{'Board':<16}  {'Value':>8}  {'Mean':>8}  {'Temp':>8}  Winner")
    print("-" * 60)
    for name, board in PRESETS:
        v = game_value(board)
        m, t = mean_and_temp(board)
        w = who_wins(board)
        board_str = "".join(board)
        print(f"{board_str:<16}  {format_val(v):>8}  {format_val(m):>8}  "
              f"{format_val(t):>8}  {w}")
    print("=" * 60 + "\n")


# ============================================================
# Entry point
# ============================================================

if __name__ == "__main__":
    # Run headless verification first (prints to terminal)
    verify_presets()
    # Then launch GUI
    app = SkiJumpsApp()
    app.mainloop()
