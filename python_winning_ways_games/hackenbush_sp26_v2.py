"""
Hackenbush Step-by-Step Solver  (with Temperature & Mean Value)
================================================================
Build a Hackenbush tree, then watch it compute the {L|R} value step by step.
Also displays temperature and mean value for each position.

Requires Python 3.x with tkinter (standard library).
Run with: python hackenbush_solver.py

Controls (Build mode):
  - Click the ground dot or any node to SELECT it (turns yellow)
  - With a node selected, click  + Blue edge  or  + Red edge
    (or press B / R on the keyboard)
  - Click an existing edge to DELETE it
  - Press Escape or click blank canvas to deselect
  - Press "Solve Step by Step" to enter solve mode

Controls (Solve mode):
  - Click "Next Step" (or press Enter / Space) to advance one step
  - Click "Back to Build" to return and edit the tree
"""

import tkinter as tk
from fractions import Fraction


# ============================================================
# Game-theory core
# ============================================================

def get_connected(nodes: dict, chopped: frozenset) -> set:
    """BFS from ground (node 0) ignoring chopped nodes."""
    connected = {0}
    changed = True
    while changed:
        changed = False
        for nid, n in nodes.items():
            if nid == 0 or nid in chopped:
                continue
            if n["parent"] in connected and nid not in connected:
                connected.add(nid)
                changed = True
    return connected


def chop_edge(nodes: dict, chopped: frozenset, edge_id: int) -> frozenset:
    """Return a new frozenset after chopping edge_id and all its descendants."""
    new_chopped = set(chopped) | {edge_id}
    stack = [edge_id]
    while stack:
        cur = stack.pop()
        for child in nodes[cur]["children"]:
            new_chopped.add(child)
            stack.append(child)
    return frozenset(new_chopped)


def simplest_between(lo, hi) -> Fraction:
    """
    Return the simplest surreal number (dyadic rational) x with  lo < x < hi.

    lo = max of Left's option values   (None means Left has no moves => lo = -inf)
    hi = min of Right's option values  (None means Right has no moves => hi = +inf)

    Simplicity order: 0, 1, -1, 2, -2, 3, -3, ...  then  1/2, -1/2, 3/2, ...
    """
    def ok(v: Fraction) -> bool:
        return (lo is None or v > lo) and (hi is None or v < hi)

    # 0 is the universally simplest surreal
    if ok(Fraction(0)):
        return Fraction(0)

    # Try integers, expanding outward from 0
    bound = max(
        abs(int(lo)) + 2 if lo is not None else 0,
        abs(int(hi)) + 2 if hi is not None else 0,
        4
    )
    for n in range(0, bound + 1):
        for candidate in (Fraction(n), Fraction(-n)):
            if ok(candidate):
                return candidate

    # Try dyadic rationals with increasing denominator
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

    raise ValueError(f"simplest_between: no result in ({lo}, {hi})")


def format_val(v, show_mixed=True) -> str:
    """Format a Fraction nicely, optionally as a mixed number."""
    if v is None:
        return "?"
    if v.denominator == 1:
        return str(v.numerator)
    # Mixed number format for values with |numerator| > denominator
    if show_mixed and abs(v.numerator) > v.denominator:
        whole = int(v.numerator / v.denominator)
        remainder = abs(v.numerator) - abs(whole) * v.denominator
        if remainder == 0:
            return str(whole)
        return f"{whole} {remainder}/{v.denominator}"
    return f"{v.numerator}/{v.denominator}"


def compute_temperature(best_l, best_r):
    """
    For G = {a | b} where a = best_l (Left's best option) and b = best_r
    (Right's best option), with a < b always holding for a valid number game
    (per Winning Ways Ch. 6):
      mean value  m = (a + b) / 2
      temperature t = (b - a) / 2   (always >= 0)

    Both best_l and best_r are None when the game is empty (value=0, temp=0).
    """
    if best_l is None and best_r is None:
        return Fraction(0), Fraction(0)
    if best_l is None:
        # No Left moves: game like {|R} — Left has no options
        # Temperature is infinite in theory; we approximate as very negative
        return best_r, None   # mean=best_r, temp=None (unbounded)
    if best_r is None:
        # No Right moves: game like {L|}
        return best_l, None   # mean=best_l, temp=None (unbounded)
    mean = (best_l + best_r) / 2
    temp = (best_r - best_l) / 2
    return mean, temp


# ============================================================
# Step-by-step solver
# ============================================================

class Step:
    def __init__(self, kind, **kw):
        self.kind = kind
        self.__dict__.update(kw)


