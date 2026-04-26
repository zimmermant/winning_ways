"""
Snort  —  Combinatorial Game Theory Analyzer
=============================================
From Winning Ways for your Mathematical Plays.

Rules (on a linear strip):
  Each cell is empty (·), Blue (B), or Red (R).
  - LEFT  places Blue on any empty cell that is NOT adjacent to a Red cell.
  - RIGHT places Red  on any empty cell that is NOT adjacent to a Blue cell.
  Players are blocked by the OPPONENT'S colour (opposite of Col).
  Normal play convention: last player to move wins.

Compare to Col:
  Col:   Left blocked by adjacent Blue  (own colour)
  Snort: Left blocked by adjacent Red   (opponent's colour)

Example strip · B · · R ·:
  Left can place at 0 (no adj Red), 2 (adj to B not R — wait: pos 2 adj to B at 1 and R at 4?
  No: pos 2 adj are 1 (B) and 3 (.). Left is blocked by Red; B does NOT block Left.
  So Left can place at 0, 2, 3 (none are adjacent to Red at pos 4 — pos 3 IS adj to R at 4,
  so pos 3 is blocked). Left can place at 0 and 2. Right is blocked by Blue at pos 1;
  pos 0 adj to B at 1 → blocked; pos 2 adj to B at 1 → blocked. Right can place at 3, 5.

Controls (Play mode):
  Click an empty cell to place your colour.
  Valid placements highlighted in yellow on hover.

Controls (Edit mode):
  Click a cell to cycle:  empty → Blue → Red → empty.
  Resize the strip with the spinbox and Resize button.

Requires Python 3.x with tkinter (standard library).
Run with:  python snort_sp26_v1.py
"""

import tkinter as tk
from fractions import Fraction
from functools import lru_cache


# ============================================================
# CGT core
# ============================================================

def get_moves_left(board: tuple) -> list:
    """Left places Blue on empty cells not adjacent to Red."""
    moves, n = [], len(board)
    for i in range(n):
        if board[i] != '.':
            continue
        if i > 0     and board[i - 1] == 'R':
            continue
        if i < n - 1 and board[i + 1] == 'R':
            continue
        b = list(board)
        b[i] = 'B'
        moves.append(tuple(b))
    return moves


def get_moves_right(board: tuple) -> list:
    """Right places Red on empty cells not adjacent to Blue."""
    moves, n = [], len(board)
    for i in range(n):
        if board[i] != '.':
            continue
        if i > 0     and board[i - 1] == 'B':
            continue
        if i < n - 1 and board[i + 1] == 'B':
            continue
        b = list(board)
        b[i] = 'R'
        moves.append(tuple(b))
    return moves


# ── Non-number game types ─────────────────────────────────────

class StarGame:
    """* = {0|0}: first-player-wins game."""
    def __repr__(self): return "*"
    def __eq__(self, other): return isinstance(other, StarGame)
    def __hash__(self): return hash("StarGame")
    def __lt__(self, other): return NotImplemented
    def __gt__(self, other): return NotImplemented
    def __le__(self, other): return NotImplemented
    def __ge__(self, other): return NotImplemented


class HotGame:
    """{lo|hi} where lo > hi: a hot partisan game."""
    def __init__(self, lo: Fraction, hi: Fraction):
        self.lo, self.hi = lo, hi

    @property
    def mean(self): return (self.lo + self.hi) / 2

    @property
    def temperature(self): return (self.lo - self.hi) / 2

    def __repr__(self):
        return f"{{{_fmt(self.lo)}|{_fmt(self.hi)}}}"

    def __eq__(self, other):
        return isinstance(other, HotGame) and self.lo == other.lo and self.hi == other.hi

    def __hash__(self): return hash((self.lo, self.hi))
    def __lt__(self, other): return NotImplemented
    def __gt__(self, other): return NotImplemented
    def __le__(self, other): return NotImplemented
    def __ge__(self, other): return NotImplemented


