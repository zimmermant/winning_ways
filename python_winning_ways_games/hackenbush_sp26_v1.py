"""
Red-Blue Hackenbush Tree Visualizer
====================================
Requires Python 3.x with tkinter (standard library).
Run with: python hackenbush.py

Controls:
  - Click an edge to chop it (and anything above it falls)
  - Click a node to select it, then press B or R to add a branch
  - Press ESC to deselect
  - Buttons: Reset Chops, Clear Tree, load presets
"""

import tkinter as tk
from tkinter import font as tkfont
from math import gcd
from fractions import Fraction


# ---------------------------------------------------------------------------
# Game value computation
# ---------------------------------------------------------------------------

def compute_game_value(nodes: dict) -> Fraction:
    """
    Recursively compute the surreal number value of a Hackenbush tree
    using the {L | R} definition and the simplicity rule.

    nodes: dict of id -> {"color": "B"|"R"|None, "parent": id|None, "children": [id]}
    Ground node has id=0, color=None, parent=None.
    """
    edges = [
        {"id": nid, "color": n["color"], "frm": n["parent"], "to": nid}
        for nid, n in nodes.items()
        if n["parent"] is not None
    ]

    memo: dict[frozenset, Fraction] = {}

    def get_connected(edge_set: frozenset) -> set:
        connected = {0}
        changed = True
        while changed:
            changed = False
            for e in edges:
                if e["id"] not in edge_set:
                    continue
                if e["frm"] in connected and e["to"] not in connected:
                    connected.add(e["to"])
                    changed = True
        return connected

    def chop(edge_set: frozenset, edge_id: int) -> frozenset:
        new_set = edge_set - {edge_id}
        connected = get_connected(new_set)
        # Remove any edges whose endpoints are disconnected from ground
        new_set = frozenset(
            e["id"] for e in edges
            if e["id"] in new_set and e["frm"] in connected and e["to"] in connected
        )
        return new_set

    def game_value(edge_set: frozenset) -> Fraction:
        if edge_set in memo:
            return memo[edge_set]

        blue = [e for e in edges if e["id"] in edge_set and e["color"] == "B"]
        red  = [e for e in edges if e["id"] in edge_set and e["color"] == "R"]

        if not blue and not red:
            memo[edge_set] = Fraction(0)
            return Fraction(0)

        left_opts  = [game_value(chop(edge_set, e["id"])) for e in blue]
        right_opts = [game_value(chop(edge_set, e["id"])) for e in red]

        max_r = max(right_opts) if right_opts else None
        min_l = min(left_opts)  if left_opts  else None

        val = simplest_between(max_r, min_l)
        memo[edge_set] = val
        return val

    all_edges = frozenset(e["id"] for e in edges)
    return game_value(all_edges)


def simplest_between(lo, hi) -> Fraction:
    """
    Return the simplest (smallest denominator) dyadic rational strictly
    between lo and hi. lo=None means -infinity, hi=None means +infinity.
    """
    lo_f = lo if lo is not None else None
    hi_f = hi if hi is not None else None

    # 0 in range?
    if (lo_f is None or lo_f < 0) and (hi_f is None or hi_f > 0):
        return Fraction(0)

    # Search integers first, then dyadic rationals with increasing denominator
    den = 1
    while den <= 1024:
        # Range of numerators
        if lo_f is None:
            num_lo = int(hi_f * den) - 2 * den  # some sufficiently small start
        else:
            num_lo = int(lo_f * den) + 1

        if hi_f is None:
            num_hi = num_lo + 2 * den
        else:
            num_hi = int(hi_f * den) + 1

        for num in range(num_lo, num_hi + 1):
            v = Fraction(num, den)
            lo_ok = (lo_f is None) or (v > Fraction(lo_f))
            hi_ok = (hi_f is None) or (v < Fraction(hi_f))
            if lo_ok and hi_ok:
                return v
        den *= 2

    # Fallback
    if lo_f is None:
        return Fraction(hi_f) - 1
    if hi_f is None:
        return Fraction(lo_f) + 1
    return Fraction(lo_f + hi_f) / 2


def format_value(v: Fraction) -> str:
    if v.denominator == 1:
        return str(v.numerator)
    return f"{v.numerator}/{v.denominator}"


# ---------------------------------------------------------------------------
# Tree layout
# ---------------------------------------------------------------------------

GROUND_Y = 360
LEVEL_H  = 80
SPREAD   = 48   # horizontal spread per unit width


def subtree_width(nodes: dict, nid: int) -> int:
    children = nodes[nid]["children"]
    if not children:
        return 1
    return sum(subtree_width(nodes, c) for c in children)


