"""
Red-Blue Nim  —  Combinatorial Game Theory Analyzer
====================================================
From Winning Ways for your Mathematical Plays.

Rules:
  Each pile is a stack of tokens coloured Blue or Red (shown top to bottom).
  - LEFT  may take 1 or more tokens from the TOP of any pile,
    provided every token taken is Blue.  Left stops before the first Red.
  - RIGHT may take 1 or more tokens from the TOP of any pile,
    provided every token taken is Red.  Right stops before the first Blue.
  - Normal play convention: last player to move wins.

Example  pile  B B R B  (top → bottom):
  Left can take 1 token (top B) or 2 tokens (both Bs).
  Right cannot take (top token is Blue).

Controls (Play mode):
  Whose-turn indicator shown at top.
  Click any token to take all tokens from the pile-top down to
  (and including) that token — provided they are all your colour.
  Hover shows a preview of what would be taken.

Controls (Edit mode):
  Click a token to cycle its colour: Blue → Red → (remove).
  Click the empty space below a pile to add a Blue token at the bottom.
  Use "Add Pile" to append a new single-Blue-token pile.

Requires Python 3.x with tkinter (standard library).
Run with:  python red_blue_nim_sp26_v1.py
"""

import tkinter as tk
from fractions import Fraction
from functools import lru_cache


# ============================================================
# CGT core
# ============================================================

def canonical(state):
    """Sorted tuple of non-empty piles — canonical form for hashing."""
    return tuple(sorted(p for p in state if p))


def get_moves_left(state: tuple) -> list:
    """
    Left takes k ≥ 1 tokens from the top of some pile,
    where the top k tokens are all Blue.
    Returns list of canonical successor states.
    """
    seen, moves = set(), []
    for i, pile in enumerate(state):
        for k in range(1, len(pile) + 1):
            if pile[k - 1] != 'B':
                break
            rest = state[:i] + (pile[k:],) + state[i + 1:]
            s = canonical(rest)
            if s not in seen:
                seen.add(s)
                moves.append(s)
    return moves


def get_moves_right(state: tuple) -> list:
    """Right takes k ≥ 1 Red tokens from the top of some pile."""
    seen, moves = set(), []
    for i, pile in enumerate(state):
        for k in range(1, len(pile) + 1):
            if pile[k - 1] != 'R':
                break
            rest = state[:i] + (pile[k:],) + state[i + 1:]
            s = canonical(rest)
            if s not in seen:
                seen.add(s)
                moves.append(s)
    return moves


# ── Non-number game types (same as other programs) ───────────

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
def game_value(state: tuple):
    """CGT value of a Red-Blue Nim position (canonical state)."""
    lv = [game_value(s) for s in get_moves_left(state)]
    rv = [game_value(s) for s in get_moves_right(state)]
    lo = safe_max(lv)
    hi = safe_min(rv)
    if lo is None and hi is None: return Fraction(0)
    if lo is not None and hi is not None:
        if lo == hi:
            return STAR if lo == Fraction(0) else HotGame(lo, hi)
        if lo > hi:
            return HotGame(lo, hi)
    return simplest_between(lo, hi)


def who_wins(state: tuple) -> str:
    v = game_value(canonical(state))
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


def lr_expr(state: tuple) -> str:
    s = canonical(state)
    lv = [game_value(t) for t in get_moves_left(s)]
    rv = [game_value(t) for t in get_moves_right(s)]
    lo = safe_max(lv)
    hi = safe_min(rv)
    l = _fmt(lo) if lo is not None else "∅"
    r = _fmt(hi) if hi is not None else "∅"
    return f"{{ {l} | {r} }}"


def mean_and_temp(state: tuple):
    """
    Mean and temperature of a position.
    When only one player has options (a pure number position), temperature = 0
    and mean = the game value.  When both have options, use the thermograph
    formula: mean = (lo+hi)/2, temperature = |hi-lo|/2.
    """
    s = canonical(state)
    lv = [game_value(t) for t in get_moves_left(s)]
    rv = [game_value(t) for t in get_moves_right(s)]
    lo = safe_max(lv)
    hi = safe_min(rv)
    if lo is None and hi is None:
        return Fraction(0), Fraction(0)
    if lo is None or hi is None:
        # One-sided: pure number; temperature = 0, mean = value
        v = game_value(s)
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


