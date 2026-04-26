"""
Sprouts — Simplified Combinatorial Game Theory Analyzer
========================================================
From Winning Ways for your Mathematical Plays.

Simplified Sprouts (planarity NOT enforced)
-------------------------------------------
In the real game, curves cannot cross (planarity constraint).  For CGT
analysis purposes this implementation tracks only the multiset of live-dot
counts and ignores topology.  Results are exact for n = 1, 2, 3; for n >= 4
some positions may admit moves that would be blocked in the planar game, so
Grundy values may differ from exact Sprouts.

Rules:
  - Start with n dots, each with 3 "lives" (maximum degree 3).
  - On each turn a player draws a curve connecting two dots (or a loop from
    a dot to itself) and places a new dot somewhere on the new curve.
  - Connecting dot i to dot j (i != j): each loses 1 life; new dot gets 1
    life remaining (2 connections already used on the curve).
  - A loop at dot i: dot i loses 2 lives; new dot gets 1 life remaining.
  - Dead dots (0 lives) are removed from the state (canonical form).
  - Normal play: last player to move wins.
  - Impartial game — Sprague-Grundy theory applies.

Requires Python 3.x with tkinter (standard library).
Run with:  python sprouts_sp26_v1.py
"""

import math
import tkinter as tk
from functools import lru_cache


# ============================================================
# Logic  (no tkinter)
# ============================================================

def canonical(lives) -> tuple:
    """Sorted tuple of positive live counts only (dead dots removed)."""
    return tuple(sorted(x for x in lives if x > 0))


def get_moves(state: tuple) -> list:
    """
    All states reachable from `state` in one Sprouts move.

    Move: connect dot i to dot j (i <= j).
      - If i == j (loop): dot i must have lives >= 2; reduces by 2; new dot
        gets 1 life remaining.
      - If i != j: each must have lives >= 1; each reduces by 1; new dot
        gets 1 life remaining.
    After the move dead dots (0 lives) are removed (canonical form).
    """
    moves: set = set()
    n = len(state)
    piles = list(state)

    # Loop at dot i
    for i in range(n):
        if piles[i] >= 2:
            new = piles[:i] + [piles[i] - 2] + piles[i + 1:] + [1]
            moves.add(canonical(new))

    # Connect dot i to dot j  (i < j)
    for i in range(n):
        for j in range(i + 1, n):
            if piles[i] >= 1 and piles[j] >= 1:
                new = list(piles)
                new[i] -= 1
                new[j] -= 1
                new.append(1)
                moves.add(canonical(new))

    return list(moves)


@lru_cache(maxsize=None)
def grundy(state: tuple) -> int:
    """Sprague-Grundy value: mex of Grundy values of all reachable positions."""
    child_grundys = {grundy(s) for s in get_moves(state)}
    g = 0
    while g in child_grundys:
        g += 1
    return g


def who_wins(state: tuple) -> str:
    g = grundy(state)
    if g != 0:
        return f"First player wins (Grundy = {g})"
    return "Second player wins (Grundy = 0)"


# ============================================================
# Presets  — labels filled with computed values at module load
# ============================================================

def _make_presets():
    """Build preset list with correct Grundy values in labels."""
    raw = [
        ("1 dot  (n=1)",    (3,)),
        ("2 dots (n=2)",    (3, 3)),
        ("3 dots (n=3)",    (3, 3, 3)),
        ("4 dots (n=4)",    (3, 3, 3, 3)),
        ("Halfway: (1,)",   (1,)),
        ("Halfway: (1,1)",  (1, 1)),
        ("Halfway: (1,1,1)",(1, 1, 1)),
        ("Halfway: (2,)",   (2,)),
        ("Halfway: (1,2)",  (1, 2)),
        ("Halfway: (2,2)",  (2, 2)),
    ]
    result = []
    for label, state in raw:
        g = grundy(state)
        winner = "P2 wins" if g == 0 else f"P1 wins, G={g}"
        result.append((f"{label}  [{winner}]", state))
    return result


PRESETS = _make_presets()


# ============================================================
# Style
# ============================================================