def solve_with_steps(nodes: dict):
    """
    Recursively compute the game value, recording each decision as a Step.
    Returns (steps_list, memo_dict).
    """
    steps: list = []
    memo:  dict = {}

    def elabel(nid):
        c = "Blue" if nodes[nid]["color"] == "B" else "Red"
        return f"{c} edge #{nid}"

    def compute(chopped: frozenset, depth: int) -> Fraction:
        key = frozenset(chopped)
        if key in memo:
            return memo[key]

        connected  = get_connected(nodes, chopped)
        live_edges = [
            nid for nid, n in nodes.items()
            if nid != 0 and nid not in chopped and nid in connected
        ]

        steps.append(Step(kind="enter", chopped=key,
                          live_edges=list(live_edges), depth=depth))

        if not live_edges:
            memo[key] = Fraction(0)
            steps.append(Step(kind="result", chopped=key, depth=depth,
                               left_results=[], right_results=[],
                               best_l=None, best_r=None,
                               value=Fraction(0), mean=Fraction(0),
                               temp=Fraction(0), is_empty=True))
            return Fraction(0)

        blue_ids = [n for n in live_edges if nodes[n]["color"] == "B"]
        red_ids  = [n for n in live_edges if nodes[n]["color"] == "R"]

        left_results, right_results = [], []
        for nid in blue_ids:
            nc = chop_edge(nodes, chopped, nid)
            v  = compute(nc, depth + 1)
            left_results.append((elabel(nid), nc, v))
        for nid in red_ids:
            nc = chop_edge(nodes, chopped, nid)
            v  = compute(nc, depth + 1)
            right_results.append((elabel(nid), nc, v))

        left_vals  = [v for _, _, v in left_results]
        right_vals = [v for _, _, v in right_results]

        best_l = max(left_vals)  if left_vals  else None
        best_r = min(right_vals) if right_vals else None

        value = simplest_between(lo=best_l, hi=best_r)
        mean, temp = compute_temperature(best_l, best_r)

        memo[key] = value
        steps.append(Step(kind="result", chopped=key, depth=depth,
                           left_results=left_results, right_results=right_results,
                           left_vals=left_vals, right_vals=right_vals,
                           best_l=best_l, best_r=best_r,
                           value=value, mean=mean, temp=temp,
                           is_empty=False))
        return value

    compute(frozenset(), 0)
    return steps, memo


# ============================================================
# Layout
# ============================================================

GROUND_Y = 290
LEVEL_H  = 72
SPREAD   = 54


def subtree_width(nodes, nid):
    ch = nodes[nid]["children"]
    return 1 if not ch else sum(subtree_width(nodes, c) for c in ch)