def solve_steps(state: tuple) -> list:
    """Walk through the full {L|R} computation, returning a list of Steps."""
    steps, visited = [], set()

    def recurse(s, depth):
        if s in visited: return
        visited.add(s)
        lm = get_moves_left(s)
        rm = get_moves_right(s)
        steps.append(Step(kind="enter", state=s, depth=depth,
                          left_moves=lm, right_moves=rm))
        for m in lm + rm:
            recurse(m, depth + 1)
        lv = [game_value(m) for m in lm]
        rv = [game_value(m) for m in rm]
        lo = safe_max(lv)
        hi = safe_min(rv)
        value = game_value(s)
        mean, temp = mean_and_temp(s)
        steps.append(Step(kind="result", state=s, depth=depth,
                          left_moves=lm, right_moves=rm,
                          left_vals=lv, right_vals=rv,
                          lo=lo, hi=hi, value=value, mean=mean, temp=temp,
                          is_empty=(not lm and not rm)))

    recurse(canonical(state), 0)
    return steps


# ============================================================
# Presets
# ============================================================
# Each preset: (label, list-of-piles)  where each pile is a list of 'B'/'R'
# Interesting positions demonstrating various CGT values.

PRESETS = [
    ("B  (value=1)",          [['B']]),
    ("R  (value=−1)",         [['R']]),
    ("BB  (value=2)",         [['B', 'B']]),
    ("RR  (value=−2)",        [['R', 'R']]),
    ("BR  (value=0)",         [['B', 'R']]),
    ("RB  (value=0)",         [['R', 'B']]),
    ("BBR  (value=1)",        [['B', 'B', 'R']]),
    ("BRB  (value=1)",        [['B', 'R', 'B']]),
    ("B + R  (sum=0)",        [['B'], ['R']]),
    ("BB + RR  (sum=0)",      [['B', 'B'], ['R', 'R']]),
    ("BR + RB  (explore)",    [['B', 'R'], ['R', 'B']]),
    ("BBR + R  (explore)",    [['B', 'B', 'R'], ['R']]),
]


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

TOK_W  = 70    # token width
TOK_H  = 38    # token height
PAD    = 6     # gap between tokens and piles
PILE_W = TOK_W + 2 * PAD


# ============================================================
# Game canvas — displays all piles side by side
# ============================================================

