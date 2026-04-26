"""
Cram  —  Combinatorial Game Theory Analyzer (Sprague-Grundy)
============================================================
From Winning Ways for your Mathematical Plays.

Rules:
  - BOTH players may place a 1×2 domino HORIZONTALLY or VERTICALLY
    on any two adjacent empty cells.
  - Normal play convention: last player to move wins.
  - Cram is an IMPARTIAL game (same moves available to both players),
    so Sprague-Grundy theory applies: every position has a Grundy value.
  - Grundy = 0  →  Second player wins (P2)
  - Grundy ≠ 0  →  First  player wins (P1)

Controls (Play mode):
  Click any empty cell to place a domino anchored at that cell.
  The domino shown in the yellow hover-highlight is the one that
  will be placed.  Hover logic: horizontal is preferred; if the cell
  to the right is occupied or off-board, vertical is tried instead.

Controls (Edit mode):
  Click cells to toggle occupied/empty.
  Change board size with the spinboxes and press Resize.

Requires Python 3.x with tkinter (standard library).
Run with:  python cram_sp26_v1.py
"""

import tkinter as tk
from functools import lru_cache


# ============================================================
# CGT / Sprague-Grundy core
# ============================================================

def empty_board(rows: int, cols: int) -> tuple:
    return tuple('.' for _ in range(rows * cols))


def get_moves(board: tuple, rows: int, cols: int) -> list:
    """All boards reachable by placing one domino (horizontal or vertical)."""
    moves: set = set()
    for r in range(rows):
        for c in range(cols):
            i = r * cols + c
            if board[i] != '.':
                continue
            # Horizontal domino: cells (r,c) and (r,c+1)
            if c + 1 < cols:
                j = r * cols + c + 1
                if board[j] == '.':
                    b = list(board)
                    b[i] = b[j] = 'X'
                    moves.add(tuple(b))
            # Vertical domino: cells (r,c) and (r+1,c)
            if r + 1 < rows:
                j = (r + 1) * cols + c
                if board[j] == '.':
                    b = list(board)
                    b[i] = b[j] = 'X'
                    moves.add(tuple(b))
    return list(moves)


@lru_cache(maxsize=None)
def grundy(board: tuple, rows: int, cols: int) -> int:
    """Sprague-Grundy value (mex of children's Grundy values)."""
    child_g = {grundy(m, rows, cols) for m in get_moves(board, rows, cols)}
    g = 0
    while g in child_g:
        g += 1
    return g


def who_wins(board: tuple, rows: int, cols: int) -> str:
    g = grundy(board, rows, cols)
    if g != 0:
        return f"First player wins  (G = {g})"
    return "Second player wins  (G = 0)"


# ============================================================
# Presets  (name, rows, cols)
# Grundy values verified by computation.
# ============================================================

PRESETS = [
    ("1×1  (G=0, P2 wins)",     1, 1),
    ("1×2  (G=1, P1 wins)",     1, 2),
    ("1×3  (G=1, P1 wins)",     1, 3),
    ("1×4  (G=2, P1 wins)",     1, 4),
    ("1×5  (G=0, P2 wins)",     1, 5),
    ("2×2  (G=0, P2 wins)",     2, 2),
    ("2×3  (G=1, P1 wins)",     2, 3),
    ("2×4  (G=0, P2 wins)",     2, 4),
    ("3×3  (G=0, P2 wins)",     3, 3),
    ("3×4  (G=1, P1 wins)",     3, 4),
]


# ============================================================
# Style
# ============================================================

BG        = "#1a1208"
PANEL_BG  = "#1e160a"
BORDER    = "#3a2e18"
FG        = "#f0e6c8"
DIM       = "#7a6a4a"
CELL_BG   = "#2a2010"
OCC_BG    = "#111008"
P1_COL    = "#4fc3f7"   # blue  — Player 1
P2_COL    = "#ef5350"   # red   — Player 2
HINT_COL  = "#ffd740"   # yellow — hover hint
OCC_FG    = "#3a2e18"

CELL_W = 56
CELL_H = 56
PAD    = 6


# ============================================================
# Grid canvas widget
# ============================================================

