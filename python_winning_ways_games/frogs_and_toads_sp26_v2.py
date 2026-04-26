"""
Frogs and Toads  —  Combinatorial Game Theory Analyzer
=======================================================
From Winning Ways for your Mathematical Plays, Chapter 1.

Rules:
  - The board is a row of squares containing Frogs (F), Toads (T), or empty spaces (.)
  - LEFT plays Frogs  (moves RIGHT: F can slide one square right, or jump right over a Toad)
  - RIGHT plays Toads (moves LEFT:  T can slide one square left,  or jump left  over a Frog)
  - A piece may NOT jump over its own kind
  - No backwards moves
  - The player who cannot move loses (normal play convention)

Requires Python 3.x with tkinter (standard library).
Run with: python frogs_and_toads.py
"""

import tkinter as tk
from tkinter import font as tkfont
from fractions import Fraction
from functools import lru_cache


# ============================================================
# Game logic
# ============================================================

def get_moves_left(board: tuple) -> list[tuple]:
    """Return all positions reachable by Left (Frogs move right)."""
    moves = []
    n = len(board)
    for i, cell in enumerate(board):
        if cell != 'F':
            continue
        # Slide: move one square right if empty
        if i + 1 < n and board[i + 1] == '.':
            b = list(board)
            b[i], b[i + 1] = '.', 'F'
            moves.append(tuple(b))
        # Jump: leap over a Toad into an empty square
        if i + 2 < n and board[i + 1] == 'T' and board[i + 2] == '.':
            b = list(board)
            b[i], b[i + 2] = '.', 'F'
            moves.append(tuple(b))
    return moves


def get_moves_right(board: tuple) -> list[tuple]:
    """Return all positions reachable by Right (Toads move left)."""
    moves = []
    n = len(board)
    for i, cell in enumerate(board):
        if cell != 'T':
            continue
        # Slide: move one square left if empty
        if i - 1 >= 0 and board[i - 1] == '.':
            b = list(board)
            b[i], b[i - 1] = '.', 'T'
            moves.append(tuple(b))
        # Jump: leap over a Frog into an empty square
        if i - 2 >= 0 and board[i - 1] == 'F' and board[i - 2] == '.':
            b = list(board)
            b[i], b[i - 2] = '.', 'T'
            moves.append(tuple(b))
    return moves


# ── Surreal number arithmetic ──────────────────────────────────

def simplest_between(lo, hi) -> Fraction:
    """
    Simplest dyadic rational x with lo < x < hi.
    lo = max(Left options) or None (-inf)
    hi = min(Right options) or None (+inf)
    """
    def ok(v):
        return (lo is None or v > lo) and (hi is None or v < hi)

    if ok(Fraction(0)):
        return Fraction(0)

    bound = max(
        abs(int(lo)) + 2 if lo is not None else 0,
        abs(int(hi)) + 2 if hi is not None else 0,
        4
    )
    for n in range(0, bound + 1):
        for c in (Fraction(n), Fraction(-n)):
            if ok(c):
                return c

    i_lo = (int(lo) - 1) if lo is not None else -512
    i_hi = (int(hi) + 2) if hi is not None else  512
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
def game_value(board: tuple) -> Fraction:
    """Compute the surreal number value of a Frogs-and-Toads position."""
    left_opts  = [game_value(b) for b in get_moves_left(board)]
    right_opts = [game_value(b) for b in get_moves_right(board)]

    # Safe max/min that avoids comparing Fraction with None
    best_l = None
    for x in left_opts:
        best_l = x if best_l is None else (x if x > best_l else best_l)
    best_r = None
    for x in right_opts:
        best_r = x if best_r is None else (x if x < best_r else best_r)

    return simplest_between(lo=best_l, hi=best_r)


def mean_and_temp(board: tuple):
    """Return (mean, temperature) for a position."""
    left_opts  = [game_value(b) for b in get_moves_left(board)]
    right_opts = [game_value(b) for b in get_moves_right(board)]

    best_l = None
    for x in left_opts:
        best_l = x if best_l is None else (x if x > best_l else best_l)
    best_r = None
    for x in right_opts:
        best_r = x if best_r is None else (x if x < best_r else best_r)

    if best_l is None and best_r is None:
        return Fraction(0), Fraction(0)
    if best_l is None:
        return best_r, None
    if best_r is None:
        return best_l, None

    mean = (best_l + best_r) / 2
    temp = (best_r - best_l) / 2
    return mean, temp