STAR = StarGame()


def safe_max(vals):
    result = None
    for x in vals:
        if not isinstance(x, Fraction): continue
        result = x if result is None else (x if x > result else result)
    return result


def safe_min(vals):
    result = None
    for x in vals:
        if not isinstance(x, Fraction): continue
        result = x if result is None else (x if x < result else result)
    return result


def simplest_between(lo, hi) -> Fraction:
    def ok(v):
        return (lo is None or v > lo) and (hi is None or v < hi)
    if ok(Fraction(0)): return Fraction(0)
    bound = max(abs(int(lo)) + 2 if lo is not None else 0,
                abs(int(hi)) + 2 if hi is not None else 0, 4)
    for n in range(0, bound + 1):
        for c in (Fraction(n), Fraction(-n)):
            if ok(c): return c
    i_lo = int(lo) - 1 if lo is not None else -512
    i_hi = int(hi) + 2 if hi is not None else 512
    den = 2
    while den <= 8192:
        n_lo = int(lo * den)     if lo is not None else i_lo * den
        n_hi = int(hi * den) + 1 if hi is not None else i_hi * den
        for num in range(n_lo, n_hi + 1):
            v = Fraction(num, den)
            if ok(v): return v
        den *= 2
    raise ValueError(f"simplest_between({lo}, {hi}): not found")


@lru_cache(maxsize=None)
def game_value(board: tuple):
    """CGT value of a Snort position."""
    lv = [game_value(b) for b in get_moves_left(board)]
    rv = [game_value(b) for b in get_moves_right(board)]
    lo = safe_max(lv)
    hi = safe_min(rv)
    if lo is None and hi is None: return Fraction(0)
    if lo is not None and hi is not None:
        if lo == hi:
            return STAR if lo == Fraction(0) else HotGame(lo, hi)
        if lo > hi:
            return HotGame(lo, hi)
    return simplest_between(lo, hi)


def who_wins(board: tuple) -> str:
    v = game_value(board)
    if isinstance(v, Fraction):
        if v > 0: return "Left (Blue)"
        if v < 0: return "Right (Red)"
        return "Second player"
    if isinstance(v, StarGame):  return "First player (value = *)"
    if isinstance(v, HotGame):   return "First player (hot game)"
    return "Unknown"


def _fmt(v) -> str:
    if v is None:               return "∞"
    if isinstance(v, StarGame): return "*"
    if isinstance(v, HotGame):  return repr(v)
    if v.denominator == 1:      return str(v.numerator)
    return f"{v.numerator}/{v.denominator}"


def lr_expr(board: tuple) -> str:
    lv = [game_value(b) for b in get_moves_left(board)]
    rv = [game_value(b) for b in get_moves_right(board)]
    lo = safe_max(lv)
    hi = safe_min(rv)
    l = _fmt(lo) if lo is not None else "∅"
    r = _fmt(hi) if hi is not None else "∅"
    return f"{{ {l} | {r} }}"


def mean_and_temp(board: tuple):
    """
    Mean and temperature of a position.
    One-sided positions (pure numbers): temp = 0, mean = value.
    Both sides present: thermograph formula.
    """
    lv = [game_value(b) for b in get_moves_left(board)]
    rv = [game_value(b) for b in get_moves_right(board)]
    lo = safe_max(lv)
    hi = safe_min(rv)
    if lo is None and hi is None: return Fraction(0), Fraction(0)
    if lo is None or hi is None:
        v = game_value(board)
        return (v, Fraction(0)) if isinstance(v, Fraction) else (Fraction(0), Fraction(0))
    if lo >= hi: return (lo + hi) / 2, (lo - hi) / 2
    return (lo + hi) / 2, (hi - lo) / 2


# ============================================================
# Step-by-step solver
# ============================================================

class Step:
    def __init__(self, kind, **kw):
        self.kind = kind
        self.__dict__.update(kw)


