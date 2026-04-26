"""
Nim  —  Combinatorial Game Theory Analyzer
==========================================
From Winning Ways for your Mathematical Plays.

Rules:
  - There are 1 or more piles of tokens.
  - On your turn, take any number (>=1) of tokens from exactly one pile.
  - Last player to move wins (normal play convention).
  - This is an IMPARTIAL game: both players have the same available moves.

CGT / Sprague-Grundy theory:
  - Grundy value (nim-value) = XOR of all pile sizes: g = p1 XOR p2 XOR ... XOR pk
  - First player wins iff the Grundy value != 0.
  - Optimal move: find a pile pi where pi XOR g < pi, then reduce that pile to pi XOR g.
  - This is NOT a partisan game; there are no Left/Right CGT values, only Grundy values.

Controls:
  - Click a token to take all tokens from that height downward in that pile.
  - Hover to preview which tokens would be removed (highlighted in red).
  - Use the sidebar to load presets, add/remove piles, or reset.

Requires Python 3.x with tkinter (standard library).
Run with:  python nim_sp26_v1.py
"""

# ============================================================
# CGT core  (no GUI dependencies — pure logic)
# ============================================================

def canonical(piles) -> tuple:
    """
    Return a sorted tuple of positive pile sizes (canonical form for caching).

    Empty piles (size 0) are discarded because they contribute nothing to
    Nim strategy — removing them keeps the state space minimal.
    """
    return tuple(sorted(p for p in piles if p > 0))


def nim_value(state: tuple) -> int:
    """
    Compute the Grundy (nim) value of a Nim position.

    The nim-value of a multi-pile Nim game equals the bitwise XOR of all
    pile sizes.  This is the core result of Sprague-Grundy theory applied
    to Nim (Bouton's theorem, 1901).

    Parameters
    ----------
    state : tuple of int
        Pile sizes (zeros are ignored).

    Returns
    -------
    int
        Grundy value (>= 0).  Zero means second player wins; non-zero
        means first player wins.
    """
    result = 0
    for p in state:
        result ^= p
    return result


def get_moves(state: tuple) -> list[tuple]:
    """
    Return all game states reachable from *state* in one move.

    A move consists of choosing one pile and removing at least one token
    from it.  The resulting states are returned in canonical form, with
    duplicates removed.

    Parameters
    ----------
    state : tuple of int
        Current pile sizes (canonical — sorted, no zeros).

    Returns
    -------
    list of tuple
        List of reachable states in canonical form.
    """
    moves = []
    piles = list(state)
    for i, pile in enumerate(piles):
        for take in range(1, pile + 1):
            new_piles = piles[:i] + [pile - take] + piles[i + 1:]
            moves.append(canonical(new_piles))
    # Deduplicate (canonical form handles most cases with equal-sized piles)
    return list(set(moves))


def optimal_move(state: tuple):
    """
    Return the optimal move as (pile_before, pile_after), or None if losing.

    The first player wins iff the nim-value g != 0.  When g != 0 there
    always exists at least one pile pi with pi XOR g < pi; reducing that
    pile to (pi XOR g) leaves the opponent in a losing position (g = 0).

    Parameters
    ----------
    state : tuple of int
        Current pile sizes (canonical).

    Returns
    -------
    (int, int) or None
        (original_pile_size, reduced_pile_size) for the recommended pile,
        or None if the current player is already in a losing position.
    """
    g = nim_value(state)
    if g == 0:
        return None
    for pile in state:
        target = pile ^ g
        if target < pile:
            return (pile, target)
    return None


def who_wins(state: tuple) -> str:
    """
    Return a human-readable string describing who wins from *state*.

    Parameters
    ----------
    state : tuple of int
        Current pile sizes.

    Returns
    -------
    str
        Win description including the nim-value.
    """
    g = nim_value(state)
    if g != 0:
        return f"First player wins (nim-value = {g})"
    return "Second player wins (nim-value = 0)"


# ============================================================
# Presets  (pile sizes as tuples)
# ============================================================

PRESETS = [
    ("1 pile: 3  (first wins, g=3)",       (3,)),
    ("1 pile: 7  (first wins, g=7)",       (7,)),
    ("(1, 2, 3)  — second wins, g=0",      (1, 2, 3)),
    ("(3, 5, 6)  — second wins, g=0",      (3, 5, 6)),
    ("(1, 3, 5, 7)  — second wins, g=0",   (1, 3, 5, 7)),
    ("(1, 2)  — first wins, g=3",          (1, 2)),
    ("(3, 5)  — first wins, g=6",          (3, 5)),
    ("(4, 4)  — second wins, g=0",         (4, 4)),
    ("(1, 2, 4, 8)  — first wins, g=15",   (1, 2, 4, 8)),
    ("(5, 5, 5)  — first wins, g=5",       (5, 5, 5)),
]