BG        = "#1a1a2e"
PANEL_BG  = "#16213e"
BORDER    = "#0f3460"
FG        = "#e0e0e0"
DIM       = "#6a6a8a"
DOT_LIVE  = "#4fc3f7"       # blue — live dot
DOT_DEAD  = "#555577"       # grey — dead dot
DOT_SEL   = "#ffd740"       # yellow — selected dot
DOT_NEW   = "#69f0ae"       # green — newly placed dot
LINE_COL  = "#90caf9"
HINT_COL  = "#ffd740"

DOT_R    = 20   # dot radius
CANVAS_W = 600
CANVAS_H = 540


# ============================================================
# Sprouts canvas widget
# ============================================================

class SproutsCanvas(tk.Frame):
    """
    Interactive canvas for playing Sprouts.

    Dots are displayed as numbered circles with a lives count.
    Click a dot to select it (first endpoint), then click another dot
    (or the same dot for a loop) to make the move.
    """

    def __init__(self, parent, on_move=None, **kw):
        super().__init__(parent, bg=BG, **kw)
        self.on_move = on_move or (lambda state: None)

        # Game state
        self._lives: list = []          # lives remaining per dot
        self._pos: list   = []          # (x, y) per dot
        self._selected: int | None = None
        self._last_new: int | None = None   # index of the most-recently added dot
        self._moves: list = []          # list of (a, new_idx, b) triples per move

        self._canvas = tk.Canvas(self, bg="#f5f5f5",
                                 width=CANVAS_W, height=CANVAS_H,
                                 highlightthickness=1,
                                 highlightbackground=BORDER)
        self._canvas.pack()
        self._canvas.bind("<Button-1>", self._click)

    # ── public API ────────────────────────────────────────────

    def set_state(self, lives: list, positions=None):
        """
        Reset to a new game state.
        `lives`     : list of live counts (one per dot).
        `positions` : optional list of (x, y); auto-arranged if None.
        """
        self._lives = list(lives)
        self._selected = None
        self._last_new = None
        self._moves = []
        n = len(lives)
        if positions is not None:
            self._pos = list(positions)
        else:
            self._pos = self._circle_layout(n)
        self._redraw()

    def _circle_layout(self, n: int) -> list:
        """Arrange n dots evenly around a circle with generous spacing."""
        cx, cy = CANVAS_W // 2, CANVAS_H // 2
        r = min(cx, cy) - DOT_R - 50
        if n == 0:
            return []
        if n == 1:
            return [(cx, cy)]
        if n == 2:
            # Side by side with clear gap
            gap = min(r, 120)
            return [(cx - gap, cy), (cx + gap, cy)]
        return [
            (cx + int(r * math.cos(2 * math.pi * i / n - math.pi / 2)),
             cy + int(r * math.sin(2 * math.pi * i / n - math.pi / 2)))
            for i in range(n)
        ]

    def _min_dist_to_others(self, x: float, y: float, exclude=()) -> float:
        """Minimum Euclidean distance from (x,y) to all dots not in exclude."""
        min_d = float('inf')
        for k, (ex, ey) in enumerate(self._pos):
            if k in exclude:
                continue
            d = math.sqrt((x - ex) ** 2 + (y - ey) ** 2)
            if d < min_d:
                min_d = d
        return min_d

    def _find_new_dot_pos(self, i: int, j: int) -> tuple:
        """
        Find a canvas position for the new dot that avoids crowding.
        For a connection i→j: try perpendicular offsets from the midpoint.
        For a loop at i: try offsets in a ring around the dot.
        """
        xi, yi = self._pos[i]
        xj, yj = self._pos[j]
        margin = DOT_R + 12
        w, h = CANVAS_W, CANVAS_H

        def clamp(nx, ny):
            return max(margin, min(w - margin, nx)), max(margin, min(h - margin, ny))

        def clear(nx, ny, ex=()):
            return self._min_dist_to_others(nx, ny, exclude=ex) >= DOT_R * 2.8

        if i == j:
            # Loop: orbit around the dot at radius ≈ 3×DOT_R
            for angle_deg in range(0, 360, 30):
                a = math.radians(angle_deg)
                nx, ny = clamp(xi + DOT_R * 3.2 * math.cos(a),
                               yi + DOT_R * 3.2 * math.sin(a))
                if clear(nx, ny, ex=(i,)):
                    return int(nx), int(ny)
            # Fallback: straight up
            nx, ny = clamp(xi, yi - DOT_R * 3.5)
            return int(nx), int(ny)

        mx, my = (xi + xj) / 2, (yi + yj) / 2
        # Perpendicular unit vector
        px, py = -(yj - yi), (xj - xi)
        length = math.sqrt(px * px + py * py) or 1.0
        px, py = px / length, py / length

        # Try increasing perpendicular offsets on both sides
        for dist in [55, -55, 90, -90, 120, -120, 150, -150, 30, -30, 0]:
            nx, ny = clamp(mx + px * dist, my + py * dist)
            if clear(nx, ny, ex=(i, j)):
                return int(nx), int(ny)

        # Last resort: just use midpoint shifted a bit
        return int(clamp(mx + px * 55, my + py * 55)[0]), int(clamp(mx + px * 55, my + py * 55)[1])

    # ── event handling ────────────────────────────────────────

    def _dot_at(self, x, y) -> int | None:
        """Return index of the dot under (x, y), or None."""
        for i, (dx, dy) in enumerate(self._pos):
            if (x - dx) ** 2 + (y - dy) ** 2 <= (DOT_R + 4) ** 2:
                return i
        return None

    def _click(self, event):
        idx = self._dot_at(event.x, event.y)
        if idx is None:
            # Deselect
            self._selected = None
            self._redraw()
            return

        if self._selected is None:
            # First click: select a dot (must have at least 1 life)
            if self._lives[idx] >= 1:
                self._selected = idx
                self._redraw()
        else:
            first = self._selected
            second = idx
            self._selected = None

            # Validate move
            if first == second:
                # Loop: needs 2 lives
                if self._lives[first] < 2:
                    self._redraw()
                    return
            else:
                if self._lives[first] < 1 or self._lives[second] < 1:
                    self._redraw()
                    return

            self._apply_move(first, second)

    def _apply_move(self, i: int, j: int):
        """Apply a move (connect dot i to dot j, or loop if i==j)."""
        new_x, new_y = self._find_new_dot_pos(i, j)

        # Update lives
        if i == j:
            self._lives[i] -= 2
        else:
            self._lives[i] -= 1
            self._lives[j] -= 1

        # Add new dot at the computed position
        new_idx = len(self._lives)
        self._lives.append(1)
        self._pos.append((new_x, new_y))
        self._last_new = new_idx

        # Record as triple (a, new_dot, b) so we can draw a smooth arc
        self._moves.append((i, new_idx, j))

        self._redraw()

        # Report canonical state (stripping dead dots from lives list)
        state = canonical(self._lives)
        self.on_move(state)

    # ── drawing ───────────────────────────────────────────────

    def _redraw(self):
        cv = self._canvas
        cv.delete("all")

        # Draw each move as a smooth arc through the new dot
        for (a, mid, b) in self._moves:
            ax, ay = self._pos[a]
            mx, my = self._pos[mid]
            bx, by = self._pos[b]
            if a == b:
                # Loop: draw as a smooth teardrop from dot → new_dot → dot
                # Use extra control points to make it look like a proper loop
                cv.create_line(ax, ay, mx, my, ax, ay,
                               smooth=True, splinesteps=32,
                               fill=LINE_COL, width=2)
            else:
                # Arc from a through new_dot to b
                cv.create_line(ax, ay, mx, my, bx, by,
                               smooth=True, splinesteps=32,
                               fill=LINE_COL, width=2)

        # Draw dots (on top of curves)
        for i, (x, y) in enumerate(self._pos):
            lives = self._lives[i]
            is_selected = (i == self._selected)
            is_new      = (i == self._last_new)
            is_dead     = (lives == 0)

            if is_selected:
                fill, outline, txt_col = DOT_SEL,  "#b8860b", "#000000"
            elif is_new:
                fill, outline, txt_col = DOT_NEW,  "#1b5e20", "#000000"
            elif is_dead:
                fill, outline, txt_col = DOT_DEAD, "#444466", DIM
            else:
                fill, outline, txt_col = DOT_LIVE, "#0277bd", "#000000"

            cv.create_oval(x - DOT_R, y - DOT_R, x + DOT_R, y + DOT_R,
                           fill=fill, outline=outline, width=2)

            # Lives as a bold number in the centre of the dot
            cv.create_text(x, y, text=str(lives),
                           fill=txt_col, font=("Courier", 12, "bold"))

            # Dot index as a small label just above the dot
            cv.create_text(x, y - DOT_R - 7, text=str(i),
                           fill=DIM, font=("Courier", 8))

        # Instruction hint at bottom
        if self._selected is not None:
            s = self._selected
            cv.create_text(CANVAS_W // 2, CANVAS_H - 14,
                           text=f"Dot {s} selected — click another dot (or same dot for loop)",
                           fill=HINT_COL, font=("Courier", 10))
        else:
            cv.create_text(CANVAS_W // 2, CANVAS_H - 14,
                           text="Click a live dot to start a move",
                           fill=DIM, font=("Courier", 10))