class GameCanvas(tk.Frame):
    """
    Draws all piles as stacked coloured tokens.
    Handles play-mode click/hover and edit-mode click.
    """

    MAX_VISIBLE = 12   # max tokens shown per pile before truncating

    def __init__(self, parent, piles, mode_getter, turn_getter,
                 on_move=None, on_edit=None, **kw):
        super().__init__(parent, bg=BG, **kw)
        self.piles       = [list(p) for p in piles]
        self.mode_getter = mode_getter
        self.turn_getter = turn_getter
        self.on_move     = on_move or (lambda p: None)
        self.on_edit     = on_edit or (lambda p: None)
        # hover state: (pile_idx, token_idx_from_top) or None
        self._hover: tuple | None = None
        self._make_canvas()
        self.draw()

    # ── canvas lifecycle ─────────────────────────────────────

    def _make_canvas(self):
        n_piles   = max(len(self.piles), 1)
        max_toks  = max((len(p) for p in self.piles), default=1)
        max_toks  = min(max_toks + 1, self.MAX_VISIBLE + 1)
        w = n_piles * PILE_W + PAD
        h = max_toks * (TOK_H + PAD) + PAD + 24   # +24 for index labels
        if hasattr(self, 'canvas'):
            self.canvas.destroy()
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0,
                                width=w, height=h)
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self._click)
        self.canvas.bind("<Motion>",   self._hover_event)
        self.canvas.bind("<Leave>",    self._leave)

    def set_piles(self, piles):
        self.piles  = [list(p) for p in piles]
        self._hover = None
        self._make_canvas()
        self.draw()

    # ── coordinate helpers ───────────────────────────────────

    def _pile_x0(self, pi):
        return PAD + pi * PILE_W

    def _tok_y0(self, ti):
        """y0 of token at depth ti (0 = top)."""
        return PAD + ti * (TOK_H + PAD)

    def _hit_test(self, x, y):
        """
        Return (pile_idx, tok_idx) for pixel (x,y), where tok_idx is
        depth from top (0 = topmost token).  Returns None if no hit.
        Also returns (pile_idx, 'below') if click is in the empty space
        below the pile (used for adding tokens in edit mode).
        """
        for pi, pile in enumerate(self.piles):
            x0 = self._pile_x0(pi)
            if not (x0 <= x < x0 + PILE_W):
                continue
            for ti in range(len(pile)):
                y0 = self._tok_y0(ti)
                if y0 <= y < y0 + TOK_H:
                    return (pi, ti)
            # below all tokens (for adding in edit mode)
            y_below = self._tok_y0(len(pile))
            if y_below <= y < y_below + TOK_H:
                return (pi, 'below')
        return None

    # ── event handlers ───────────────────────────────────────

    def _hover_event(self, event):
        if self.mode_getter() != "play":
            self._hover = None
            self.draw()
            return
        hit = self._hit_test(event.x, event.y)
        if hit is None or hit[1] == 'below':
            self._hover = None
            self.draw()
            return
        pi, ti = hit
        turn = self.turn_getter()
        colour = 'B' if turn == "Left" else 'R'
        pile = self.piles[pi]
        # Check tokens from top (0) to ti are all the right colour
        if all(pile[k] == colour for k in range(ti + 1)):
            self._hover = (pi, ti)
        else:
            self._hover = None
        self.draw()

    def _leave(self, event):
        self._hover = None
        self.draw()

    def _click(self, event):
        hit = self._hit_test(event.x, event.y)
        if hit is None:
            return
        pi, ti = hit
        mode = self.mode_getter()

        if mode == "edit":
            if ti == 'below':
                # Add a Blue token at the bottom of the pile
                self.piles[pi].append('B')
            else:
                pile = self.piles[pi]
                tok = pile[ti]
                if tok == 'B':
                    pile[ti] = 'R'
                else:
                    pile.pop(ti)   # remove Red → empty slot removed
            self.on_edit([list(p) for p in self.piles])
            self._make_canvas()
            self.draw()
            return

        if mode != "play" or ti == 'below':
            return

        turn = self.turn_getter()
        colour = 'B' if turn == "Left" else 'R'
        pile = self.piles[pi]
        if ti < len(pile) and all(pile[k] == colour for k in range(ti + 1)):
            # Take tokens 0..ti from this pile
            self.piles[pi] = pile[ti + 1:]
            # Remove empty piles
            self.piles = [p for p in self.piles if p]
            self._hover = None
            self._make_canvas()
            self.draw()
            self.on_move([list(p) for p in self.piles])

    # ── drawing ──────────────────────────────────────────────

    def draw(self):
        cv = self.canvas
        cv.delete("all")

        hover_pi = self._hover[0] if self._hover else None
        hover_ti = self._hover[1] if self._hover else None

        for pi, pile in enumerate(self.piles):
            x0 = self._pile_x0(pi)
            cx = x0 + PILE_W // 2

            # Pile index label at bottom
            label_y = self._tok_y0(len(pile)) + TOK_H // 2
            cv.create_text(cx, label_y + TOK_H // 2 + 4,
                           text=f"pile {pi + 1}", fill=DIM,
                           font=("Courier", 8))

            # Draw each token
            for ti, tok in enumerate(pile):
                if ti >= self.MAX_VISIBLE:
                    cv.create_text(cx, self._tok_y0(ti) + TOK_H // 2,
                                   text="…", fill=DIM, font=("Courier", 14))
                    break
                y0 = self._tok_y0(ti)
                y1 = y0 + TOK_H
                tok_cx = cx
                tok_cy = (y0 + y1) // 2

                # Highlight if this token would be taken on hover
                taking = (pi == hover_pi and hover_ti is not None
                          and ti <= hover_ti)
                if taking:
                    bg = "#3a2d10"
                    ol = HINT_COL
                    ow = 3
                elif tok == 'B':
                    bg = "#14283a"
                    ol = BLUE_COL
                    ow = 2
                else:
                    bg = "#3a1410"
                    ol = RED_COL
                    ow = 2

                cv.create_rectangle(x0 + PAD, y0, x0 + PAD + TOK_W, y1,
                                    fill=bg, outline=ol, width=ow)
                col = HINT_COL if taking else (BLUE_COL if tok == 'B' else RED_COL)
                cv.create_text(tok_cx, tok_cy,
                               text="Blue" if tok == 'B' else "Red",
                               fill=col, font=("Courier", 11, "bold"))
                # Depth label
                cv.create_text(x0 + PAD + 4, y1 - 3,
                               text=str(ti), fill=DIM,
                               font=("Courier", 7), anchor="sw")

            # Empty slot indicator (edit mode: click to add token)
            if mode := self.mode_getter():
                if mode == "edit":
                    ti = len(pile)
                    y0 = self._tok_y0(ti)
                    cv.create_rectangle(x0 + PAD, y0,
                                        x0 + PAD + TOK_W, y0 + TOK_H,
                                        fill=EMPTY_BG, outline=BORDER,
                                        width=1, dash=(4, 4))
                    cv.create_text(cx, y0 + TOK_H // 2,
                                   text="+ Blue", fill=DIM,
                                   font=("Courier", 9))