# ============================================================
# Verification tests (run before GUI)
# ============================================================

def run_tests() -> None:
    """
    Assert known Grundy values and optimal-move properties.

    Raises AssertionError with a descriptive message on any failure.
    """
    assert nim_value((1, 2, 3)) == 0,   f"nim_value(1,2,3) should be 0, got {nim_value((1,2,3))}"
    assert nim_value((3, 5, 6)) == 0,   f"nim_value(3,5,6) should be 0, got {nim_value((3,5,6))}"
    assert nim_value((1, 3, 5, 7)) == 0, f"nim_value(1,3,5,7) should be 0"
    assert nim_value((4, 4)) == 0,       f"nim_value(4,4) should be 0"
    assert nim_value((1, 2)) == 3,       f"nim_value(1,2) should be 3, got {nim_value((1,2))}"
    assert nim_value((3, 5)) == 6,       f"nim_value(3,5) should be 6, got {nim_value((3,5))}"
    assert nim_value((3,)) == 3,         f"nim_value(3,) should be 3"
    assert nim_value((5, 5, 5)) == 5,    f"nim_value(5,5,5) should be 5"
    assert nim_value((1, 2, 4, 8)) == 15, f"nim_value(1,2,4,8) should be 15"

    assert optimal_move((1, 2, 3)) is None,  "optimal_move((1,2,3)) should be None (second wins)"
    assert optimal_move((4, 4)) is None,     "optimal_move((4,4)) should be None (second wins)"

    result = optimal_move((1, 2))
    assert result is not None,   "optimal_move((1,2)) should not be None"
    p, t = result
    assert t < p,  f"optimal_move((1,2)) target {t} should be < original {p}"

    result2 = optimal_move((3, 5))
    assert result2 is not None, "optimal_move((3,5)) should not be None"
    p2, t2 = result2
    assert t2 < p2, f"optimal_move((3,5)) target {t2} should be < original {p2}"

    # Verify canonical form
    assert canonical([3, 0, 1]) == (1, 3), "canonical should sort and drop zeros"
    assert canonical([]) == (),             "canonical of empty should be empty tuple"

    print("All Nim tests passed.")


# ============================================================
# GUI imports (tkinter)
# ============================================================

import tkinter as tk
from tkinter import ttk  # noqa: F401  (available for future use)


# ============================================================
# Style constants
# ============================================================

BG          = "#0d1117"
PANEL_BG    = "#161b22"
BORDER      = "#30363d"
FG          = "#e6edf3"
DIM         = "#8b949e"
HINT_COL    = "#ffd700"
REMOVE_COL  = "#f85149"   # tokens to be removed on hover
KEEP_COL    = "#58a6ff"   # tokens staying in pile

# Colours cycling through piles
PILE_COLORS = [
    "#58a6ff",  # blue
    "#3fb950",  # green
    "#d2a8ff",  # lavender
    "#ffa657",  # orange
    "#79c0ff",  # sky
    "#56d364",  # bright green
    "#f78166",  # salmon
    "#e3b341",  # gold
]

TOKEN_R    = 18    # token circle radius
PILE_GAP   = 56   # horizontal distance between pile centres
PILE_LEFT  = 40   # x of first pile centre
BOTTOM_PAD = 36   # space at bottom for pile-size labels
TOP_PAD    = 20   # space at top
V_SPACING  = 44   # vertical distance between token centres


# ============================================================
# Pile canvas widget
# ============================================================