# ============================================================
# Main application
# ============================================================

class SproutsApp(tk.Tk):
    """
    Sprouts game — CGT Analyzer.

    Left panel : interactive game board (SproutsCanvas).
    Right panel: Sprague-Grundy analysis sidebar.

    Human vs Human alternating turns (impartial game — no Left/Right
    distinction, just First and Second player).
    """

    def __init__(self):
        super().__init__()
        self.title("Sprouts — CGT Analyzer (Simplified, planarity not enforced)")
        self.configure(bg=BG)
        self.resizable(True, True)

        self._n_var   = tk.IntVar(value=2)
        self._turn    = 1           # 1 = first player, 2 = second player
        self._game_over = False
        self._current_state: tuple = (3, 3)

        self._build_ui()

        # Load first preset
        self._load_preset_by_name(PRESETS[1][0])

    # ── UI construction ───────────────────────────────────────

    def _build_ui(self):
        # ---- Left panel: board ----
        left = tk.Frame(self, bg=BG)
        left.pack(side=tk.LEFT, fill=tk.BOTH, padx=12, pady=12)

        tk.Label(left, text="Sprouts", bg=BG, fg=DOT_LIVE,
                 font=("Courier", 16, "bold")).pack(pady=(0, 6))

        self._board = SproutsCanvas(left, on_move=self._on_move)
        self._board.pack()

        self._turn_label = tk.Label(left, text="", bg=BG, fg=FG,
                                    font=("Courier", 12, "bold"))
        self._turn_label.pack(pady=(6, 2))

        # Control row: Reset + New game
        ctrl = tk.Frame(left, bg=BG)
        ctrl.pack(fill=tk.X, pady=(6, 0))

        tk.Button(ctrl, text="Reset", width=7,
                  bg=BORDER, fg=FG, relief="flat",
                  command=self._reset).pack(side=tk.LEFT, padx=4)

        tk.Label(ctrl, text="n=", bg=BG, fg=FG,
                 font=("Courier", 11)).pack(side=tk.LEFT, padx=(8, 0))
        tk.Spinbox(ctrl, from_=1, to=6, width=3,
                   textvariable=self._n_var,
                   bg=PANEL_BG, fg=FG, buttonbackground=PANEL_BG,
                   relief="flat").pack(side=tk.LEFT, padx=2)
        tk.Button(ctrl, text="New game", width=9,
                  bg=BORDER, fg=FG, relief="flat",
                  command=self._new_game).pack(side=tk.LEFT, padx=4)

        # Preset selector
        pre_row = tk.Frame(left, bg=BG)
        pre_row.pack(fill=tk.X, pady=(8, 0))
        tk.Label(pre_row, text="Preset:", bg=BG, fg=FG,
                 font=("Courier", 10)).pack(side=tk.LEFT)
        self._preset_var = tk.StringVar(value=PRESETS[1][0])
        menu = tk.OptionMenu(pre_row, self._preset_var,
                             *[p[0] for p in PRESETS],
                             command=self._load_preset_by_name)
        menu.config(bg=PANEL_BG, fg=FG, relief="flat",
                    highlightthickness=0, activebackground=BORDER)
        menu["menu"].config(bg=PANEL_BG, fg=FG)
        menu.pack(side=tk.LEFT, padx=4)

        # ---- Right panel: analysis ----
        right = tk.Frame(self, bg=PANEL_BG, bd=1, relief="solid")
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True,
                   padx=(0, 12), pady=12)

        tk.Label(right, text="CGT Analysis", bg=PANEL_BG, fg=FG,
                 font=("Courier", 13, "bold")).pack(pady=(10, 4))

        self._info_text = tk.Text(right, bg=PANEL_BG, fg=FG,
                                  font=("Courier", 11), relief="flat",
                                  state="disabled", width=40, height=16)
        self._info_text.pack(padx=10, fill=tk.X)

        tk.Frame(right, bg=BORDER, height=1).pack(fill=tk.X, padx=10, pady=8)

        tk.Label(right, text="Reachable Positions", bg=PANEL_BG, fg=FG,
                 font=("Courier", 11, "bold")).pack()

        self._moves_text = tk.Text(right, bg=PANEL_BG, fg=FG,
                                   font=("Courier", 10), relief="flat",
                                   state="disabled", width=40, height=14)
        self._moves_text.pack(padx=10, pady=(4, 10), fill=tk.BOTH, expand=True)

    # ── event handlers ────────────────────────────────────────

    def _on_move(self, new_state: tuple):
        self._current_state = new_state
        # Check if game over
        if not get_moves(new_state):
            self._game_over = True
            winner = 3 - self._turn   # the player who just moved
            self._turn_label.config(
                text=f"Game over!  Player {winner} wins!",
                fg=DOT_SEL)
        else:
            self._turn = 3 - self._turn   # toggle 1 <-> 2
            self._game_over = False
        self._refresh_info()

    def _reset(self):
        """Reload the current preset / state from the beginning."""
        name = self._preset_var.get()
        self._load_preset_by_name(name)

    def _new_game(self):
        n = self._n_var.get()
        lives = [3] * n
        self._start_game(lives)

    def _load_preset_by_name(self, name: str):
        for pname, pstate in PRESETS:
            if pname == name:
                self._preset_var.set(pname)
                self._start_game(list(pstate))
                return

    def _start_game(self, lives: list):
        self._turn = 1
        self._game_over = False
        self._current_state = canonical(lives)
        self._board.set_state(lives)
        self._refresh_info()

    # ── display helpers ───────────────────────────────────────

    def _refresh_info(self):
        self._refresh_turn_label()
        state = self._current_state
        try:
            g   = grundy(state)
            win = who_wins(state)
            mvs = get_moves(state)
        except Exception as exc:
            self._set_text(self._info_text, f"Error: {exc}")
            return

        lines = [
            f"State (lives):  {state}",
            f"Grundy value:   {g}",
            f"",
            f"Winner:  {win}",
            f"",
            f"Available moves: {len(mvs)}",
        ]
        self._set_text(self._info_text, "\n".join(lines))

        # List all moves with their Grundy values
        move_lines = []
        for ms in sorted(mvs):
            mg = grundy(ms)
            tag = " ← best" if mg == 0 and g != 0 else ""
            move_lines.append(f"  {ms!s:<22s}  G={mg}{tag}")
        if not move_lines:
            move_lines = ["  (no moves — terminal position)"]
        self._set_text(self._moves_text, "\n".join(move_lines))

    def _refresh_turn_label(self):
        if self._game_over:
            return
        self._turn_label.config(
            text=f"Player {self._turn}'s turn",
            fg=DOT_SEL if self._turn == 1 else DOT_NEW)

    @staticmethod
    def _set_text(widget: tk.Text, text: str):
        widget.config(state="normal")
        widget.delete("1.0", tk.END)
        widget.insert(tk.END, text)
        widget.config(state="disabled")


# ============================================================
# Headless self-test
# ============================================================

def _run_tests():
    # Verify specific Grundy values from the prompt
    assert grundy(()) == 0,          f"grundy(()) should be 0, got {grundy(())}"
    assert grundy((1,)) == 0,        f"grundy((1,)) should be 0, got {grundy((1,))}"
    assert grundy((1, 1)) == 1,      f"grundy((1,1)) should be 1, got {grundy((1,1))}"
    assert grundy((3,)) == 0,        f"grundy((3,)) should be 0, got {grundy((3,))}"

    # Report n=1..4
    for n in range(1, 5):
        state = tuple([3] * n)
        g = grundy(state)
        winner = "P2 wins" if g == 0 else f"P1 wins"
        print(f"n={n}: state={state}  grundy={g}  ({winner})")

    print("\nAll headless assertions passed.")


# ============================================================
# Entry point
# ============================================================

if __name__ == "__main__":
    import sys
    if "--test" in sys.argv:
        _run_tests()
    else:
        _run_tests()          # always run tests silently on startup
        app = SproutsApp()
        app.mainloop()