def layout(nodes: dict, canvas_w: int = 560) -> dict:
    """Returns {node_id: (x, y)}"""
    pos = {0: (canvas_w // 2, GROUND_Y)}

    def assign(nid, cx, cy):
        children = nodes[nid]["children"]
        if not children:
            return
        widths = [subtree_width(nodes, c) for c in children]
        total  = sum(widths)
        start_x = cx - (total - 1) * SPREAD / 2
        for c, w in zip(children, widths):
            child_x = start_x + (w - 1) * SPREAD / 2
            pos[c] = (child_x, cy - LEVEL_H)
            assign(c, child_x, cy - LEVEL_H)
            start_x += w * SPREAD

    assign(0, canvas_w // 2, GROUND_Y)
    return pos


# ---------------------------------------------------------------------------
# Preset trees
# ---------------------------------------------------------------------------

def make_tree(*edges):
    """
    edges: list of (parent_id, color) in order.
    Assigns ids 1, 2, 3, ... automatically.
    Returns (nodes_dict, next_id).
    """
    nodes = {0: {"color": None, "parent": None, "children": []}}
    for nid, (parent, color) in enumerate(edges, start=1):
        nodes[parent]["children"].append(nid)
        nodes[nid] = {"color": color, "parent": parent, "children": []}
    return nodes, len(edges) + 1


PRESETS = [
    ("B stalk (+1)",          make_tree((0,"B"))),
    ("R stalk (−1)",          make_tree((0,"R"))),
    ("B+R side by side (0)",  make_tree((0,"B"), (0,"R"))),
    ("B-R string (½)",        make_tree((0,"B"), (1,"R"))),
    ("B-B string (2)",        make_tree((0,"B"), (1,"B"))),
    ("B-R-B string (¾)",      make_tree((0,"B"), (1,"R"), (2,"B"))),
    ("Fork: B with R,B kids", make_tree((0,"B"), (1,"R"), (1,"B"))),
]


# ---------------------------------------------------------------------------
# GUI
# ---------------------------------------------------------------------------

BLUE_COL   = "#4fc3f7"
RED_COL    = "#ef5350"
GROUND_COL = "#4a7a50"
BG         = "#0c150d"
FG         = "#b8f0c0"
DIM        = "#4a6a4e"
PANEL_BG   = "#0e1a10"
BORDER     = "#1e3a22"

EDGE_W       = 5
HIT_W        = 18   # invisible hit-target width


class HackenbushApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Red-Blue Hackenbush Tree Visualizer")
        self.configure(bg=BG)
        self.resizable(False, False)

        self.canvas_w = 560
        self.canvas_h = GROUND_Y + 60

        # Tree state
        self.nodes: dict  = {}
        self.next_id: int = 1
        self.chopped: set = set()
        self.selected: int | None = None   # node selected for adding branch

        self._build_ui()
        self._load_preset(PRESETS[3][1])  # default: B-R string (pass tree_data, not the full preset tuple)

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        # Title
        title_f = tkfont.Font(family="Courier", size=16, weight="bold")
        tk.Label(self, text="RED-BLUE HACKENBUSH", font=title_f,
                 bg=BG, fg=FG).pack(pady=(18, 2))
        tk.Label(self, text="INTERACTIVE TREE CALCULATOR",
                 font=("Courier", 9), bg=BG, fg=DIM).pack()

        # Value display
        self.val_var = tk.StringVar(value="0")
        val_f = tkfont.Font(family="Courier", size=28, weight="bold")
        val_frame = tk.Frame(self, bg=BG)
        val_frame.pack(pady=8)
        tk.Label(val_frame, text="Value = ", font=("Courier", 13),
                 bg=BG, fg=DIM).pack(side=tk.LEFT)
        tk.Label(val_frame, textvariable=self.val_var, font=val_f,
                 bg=BG, fg=FG).pack(side=tk.LEFT)

        # Canvas
        self.canvas = tk.Canvas(self, width=self.canvas_w, height=self.canvas_h,
                                bg=BG, highlightthickness=0)
        self.canvas.pack(padx=20)
        self.canvas.bind("<Button-1>", self._on_canvas_click)

        # Instruction label
        self.info_var = tk.StringVar(value="Click a node to select it, then press B or R to add a branch")
        tk.Label(self, textvariable=self.info_var, font=("Courier", 10),
                 bg=BG, fg=DIM, wraplength=520).pack(pady=4)

        # Key bindings
        self.bind("<b>", lambda e: self._add_branch("B"))
        self.bind("<r>", lambda e: self._add_branch("R"))
        self.bind("<B>", lambda e: self._add_branch("B"))
        self.bind("<R>", lambda e: self._add_branch("R"))
        self.bind("<Escape>", lambda e: self._deselect())

        # Buttons row 1: actions
        btn_frame = tk.Frame(self, bg=BG)
        btn_frame.pack(pady=6)
        for label, cmd in [
            ("Reset Chops", self._reset_chops),
            ("Clear Tree",  self._clear_tree),
        ]:
            tk.Button(btn_frame, text=label, command=cmd,
                      font=("Courier", 10), bg=PANEL_BG, fg=DIM,
                      activebackground="#1e3a22", activeforeground=FG,
                      relief="flat", padx=10, pady=4).pack(side=tk.LEFT, padx=4)

        # Buttons row 2: presets
        preset_label = tk.Label(self, text="PRESETS", font=("Courier", 9),
                                bg=BG, fg=DIM)
        preset_label.pack()
        pf = tk.Frame(self, bg=BG)
        pf.pack(pady=4)
        for name, tree_data in PRESETS:
            tk.Button(pf, text=name, command=lambda t=tree_data: self._load_preset(t),
                      font=("Courier", 9), bg=PANEL_BG, fg="#7ab87e",
                      activebackground="#1e3a22", activeforeground=FG,
                      relief="flat", padx=6, pady=3).pack(side=tk.LEFT, padx=2)

        # Legend
        leg = tk.Frame(self, bg=BG)
        leg.pack(pady=(6, 14))
        tk.Label(leg, text="■ Blue = Left's edge",  font=("Courier", 10),
                 bg=BG, fg=BLUE_COL).pack(side=tk.LEFT, padx=10)
        tk.Label(leg, text="■ Red = Right's edge", font=("Courier", 10),
                 bg=BG, fg=RED_COL).pack(side=tk.LEFT, padx=10)
        tk.Label(leg, text="Click edge to chop · Click node then B/R to extend",
                 font=("Courier", 9), bg=BG, fg=DIM).pack(side=tk.LEFT, padx=10)

    # ------------------------------------------------------------------
    # Tree management
    # ------------------------------------------------------------------

    def _load_preset(self, tree_data):
        nodes, next_id = tree_data
        # Deep copy
        self.nodes = {
            nid: {"color": n["color"], "parent": n["parent"], "children": list(n["children"])}
            for nid, n in nodes.items()
        }
        self.next_id = next_id
        self.chopped = set()
        self.selected = None
        self._refresh()

    def _reset_chops(self):
        self.chopped = set()
        self.selected = None
        self._refresh()

    def _clear_tree(self):
        self.nodes = {0: {"color": None, "parent": None, "children": []}}
        self.next_id = 1
        self.chopped = set()
        self.selected = None
        self._refresh()

    def _deselect(self):
        self.selected = None
        self._refresh()

    def _add_branch(self, color: str):
        if self.selected is None:
            return
        parent = self.selected
        # Can only add to alive nodes
        if parent != 0 and (parent in self.chopped or parent not in self._get_connected()):
            self.info_var.set("Cannot add to a chopped/disconnected node.")
            return
        nid = self.next_id
        self.next_id += 1
        self.nodes[parent]["children"].append(nid)
        self.nodes[nid] = {"color": color, "parent": parent, "children": []}
        self.selected = None
        self.chopped = set()   # reset chops when tree structure changes
        self._refresh()

    def _chop(self, node_id: int):
        """Chop an edge (node and all its descendants)."""
        stack = [node_id]
        while stack:
            cur = stack.pop()
            self.chopped.add(cur)
            stack.extend(self.nodes[cur]["children"])
        self.selected = None
        self._refresh()

    def _get_connected(self) -> set:
        connected = {0}
        changed = True
        while changed:
            changed = False
            for nid, n in self.nodes.items():
                if nid == 0 or nid in self.chopped:
                    continue
                if n["parent"] in connected and nid not in connected:
                    connected.add(nid)
                    changed = True
        return connected

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def _refresh(self):
        self.canvas.delete("all")
        pos = layout(self.nodes, self.canvas_w)
        connected = self._get_connected()

        # Ground line
        gx0, gx1 = 30, self.canvas_w - 30
        self.canvas.create_line(gx0, GROUND_Y, gx1, GROUND_Y,
                                fill=GROUND_COL, width=3)
        for i in range(20):
            x = gx0 + i * ((gx1 - gx0) // 20)
            self.canvas.create_line(x, GROUND_Y, x - 6, GROUND_Y + 10,
                                    fill="#2a4a2e", width=1)
        self.canvas.create_text(self.canvas_w // 2, GROUND_Y + 28,
                                text="ground", fill="#2a4a2e",
                                font=("Courier", 9))

        # Draw edges
        self._edge_items = {}  # node_id -> canvas item id (hit target)
        for nid, n in self.nodes.items():
            if nid == 0 or n["parent"] is None:
                continue
            x1, y1 = pos[n["parent"]]
            x2, y2 = pos[nid]
            is_chopped = nid in self.chopped
            is_alive   = not is_chopped and nid in connected
            color      = BLUE_COL if n["color"] == "B" else RED_COL

            if is_alive:
                # Glow
                self.canvas.create_line(x1, y1, x2, y2,
                                        fill=color, width=12,
                                        capstyle=tk.ROUND)
                self.canvas.create_line(x1, y1, x2, y2,
                                        fill=BG, width=6,
                                        capstyle=tk.ROUND)
                self.canvas.create_line(x1, y1, x2, y2,
                                        fill=color, width=EDGE_W,
                                        capstyle=tk.ROUND)
                # Color label
                mx, my = (x1 + x2) / 2 + 10, (y1 + y2) / 2
                self.canvas.create_text(mx, my, text=n["color"],
                                        fill=color, font=("Courier", 9))
                # Invisible hit target
                hit = self.canvas.create_line(x1, y1, x2, y2,
                                              fill="", width=HIT_W,
                                              capstyle=tk.ROUND, tags=f"edge_{nid}")
                self.canvas.tag_bind(f"edge_{nid}", "<Button-1>",
                                     lambda e, n=nid: self._on_edge_click(n))
                self.canvas.tag_bind(f"edge_{nid}", "<Enter>",
                                     lambda e, n=nid: self.canvas.config(cursor="hand2"))
                self.canvas.tag_bind(f"edge_{nid}", "<Leave>",
                                     lambda e: self.canvas.config(cursor=""))
            else:
                # Faded dashed
                self.canvas.create_line(x1, y1, x2, y2,
                                        fill="#2a2a2a", width=2,
                                        dash=(5, 4), capstyle=tk.ROUND)

        # Draw nodes
        for nid, n in self.nodes.items():
            if nid not in pos:
                continue
            x, y = pos[nid]
            is_alive = (nid == 0) or (nid not in self.chopped and nid in connected)
            is_sel   = (nid == self.selected)

            if nid == 0:
                r, fill, outline = 6, GROUND_COL, ""
            elif is_alive:
                r    = 8 if is_sel else 5
                fill = FG if is_sel else "#aaaaaa"
                outline = BLUE_COL if is_sel else ""
            else:
                r, fill, outline = 4, "#333333", ""

            ow = 2 if outline else 0
            self.canvas.create_oval(x-r, y-r, x+r, y+r,
                                    fill=fill, outline=outline, width=ow,
                                    tags=f"node_{nid}")
            if is_alive and nid != 0:
                self.canvas.tag_bind(f"node_{nid}", "<Button-1>",
                                     lambda e, n=nid: self._on_node_click(n))
                self.canvas.tag_bind(f"node_{nid}", "<Enter>",
                                     lambda e: self.canvas.config(cursor="hand2"))
                self.canvas.tag_bind(f"node_{nid}", "<Leave>",
                                     lambda e: self.canvas.config(cursor=""))

        # Ground node clickable too
        self.canvas.tag_bind("node_0", "<Button-1>",
                             lambda e: self._on_node_click(0))

        # Update value
        # Build a "live" version of nodes for value computation
        live_nodes = self._live_nodes(connected)
        val = compute_game_value(live_nodes)
        self.val_var.set(format_value(val))

    def _live_nodes(self, connected: set) -> dict:
        """Return only connected, non-chopped nodes."""
        live = {}
        for nid, n in self.nodes.items():
            if nid not in connected and nid != 0:
                continue
            live[nid] = {
                "color":    n["color"],
                "parent":   n["parent"] if (n["parent"] in connected or n["parent"] == 0) else None,
                "children": [c for c in n["children"] if c in connected]
            }
        return live

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------

    def _on_canvas_click(self, event):
        # Clicking blank canvas deselects
        self.selected = None
        self._refresh()

    def _on_edge_click(self, node_id: int):
        self._chop(node_id)

    def _on_node_click(self, node_id: int):
        if self.selected == node_id:
            self.selected = None
            self.info_var.set("Deselected.")
        else:
            self.selected = node_id
            label = "ground" if node_id == 0 else f"node {node_id}"
            self.info_var.set(f"Selected {label} — press B (blue) or R (red) to add a branch")
        self._refresh()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app = HackenbushApp()
    app.mainloop()