def layout(nodes, canvas_w=520):
    pos = {0: (canvas_w // 2, GROUND_Y)}

    def assign(nid, cx, cy):
        ch = nodes[nid]["children"]
        if not ch:
            return
        ws    = [subtree_width(nodes, c) for c in ch]
        total = sum(ws)
        sx    = cx - (total - 1) * SPREAD / 2
        for c, w in zip(ch, ws):
            px = sx + (w - 1) * SPREAD / 2
            pos[c] = (px, cy - LEVEL_H)
            assign(c, px, cy - LEVEL_H)
            sx += w * SPREAD

    assign(0, canvas_w // 2, GROUND_Y)
    return pos


# ============================================================
# Style constants
# ============================================================

BG         = "#0d0d1a"
PANEL_BG   = "#12121f"
BORDER     = "#252540"
FG         = "#e8e8ff"
DIM        = "#666699"
BLUE_COL   = "#4fc3f7"
RED_COL    = "#ef5350"
GREEN_COL  = "#69f0ae"
YELLOW_COL = "#ffd740"
ORANGE_COL = "#ffab40"
PURPLE_COL = "#ce93d8"
GROUND_COL = "#4a5a7a"


# ============================================================
# Application
# ============================================================

class HackenbushSolver(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Hackenbush Step-by-Step Solver")
        self.configure(bg=BG)
        self.resizable(True, True)

        self.CW = 520
        self.CH = GROUND_Y + 55

        self.nodes:   dict     = {}
        self.next_id: int      = 1
        self.sel:     int|None = None

        self.mode   = "build"
        self.steps  = []
        self.step_i = 0
        self.memo   = {}

        self._build_ui()
        self._preset_fork()

    # ── presets ────────────────────────────────────────────────

    def _preset_fork(self):
        self.nodes = {
            0: {"color": None, "parent": None, "children": [1]},
            1: {"color": "B",  "parent": 0,    "children": [2, 3]},
            2: {"color": "R",  "parent": 1,    "children": []},
            3: {"color": "B",  "parent": 1,    "children": []},
        }
        self.next_id = 4
        self._reset_build()

    def _preset_string(self, colors):
        self.nodes = {0: {"color": None, "parent": None, "children": []}}
        self.next_id = 1
        p = 0
        for c in colors:
            nid = self.next_id; self.next_id += 1
            self.nodes[p]["children"].append(nid)
            self.nodes[nid] = {"color": c, "parent": p, "children": []}
            p = nid
        self._reset_build()

    def _preset_side_by_side(self):
        self.nodes = {
            0: {"color": None, "parent": None, "children": [1, 2]},
            1: {"color": "B",  "parent": 0,    "children": []},
            2: {"color": "R",  "parent": 0,    "children": []},
        }
        self.next_id = 3
        self._reset_build()

    def _preset_hot(self):
        """A genuinely hot game: B-B stalk with R,B fork at top."""
        self.nodes = {
            0: {"color": None, "parent": None, "children": [1]},
            1: {"color": "B",  "parent": 0,    "children": [2]},
            2: {"color": "B",  "parent": 1,    "children": [3, 4]},
            3: {"color": "R",  "parent": 2,    "children": []},
            4: {"color": "B",  "parent": 2,    "children": []},
        }
        self.next_id = 5
        self._reset_build()

    # ── UI construction ────────────────────────────────────────

    def _build_ui(self):
        # title
        top = tk.Frame(self, bg=BG)
        top.pack(fill=tk.X, padx=16, pady=(12, 0))
        tk.Label(top, text="HACKENBUSH  STEP-BY-STEP  SOLVER",
                 font=("Courier", 14, "bold"), bg=BG, fg=FG).pack(side=tk.LEFT)
        self.mode_lbl = tk.Label(top, text="[ BUILD ]",
                                 font=("Courier", 10), bg=BG, fg=YELLOW_COL)
        self.mode_lbl.pack(side=tk.LEFT, padx=14)

        # presets
        pf = tk.Frame(self, bg=BG)
        pf.pack(fill=tk.X, padx=16, pady=4)
        tk.Label(pf, text="Presets:", font=("Courier", 9),
                 bg=BG, fg=DIM).pack(side=tk.LEFT, padx=(0, 6))
        for lbl, cmd in [
            ("Fork B(R,B)",    self._preset_fork),
            ("B-R  ½",         lambda: self._preset_string(["B","R"])),
            ("B-R-B  ¾",       lambda: self._preset_string(["B","R","B"])),
            ("B-B  2",         lambda: self._preset_string(["B","B"])),
            ("B|R  0",         self._preset_side_by_side),
            ("R-B  −½",        lambda: self._preset_string(["R","B"])),
            ("Single B  +1",   lambda: self._preset_string(["B"])),
            ("Single R  −1",   lambda: self._preset_string(["R"])),
            ("Hot game",       self._preset_hot),
        ]:
            tk.Button(pf, text=lbl, command=cmd,
                      font=("Courier", 9), bg=PANEL_BG, fg="#7a7acc",
                      activebackground=BORDER, activeforeground=FG,
                      relief="flat", padx=5, pady=2).pack(side=tk.LEFT, padx=2)

        # main pane
        main = tk.Frame(self, bg=BG)
        main.pack(fill=tk.BOTH, expand=True, padx=16, pady=6)

        # ── canvas panel ───────────────────────────────────────
        cf = tk.Frame(main, bg=PANEL_BG,
                      highlightbackground=BORDER, highlightthickness=1)
        cf.pack(side=tk.LEFT, fill=tk.BOTH)

        self.canvas = tk.Canvas(cf, width=self.CW, height=self.CH,
                                bg=BG, highlightthickness=0)
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self._canvas_bg_click)

        self.info_lbl = tk.Label(cf, text="", font=("Courier", 9),
                                 bg=PANEL_BG, fg=DIM, wraplength=self.CW - 10)
        self.info_lbl.pack(pady=3)

        # value / temperature display panel
        vf = tk.Frame(cf, bg="#0a0a14",
                      highlightbackground=BORDER, highlightthickness=1)
        vf.pack(fill=tk.X, padx=10, pady=(0, 6))

        # Row 1: Value and Mean
        row1 = tk.Frame(vf, bg="#0a0a14")
        row1.pack(fill=tk.X, padx=10, pady=(8, 2))

        tk.Label(row1, text="Value:", font=("Courier", 9),
                 bg="#0a0a14", fg=DIM).pack(side=tk.LEFT)
        self.val_lbl = tk.Label(row1, text="—",
                                font=("Courier", 16, "bold"),
                                bg="#0a0a14", fg=YELLOW_COL)
        self.val_lbl.pack(side=tk.LEFT, padx=(6, 20))

        tk.Label(row1, text="Mean:", font=("Courier", 9),
                 bg="#0a0a14", fg=DIM).pack(side=tk.LEFT)
        self.mean_lbl = tk.Label(row1, text="—",
                                 font=("Courier", 16, "bold"),
                                 bg="#0a0a14", fg=ORANGE_COL)
        self.mean_lbl.pack(side=tk.LEFT, padx=6)

        # Row 2: Temperature and hotness bar
        row2 = tk.Frame(vf, bg="#0a0a14")
        row2.pack(fill=tk.X, padx=10, pady=(2, 4))

        tk.Label(row2, text="Temp:", font=("Courier", 9),
                 bg="#0a0a14", fg=DIM).pack(side=tk.LEFT)
        self.temp_lbl = tk.Label(row2, text="—",
                                 font=("Courier", 16, "bold"),
                                 bg="#0a0a14", fg=PURPLE_COL)
        self.temp_lbl.pack(side=tk.LEFT, padx=(6, 16))

        self.hot_lbl = tk.Label(row2, text="",
                                font=("Courier", 9),
                                bg="#0a0a14", fg=ORANGE_COL)
        self.hot_lbl.pack(side=tk.LEFT)

        # explanation label
        self.thermo_lbl = tk.Label(vf, text="",
                                   font=("Courier", 8),
                                   bg="#0a0a14", fg=DIM,
                                   wraplength=self.CW - 40,
                                   justify=tk.LEFT)
        self.thermo_lbl.pack(fill=tk.X, padx=10, pady=(0, 8))

        # +Blue / +Red buttons
        ab = tk.Frame(cf, bg=PANEL_BG)
        ab.pack(pady=(0, 4))
        self.btn_blue = tk.Button(
            ab, text="+ Blue edge  (B)",
            command=lambda: self._add_branch("B"),
            font=("Courier", 10, "bold"),
            bg="#0a2233", fg=BLUE_COL,
            activebackground="#0d3044", activeforeground=BLUE_COL,
            relief="flat", padx=10, pady=5)
        self.btn_blue.pack(side=tk.LEFT, padx=8)
        self.btn_red = tk.Button(
            ab, text="+ Red edge  (R)",
            command=lambda: self._add_branch("R"),
            font=("Courier", 10, "bold"),
            bg="#330a0a", fg=RED_COL,
            activebackground="#441010", activeforeground=RED_COL,
            relief="flat", padx=10, pady=5)
        self.btn_red.pack(side=tk.LEFT, padx=8)

        # clear / solve
        cb = tk.Frame(cf, bg=PANEL_BG)
        cb.pack(pady=(2, 10))
        tk.Button(cb, text="Clear Tree", command=self._clear_tree,
                  font=("Courier", 9), bg=PANEL_BG, fg=DIM,
                  activebackground=BORDER, relief="flat",
                  padx=8, pady=3).pack(side=tk.LEFT, padx=4)
        self.solve_btn = tk.Button(
            cb, text="▶  Solve Step by Step",
            command=self._start_solve,
            font=("Courier", 10, "bold"),
            bg="#0d2010", fg=GREEN_COL,
            activebackground="#1a3a1a", relief="flat",
            padx=12, pady=4)
        self.solve_btn.pack(side=tk.LEFT, padx=4)

        # ── log panel ──────────────────────────────────────────
        lf = tk.Frame(main, bg=PANEL_BG,
                      highlightbackground=BORDER, highlightthickness=1)
        lf.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 0))

        tk.Label(lf, text="STEP-BY-STEP  LOG",
                 font=("Courier", 10, "bold"),
                 bg=PANEL_BG, fg=DIM).pack(pady=(8, 2))

        self.log = tk.Text(lf, width=46, height=28,
                           bg="#080810", fg=FG,
                           font=("Courier", 10),
                           relief="flat", wrap=tk.WORD,
                           state=tk.DISABLED, padx=10, pady=8)
        self.log.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0, 4))

        self.log.tag_config("hdr",    foreground=YELLOW_COL,
                            font=("Courier", 10, "bold"))
        self.log.tag_config("blue",   foreground=BLUE_COL)
        self.log.tag_config("red",    foreground=RED_COL)
        self.log.tag_config("green",  foreground=GREEN_COL)
        self.log.tag_config("dim",    foreground=DIM)
        self.log.tag_config("orange", foreground=ORANGE_COL)
        self.log.tag_config("purple", foreground=PURPLE_COL)
        self.log.tag_config("result", foreground=YELLOW_COL,
                            font=("Courier", 12, "bold"))

        # nav
        nb = tk.Frame(lf, bg=PANEL_BG)
        nb.pack(pady=(0, 8))
        self.back_btn = tk.Button(
            nb, text="◀ Back to Build",
            command=self._back_to_build,
            font=("Courier", 9), bg=PANEL_BG, fg=DIM,
            activebackground=BORDER, relief="flat",
            padx=8, pady=3, state=tk.DISABLED)
        self.back_btn.pack(side=tk.LEFT, padx=4)
        self.next_btn = tk.Button(
            nb, text="Next Step ▶",
            command=self._next_step,
            font=("Courier", 10, "bold"),
            bg="#0d0d22", fg=BLUE_COL,
            activebackground=BORDER, relief="flat",
            padx=12, pady=4, state=tk.DISABLED)
        self.next_btn.pack(side=tk.LEFT, padx=4)
        self.ctr_lbl = tk.Label(nb, text="", font=("Courier", 9),
                                bg=PANEL_BG, fg=DIM)
        self.ctr_lbl.pack(side=tk.LEFT, padx=8)

        # keyboard shortcuts
        self.bind("<b>",      lambda e: self._add_branch("B"))
        self.bind("<B>",      lambda e: self._add_branch("B"))
        self.bind("<r>",      lambda e: self._add_branch("R"))
        self.bind("<R>",      lambda e: self._add_branch("R"))
        self.bind("<Escape>", lambda e: self._deselect())
        self.bind("<Return>", lambda e: self._next_step())
        self.bind("<space>",  lambda e: self._next_step())

    # ── tree management ────────────────────────────────────────

    def _reset_build(self):
        self.sel  = None
        self.mode = "build"
        self.mode_lbl.config(text="[ BUILD ]", fg=YELLOW_COL)
        self.solve_btn.config(state=tk.NORMAL)
        self.next_btn.config(state=tk.DISABLED)
        self.back_btn.config(state=tk.DISABLED)
        self.btn_blue.config(state=tk.NORMAL)
        self.btn_red.config(state=tk.NORMAL)
        self.ctr_lbl.config(text="")
        self._log_clear()
        self._emit(
            "Build your tree, then press  ▶ Solve.\n\n"
            "  1. Click the ground dot or any node to SELECT it\n"
            "     (it turns yellow)\n"
            "  2. Click  + Blue edge  or  + Red edge\n"
            "     (or press B / R on the keyboard)\n"
            "  3. Click an edge to DELETE it\n"
            "  4. Esc or click blank area to deselect\n", "dim")
        self._update_value_display(None, None, None)
        self._draw()

    def _clear_tree(self):
        self.nodes   = {0: {"color": None, "parent": None, "children": []}}
        self.next_id = 1
        self._reset_build()

    def _add_branch(self, color: str):
        if self.mode != "build":
            return
        if self.sel is None:
            self.info_lbl.config(
                text="⚠  Select a node first (click it so it turns yellow), then press B or R.",
                fg=YELLOW_COL)
            return
        nid = self.next_id
        self.next_id += 1
        self.nodes[self.sel]["children"].append(nid)
        self.nodes[nid] = {"color": color, "parent": self.sel, "children": []}
        self.sel = None
        self._draw()

    def _delete_edge(self, nid: int):
        parent = self.nodes[nid]["parent"]
        if parent is not None and nid in self.nodes[parent]["children"]:
            self.nodes[parent]["children"].remove(nid)
        stack = [nid]
        while stack:
            cur = stack.pop()
            stack.extend(self.nodes[cur]["children"])
            del self.nodes[cur]
        self.sel = None
        self._draw()

    def _deselect(self):
        self.sel = None
        self._draw()

    # ── value display ──────────────────────────────────────────

    def _update_value_display(self, value, mean, temp):
        """Update the value / mean / temperature panel."""
        if value is None:
            self.val_lbl.config(text="—")
            self.mean_lbl.config(text="—")
            self.temp_lbl.config(text="—")
            self.hot_lbl.config(text="")
            self.thermo_lbl.config(text="")
            return

        self.val_lbl.config(text=format_val(value))

        if mean is None:
            self.mean_lbl.config(text="±∞")
            self.temp_lbl.config(text="∞")
            self.hot_lbl.config(text="🔥 unbounded temperature", fg=RED_COL)
            self.thermo_lbl.config(
                text="One player has no moves — temperature is infinite.")
            return

        self.mean_lbl.config(text=format_val(mean))

        if temp is None:
            self.temp_lbl.config(text="∞")
            self.hot_lbl.config(text="🔥 unbounded", fg=RED_COL)
            self.thermo_lbl.config(text="")
            return

        self.temp_lbl.config(text=format_val(temp))

        # Hotness description
        t = float(temp)
        if t == 0:
            hotness = "❄  cold game  (t = 0)"
            col = "#4a9a6a"
            explanation = (
                "Temperature = 0 means neither player gains an advantage "
                "by moving first in this component. It is already settled."
            )
        elif t < Fraction(1, 2):
            hotness = "cool game"
            col = "#4a8a9a"
            explanation = (
                f"Temperature = {format_val(temp)}.  A cool game — moving first "
                f"gives a small advantage.  Mean value {format_val(mean)} is the "
                f"'fair' value if neither player had the initiative."
            )
        elif t < 1:
            hotness = "⚡ warm game"
            col = ORANGE_COL
            explanation = (
                f"Temperature = {format_val(temp)}.  A warm game — both players "
                f"are eager to move here.  Mean = {format_val(mean)}.  "
                f"Moving first is worth {format_val(temp)} to either player."
            )
        elif t < 2:
            hotness = "🔥 hot game!"
            col = RED_COL
            explanation = (
                f"Temperature = {format_val(temp)}.  A HOT game — moving first "
                f"here is very valuable.  Mean = {format_val(mean)}.  "
                f"In a sum of games, always move here first!"
            )
        else:
            hotness = "🔥🔥 very hot game!"
            col = RED_COL
            explanation = (
                f"Temperature = {format_val(temp)}.  Very hot!  "
                f"Mean = {format_val(mean)}.  "
                f"This component dominates — move here immediately."
            )

        self.hot_lbl.config(text=hotness, fg=col)
        self.thermo_lbl.config(
            text=explanation,
            fg=col if t > 0 else DIM)

    # ── drawing ────────────────────────────────────────────────

    def _draw(self, highlight_chopped: set | None = None):
        self.canvas.delete("all")
        chopped   = highlight_chopped or set()
        pos       = layout(self.nodes, self.CW)
        connected = get_connected(self.nodes, chopped)

        # ground line
        gx0, gx1 = 20, self.CW - 20
        self.canvas.create_line(gx0, GROUND_Y, gx1, GROUND_Y,
                                fill=GROUND_COL, width=3)
        for i in range(22):
            x = gx0 + i * ((gx1 - gx0) // 22)
            self.canvas.create_line(x, GROUND_Y, x - 6, GROUND_Y + 12,
                                    fill="#2a3a5a", width=1)
        self.canvas.create_text(self.CW // 2, GROUND_Y + 30,
                                text="ground", fill="#2a3a5a",
                                font=("Courier", 8))

        # edges
        for nid, n in self.nodes.items():
            if nid == 0 or n["parent"] is None:
                continue
            if nid not in pos or n["parent"] not in pos:
                continue
            x1, y1 = pos[n["parent"]]
            x2, y2 = pos[nid]
            dead  = (nid in chopped) or (nid not in connected)
            color = BLUE_COL if n["color"] == "B" else RED_COL

            if dead:
                self.canvas.create_line(
                    x1, y1, x2, y2,
                    fill="#252530", width=2, dash=(4, 4), capstyle=tk.ROUND)
            else:
                self.canvas.create_line(x1, y1, x2, y2, fill=color,
                                        width=12, capstyle=tk.ROUND)
                self.canvas.create_line(x1, y1, x2, y2, fill=BG,
                                        width=6,  capstyle=tk.ROUND)
                self.canvas.create_line(x1, y1, x2, y2, fill=color,
                                        width=4,  capstyle=tk.ROUND)
                mx, my = (x1 + x2) / 2 + 12, (y1 + y2) / 2
                self.canvas.create_text(mx, my, text=n["color"],
                                        fill=color, font=("Courier", 9))
                if self.mode == "build":
                    tag = f"edge_{nid}"
                    self.canvas.create_line(
                        x1, y1, x2, y2,
                        fill="", width=18, capstyle=tk.ROUND, tags=tag)
                    self.canvas.tag_bind(
                        tag, "<Button-1>",
                        lambda e, n=nid: self._on_edge_click(n, e))
                    self.canvas.tag_bind(
                        tag, "<Enter>",
                        lambda e: self.canvas.config(cursor="X_cursor"))
                    self.canvas.tag_bind(
                        tag, "<Leave>",
                        lambda e: self.canvas.config(cursor=""))

        # nodes (on top of edges)
        for nid, n in self.nodes.items():
            if nid not in pos:
                continue
            x, y   = pos[nid]
            dead   = nid != 0 and (nid in chopped or nid not in connected)
            is_sel = (nid == self.sel)

            if nid == 0:
                r    = 8
                fill = YELLOW_COL if is_sel else GROUND_COL
                ol   = YELLOW_COL if is_sel else GROUND_COL
                ow   = 3 if is_sel else 1
            elif dead:
                r, fill, ol, ow = 4, "#252530", "", 0
            elif is_sel:
                r, fill, ol, ow = 9, YELLOW_COL, YELLOW_COL, 2
            else:
                r, fill, ol, ow = 5, "#aaaacc", "", 0

            tag = f"node_{nid}"
            self.canvas.create_oval(x - r, y - r, x + r, y + r,
                                    fill=fill, outline=ol, width=ow,
                                    tags=tag)
            self.canvas.tag_raise(tag)

            if self.mode == "build" and not dead:
                self.canvas.tag_bind(
                    tag, "<Button-1>",
                    lambda e, n=nid: self._on_node_click(n, e))
                self.canvas.tag_bind(
                    tag, "<Enter>",
                    lambda e: self.canvas.config(cursor="hand2"))
                self.canvas.tag_bind(
                    tag, "<Leave>",
                    lambda e: self.canvas.config(cursor=""))

        if self.mode == "build":
            if self.sel is not None:
                who = "ground" if self.sel == 0 else f"node {self.sel}"
                self.info_lbl.config(
                    fg=YELLOW_COL,
                    text=f"✔ Selected: {who}  —  click  + Blue  or  + Red  (or B / R)")
            else:
                self.info_lbl.config(
                    fg=DIM,
                    text="Click ground or any node to select  |  Click edge to delete")

    # ── event handlers ─────────────────────────────────────────

    def _on_node_click(self, nid: int, event):
        if self.mode != "build":
            return "break"
        self.sel = None if self.sel == nid else nid
        self._draw()
        return "break"

    def _on_edge_click(self, nid: int, event):
        if self.mode != "build":
            return "break"
        self._delete_edge(nid)
        return "break"

    def _canvas_bg_click(self, event):
        if self.mode != "build":
            return
        items = self.canvas.find_overlapping(
            event.x - 3, event.y - 3, event.x + 3, event.y + 3)
        for item in items:
            tags = self.canvas.gettags(item)
            if any(t.startswith("node_") or t.startswith("edge_") for t in tags):
                return
        self.sel = None
        self._draw()

    # ── solve mode ─────────────────────────────────────────────

    def _start_solve(self):
        if len(self.nodes) <= 1:
            self._log_clear()
            self._emit("Tree is empty — add some edges first.\n", "dim")
            return

        self.mode = "solve"
        self.mode_lbl.config(text="[ SOLVE ]", fg=GREEN_COL)
        self.sel = None
        self.solve_btn.config(state=tk.DISABLED)
        self.next_btn.config(state=tk.NORMAL)
        self.back_btn.config(state=tk.NORMAL)
        self.btn_blue.config(state=tk.DISABLED)
        self.btn_red.config(state=tk.DISABLED)

        self.steps, self.memo = solve_with_steps(self.nodes)
        self.step_i = 0

        self._log_clear()
        self._emit("═" * 40 + "\n", "dim")
        self._emit("   STEP-BY-STEP  { L | R }  SOLVER\n", "hdr")
        self._emit("═" * 40 + "\n\n", "dim")
        self._emit("Press  Next Step  (or Enter / Space)\n\n", "dim")
        self._emit(f"Total steps: {len(self.steps)}\n", "dim")
        self.ctr_lbl.config(text=f"0 / {len(self.steps)}")
        self._update_value_display(None, None, None)
        self._draw()

    def _next_step(self):
        if self.step_i >= len(self.steps):
            return
        step = self.steps[self.step_i]
        self.step_i += 1
        self.ctr_lbl.config(text=f"{self.step_i} / {len(self.steps)}")
        ind = "  " * step.depth

        if step.kind == "enter":
            self._emit("\n" + "─" * 40 + "\n", "dim")
            if step.depth == 0:
                self._emit(f"{ind}▶ Computing full position\n", "hdr")
            else:
                chlist = sorted(step.chopped)
                desc   = f"edges {chlist} removed" if chlist else "nothing removed"
                self._emit(f"{ind}↳ Sub-position  ({desc})\n", "dim")
            if step.live_edges:
                descs = []
                for e in step.live_edges:
                    col = "Blue" if self.nodes[e]["color"] == "B" else "Red"
                    descs.append(f"{col}#{e}")
                self._emit(f"{ind}  Live edges: {', '.join(descs)}\n", "dim")
            else:
                self._emit(f"{ind}  No live edges → value = 0\n", "dim")
            self._draw(highlight_chopped=set(step.chopped))

        elif step.kind == "result":
            if step.is_empty:
                self._emit(f"{ind}  Empty position  →  value = ", "dim")
                self._emit("0\n", "green")
                self._draw(highlight_chopped=set(step.chopped))
                return

            # Left options
            self._emit(f"\n{ind}  ┌─ Left's options  (Blue chops):\n", "blue")
            if step.left_results:
                for lbl, _, v in step.left_results:
                    self._emit(f"{ind}  │  Chop {lbl}  →  ", "blue")
                    self._emit(f"{format_val(v)}\n", "green")
            else:
                self._emit(f"{ind}  │  (none — no blue edges)\n", "dim")

            # Right options
            self._emit(f"{ind}  ├─ Right's options  (Red chops):\n", "red")
            if step.right_results:
                for lbl, _, v in step.right_results:
                    self._emit(f"{ind}  │  Chop {lbl}  →  ", "red")
                    self._emit(f"{format_val(v)}\n", "green")
            else:
                self._emit(f"{ind}  │  (none — no red edges)\n", "dim")

            # Best options
            self._emit(f"\n{ind}  ├─ Best Left  option  (max L) = ", "blue")
            if step.best_l is not None:
                self._emit(f"{format_val(step.best_l)}\n", "blue")
            else:
                self._emit("−∞  (Left has no moves)\n", "dim")

            self._emit(f"{ind}  ├─ Best Right option  (min R) = ", "red")
            if step.best_r is not None:
                self._emit(f"{format_val(step.best_r)}\n", "red")
            else:
                self._emit("+∞  (Right has no moves)\n", "dim")

            # { L | R }
            l_s = format_val(step.best_l) if step.best_l is not None else "−∞"
            r_s = format_val(step.best_r) if step.best_r is not None else "+∞"
            self._emit(f"\n{ind}  ├─ Game  =  ", "dim")
            self._emit(f"{{ {l_s} | {r_s} }}\n", "hdr")
            self._emit(
                f"{ind}  │   Simplest in  ({l_s}, {r_s})  =  ", "dim")
            self._emit(f"{format_val(step.value)}\n", "green")

            # Temperature and mean (only show for depth=0 result or
            # any result if both sides have moves)
            if not step.is_empty and step.best_l is not None and step.best_r is not None:
                mean = step.mean
                temp = step.temp
                self._emit(f"\n{ind}  ├─ Mean value  = ", "dim")
                self._emit(f"({l_s} + {r_s}) / 2  =  ", "dim")
                self._emit(f"{format_val(mean)}\n", "orange")
                self._emit(f"{ind}  ├─ Temperature = ", "dim")
                self._emit(f"({r_s} − {l_s}) / 2  =  ", "dim")
                self._emit(f"{format_val(temp)}\n", "purple")

            if step.depth == 0:
                self._emit("\n" + "═" * 40 + "\n", "dim")
                self._emit(f"  FINAL VALUE       =  {format_val(step.value)}\n",
                           "result")
                if step.mean is not None and step.best_l is not None and step.best_r is not None:
                    self._emit(f"  MEAN VALUE        =  {format_val(step.mean)}\n",
                               "orange")
                    self._emit(f"  TEMPERATURE       =  {format_val(step.temp)}\n",
                               "purple")
                elif step.best_l is None or step.best_r is None:
                    self._emit(f"  TEMPERATURE       =  ∞  (one player has no moves)\n",
                               "purple")
                self._emit("═" * 40 + "\n", "dim")
                self.next_btn.config(state=tk.DISABLED)
                self.ctr_lbl.config(text="Done!")
                # Update the value panel
                self._update_value_display(step.value, step.mean, step.temp)

            self._draw(highlight_chopped=set(step.chopped))

    def _back_to_build(self):
        self._reset_build()

    # ── log helpers ────────────────────────────────────────────

    def _log_clear(self):
        self.log.config(state=tk.NORMAL)
        self.log.delete("1.0", tk.END)
        self.log.config(state=tk.DISABLED)

    def _emit(self, text: str, tag: str | None = None):
        self.log.config(state=tk.NORMAL)
        if tag:
            self.log.insert(tk.END, text, tag)
        else:
            self.log.insert(tk.END, text)
        self.log.see(tk.END)
        self.log.config(state=tk.DISABLED)


# ============================================================
# Entry point
# ============================================================

if __name__ == "__main__":
    app = HackenbushSolver()
    app.mainloop()