class GridCanvas(tk.Frame):
    """
    Displays a Cram board and handles interaction.

    Play mode:
      Hover over an empty cell to see the domino that would be placed
      (yellow highlight).  Horizontal placement is preferred; if the
      right neighbour is unavailable, vertical is tried.
      Click to commit the highlighted placement.

    Edit mode:
      Click any cell to toggle occupied / empty.
    """

    def __init__(self, parent, rows: int, cols: int, board: tuple,
                 mode_getter, turn_getter,
                 on_move=None, on_edit=None,
                 dominoes=None, **kw):
        super().__init__(parent, bg=BG, **kw)
        self.rows         = rows
        self.cols         = cols
        self.board        = list(board)
        self.dominoes     = dominoes or []   # list of (player, r1, c1, r2, c2)
        self.mode_getter  = mode_getter
        self.turn_getter  = turn_getter
        self.on_move      = on_move or (lambda b, d: None)
        self.on_edit      = on_edit or (lambda b: None)
        self.hints: set   = set()            # cells to highlight
        self._hover_domino = None            # (r1,c1,r2,c2) being previewed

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
        if rows is not None:
            self.rows = rows
        if cols is not None:
            self.cols = cols
        self.board         = list(board)
        self.dominoes      = dominoes if dominoes is not None else []
        self.hints         = set()
        self._hover_domino = None
        self._make_canvas()
        self.draw()

    # ── coordinate helpers ──────────────────────────────────

    def _cell_rect(self, r: int, c: int):
        x0 = PAD + c * (CELL_W + PAD)
        y0 = PAD + r * (CELL_H + PAD)
        return x0, y0, x0 + CELL_W, y0 + CELL_H

    def _cell_at(self, x: int, y: int):
        c = int((x - PAD) // (CELL_W + PAD))
        r = int((y - PAD) // (CELL_H + PAD))
        if 0 <= r < self.rows and 0 <= c < self.cols:
            x0, y0, x1, y1 = self._cell_rect(r, c)
            if x0 <= x < x1 and y0 <= y < y1:
                return r, c
        return None

    # ── hover domino resolution ──────────────────────────────

    def _best_domino(self, r: int, c: int):
        """
        Given a cell (r,c), return the domino (r1,c1,r2,c2) to preview,
        or None if no valid placement starts at this cell.

        Priority: horizontal first, then vertical.
        """
        b = self.board
        i = r * self.cols + c
        if b[i] != '.':
            return None
        # Horizontal
        if c + 1 < self.cols:
            j = r * self.cols + c + 1
            if b[j] == '.':
                return (r, c, r, c + 1)
        # Vertical
        if r + 1 < self.rows:
            j = (r + 1) * self.cols + c
            if b[j] == '.':
                return (r, c, r + 1, c)
        return None

    # ── event handlers ───────────────────────────────────────

    def _hover(self, event):
        if self.mode_getter() != "play":
            return
        cell = self._cell_at(event.x, event.y)
        if cell is None:
            self.hints = set()
            self._hover_domino = None
            self.draw()
            return
        r, c = cell
        dom = self._best_domino(r, c)
        if dom:
            r1, c1, r2, c2 = dom
            self.hints = {(r1, c1), (r2, c2)}
            self._hover_domino = dom
        else:
            self.hints = set()
            self._hover_domino = None
        self.draw()

    def _leave(self, event):
        self.hints = set()
        self._hover_domino = None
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
            self._hover_domino = None
            self.draw()
            self.on_edit(list(self.board))
            return

        if mode != "play":
            return

        dom = self._hover_domino
        if dom is None:
            dom = self._best_domino(r, c)
        if dom is None:
            return

        r1, c1, r2, c2 = dom
        player = self.turn_getter()
        i = r1 * self.cols + c1
        j = r2 * self.cols + c2
        self.board[i] = self.board[j] = 'X'
        self.dominoes = self.dominoes + [(player, r1, c1, r2, c2)]
        self.hints = set()
        self._hover_domino = None
        self.draw()
        self.on_move(list(self.board), list(self.dominoes))

    # ── drawing ─────────────────────────────────────────────

    def draw(self):
        cv = self.canvas
        cv.delete("all")

        # Map cells to their player colour (for placed dominoes)
        domino_cells: dict = {}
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
                elif player == "P1":
                    bg = "#14283a"
                    ol = P1_COL
                    ow = 2
                elif player == "P2":
                    bg = "#3a1410"
                    ol = P2_COL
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
            col = P1_COL if player == "P1" else P2_COL
            x0a, y0a, x1a, y1a = self._cell_rect(r1, c1)
            x0b, y0b, x1b, y1b = self._cell_rect(r2, c2)
            mx0 = min(x0a, x0b) + 6
            my0 = min(y0a, y0b) + 6
            mx1 = max(x1a, x1b) - 6
            my1 = max(y1a, y1b) - 6
            cv.create_rectangle(mx0, my0, mx1, my1,
                                fill=col, outline=col, width=0)
            # Orientation symbol
            is_horiz = (r1 == r2)
            symbol = "↔" if is_horiz else "↕"
            mcx = (mx0 + mx1) // 2
            mcy = (my0 + my1) // 2
            cv.create_text(mcx, mcy, text=symbol,
                           fill=BG, font=("Courier", 14, "bold"))

        # Draw hover hint symbol on each highlighted cell
        for r, c in self.hints:
            x0, y0, x1, y1 = self._cell_rect(r, c)
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            cv.create_text(cx, cy, text="·",
                           fill=HINT_COL, font=("Courier", 24))


# ============================================================
# Main application
# ============================================================

class CramApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Cram — Sprague-Grundy Analyzer")
        self.configure(bg=BG)
        self.resizable(True, True)

        self._rows     = 3
        self._cols     = 3
        self.rows_var  = tk.IntVar(value=self._rows)
        self.cols_var  = tk.IntVar(value=self._cols)
        self.board     = list(empty_board(self._rows, self._cols))
        self.dominoes  = []
        self.turn      = "P1"    # alternates P1 / P2
        self._mode     = "play"
        self._game_over = False

        self._build_ui()
        self._refresh_info()

    def _mode_getter(self): return self._mode
    def _turn_getter(self): return self.turn

    # ── UI construction ────────────────────────────────────

    def _build_ui(self):
        # ── Left: board ───────────────────────────────────
        left = tk.Frame(self, bg=BG)
        left.pack(side=tk.LEFT, fill=tk.BOTH, padx=12, pady=12)

        self.grid_canvas = GridCanvas(
            left, self._rows, self._cols, self.board,
            self._mode_getter, self._turn_getter,
            on_move=self._on_move, on_edit=self._on_edit,
        )
        self.grid_canvas.pack()

        # Turn indicator
        self.turn_label = tk.Label(left, text="", bg=BG, fg=P1_COL,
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

        # ── Right: Sprague-Grundy info panel ─────────────
        right = tk.Frame(self, bg=PANEL_BG, bd=1, relief="solid")
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True,
                   padx=(0, 12), pady=12)

        tk.Label(right, text="Sprague-Grundy Analysis", bg=PANEL_BG, fg=FG,
                 font=("Courier", 13, "bold")).pack(pady=(10, 4))

        self.info_text = tk.Text(right, bg=PANEL_BG, fg=FG,
                                 font=("Courier", 11), relief="flat",
                                 state="disabled", width=40, height=14)
        self.info_text.pack(padx=10, fill=tk.X)

        tk.Frame(right, bg=BORDER, height=1).pack(fill=tk.X, padx=10, pady=8)

        tk.Label(right, text="Successor Grundy Values", bg=PANEL_BG, fg=FG,
                 font=("Courier", 11, "bold")).pack()

        self.succ_text = tk.Text(right, bg=PANEL_BG, fg=FG,
                                 font=("Courier", 10), relief="flat",
                                 state="disabled", width=40, height=16)
        self.succ_text.pack(padx=10, pady=(4, 10), fill=tk.BOTH, expand=True)

    # ── event handlers ─────────────────────────────────────

    def _set_mode(self, mode):
        self._mode = mode
        for btn, m in [(self.btn_play, "play"), (self.btn_edit, "edit")]:
            btn.config(relief="sunken" if mode == m else "flat")
        self._refresh_turn_label()

    def _on_move(self, new_board, new_dominoes):
        self.board    = new_board
        self.dominoes = new_dominoes
        self.turn     = "P2" if self.turn == "P1" else "P1"

        board_t = tuple(self.board)
        can_move = bool(get_moves(board_t, self._rows, self._cols))

        if not can_move:
            self._game_over = True
            winner = "P2" if self.turn == "P1" else "P1"
            loser  = self.turn
            w_col  = P1_COL if winner == "P1" else P2_COL
            self.turn_label.config(
                text=f"{winner} wins!  ({loser} has no moves)", fg=w_col)
            self._refresh_info()
            return

        self._game_over = False
        self._refresh_info()

    def _on_edit(self, new_board):
        self.board    = new_board
        self.dominoes = []
        self._refresh_info()

    def _reset(self):
        self.board     = list(empty_board(self._rows, self._cols))
        self.dominoes  = []
        self.turn      = "P1"
        self._game_over = False
        self.grid_canvas.set_board(self.board, self._rows, self._cols,
                                   dominoes=[])
        self._set_mode("play")
        self._refresh_info()

    def _resize(self):
        r, c = self.rows_var.get(), self.cols_var.get()
        self._rows, self._cols = r, c
        self.board     = list(empty_board(r, c))
        self.dominoes  = []
        self.turn      = "P1"
        self._game_over = False
        self.grid_canvas.set_board(self.board, r, c, dominoes=[])
        self._set_mode("play")
        self._refresh_info()

    def _load_preset(self, name):
        for pname, pr, pc in PRESETS:
            if pname == name:
                self._rows, self._cols = pr, pc
                self.rows_var.set(pr)
                self.cols_var.set(pc)
                self.board     = list(empty_board(pr, pc))
                self.dominoes  = []
                self.turn      = "P1"
                self._game_over = False
                self.grid_canvas.set_board(self.board, pr, pc, dominoes=[])
                self._set_mode("play")
                self._refresh_info()
                break

    # ── display ────────────────────────────────────────────

    def _refresh_info(self):
        self.grid_canvas.set_board(self.board, self._rows, self._cols,
                                   dominoes=self.dominoes)
        self._refresh_turn_label()

        board_t = tuple(self.board)
        try:
            g      = grundy(board_t, self._rows, self._cols)
            win_s  = who_wins(board_t, self._rows, self._cols)
            moves  = get_moves(board_t, self._rows, self._cols)
            n_moves = len(moves)

            lines = [
                f"Board:        {self._rows} \u00d7 {self._cols}",
                f"Grundy value: {g}",
                f"",
                f"Winner:       {'First player  (G \u2260 0)' if g != 0 else 'Second player  (G = 0)'}",
                f"",
                f"Available moves:  {n_moves}",
                f"",
                f"Current turn: {self.turn}",
            ]
            self._set_text(self.info_text, "\n".join(lines))

            # Successor Grundy table
            if moves:
                child_g_list = sorted(
                    {grundy(m, self._rows, self._cols) for m in moves}
                )
                succ_lines = [
                    "Reachable Grundy values:",
                    f"  {child_g_list}",
                    "",
                    f"mex of {child_g_list} = {g}",
                    "",
                ]
                # Show each successor board compactly
                succ_lines.append("Successor boards (G):")
                child_pairs = sorted(
                    [(grundy(m, self._rows, self._cols), m) for m in moves]
                )
                for cg, mb in child_pairs[:12]:   # cap at 12 to avoid overflow
                    board_str = _board_str(mb, self._rows, self._cols)
                    succ_lines.append(f"  G={cg}  {board_str}")
                if len(child_pairs) > 12:
                    succ_lines.append(f"  ... ({len(child_pairs) - 12} more)")
            else:
                succ_lines = ["No moves available.", "", "Grundy = 0  (terminal position)."]

            self._set_text(self.succ_text, "\n".join(succ_lines))

        except Exception as e:
            self._set_text(self.info_text, f"Error: {e}")
            self._set_text(self.succ_text, "")

    def _refresh_turn_label(self):
        if self._game_over:
            return
        if self._mode == "edit":
            self.turn_label.config(
                text="[Edit mode — click to toggle cells]", fg=HINT_COL)
        else:
            col = P1_COL if self.turn == "P1" else P2_COL
            self.turn_label.config(
                text=f"{self.turn}'s turn  (place any domino)", fg=col)

    @staticmethod
    def _set_text(widget, text: str):
        widget.config(state="normal")
        widget.delete("1.0", tk.END)
        widget.insert(tk.END, text)
        widget.config(state="disabled")


# ============================================================
# Helpers
# ============================================================

def _board_str(board: tuple, rows: int, cols: int) -> str:
    """Compact single-line board representation."""
    parts = []
    for r in range(rows):
        row = "".join("." if board[r * cols + c] == '.' else "#"
                      for c in range(cols))
        parts.append(row)
    return "|".join(parts)


# ============================================================
# Headless tests
# ============================================================

def _run_tests():
    print("Running Cram Sprague-Grundy tests...")
    assert grundy(empty_board(1, 1), 1, 1) == 0, "1×1 should be G=0"
    assert grundy(empty_board(1, 2), 1, 2) == 1, "1×2 should be G=1"
    assert grundy(empty_board(2, 1), 2, 1) == 1, "2×1 should be G=1"
    assert grundy(empty_board(1, 3), 1, 3) == 1, "1×3 should be G=1"
    assert grundy(empty_board(1, 4), 1, 4) == 2, "1×4 should be G=2"
    assert grundy(empty_board(2, 2), 2, 2) == 0, "2×2 should be G=0"
    print("  Core assertions passed.")
    # Compute and report larger boards
    for r, c in [(1, 5), (2, 3), (2, 4), (3, 3), (3, 4)]:
        g = grundy(empty_board(r, c), r, c)
        w = "P1 wins" if g != 0 else "P2 wins"
        print(f"  {r}\u00d7{c}: G={g}  ({w})")
    print("All Cram tests passed.")


# ============================================================
# Entry point
# ============================================================

if __name__ == "__main__":
    import sys
    if "--test" in sys.argv:
        _run_tests()
    else:
        app = CramApp()
        app.mainloop()