# ============================================================
# Main application
# ============================================================

class RedBlueNimApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Red-Blue Nim — CGT Analyzer")
        self.configure(bg=BG)
        self.resizable(True, True)

        self.piles: list[list[str]] = [['B', 'B', 'R'], ['R']]
        self.turn      = "Left"
        self._mode     = "play"
        self._game_over = False

        self._solve_steps_list: list = []
        self._solve_idx = 0

        self._build_ui()
        self._refresh_info()

    def _mode_getter(self): return self._mode
    def _turn_getter(self): return self.turn

    # ── UI ───────────────────────────────────────────────────

    def _build_ui(self):
        # Left side: game area
        left = tk.Frame(self, bg=BG)
        left.pack(side=tk.LEFT, fill=tk.BOTH, padx=12, pady=12)

        self.game_canvas = GameCanvas(
            left, self.piles,
            self._mode_getter, self._turn_getter,
            on_move=self._on_move, on_edit=self._on_edit,
        )
        self.game_canvas.pack()

        self.turn_label = tk.Label(left, text="", bg=BG, fg=BLUE_COL,
                                   font=("Courier", 12, "bold"))
        self.turn_label.pack(pady=(6, 0))

        # Mode/action buttons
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

        # Edit-mode controls
        edit_row = tk.Frame(left, bg=BG)
        edit_row.pack(fill=tk.X, pady=(4, 0))
        self.btn_add_pile = tk.Button(edit_row, text="Add Pile",
                                      bg="#3a2e18", fg=FG, relief="flat",
                                      command=self._add_pile)
        self.btn_add_pile.pack(side=tk.LEFT, padx=2)
        self.btn_del_pile = tk.Button(edit_row, text="Del Last Pile",
                                      bg="#3a2e18", fg=FG, relief="flat",
                                      command=self._del_pile)
        self.btn_del_pile.pack(side=tk.LEFT, padx=2)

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
                                  relief="flat", padx=6,
                                  command=self._solve_prev)
        self.btn_prev.pack(side=tk.LEFT, padx=4)
        self._step_lbl = tk.Label(nav, text="", bg=PANEL_BG, fg=DIM,
                                  font=("Courier", 10))
        self._step_lbl.pack(side=tk.LEFT, padx=4)
        self.btn_next = tk.Button(nav, text="Next ▶", bg="#3a2e18", fg=FG,
                                  relief="flat", padx=6,
                                  command=self._solve_next)
        self.btn_next.pack(side=tk.LEFT, padx=4)

        self.solver_text = tk.Text(right, bg=PANEL_BG, fg=FG,
                                   font=("Courier", 10), relief="flat",
                                   state="disabled", width=36, height=20)
        self.solver_text.pack(padx=10, pady=(0, 10), fill=tk.BOTH, expand=True)

    # ── event handlers ───────────────────────────────────────

    def _set_mode(self, mode):
        self._mode = mode
        for btn, m in [(self.btn_play, "play"),
                       (self.btn_edit, "edit"),
                       (self.btn_solve, "solve")]:
            btn.config(relief="sunken" if mode == m else "flat")
        self._refresh_turn_label()
        self.game_canvas.draw()

    def _on_move(self, new_piles):
        self.piles = new_piles
        self.turn  = "Right" if self.turn == "Left" else "Left"
        state = canonical(tuple(tuple(p) for p in self.piles))
        left_ok  = bool(get_moves_left(state))
        right_ok = bool(get_moves_right(state))
        if self.turn == "Left" and not left_ok:
            self._game_over = True
            self.turn_label.config(text="Right wins! (Left has no moves)",
                                   fg=RED_COL)
            self._refresh_info()
            return
        if self.turn == "Right" and not right_ok:
            self._game_over = True
            self.turn_label.config(text="Left wins! (Right has no moves)",
                                   fg=BLUE_COL)
            self._refresh_info()
            return
        self._game_over = False
        self._refresh_info()

    def _on_edit(self, new_piles):
        self.piles = new_piles
        self._refresh_info()

    def _reset(self):
        self.turn = "Left"
        self._game_over = False
        self.game_canvas.set_piles(self.piles)
        self._set_mode("play")
        self._refresh_info()

    def _add_pile(self):
        self.piles.append(['B'])
        self.game_canvas.set_piles(self.piles)
        self._refresh_info()

    def _del_pile(self):
        if self.piles:
            self.piles.pop()
            self.game_canvas.set_piles(self.piles)
            self._refresh_info()

    def _load_preset(self, name):
        for pname, ppiles in PRESETS:
            if pname == name:
                self.piles = [list(p) for p in ppiles]
                self.turn  = "Left"
                self._game_over = False
                self.game_canvas.set_piles(self.piles)
                self._set_mode("play")
                self._refresh_info()
                break

    def _start_solve(self):
        state = canonical(tuple(tuple(p) for p in self.piles))
        self._solve_steps_list = solve_steps(state)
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
            self.game_canvas.set_piles(self.piles)
        self._refresh_turn_label()
        state = canonical(tuple(tuple(p) for p in self.piles))
        try:
            v     = game_value(state)
            lr    = lr_expr(state)
            m, t  = mean_and_temp(state)
            win   = who_wins(state)
            val_s = _fmt(v)
            m_s   = _fmt(m)
            t_s   = _fmt(t) if t is not None else "∞"
        except Exception as e:
            val_s = lr = m_s = t_s = win = f"Error: {e}"

        # Per-pile breakdown
        pile_lines = []
        for i, pile in enumerate(self.piles):
            ps = canonical((tuple(pile),))
            pv = game_value(ps) if ps else Fraction(0)
            pile_lines.append(f"  pile {i+1}: {''.join(pile):<10} = {_fmt(pv)}")

        lines = [
            f"Piles:       {len(self.piles)}",
            *pile_lines,
            f"",
            f"Total value: {val_s}",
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
                text="[Edit — click token to cycle B→R→del, click below to add]",
                fg=HINT_COL)
        elif self._mode == "solve":
            self.turn_label.config(text="[Solve mode]", fg=BLUE_COL)
        else:
            col = BLUE_COL if self.turn == "Left" else RED_COL
            self.turn_label.config(
                text=f"{self.turn}'s turn  (click a {'Blue' if self.turn == 'Left' else 'Red'} token)",
                fg=col)

    def _show_solve_step(self):
        steps = self._solve_steps_list
        if not steps:
            return
        step  = steps[self._solve_idx]
        total = len(steps)
        self._step_lbl.config(text=f"{self._solve_idx + 1}/{total}")

        # Show this step's board
        piles = [list(p) for p in step.state]
        self.game_canvas.set_piles(piles)

        ind   = "  " * min(step.depth, 5)
        lines = []
        state_str = "  ".join("".join(p) for p in step.state) or "(empty)"
        lines.append(f"{ind}State: {state_str}")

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
    app = RedBlueNimApp()
    app.mainloop()