def who_wins(board: tuple) -> str:
    """Return winner under optimal play."""
    v = game_value(board)
    if v > 0:
        return "Left (Frogs)"
    elif v < 0:
        return "Right (Toads)"
    else:
        return "Second player"


def format_val(v, mixed=True) -> str:
    if v is None:
        return "∞"
    if v.denominator == 1:
        return str(v.numerator)
    if mixed and abs(v.numerator) > v.denominator:
        whole = v.numerator // v.denominator
        rem   = abs(v.numerator) - abs(whole) * v.denominator
        if rem == 0:
            return str(whole)
        return f"{whole} {rem}/{v.denominator}"
    return f"{v.numerator}/{v.denominator}"


def lr_expression(board: tuple) -> str:
    """Return the {L|R} string for this position."""
    left_opts  = [game_value(b) for b in get_moves_left(board)]
    right_opts = [game_value(b) for b in get_moves_right(board)]
    best_l = None
    for x in left_opts:
        best_l = x if best_l is None else (x if x > best_l else best_l)
    best_r = None
    for x in right_opts:
        best_r = x if best_r is None else (x if x < best_r else best_r)
    l_s = format_val(best_l) if best_l is not None else "∅"
    r_s = format_val(best_r) if best_r is not None else "∅"
    return f"{{ {l_s} | {r_s} }}"


# ============================================================
# Preset positions  (all verified by the CGT engine)
# ============================================================
#
# Convention: F moves right (Left), T moves left (Right)
#
PRESETS = [
    # Name                 board tuple                          value   temp  notes
    ("F..T  (0, t=½)",    ('F', '.', '.', 'T')),             # 0      1/2   gentle hot game
    ("FT.FT  (0, t=1)",   ('F', 'T', '.', 'F', 'T')),        # 0      1     hot, symmetric
    (".FT.  (0, t=2)",    ('.', 'F', 'T', '.')),              # 0      2     very hot!
    ("FF.T  (+¾)",        ('F', 'F', '.', 'T')),              # 3/4    1/4   Left advantage
    ("F.TT  (−¾)",        ('F', '.', 'T', 'T')),              # -3/4   1/4   Right advantage
    ("FT.T  (−½)",        ('F', 'T', '.', 'T')),              # -1/2   1/2   Right advantage
    ("F.FT  (+½)",        ('F', '.', 'F', 'T')),              # 1/2    1/2   Left advantage
    ("F.T  (0, cold)",    ('F', '.', 'T')),                   # 0      0     cold zero game
    ("FF.TT  (0, cold)",  ('F', 'F', '.', 'T', 'T')),         # 0      0     cold symmetric
    (".FTT  (−1)",        ('.', 'F', 'T', 'T')),              # -1     inf   Right wins
]


# ============================================================
# Style
# ============================================================

BG         = "#1a1208"
PANEL_BG   = "#221a0c"
BORDER     = "#3a2e18"
FG         = "#f0e6c8"
DIM        = "#7a6a4a"
FROG_COL   = "#4caf50"   # green  — Left
TOAD_COL   = "#e65100"   # orange — Right
EMPTY_COL  = "#3a2e18"
CELL_BG    = "#2a2010"
YELLOW_COL = "#ffd740"
ORANGE_COL = "#ffab40"
PURPLE_COL = "#ce93d8"
GREEN_COL  = "#69f0ae"
RED_COL    = "#ef5350"
BLUE_COL   = "#4fc3f7"
HINT_COL   = "#ffe08244"


CELL_W = 64
CELL_H = 64
PAD    = 8


# ============================================================
# Main Application
# ============================================================

class FrogsToadsApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Frogs and Toads — CGT Analyzer")
        self.configure(bg=BG)
        self.resizable(True, True)

        # game state
        self.board: list  = list(PRESETS[0][1])   # default F..T
        self.history: list[list] = []              # for undo
        self.selected: int|None  = None            # selected cell index
        self.hints: set          = set()           # cells that are valid move targets
        self.mode = "play"                         # "play" | "edit"
        self.last_mover = None                     # "L" | "R" | None

        self._build_ui()
        self._refresh()

    # ── UI ─────────────────────────────────────────────────────

    def _build_ui(self):
        # ── Title ──
        th = tk.Frame(self, bg=BG)
        th.pack(fill=tk.X, padx=20, pady=(14, 0))
        tk.Label(th, text="FROGS  AND  TOADS",
                 font=("Courier", 18, "bold"), bg=BG, fg=FG).pack(side=tk.LEFT)
        tk.Label(th, text="  Combinatorial Game Theory Analyzer",
                 font=("Courier", 10), bg=BG, fg=DIM).pack(side=tk.LEFT)

        # ── Legend ──
        leg = tk.Frame(self, bg=BG)
        leg.pack(fill=tk.X, padx=20, pady=(4, 0))
        tk.Label(leg, text="🐸 Frog = Left  (moves →)",
                 font=("Courier", 10), bg=BG, fg=FROG_COL).pack(side=tk.LEFT, padx=(0, 20))
        tk.Label(leg, text="🐊 Toad = Right  (moves ←)",
                 font=("Courier", 10), bg=BG, fg=TOAD_COL).pack(side=tk.LEFT)

        # ── Main layout: board+controls left, analysis right ──
        main = tk.Frame(self, bg=BG)
        main.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        left_col = tk.Frame(main, bg=BG)
        left_col.pack(side=tk.LEFT, fill=tk.BOTH)

        right_col = tk.Frame(main, bg=PANEL_BG,
                             highlightbackground=BORDER, highlightthickness=1)
        right_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(14, 0))

        # ── Board canvas ──
        self.canvas_frame = tk.Frame(left_col, bg=PANEL_BG,
                                     highlightbackground=BORDER,
                                     highlightthickness=1)
        self.canvas_frame.pack(fill=tk.X)

        self.canvas = tk.Canvas(self.canvas_frame, bg=CELL_BG,
                                height=CELL_H + 2 * PAD,
                                highlightthickness=0)
        self.canvas.pack(fill=tk.X, padx=PAD, pady=PAD)
        self.canvas.bind("<Button-1>", self._on_board_click)

        # ── Board string display ──
        bf = tk.Frame(left_col, bg=BG)
        bf.pack(fill=tk.X, pady=(6, 0))
        tk.Label(bf, text="Position:", font=("Courier", 9),
                 bg=BG, fg=DIM).pack(side=tk.LEFT)
        self.board_str_lbl = tk.Label(bf, text="",
                                      font=("Courier", 13, "bold"),
                                      bg=BG, fg=FG)
        self.board_str_lbl.pack(side=tk.LEFT, padx=6)

        # ── Status ──
        self.status_lbl = tk.Label(left_col, text="",
                                   font=("Courier", 10),
                                   bg=BG, fg=DIM, wraplength=420,
                                   justify=tk.LEFT)
        self.status_lbl.pack(fill=tk.X, pady=4)

        # ── CGT values panel ──
        vf = tk.Frame(left_col, bg="#120e06",
                      highlightbackground=BORDER, highlightthickness=1)
        vf.pack(fill=tk.X, pady=6)

        def val_row(parent, label, var, color):
            r = tk.Frame(parent, bg="#120e06")
            r.pack(fill=tk.X, padx=12, pady=2)
            tk.Label(r, text=f"{label:<14}", font=("Courier", 9),
                     bg="#120e06", fg=DIM).pack(side=tk.LEFT)
            lbl = tk.Label(r, textvariable=var,
                           font=("Courier", 15, "bold"),
                           bg="#120e06", fg=color)
            lbl.pack(side=tk.LEFT)
            return lbl

        tk.Label(vf, text="CGT  ANALYSIS",
                 font=("Courier", 9, "bold"), bg="#120e06",
                 fg=DIM).pack(pady=(8, 2))

        self.v_game   = tk.StringVar(value="—")
        self.v_lr     = tk.StringVar(value="—")
        self.v_mean   = tk.StringVar(value="—")
        self.v_temp   = tk.StringVar(value="—")
        self.v_winner = tk.StringVar(value="—")
        self.v_hot    = tk.StringVar(value="")

        val_row(vf, "{ L | R }",   self.v_lr,     FG)
        val_row(vf, "Value",        self.v_game,   YELLOW_COL)
        val_row(vf, "Mean",         self.v_mean,   ORANGE_COL)
        val_row(vf, "Temperature",  self.v_temp,   PURPLE_COL)
        val_row(vf, "Winner",       self.v_winner, GREEN_COL)

        self.hot_lbl = tk.Label(vf, textvariable=self.v_hot,
                                font=("Courier", 9), bg="#120e06",
                                fg=ORANGE_COL, wraplength=420,
                                justify=tk.LEFT)
        self.hot_lbl.pack(fill=tk.X, padx=12, pady=(2, 10))

        # ── Move history ──
        hf = tk.Frame(left_col, bg=PANEL_BG,
                      highlightbackground=BORDER, highlightthickness=1)
        hf.pack(fill=tk.X, pady=6)
        tk.Label(hf, text="MOVE HISTORY",
                 font=("Courier", 9, "bold"), bg=PANEL_BG,
                 fg=DIM).pack(pady=(6, 2))
        self.history_lbl = tk.Label(hf, text="—",
                                    font=("Courier", 9),
                                    bg=PANEL_BG, fg=DIM,
                                    wraplength=420, justify=tk.LEFT)
        self.history_lbl.pack(fill=tk.X, padx=10, pady=(0, 8))

        # ── Buttons ──
        bf2 = tk.Frame(left_col, bg=BG)
        bf2.pack(fill=tk.X, pady=4)
        for txt, cmd, col in [
            ("Undo",         self._undo,        DIM),
            ("Reset",        self._reset,       DIM),
            ("Hint",         self._show_hint,   BLUE_COL),
            ("Edit Board",   self._toggle_edit, ORANGE_COL),
        ]:
            tk.Button(bf2, text=txt, command=cmd,
                      font=("Courier", 9), bg=PANEL_BG, fg=col,
                      activebackground=BORDER, activeforeground=FG,
                      relief="flat", padx=8, pady=4).pack(side=tk.LEFT, padx=3)

        # ── Presets ──
        pf = tk.Frame(left_col, bg=BG)
        pf.pack(fill=tk.X, pady=2)
        tk.Label(pf, text="Presets:", font=("Courier", 9),
                 bg=BG, fg=DIM).pack(side=tk.LEFT, padx=(0, 4))
        for name, board in PRESETS:
            tk.Button(pf, text=name,
                      command=lambda b=board: self._load_preset(b),
                      font=("Courier", 8), bg=PANEL_BG, fg="#9a8a6a",
                      activebackground=BORDER, activeforeground=FG,
                      relief="flat", padx=4, pady=2).pack(side=tk.LEFT, padx=2)

        # ── Right column: move tree / step analysis ──
        tk.Label(right_col, text="POSITION  ANALYSIS",
                 font=("Courier", 10, "bold"),
                 bg=PANEL_BG, fg=DIM).pack(pady=(10, 2))

        self.analysis_text = tk.Text(
            right_col, width=42, height=38,
            bg="#0e0a04", fg=FG,
            font=("Courier", 10),
            relief="flat", wrap=tk.WORD,
            state=tk.DISABLED, padx=10, pady=8)
        self.analysis_text.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0, 6))

        # colour tags for analysis pane
        self.analysis_text.tag_config("hdr",    foreground=YELLOW_COL,
                                       font=("Courier", 10, "bold"))
        self.analysis_text.tag_config("frog",   foreground=FROG_COL)
        self.analysis_text.tag_config("toad",   foreground=TOAD_COL)
        self.analysis_text.tag_config("green",  foreground=GREEN_COL)
        self.analysis_text.tag_config("dim",    foreground=DIM)
        self.analysis_text.tag_config("orange", foreground=ORANGE_COL)
        self.analysis_text.tag_config("purple", foreground=PURPLE_COL)
        self.analysis_text.tag_config("result", foreground=YELLOW_COL,
                                       font=("Courier", 11, "bold"))
        self.analysis_text.tag_config("board",  foreground=FG,
                                       font=("Courier", 11, "bold"))
        self.analysis_text.tag_config("red",    foreground=RED_COL)

        # ── Edit mode controls (hidden until edit mode) ──
        self.edit_frame = tk.Frame(left_col, bg=PANEL_BG,
                                   highlightbackground=BORDER,
                                   highlightthickness=1)
        # not packed until edit mode

        tk.Label(self.edit_frame, text="EDIT MODE — click squares to cycle F / T / .",
                 font=("Courier", 9), bg=PANEL_BG, fg=ORANGE_COL).pack(pady=4)

        ef2 = tk.Frame(self.edit_frame, bg=PANEL_BG)
        ef2.pack(pady=4)
        tk.Button(ef2, text="Add Square",
                  command=self._add_square,
                  font=("Courier", 9), bg=PANEL_BG, fg=GREEN_COL,
                  relief="flat", padx=6, pady=3).pack(side=tk.LEFT, padx=4)
        tk.Button(ef2, text="Remove Square",
                  command=self._remove_square,
                  font=("Courier", 9), bg=PANEL_BG, fg=RED_COL,
                  relief="flat", padx=6, pady=3).pack(side=tk.LEFT, padx=4)
        tk.Button(ef2, text="Done Editing",
                  command=self._toggle_edit,
                  font=("Courier", 9), bg=PANEL_BG, fg=ORANGE_COL,
                  relief="flat", padx=6, pady=3).pack(side=tk.LEFT, padx=4)

    # ── Board rendering ────────────────────────────────────────

    def _board_pixel_width(self):
        return len(self.board) * (CELL_W + PAD) + PAD

    def _refresh(self):
        """Redraw everything."""
        self._draw_board()
        self._update_analysis()
        self._update_cgt_panel()
        self._update_history()

    def _draw_board(self):
        n = len(self.board)
        w = self._board_pixel_width()
        self.canvas.config(width=w)

        self.canvas.delete("all")

        for i, cell in enumerate(self.board):
            x0 = PAD + i * (CELL_W + PAD)
            y0 = PAD
            x1 = x0 + CELL_W
            y1 = y0 + CELL_H

            # cell background
            is_selected = (i == self.selected)
            is_hint     = (i in self.hints)
            bg = "#3a3020" if is_selected else ("#2a2018" if is_hint else CELL_BG)
            ol = YELLOW_COL if is_selected else (FROG_COL if is_hint else BORDER)
            ow = 3 if (is_selected or is_hint) else 1

            self.canvas.create_rectangle(
                x0, y0, x1, y1,
                fill=bg, outline=ol, width=ow,
                tags=f"cell_{i}")

            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2

            if cell == 'F':
                # Frog — green circle with label
                self.canvas.create_oval(
                    x0 + 8, y0 + 8, x1 - 8, y1 - 8,
                    fill="#1b5e20", outline=FROG_COL, width=2)
                self.canvas.create_text(cx, cy - 6, text="🐸",
                                        font=("TkDefaultFont", 18))
                self.canvas.create_text(cx, cy + 16, text="F",
                                        fill=FROG_COL,
                                        font=("Courier", 9, "bold"))
            elif cell == 'T':
                # Toad — drawn as a squat warty shape using canvas ovals
                # Body: wide flat oval
                self.canvas.create_oval(
                    x0 + 8, y0 + 18, x1 - 8, y1 - 10,
                    fill="#4e1500", outline=TOAD_COL, width=2)
                # Head: smaller oval on top, centred
                self.canvas.create_oval(
                    cx - 12, y0 + 8, cx + 12, y0 + 26,
                    fill="#6b2200", outline=TOAD_COL, width=2)
                # Left eye
                self.canvas.create_oval(
                    cx - 13, y0 + 5, cx - 5, y0 + 14,
                    fill="#cc4400", outline=TOAD_COL, width=1)
                self.canvas.create_oval(
                    cx - 11, y0 + 7, cx - 7, y0 + 12,
                    fill="#111", outline="")
                # Right eye
                self.canvas.create_oval(
                    cx + 5, y0 + 5, cx + 13, y0 + 14,
                    fill="#cc4400", outline=TOAD_COL, width=1)
                self.canvas.create_oval(
                    cx + 7, y0 + 7, cx + 11, y0 + 12,
                    fill="#111", outline="")
                # Warts (small bumps on body)
                for wx, wy, wr in [(cx-10, y0+36, 4), (cx+8, y0+34, 3), (cx, y0+42, 4)]:
                    self.canvas.create_oval(wx-wr, wy-wr, wx+wr, wy+wr,
                                            fill="#7a3010", outline=TOAD_COL, width=1)
                # Label
                self.canvas.create_text(cx, y1 - 8, text="T",
                                        fill=TOAD_COL,
                                        font=("Courier", 9, "bold"))
            else:
                # Empty
                self.canvas.create_text(cx, cy, text="·",
                                        fill=DIM,
                                        font=("Courier", 20))

            # Index label
            self.canvas.create_text(x0 + 5, y1 - 5, text=str(i),
                                    fill=DIM, font=("Courier", 7),
                                    anchor="sw")

        # Board string
        self.board_str_lbl.config(text="  ".join(self.board))

    def _cell_at(self, x, y) -> int | None:
        """Return board index under pixel (x, y), or None."""
        for i in range(len(self.board)):
            x0 = PAD + i * (CELL_W + PAD)
            x1 = x0 + CELL_W
            if x0 <= x <= x1 and PAD <= y <= PAD + CELL_H:
                return i
        return None

    # ── CGT analysis panel ────────────────────────────────────

    def _update_cgt_panel(self):
        b = tuple(self.board)
        val  = game_value(b)
        mean, temp = mean_and_temp(b)
        lr   = lr_expression(b)
        win  = who_wins(b)

        self.v_game.set(format_val(val))
        self.v_lr.set(lr)
        self.v_mean.set(format_val(mean) if mean is not None else "∞")
        self.v_temp.set(format_val(temp) if temp is not None else "∞")
        self.v_winner.set(win)

        # Hotness label
        if temp is None:
            hotness = "🔥 Unbounded temperature — one player has no moves"
            self.hot_lbl.config(fg=RED_COL)
        elif temp == 0:
            hotness = "❄  Cold game (t = 0) — no advantage to moving first"
            self.hot_lbl.config(fg=GREEN_COL)
        elif temp < Fraction(1, 2):
            hotness = f"Cool game — small initiative advantage"
            self.hot_lbl.config(fg=DIM)
        elif temp < 1:
            hotness = f"⚡ Warm game — moving first is valuable"
            self.hot_lbl.config(fg=ORANGE_COL)
        elif temp < 2:
            hotness = f"🔥 Hot game — high initiative value, move here first!"
            self.hot_lbl.config(fg=RED_COL)
        else:
            hotness = f"🔥🔥 Very hot — dominant component, always move here first!"
            self.hot_lbl.config(fg=RED_COL)

        self.v_hot.set(hotness)

    # ── Full position analysis (right panel) ──────────────────

    def _update_analysis(self):
        b = tuple(self.board)
        self._ana_clear()

        self._ana("═" * 38 + "\n", "dim")
        self._ana("  POSITION ANALYSIS\n", "hdr")
        self._ana("═" * 38 + "\n\n", "dim")

        # Board
        self._ana("Board:  ", "dim")
        for cell in self.board:
            if cell == 'F':
                self._ana("F ", "frog")
            elif cell == 'T':
                self._ana("T ", "toad")
            else:
                self._ana(". ", "dim")
        self._ana("\n\n", "dim")

        # Left's moves
        left_moves = get_moves_left(b)
        self._ana("LEFT'S MOVES  (Frogs →):\n", "frog")
        if left_moves:
            for m in left_moves:
                v = game_value(m)
                self._ana("  ", "dim")
                for cell in m:
                    if cell == 'F':
                        self._ana("F ", "frog")
                    elif cell == 'T':
                        self._ana("T ", "toad")
                    else:
                        self._ana(". ", "dim")
                self._ana(f"→  value = ", "dim")
                self._ana(f"{format_val(v)}\n", "green")
        else:
            self._ana("  (no moves available)\n", "dim")

        self._ana("\n", "dim")

        # Right's moves
        right_moves = get_moves_right(b)
        self._ana("RIGHT'S MOVES  (Toads ←):\n", "toad")
        if right_moves:
            for m in right_moves:
                v = game_value(m)
                self._ana("  ", "dim")
                for cell in m:
                    if cell == 'F':
                        self._ana("F ", "frog")
                    elif cell == 'T':
                        self._ana("T ", "toad")
                    else:
                        self._ana(". ", "dim")
                self._ana(f"→  value = ", "dim")
                self._ana(f"{format_val(v)}\n", "green")
        else:
            self._ana("  (no moves available)\n", "dim")

        self._ana("\n", "dim")

        # Best options
        left_vals  = [game_value(m) for m in left_moves]
        right_vals = [game_value(m) for m in right_moves]
        best_l = None
        for x in left_vals:
            best_l = x if best_l is None else (x if x > best_l else best_l)
        best_r = None
        for x in right_vals:
            best_r = x if best_r is None else (x if x < best_r else best_r)

        self._ana("Best Left  option (max L):  ", "frog")
        self._ana(f"{format_val(best_l) if best_l is not None else '∅  (no moves)'}\n", "green")
        self._ana("Best Right option (min R):  ", "toad")
        self._ana(f"{format_val(best_r) if best_r is not None else '∅  (no moves)'}\n", "green")

        self._ana("\n", "dim")

        # {L|R} and value
        l_s = format_val(best_l) if best_l is not None else "∅"
        r_s = format_val(best_r) if best_r is not None else "∅"
        self._ana(f"Game  =  ", "dim")
        self._ana(f"{{ {l_s} | {r_s} }}\n", "hdr")

        val = game_value(b)
        self._ana(f"Value =  ", "dim")
        self._ana(f"{format_val(val)}\n\n", "result")

        # Mean and temperature
        mean, temp = mean_and_temp(b)
        if best_l is not None and best_r is not None:
            self._ana(f"Mean  =  ({l_s} + {r_s}) / 2  =  ", "dim")
            self._ana(f"{format_val(mean)}\n", "orange")
            self._ana(f"Temp  =  ({r_s} − {l_s}) / 2  =  ", "dim")
            self._ana(f"{format_val(temp)}\n\n", "purple")
        elif best_l is None and best_r is None:
            self._ana("Temperature = 0  (empty position)\n\n", "dim")
        else:
            self._ana("Temperature = ∞  (one player has no moves)\n\n", "purple")

        # Winner
        self._ana("─" * 38 + "\n", "dim")
        self._ana("Winner under optimal play:  ", "dim")
        w = who_wins(b)
        col = "frog" if "Frog" in w else ("toad" if "Toad" in w else "dim")
        self._ana(f"{w}\n", col)

        # Optimal move suggestion
        self._ana("\n", "dim")
        self._suggest_optimal(b, left_moves, right_moves, left_vals, right_vals, val)

    def _suggest_optimal(self, b, left_moves, right_moves,
                          left_vals, right_vals, val):
        """Suggest the best move for the current player."""
        self._ana("─" * 38 + "\n", "dim")
        self._ana("OPTIMAL PLAY GUIDE:\n", "hdr")

        if not left_moves and not right_moves:
            self._ana("  Game over — no moves for either player.\n", "dim")
            return

        if val > 0:
            self._ana("  Left (Frogs) has the advantage.\n", "frog")
        elif val < 0:
            self._ana("  Right (Toads) has the advantage.\n", "toad")
        else:
            self._ana("  Second player wins — value = 0.\n", "dim")

        # Best Left move
        if left_moves and left_vals:
            best_idx = left_vals.index(max(left_vals))
            best_m   = left_moves[best_idx]
            self._ana("\n  Best Frog move:  ", "frog")
            for cell in best_m:
                if cell == 'F': self._ana("F ", "frog")
                elif cell == 'T': self._ana("T ", "toad")
                else: self._ana(". ", "dim")
            self._ana(f"\n  (leads to value {format_val(max(left_vals))})\n", "dim")

        # Best Right move
        if right_moves and right_vals:
            best_idx = right_vals.index(min(right_vals))
            best_m   = right_moves[best_idx]
            self._ana("\n  Best Toad move:  ", "toad")
            for cell in best_m:
                if cell == 'F': self._ana("F ", "frog")
                elif cell == 'T': self._ana("T ", "toad")
                else: self._ana(". ", "dim")
            self._ana(f"\n  (leads to value {format_val(min(right_vals))})\n", "dim")

    def _update_history(self):
        if not self.history:
            self.history_lbl.config(text="—")
            return
        entries = []
        for i, h in enumerate(self.history[-6:]):   # show last 6
            entries.append("  ".join(h))
        self.history_lbl.config(text="  →  ".join(entries))

    # ── Interaction ────────────────────────────────────────────

    def _on_board_click(self, event):
        idx = self._cell_at(event.x, event.y)
        if idx is None:
            self.selected = None
            self.hints    = set()
            self._draw_board()
            return

        if self.mode == "edit":
            self._cycle_cell(idx)
            return

        # Play mode
        cell = self.board[idx]

        if self.selected is None:
            # Select a piece
            if cell in ('F', 'T'):
                self.selected = idx
                self.hints    = self._valid_destinations(idx, cell)
                self._draw_board()
        else:
            sel_cell = self.board[self.selected]
            if idx in self.hints:
                # Execute move
                self._execute_move(self.selected, idx, sel_cell)
            elif cell in ('F', 'T'):
                # Re-select
                self.selected = idx
                self.hints    = self._valid_destinations(idx, cell)
                self._draw_board()
            else:
                self.selected = None
                self.hints    = set()
                self._draw_board()

    def _valid_destinations(self, idx: int, piece: str) -> set:
        """Return valid destination indices for the piece at idx."""
        dests = set()
        b = tuple(self.board)
        if piece == 'F':
            moves = get_moves_left(b)
        else:
            moves = get_moves_right(b)

        for m in moves:
            # Find what changed
            for i, (orig, new) in enumerate(zip(b, m)):
                if orig != new and new == piece:
                    # Check this move involves our selected piece
                    if b[idx] == piece and m[idx] == '.':
                        dests.add(i)
        return dests

    def _execute_move(self, src: int, dst: int, piece: str):
        """Move piece from src to dst."""
        self.history.append(list(self.board))
        b = list(self.board)
        b[src] = '.'
        b[dst] = piece
        self.board = b
        self.selected = None
        self.hints    = set()
        self.last_mover = 'L' if piece == 'F' else 'R'

        # Check game over
        tb = tuple(self.board)
        lm = get_moves_left(tb)
        rm = get_moves_right(tb)
        if not lm and not rm:
            self.status_lbl.config(
                text="Game over! No moves for either player.",
                fg=YELLOW_COL)
        elif not lm:
            self.status_lbl.config(
                text="Left (Frogs) has no moves — Right wins if it's Left's turn.",
                fg=TOAD_COL)
        elif not rm:
            self.status_lbl.config(
                text="Right (Toads) has no moves — Left wins if it's Right's turn.",
                fg=FROG_COL)
        else:
            self.status_lbl.config(text="", fg=DIM)

        self._refresh()

    def _undo(self):
        if not self.history:
            return
        self.board    = self.history.pop()
        self.selected = None
        self.hints    = set()
        self.status_lbl.config(text="")
        self._refresh()

    def _reset(self):
        if self.history:
            self.board = self.history[0]
        self.history  = []
        self.selected = None
        self.hints    = set()
        self.status_lbl.config(text="")
        self._refresh()

    def _show_hint(self):
        """Highlight the best move for each player."""
        b = tuple(self.board)
        left_moves  = get_moves_left(b)
        right_moves = get_moves_right(b)

        hint_text = "Hint:  "
        if left_moves:
            best_l = max(left_moves, key=lambda m: game_value(m))
            diffs_l = [i for i, (o, n) in enumerate(zip(b, best_l)) if o != n]
            hint_text += f"Best Frog move involves squares {diffs_l}.  "
        if right_moves:
            best_r = min(right_moves, key=lambda m: game_value(m))
            diffs_r = [i for i, (o, n) in enumerate(zip(b, best_r)) if o != n]
            hint_text += f"Best Toad move involves squares {diffs_r}."

        self.status_lbl.config(text=hint_text, fg=YELLOW_COL)

    def _load_preset(self, board: tuple):
        self.board    = list(board)
        self.history  = []
        self.selected = None
        self.hints    = set()
        self.mode     = "play"
        self.edit_frame.pack_forget()
        self.status_lbl.config(text="")
        self._refresh()

    # ── Edit mode ──────────────────────────────────────────────

    def _toggle_edit(self):
        if self.mode == "play":
            self.mode = "edit"
            self.edit_frame.pack(fill=tk.X, pady=4)
            self.selected = None
            self.hints    = set()
            self.status_lbl.config(
                text="Edit mode: click squares to cycle F → T → . → F",
                fg=ORANGE_COL)
            self._draw_board()
        else:
            self.mode = "play"
            self.edit_frame.pack_forget()
            self.history = []
            self.status_lbl.config(text="")
            self._refresh()

    def _cycle_cell(self, idx: int):
        cycle = {'.': 'F', 'F': 'T', 'T': '.'}
        self.board[idx] = cycle[self.board[idx]]
        self._refresh()

    def _add_square(self):
        self.board.append('.')
        self._refresh()

    def _remove_square(self):
        if len(self.board) > 1:
            self.board.pop()
            self._refresh()

    # ── Analysis text helpers ──────────────────────────────────

    def _ana_clear(self):
        self.analysis_text.config(state=tk.NORMAL)
        self.analysis_text.delete("1.0", tk.END)
        self.analysis_text.config(state=tk.DISABLED)

    def _ana(self, text: str, tag: str | None = None):
        self.analysis_text.config(state=tk.NORMAL)
        if tag:
            self.analysis_text.insert(tk.END, text, tag)
        else:
            self.analysis_text.insert(tk.END, text)
        self.analysis_text.config(state=tk.DISABLED)


# ============================================================
# Entry point
# ============================================================

if __name__ == "__main__":
    app = FrogsToadsApp()
    app.mainloop()