def solve_steps(board: tuple) -> list:
    steps, visited = [], set()

    def recurse(b, depth):
        if b in visited: return
        visited.add(b)
        lm = get_moves_left(b)
        rm = get_moves_right(b)
        steps.append(Step(kind="enter", board=b, depth=depth,
                          left_moves=lm, right_moves=rm))
        for m in lm + rm:
            recurse(m, depth + 1)
        lv = [game_value(m) for m in lm]
        rv = [game_value(m) for m in rm]
        lo = safe_max(lv)
        hi = safe_min(rv)
        value = game_value(b)
        mean, temp = mean_and_temp(b)
        steps.append(Step(kind="result", board=b, depth=depth,
                          left_moves=lm, right_moves=rm,
                          left_vals=lv, right_vals=rv,
                          lo=lo, hi=hi, value=value, mean=mean, temp=temp,
                          is_empty=(not lm and not rm)))

    recurse(board, 0)
    return steps


# ============================================================
# Presets  (board as tuple of chars)
# Actual computed values shown in labels.
# ============================================================

PRESETS = [
    ("·  (value = *)",              ('.',)),
    ("··  (value = {1|-1}, hot)",   ('.', '.')),
    ("···  (value = {2|-2}, hot)",  ('.', '.', '.')),
    ("····  (value = 0)",           ('.', '.', '.', '.')),
    ("B·  (value = 1)",             ('B', '.')),
    ("·R  (value = −1)",            ('.', 'R')),
    ("B·R  (value = 0)",            ('B', '.', 'R')),
    ("B··R  (value = *)",           ('B', '.', '.', 'R')),
    ("·B·  (value = 2)",            ('.', 'B', '.')),
    ("·R·  (value = −2)",           ('.', 'R', '.')),
    ("B·B  (value = 1)",            ('B', '.', 'B')),
    ("R·R  (value = −1)",           ('R', '.', 'R')),
    ("·B·R·  (value = 0)",          ('.', 'B', '.', 'R', '.')),
]


# ============================================================
# Headless tests
# ============================================================

def _run_tests():
    # Single cell
    assert isinstance(game_value(('.',)), StarGame), \
        f"· should be *, got {game_value(('.',))}"
    # Two cells: should be hot {1|-1}
    v2 = game_value(('.', '.'))
    assert isinstance(v2, HotGame) and v2.lo == Fraction(1) and v2.hi == Fraction(-1), \
        f".. should be {{1|-1}}, got {v2}"
    # Three cells: should be hot {2|-2}
    v3 = game_value(('.', '.', '.'))
    assert isinstance(v3, HotGame) and v3.lo == Fraction(2) and v3.hi == Fraction(-2), \
        f"... should be {{2|-2}}, got {v3}"
    # B. = 1
    assert game_value(('B', '.')) == Fraction(1), "B. should be 1"
    # .R = -1
    assert game_value(('.', 'R')) == Fraction(-1), ".R should be -1"
    # B.R = 0
    assert game_value(('B', '.', 'R')) == Fraction(0), "B.R should be 0"
    # .... = 0 (not {3|-3})
    assert game_value(('.', '.', '.', '.')) == Fraction(0), ".... should be 0"
    # B..R = * (each player has one move leading to other blocked)
    assert isinstance(game_value(('B', '.', '.', 'R')), StarGame), \
        f"B..R should be *, got {game_value(('B', '.', '.', 'R'))}"
    # B.B = 1 (Right blocked, Left has middle)
    assert game_value(('B', '.', 'B')) == Fraction(1), \
        f"B.B should be 1, got {game_value(('B', '.', 'B'))}"
    # R.R = -1 (Left blocked, Right has middle)
    assert game_value(('R', '.', 'R')) == Fraction(-1), \
        f"R.R should be -1, got {game_value(('R', '.', 'R'))}"
    print("All Snort tests passed.")


# ============================================================
# Style
# ============================================================