class PileCanvas(tk.Frame):
    """
    Displays the Nim piles as vertical columns of coloured circles.

    Interaction
    -----------
    - Hovering over a token highlights that token and all tokens above it
      in a red/yellow colour, indicating they would be removed by a click.
    - Clicking performs the take: all tokens from the clicked height upward
      are removed from the pile.
    """

    def __init__(self, parent, piles: list[int],
                 on_move=None, **kw):
        super().__init__(parent, bg=BG, **kw)
        self.piles: list[int] = list(piles)
        self.on_move = on_move or (lambda piles: None)
        # hover state: (pile_index, token_row_from_bottom_0indexed) or None
        self._hover: tuple[int, int] | None = None
        self._build_canvas()
        self.draw()

    # ── setup ────────────────────────────────────────────────

    def _build_canvas(self) -> None:
        """Create (or recreate) the canvas sized to the current piles."""
        max_pile = max(self.piles, default=1)
        n_piles  = max(len(self.piles), 1)
        width    = PILE_LEFT * 2 + (n_piles - 1) * PILE_GAP
        height   = TOP_PAD + max_pile * V_SPACING + BOTTOM_PAD + TOKEN_R
        if hasattr(self, "canvas"):
            self.canvas.destroy()
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0,
                                width=max(width, 200), height=max(height, 120))
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Motion>",   self._on_hover)
        self.canvas.bind("<Leave>",    self._on_leave)
        self.canvas.bind("<Button-1>", self._on_click)

    def set_piles(self, piles: list[int]) -> None:
        """Update the display to show new pile sizes."""
        self.piles  = list(piles)
        self._hover = None
        self._build_canvas()
        self.draw()

    # ── coordinate helpers ───────────────────────────────────

    def _pile_x(self, pile_idx: int) -> int:
        """X-coordinate of the centre of pile *pile_idx*."""
        return PILE_LEFT + pile_idx * PILE_GAP

    def _token_y(self, pile_idx: int, row: int) -> int:
        """
        Y-coordinate of the centre of a token.

        *row* is 0-based from the bottom: row 0 is the lowest token.
        """
        max_pile = max(self.piles, default=1)
        # Bottom of the drawing area (leaving room for labels)
        bottom_y = TOP_PAD + max_pile * V_SPACING
        return bottom_y - row * V_SPACING

    def _hit_test(self, x: int, y: int) -> tuple[int, int] | None:
        """
        Return (pile_idx, row_from_bottom) for the token under (x, y),
        or None if no token is hit.
        """
        for pi, pile_size in enumerate(self.piles):
            cx = self._pile_x(pi)
            if abs(x - cx) > TOKEN_R + 4:
                continue
            for row in range(pile_size):
                cy = self._token_y(pi, row)
                if (x - cx) ** 2 + (y - cy) ** 2 <= (TOKEN_R + 4) ** 2:
                    return (pi, row)
        return None

    # ── event handlers ───────────────────────────────────────

    def _on_hover(self, event) -> None:
        hit = self._hit_test(event.x, event.y)
        if hit != self._hover:
            self._hover = hit
            self.draw()

    def _on_leave(self, event) -> None:
        if self._hover is not None:
            self._hover = None
            self.draw()

    def _on_click(self, event) -> None:
        hit = self._hit_test(event.x, event.y)
        if hit is None:
            return
        pile_idx, row = hit
        # Take from row upward: new pile size = row (keep tokens 0..row-1)
        new_size = row
        if new_size == self.piles[pile_idx]:
            return   # no change (clicked above the pile — shouldn't happen)
        new_piles = list(self.piles)
        new_piles[pile_idx] = new_size
        self._hover = None
        self.on_move(new_piles)

    # ── drawing ──────────────────────────────────────────────

    def draw(self) -> None:
        """Redraw all tokens and pile labels on the canvas."""
        cv = self.canvas
        cv.delete("all")

        hover_pile = self._hover[0] if self._hover is not None else None
        hover_row  = self._hover[1] if self._hover is not None else None

        for pi, pile_size in enumerate(self.piles):
            cx = self._pile_x(pi)
            color = PILE_COLORS[pi % len(PILE_COLORS)]

            for row in range(pile_size):
                cy = self._token_y(pi, row)

                # Determine colour: tokens at or above hover_row are "to be removed"
                if hover_pile == pi and hover_row is not None and row >= hover_row:
                    fill    = REMOVE_COL
                    outline = "#ff6e6e"
                    ow      = 2
                else:
                    fill    = color
                    outline = _lighten(color)
                    ow      = 1

                cv.create_oval(cx - TOKEN_R, cy - TOKEN_R,
                               cx + TOKEN_R, cy + TOKEN_R,
                               fill=fill, outline=outline, width=ow)

            # Pile-size label below the pile
            label_y = self._token_y(pi, -1) + TOKEN_R + 6
            cv.create_text(cx, label_y, text=str(pile_size),
                           fill=FG, font=("Courier", 11, "bold"))

            # Show hover hint: "−N" beside the label when hovering
            if hover_pile == pi and hover_row is not None:
                take = pile_size - hover_row
                cv.create_text(cx + TOKEN_R + 14, label_y,
                               text=f"−{take}", fill=REMOVE_COL,
                               font=("Courier", 10))

        # Empty-game message
        if all(p == 0 for p in self.piles):
            cv.create_text(100, 60, text="All piles empty\nGame over",
                           fill=DIM, font=("Courier", 13), justify="center")