BG        = "#1a1208"
PANEL_BG  = "#1e160a"
BORDER    = "#3a2e18"
FG        = "#f0e6c8"
DIM       = "#7a6a4a"
BLUE_COL  = "#4fc3f7"
RED_COL   = "#ef5350"
HINT_COL  = "#ffd740"
EMPTY_BG  = "#2a2010"
BLUE_BG   = "#14283a"
RED_BG    = "#3a1410"

CELL_W = 64
CELL_H = 64
PAD    = 6


# ============================================================
# Board canvas widget
# ============================================================

class SnortCanvas(tk.Frame):
    """
    Displays a Snort strip and handles play/edit interaction.
    Play mode:  click to place your colour on a valid empty cell.
    Edit mode:  click to cycle  · → B → R → ·.

    Snort: Left (Blue) is blocked by adjacent Red; Right (Red) by adjacent Blue.
    """

    def __init__(self, parent, board, mode_getter, turn_getter,
                 on_move=None, on_edit=None, **kw):
        super().__init__(parent, bg=BG, **kw)
        self.board       = list(board)
        self.mode_getter = mode_getter
        self.turn_getter = turn_getter
        self.on_move     = on_move or (lambda b: None)
        self.on_edit     = on_edit or (lambda b: None)
        self.hints: set  = set()
        self._make_canvas()
        self.draw()

    def _make_canvas(self):
        n = max(len(self.board), 1)
        w = n * (CELL_W + PAD) + PAD
        h = CELL_H + 2 * PAD
        if hasattr(self, 'canvas'):
            self.canvas.destroy()
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0,
                                width=w, height=h)
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self._click)
        self.canvas.bind("<Motion>",   self._hover)
        self.canvas.bind("<Leave>",    self._leave)

    def set_board(self, board):
        self.board = list(board)
        self.hints = set()
        self._make_canvas()
        self.draw()

    # ── coordinate helpers ───────────────────────────────────

    def _cell_rect(self, i):
        x0 = PAD + i * (CELL_W + PAD)
        return x0, PAD, x0 + CELL_W, PAD + CELL_H

    def _cell_at(self, x, y):
        i = int((x - PAD) // (CELL_W + PAD))
        if 0 <= i < len(self.board):
            x0, y0, x1, y1 = self._cell_rect(i)
            if x0 <= x < x1 and y0 <= y < y1:
                return i
        return None

    # ── valid move sets ──────────────────────────────────────

    def _valid_indices(self) -> set:
        """Indices where the current player can legally move."""
        turn = self.turn_getter()
        board = tuple(self.board)
        n = len(board)
        result = set()
        if turn == "Left":
            for i in range(n):
                if board[i] != '.': continue
                if (i > 0 and board[i-1] == 'R') or (i < n-1 and board[i+1] == 'R'):
                    continue
                result.add(i)
        else:
            for i in range(n):
                if board[i] != '.': continue
                if (i > 0 and board[i-1] == 'B') or (i < n-1 and board[i+1] == 'B'):
                    continue
                result.add(i)
        return result

    # ── event handlers ───────────────────────────────────────

    def _hover(self, event):
        if self.mode_getter() != "play":
            self.hints = set()
            self.draw()
            return
        i = self._cell_at(event.x, event.y)
        self.hints = {i} if i in self._valid_indices() else set()
        self.draw()

    def _leave(self, event):
        self.hints = set()
        self.draw()

    def _click(self, event):
        i = self._cell_at(event.x, event.y)
        if i is None:
            return
        mode = self.mode_getter()

        if mode == "edit":
            cycle = {'.': 'B', 'B': 'R', 'R': '.'}
            self.board[i] = cycle[self.board[i]]
            self.hints = set()
            self.draw()
            self.on_edit(list(self.board))
            return

        if mode != "play":
            return

        if i in self._valid_indices():
            colour = 'B' if self.turn_getter() == "Left" else 'R'
            self.board[i] = colour
            self.hints = set()
            self.draw()
            self.on_move(list(self.board))

    # ── drawing ──────────────────────────────────────────────

    def draw(self):
        cv = self.canvas
        cv.delete("all")

        for i, cell in enumerate(self.board):
            x0, y0, x1, y1 = self._cell_rect(i)
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            is_hint = (i in self.hints)

            if is_hint:
                bg = "#3a2d10"
                ol = HINT_COL
                ow = 3
            elif cell == 'B':
                bg = BLUE_BG
                ol = BLUE_COL
                ow = 2
            elif cell == 'R':
                bg = RED_BG
                ol = RED_COL
                ow = 2
            else:
                bg = EMPTY_BG
                ol = BORDER
                ow = 1

            cv.create_rectangle(x0, y0, x1, y1, fill=bg, outline=ol, width=ow)

            # Cell index
            cv.create_text(x0 + 4, y1 - 3, text=str(i),
                           fill=DIM, font=("Courier", 7), anchor="sw")

            if cell == 'B':
                cv.create_text(cx, cy, text="B", fill=BLUE_COL,
                               font=("Courier", 22, "bold"))
            elif cell == 'R':
                cv.create_text(cx, cy, text="R", fill=RED_COL,
                               font=("Courier", 22, "bold"))
            elif is_hint:
                turn = self.turn_getter()
                col  = BLUE_COL if turn == "Left" else RED_COL
                letter = "B" if turn == "Left" else "R"
                cv.create_text(cx, cy, text=letter, fill=col,
                               font=("Courier", 22))
            else:
                cv.create_text(cx, cy, text="·", fill=DIM,
                               font=("Courier", 22))


# ============================================================
# Main application
# ============================================================

class SnortApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Snort — CGT Analyzer")
        self.configure(bg=BG)
        self.resizable(True, True)

        self.board = list(PRESETS[0][1])
        self.turn  = "Left"
        self._mode = "play"
        self._game_over = False
        self._strip_len = tk.IntVar(value=len(self.board))

        self._solve_steps_list: list = []
        self._solve_idx = 0

        self._build_ui()
        self._refresh_info()

    def _mode_getter(self): return self._mode
    def _turn_getter(self): return self.turn

    # ── UI ───────────────────────────────────────────────────

    def _build_ui(self):
        left = tk.Frame(self, bg=BG)
        left.pack(side=tk.LEFT, fill=tk.BOTH, padx=12, pady=12)

        self.board_canvas = SnortCanvas(
            left, self.board,
            self._mode_getter, self._turn_getter,
            on_move=self._on_move, on_edit=self._on_edit,
        )
        self.board_canvas.pack()

        self.turn_label = tk.Label(left, text="", bg=BG, fg=BLUE_COL,
                                   font=("Courier", 12, "bold"))
        self.turn_label.pack(pady=(6, 0))

        # Mode buttons
        btn_row = tk.Frame(left, bg=BG)
        btn_row.pack(fill=tk.X, pady=(6, 0))
        self.btn_play  = tk.Button(btn_row, text="Play",  width=6,
                                   bg="#3a2e18", fg=FG, relief="sunken",
                                   command=lambda: self._set_mode("play"))
        self.btn_play.pack(side=tk.LEFT, padx=2)
        self.btn_edit  = tk.Button(btn_row, text="Edit",  width=6,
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

        # Strip length control
        size_row = tk.Frame(left, bg=BG)
        size_row.pack(fill=tk.X, pady=(8, 0))
        tk.Label(size_row, text="Strip length:", bg=BG, fg=FG,
                 font=("Courier", 10)).pack(side=tk.LEFT)
        tk.Spinbox(size_row, from_=1, to=14, width=3,
                   textvariable=self._strip_len,
                   bg=PANEL_BG, fg=FG, buttonbackground=PANEL_BG,
                   relief="flat").pack(side=tk.LEFT, padx=4)
        tk.Button(size_row, text="New empty strip", bg="#3a2e18", fg=FG,
                  relief="flat", padx=4,
                  command=self._new_strip).pack(side=tk.LEFT, padx=4)

        # Preset selector
        pre_row = tk.Frame(left, bg=BG)
        pre_row.pack(fill=tk.X, pady=(6, 0))
        tk.Label(pre_row, text="Preset:", bg=BG, fg=FG,
                 font=("Courier", 10)).pack(side=tk.LEFT)
        self._preset_var = tk.StringVar(value=PRESETS[0][0])
        menu = tk.OptionMenu(pre_row, self._preset_var,
                             *[p[0] for p in PRESETS],
                             command=self._load_preset)
        menu.config(bg=PANEL_BG, fg=FG, relief="flat",
                    highlightthickness=0, activebackground="#3a2e18")
        menu["menu"].config(bg=PANEL_BG, fg=FG)
        menu.pack(side=tk.LEFT, padx=4)

        # Right side: CGT info + solver
        right = tk.Frame(self, bg=PANEL_BG, bd=1, relief="solid")
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True,
                   padx=(0, 12), pady=12)

        tk.Label(right, text="CGT Analysis", bg=PANEL_BG, fg=FG,
                 font=("Courier", 13, "bold")).pack(pady=(10, 4))

        self.info_text = tk.Text(right, bg=PANEL_BG, fg=FG,
                                 font=("Courier", 11), relief="flat",
                                 state="disabled", width=36, height=10)
        self.info_text.pack(padx=10, fill=tk.X)

        tk.Frame(right, bg=BORDER, height=1).pack(fill=tk.X, padx=10, pady=8)

        tk.Label(right, text="Step-by-Step Solver", bg=PANEL_BG, fg=FG,
                 font=("Courier", 11, "bold")).pack()

        nav = tk.Frame(right, bg=PANEL_BG)
        nav.pack(pady=4)
        self.btn_prev = tk.Button(nav, text="◀ Prev", bg="#3a2e18", fg=FG,
                                  relief="flat", padx=6, command=self._solve_prev)
        self.btn_prev.pack(side=tk.LEFT, padx=4)
        self._step_lbl = tk.Label(nav, text="", bg=PANEL_BG, fg=DIM,
                                  font=("Courier", 10))
        self._step_lbl.pack(side=tk.LEFT, padx=4)
        self.btn_next = tk.Button(nav, text="Next ▶", bg="#3a2e18", fg=FG,
                                  relief="flat", padx=6, command=self._solve_next)
        self.btn_next.pack(side=tk.LEFT, padx=4)

        self.solver_text = tk.Text(right, bg=PANEL_BG, fg=FG,
                                   font=("Courier", 10), relief="flat",
                                   state="disabled", width=36, height=20)
        self.solver_text.pack(padx=10, pady=(0, 10), fill=tk.BOTH, expand=True)

    # ── event handlers ───────────────────────────────────────

    def _set_mode(self, mode):
        self._mode = mode
        for btn, m in [(self.btn_play, "play"), (self.btn_edit, "edit"),
                       (self.btn_solve, "solve")]:
            btn.config(relief="sunken" if mode == m else "flat")
        self._refresh_turn_label()
        self.board_canvas.draw()

    def _on_move(self, new_board):
        self.board = new_board
        self.turn  = "Right" if self.turn == "Left" else "Left"
        board_t = tuple(self.board)
        left_ok  = bool(get_moves_left(board_t))
        right_ok = bool(get_moves_right(board_t))
        if self.turn == "Left" and not left_ok:
            self._game_over = True
            self.turn_label.config(text="Right (Red) wins! (Blue has no moves)", fg=RED_COL)
            self._refresh_info()
            return
        if self.turn == "Right" and not right_ok:
            self._game_over = True
            self.turn_label.config(text="Left (Blue) wins! (Red has no moves)", fg=BLUE_COL)
            self._refresh_info()
            return
        self._game_over = False
        self._refresh_info()

    def _on_edit(self, new_board):
        self.board = new_board
        self._refresh_info()

    def _reset(self):
        self.turn = "Left"
        self._game_over = False
        self.board_canvas.set_board(self.board)
        self._set_mode("play")
        self._refresh_info()

    def _new_strip(self):
        n = self._strip_len.get()
        self.board = ['.'] * n
        self.turn  = "Left"
        self._game_over = False
        self.board_canvas.set_board(self.board)
        self._set_mode("play")
        self._refresh_info()

    def _load_preset(self, name):
        for pname, pboard in PRESETS:
            if pname == name:
                self.board = list(pboard)
                self._strip_len.set(len(pboard))
                self.turn  = "Left"
                self._game_over = False
                self.board_canvas.set_board(self.board)
                self._set_mode("play")
                self._refresh_info()
                break

    def _start_solve(self):
        board_t = tuple(self.board)
        self._solve_steps_list = solve_steps(board_t)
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

    # ── display ──────────────────────────────────────────────

    def _refresh_info(self):
        if self._mode != "solve":
            self.board_canvas.set_board(self.board)
        self._refresh_turn_label()
        board_t = tuple(self.board)
        try:
            v     = game_value(board_t)
            lr    = lr_expr(board_t)
            m, t  = mean_and_temp(board_t)
            win   = who_wins(board_t)
            val_s = _fmt(v)
            m_s   = _fmt(m)
            t_s   = _fmt(t) if t is not None else "∞"
            lm_count = len(get_moves_left(board_t))
            rm_count = len(get_moves_right(board_t))
        except Exception as e:
            val_s = lr = m_s = t_s = win = f"Error: {e}"
            lm_count = rm_count = 0

        strip_str = "".join(self.board).replace('.', '·')
        lines = [
            f"Strip:       {strip_str}",
            f"Length:      {len(self.board)}",
            f"Left moves:  {lm_count}  (Blue, blocked by Red)",
            f"Right moves: {rm_count}  (Red, blocked by Blue)",
            f"",
            f"Value:       {val_s}",
            f"{lr}",
            f"Mean:        {m_s}",
            f"Temperature: {t_s}",
            f"",
            f"Winner:      {win}",
        ]
        self._set_text(self.info_text, "\n".join(lines))

    def _refresh_turn_label(self):
        if self._game_over:
            return
        if self._mode == "edit":
            self.turn_label.config(
                text="[Edit — click to cycle · → B → R → ·]", fg=HINT_COL)
        elif self._mode == "solve":
            self.turn_label.config(text="[Solve mode]", fg=BLUE_COL)
        else:
            col = BLUE_COL if self.turn == "Left" else RED_COL
            self.turn_label.config(
                text=f"{self.turn}'s turn  (place {'Blue' if self.turn == 'Left' else 'Red'})",
                fg=col)

    def _show_solve_step(self):
        steps = self._solve_steps_list
        if not steps: return
        step  = steps[self._solve_idx]
        total = len(steps)
        self._step_lbl.config(text=f"{self._solve_idx + 1}/{total}")
        self.board_canvas.set_board(list(step.board))

        ind   = "  " * min(step.depth, 5)
        strip = "".join(step.board).replace('.', '·')
        lines = [f"{ind}{strip}"]

        if step.kind == "enter":
            lines.append(f"{ind}Left  moves: {len(step.left_moves)}")
            lines.append(f"{ind}Right moves: {len(step.right_moves)}")
            if not step.left_moves and not step.right_moves:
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
                lines.append(f"{ind}  mean={_fmt(step.mean)}, "
                             f"temp={_fmt(step.temp) if step.temp is not None else '∞'}")

        self._set_text(self.solver_text, "\n".join(lines))

    @staticmethod
    def _set_text(widget, text):
        widget.config(state="normal")
        widget.delete("1.0", tk.END)
        widget.insert(tk.END, text)
        widget.config(state="disabled")


# ============================================================
# Entry point
# ============================================================

if __name__ == "__main__":
    _run_tests()
    app = SnortApp()
    app.mainloop()