def _lighten(hex_color: str) -> str:
    """Return a slightly lighter version of a hex colour string."""
    r = min(255, int(hex_color[1:3], 16) + 40)
    g = min(255, int(hex_color[3:5], 16) + 40)
    b = min(255, int(hex_color[5:7], 16) + 40)
    return f"#{r:02x}{g:02x}{b:02x}"


# ============================================================
# Main application
# ============================================================

class NimApp(tk.Tk):
    """
    Main window for the Nim CGT Analyzer.

    Layout
    ------
    Left  : pile canvas (visual game board)
    Right : analysis sidebar (nim-value, winner, optimal move, controls)
    """

    def __init__(self):
        super().__init__()
        self.title("Nim — CGT Analyzer")
        self.configure(bg=BG)
        self.resizable(True, True)

        # Start with first preset
        self._initial_piles = list(PRESETS[0][1])
        self.piles: list[int] = list(self._initial_piles)
        self._game_over = False
        self._next_pile_size = tk.IntVar(value=3)

        self._build_ui()
        self._refresh_info()

    # ── UI construction ──────────────────────────────────────

    def _build_ui(self) -> None:
        """Construct all widgets."""
        # ---- Left panel: pile display ----
        left = tk.Frame(self, bg=BG)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=12, pady=12)

        tk.Label(left, text="Nim — Pile Display", bg=BG, fg=FG,
                 font=("Courier", 13, "bold")).pack(pady=(0, 6))

        self.pile_canvas = PileCanvas(left, self.piles, on_move=self._on_move)
        self.pile_canvas.pack(fill=tk.BOTH, expand=True)

        self.status_label = tk.Label(left, text="", bg=BG, fg=HINT_COL,
                                     font=("Courier", 11, "bold"))
        self.status_label.pack(pady=(6, 0))

        # ---- Right panel: analysis sidebar ----
        right = tk.Frame(self, bg=PANEL_BG, bd=1, relief="solid")
        right.pack(side=tk.LEFT, fill=tk.BOTH,
                   padx=(0, 12), pady=12, ipadx=6, ipady=6)

        tk.Label(right, text="CGT Analysis", bg=PANEL_BG, fg=FG,
                 font=("Courier", 13, "bold")).pack(pady=(10, 4))

        # Analysis text box
        self.info_text = tk.Text(right, bg=PANEL_BG, fg=FG,
                                 font=("Courier", 11), relief="flat",
                                 state="disabled", width=38, height=12,
                                 wrap="word")
        self.info_text.pack(padx=10, fill=tk.X)

        tk.Frame(right, bg=BORDER, height=1).pack(fill=tk.X, padx=10, pady=8)

        # ---- Controls section ----
        tk.Label(right, text="Controls", bg=PANEL_BG, fg=FG,
                 font=("Courier", 11, "bold")).pack()

        # Preset selector
        pre_row = tk.Frame(right, bg=PANEL_BG)
        pre_row.pack(fill=tk.X, padx=10, pady=(6, 2))
        tk.Label(pre_row, text="Preset:", bg=PANEL_BG, fg=FG,
                 font=("Courier", 10)).pack(side=tk.LEFT)
        self._preset_var = tk.StringVar(value=PRESETS[0][0])
        preset_menu = tk.OptionMenu(pre_row, self._preset_var,
                                    *[p[0] for p in PRESETS])
        preset_menu.config(bg=PANEL_BG, fg=FG, relief="flat",
                           highlightthickness=0, activebackground="#2d333b",
                           width=22)
        preset_menu["menu"].config(bg=PANEL_BG, fg=FG)
        preset_menu.pack(side=tk.LEFT, padx=4)

        tk.Button(right, text="Load Preset", bg="#2d333b", fg=FG,
                  relief="flat", padx=6,
                  command=self._load_preset).pack(pady=(2, 6))

        tk.Frame(right, bg=BORDER, height=1).pack(fill=tk.X, padx=10, pady=4)

        # Add pile controls
        add_row = tk.Frame(right, bg=PANEL_BG)
        add_row.pack(fill=tk.X, padx=10, pady=4)
        tk.Label(add_row, text="New pile size:", bg=PANEL_BG, fg=FG,
                 font=("Courier", 10)).pack(side=tk.LEFT)
        tk.Spinbox(add_row, from_=1, to=20, width=3,
                   textvariable=self._next_pile_size,
                   bg=PANEL_BG, fg=FG, buttonbackground=PANEL_BG,
                   relief="flat").pack(side=tk.LEFT, padx=4)

        btn_row = tk.Frame(right, bg=PANEL_BG)
        btn_row.pack(fill=tk.X, padx=10, pady=2)
        tk.Button(btn_row, text="Add Pile", bg="#2d333b", fg=FG,
                  relief="flat", padx=6,
                  command=self._add_pile).pack(side=tk.LEFT, padx=2)
        tk.Button(btn_row, text="Remove Pile", bg="#2d333b", fg=FG,
                  relief="flat", padx=6,
                  command=self._remove_pile).pack(side=tk.LEFT, padx=2)

        tk.Frame(right, bg=BORDER, height=1).pack(fill=tk.X, padx=10, pady=4)

        tk.Button(right, text="Reset", bg="#2d333b", fg=FG,
                  relief="flat", padx=8,
                  command=self._reset).pack(pady=4)

        # Hint section
        tk.Frame(right, bg=BORDER, height=1).pack(fill=tk.X, padx=10, pady=4)
        tk.Label(right, text="Optimal Move Hint", bg=PANEL_BG, fg=FG,
                 font=("Courier", 11, "bold")).pack()
        self.hint_text = tk.Text(right, bg=PANEL_BG, fg=FG,
                                 font=("Courier", 11), relief="flat",
                                 state="disabled", width=38, height=5,
                                 wrap="word")
        self.hint_text.pack(padx=10, pady=(4, 10), fill=tk.X)

    # ── event handlers ───────────────────────────────────────

    def _on_move(self, new_piles: list[int]) -> None:
        """Called by PileCanvas when the user clicks a token."""
        self.piles = new_piles
        self.pile_canvas.set_piles(self.piles)
        if all(p == 0 for p in self.piles):
            self._game_over = True
            self.status_label.config(text="All piles empty — game over!", fg=REMOVE_COL)
        else:
            self._game_over = False
            self.status_label.config(text="")
        self._refresh_info()

    def _load_preset(self) -> None:
        """Load the currently selected preset."""
        name = self._preset_var.get()
        for pname, ppiles in PRESETS:
            if pname == name:
                self.piles = list(ppiles)
                self._game_over = False
                self.status_label.config(text="")
                self.pile_canvas.set_piles(self.piles)
                self._refresh_info()
                break

    def _add_pile(self) -> None:
        """Add a new pile of the specified size."""
        size = self._next_pile_size.get()
        if size < 1:
            size = 1
        self.piles.append(size)
        self._game_over = False
        self.status_label.config(text="")
        self.pile_canvas.set_piles(self.piles)
        self._refresh_info()

    def _remove_pile(self) -> None:
        """Remove the last pile."""
        if len(self.piles) > 1:
            self.piles.pop()
            self._game_over = False
            self.status_label.config(text="")
            self.pile_canvas.set_piles(self.piles)
            self._refresh_info()

    def _reset(self) -> None:
        """Restore piles to the state when this preset was last loaded."""
        self._load_preset()

    # ── display ──────────────────────────────────────────────

    def _refresh_info(self) -> None:
        """Update the analysis sidebar with current nim-value and hints."""
        state = canonical(self.piles)
        g     = nim_value(state)
        win   = who_wins(state)
        move  = optimal_move(state)

        pile_str = "(" + ", ".join(str(p) for p in self.piles) + ")"
        binary_str = "  ".join(f"{p}={p:b}" for p in state) if state else "—"

        lines = [
            f"Piles:       {pile_str}",
            f"Canonical:   {state if state else '(empty)'}",
            f"",
            f"Binary XOR:",
            f"  {binary_str}",
            f"",
            f"Nim-value:   {g}  (0b{g:b})",
            f"",
            f"Winner:      {win}",
        ]
        self._set_text(self.info_text, "\n".join(lines))

        if self._game_over:
            hint_lines = ["All piles empty.",
                          "The player who just moved wins."]
        elif move is None:
            hint_lines = [
                "No winning move available.",
                "Current player loses with best play.",
                "",
                "Any legal move leaves nim-value != 0,",
                "giving the opponent the win.",
            ]
        else:
            p_before, p_after = move
            take = p_before - p_after
            hint_lines = [
                f"Winning move found:",
                f"  Pile of size {p_before}",
                f"  Take {take} token{'s' if take != 1 else ''}",
                f"  Reduce to size {p_after}",
                f"",
                f"  ({p_before} XOR {g} = {p_after})",
                f"  Leaves nim-value = 0",
            ]
        self._set_text(self.hint_text, "\n".join(hint_lines))

    @staticmethod
    def _set_text(widget: tk.Text, text: str) -> None:
        """Replace all text in a read-only Text widget."""
        widget.config(state="normal")
        widget.delete("1.0", tk.END)
        widget.insert(tk.END, text)
        widget.config(state="disabled")


# ============================================================
# Entry point
# ============================================================

if __name__ == "__main__":
    run_tests()
    app = NimApp()
    app.mainloop()
