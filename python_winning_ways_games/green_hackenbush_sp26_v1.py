"""
Green Hackenbush  —  Sprague-Grundy Solver
==========================================
An impartial combinatorial game.  Both players may remove any edge.
After removal, edges/nodes disconnected from the ground fall away.
Normal play convention: last player to move wins.

Sprague-Grundy theory applies: Grundy value 0 => second player wins,
any nonzero Grundy value => first player wins.

Controls (Play mode):
  - Hover an edge to preview its removal (highlight)
  - Click an edge to make a move (removes it + cascade)
  - Sidebar shows Grundy value, optimal move analysis, successors

Controls (Edit mode):
  - Click on ground line => add a ground node
  - Click on empty canvas area => add a floating node
  - Click-drag between two nodes => add an edge
  - Right-click a node => delete it and its edges
  - "Clear" button resets to empty graph

Requires Python 3.x with tkinter (standard library).
Run with: python green_hackenbush_sp26_v1.py
"""

import tkinter as tk
from tkinter import ttk
from functools import lru_cache
import math


# ============================================================
# Sprague-Grundy core  (pure functions, hashable state)
# ============================================================

def canonical(edges: tuple) -> tuple:
    """
    Given a tuple of (a, b) edge pairs, remove edges disconnected from
    node 0 (the ground), then BFS-renumber nodes so the result is a
    canonical, stable key.

    Returns a sorted tuple of (min, max) edge pairs.
    """
    if not edges:
        return ()

    # Build adjacency list
    adj: dict[int, set] = {}
    for a, b in edges:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)

    # BFS from ground node 0 to find reachable nodes
    visited: set = {0}
    queue: list = [0]
    while queue:
        n = queue.pop()
        for m in adj.get(n, set()):
            if m not in visited:
                visited.add(m)
                queue.append(m)

    # Keep only edges whose both endpoints are reachable from ground
    live = [(a, b) for a, b in edges if a in visited and b in visited]
    if not live:
        return ()

    # BFS-order renumbering so node 0 stays 0 and the rest are
    # assigned in a deterministic breadth-first order
    order: list = [0]
    seen: set = {0}
    queue = [0]
    while queue:
        n = queue.pop(0)
        for m in sorted(adj.get(n, set())):
            if m not in seen and m in visited:
                seen.add(m)
                order.append(m)
                queue.append(m)

    remap = {old: new for new, old in enumerate(order)}
    new_edges = tuple(sorted(
        (min(remap[a], remap[b]), max(remap[a], remap[b]))
        for a, b in live
        if a in remap and b in remap
    ))
    return new_edges


def get_moves(state: tuple) -> list:
    """
    Return a list of canonical successor states reachable by removing
    any single edge from *state*.
    """
    moves: set = set()
    for i in range(len(state)):
        rest = state[:i] + state[i + 1:]
        moves.add(canonical(rest))
    return list(moves)


@lru_cache(maxsize=None)
def grundy(state: tuple) -> int:
    """
    Compute the Sprague-Grundy value (nimber) of *state* via mex of
    all successor Grundy values.  Uses memoisation for efficiency.
    """
    child_g = {grundy(m) for m in get_moves(state)}
    g = 0
    while g in child_g:
        g += 1
    return g


def who_wins(state: tuple) -> str:
    g = grundy(state)
    if g != 0:
        return f"First player wins  (Grundy = {g})"
    return "Second player wins  (Grundy = 0)"


# ============================================================
# Headless tests  (run before GUI starts)
# ============================================================

def _run_tests() -> None:
    assert grundy(()) == 0,                                      "empty"
    assert grundy(((0, 1),)) == 1,                               "stalk 1"
    assert grundy(((0, 1), (1, 2))) == 2,                        "stalk 2"
    assert grundy(((0, 1), (1, 2), (2, 3))) == 3,                "stalk 3"
    assert grundy(((0, 1), (1, 2), (2, 3), (3, 4))) == 4,        "stalk 4"

    s22 = canonical(((0, 1), (1, 2), (0, 3), (3, 4)))
    assert grundy(s22) == 0,   f"2+2 stalks: expected 0, got {grundy(s22)}"

    s23 = canonical(((0, 1), (1, 2), (0, 3), (3, 4), (4, 5)))
    assert grundy(s23) == 1,   f"2+3 stalks: expected 1, got {grundy(s23)}"

    s123 = canonical(((0, 1), (0, 2), (2, 3), (0, 4), (4, 5), (5, 6)))
    assert grundy(s123) == 0,  f"1+2+3 stalks: expected 0, got {grundy(s123)}"

    print("All Green Hackenbush tests passed.")


# ============================================================
# Presets  (labels reflect computed Grundy values)
# ============================================================
#
# NOTE — Y-shape entry:
#   ((0,1),(1,2),(1,3),(1,4)) has node 1 with THREE branches (2,3,4).
#   Grundy = 2 by direct computation (NOT 1).
#   The "G=1" case from the Colon-Principle discussion in the spec
#   uses only TWO branches: ((0,1),(1,2),(1,3)).
#
PRESETS = [
    ("Bamboo: length 1   (G=1)",          ((0, 1),)),
    ("Bamboo: length 2   (G=2)",          ((0, 1), (1, 2))),
    ("Bamboo: length 3   (G=3)",          ((0, 1), (1, 2), (2, 3))),
    ("Bamboo: length 4   (G=4)",          ((0, 1), (1, 2), (2, 3), (3, 4))),
    ("Two stalks: 2+2    (G=0, P2 wins)", ((0, 1), (1, 2), (0, 3), (3, 4))),
    ("Two stalks: 2+3    (G=1)",          ((0, 1), (1, 2), (0, 3), (3, 4), (4, 5))),
    ("Three stalks: 1+2+3 (G=0)",         ((0, 1), (0, 2), (2, 3), (0, 4), (4, 5), (5, 6))),
    ("Y-shape: 3 branches (G=2)",         ((0, 1), (1, 2), (1, 3), (1, 4))),
    ("Star: ground+3 leaves (G=1)",       ((0, 1), (0, 2), (0, 3))),
    ("Star: ground+4 leaves (G=0)",       ((0, 1), (0, 2), (0, 3), (0, 4))),
]


# ============================================================
# Layout helpers
# ============================================================

CANVAS_W  = 600
CANVAS_H  = 500
GROUND_Y  = 440   # y-coordinate of the ground line
NODE_R    = 10    # node circle radius
LEVEL_H   = 70    # vertical spacing between tree levels

BG        = "#0d0d1a"
PANEL_BG  = "#12121f"
BORDER    = "#252540"
FG        = "#e8e8ff"
DIM       = "#666699"
GREEN_COL = "#69f0ae"
YELLOW_COL= "#ffd740"
ORANGE_COL= "#ffab40"
RED_COL   = "#ef5350"
BLUE_COL  = "#4fc3f7"
GROUND_COL= "#8b6914"   # brown for the ground line


def _build_adjacency(edges):
    adj = {}
    for a, b in edges:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    return adj


def _layout_preset(edges: tuple) -> dict:
    """
    Produce {node_id: (x, y)} positions for a preset state.

    Strategy:
      - Collect all nodes from ground (BFS).
      - Ground node 0 sits at (CANVAS_W//2, GROUND_Y); if there are
        multiple direct ground-connected nodes, space them horizontally.
      - A simple recursive subtree-width layout places each node above
        its parent.
    """
    if not edges:
        return {0: (CANVAS_W // 2, GROUND_Y)}

    adj = _build_adjacency(edges)

    # BFS from 0 to build parent map and level map
    parent_map: dict = {0: None}
    children_map: dict = {0: []}
    level_map: dict = {0: 0}
    queue = [0]
    visited = {0}
    # Use a deterministic BFS ordering
    while queue:
        n = queue.pop(0)
        children_map.setdefault(n, [])
        for m in sorted(adj.get(n, [])):
            if m not in visited:
                visited.add(m)
                parent_map[m] = n
                level_map[m] = level_map[n] + 1
                children_map[n].append(m)
                children_map.setdefault(m, [])
                queue.append(m)

    # Compute subtree widths (number of leaves)
    def subtree_width(nid):
        ch = children_map.get(nid, [])
        if not ch:
            return 1
        return sum(subtree_width(c) for c in ch)

    SPREAD = 60   # horizontal spacing between leaf positions

    pos = {}

    def assign(nid, cx, cy):
        pos[nid] = (cx, cy)
        ch = children_map.get(nid, [])
        if not ch:
            return
        ws    = [subtree_width(c) for c in ch]
        total = sum(ws)
        sx    = cx - (total - 1) * SPREAD / 2
        for c, w in zip(ch, ws):
            px = sx + (w - 1) * SPREAD / 2
            assign(c, px, cy - LEVEL_H)
            sx += w * SPREAD

    assign(0, CANVAS_W // 2, GROUND_Y)
    return pos


# ============================================================
# Application
# ============================================================

class GreenHackenbushApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Green Hackenbush  —  Sprague-Grundy Solver")
        self.configure(bg=BG)
        self.resizable(True, True)

        # ── game state ───────────────────────────────────────
        self.state: tuple = ()           # canonical edge tuple
        self.node_pos: dict = {}         # {node_id: (x, y)}
        self.hover_edge = None           # index into self.state or None
        self.move_count: int = 0         # whose turn (0 = first, 1 = second)

        # ── edit-mode state ──────────────────────────────────
        self.edit_mode: bool = False
        self.drag_start_node = None      # node being dragged from
        self.drag_line_id = None         # canvas item id of drag rubber-band
        self._next_node_id: int = 1      # counter for new nodes in edit mode

        self._build_ui()
        self._load_preset(0)

    # ── UI construction ──────────────────────────────────────────

    def _build_ui(self):
        # Title bar
        top = tk.Frame(self, bg=BG)
        top.pack(fill=tk.X, padx=16, pady=(12, 0))
        tk.Label(top, text="GREEN HACKENBUSH  —  SPRAGUE-GRUNDY SOLVER",
                 font=("Courier", 13, "bold"), bg=BG, fg=FG).pack(side=tk.LEFT)

        # Mode indicator
        self.mode_lbl = tk.Label(top, text="[ PLAY ]",
                                 font=("Courier", 10), bg=BG, fg=GREEN_COL)
        self.mode_lbl.pack(side=tk.LEFT, padx=14)

        # Preset row
        pf = tk.Frame(self, bg=BG)
        pf.pack(fill=tk.X, padx=16, pady=4)
        tk.Label(pf, text="Preset:", font=("Courier", 9),
                 bg=BG, fg=DIM).pack(side=tk.LEFT, padx=(0, 6))

        self.preset_var = tk.StringVar(value=PRESETS[0][0])
        preset_names = [p[0] for p in PRESETS]
        self.preset_menu = ttk.Combobox(
            pf, textvariable=self.preset_var,
            values=preset_names, width=38, state="readonly",
            font=("Courier", 9)
        )
        self.preset_menu.pack(side=tk.LEFT, padx=4)
        self.preset_menu.bind("<<ComboboxSelected>>", self._on_preset_select)

        tk.Button(pf, text="Load", command=self._on_preset_load,
                  font=("Courier", 9), bg=PANEL_BG, fg=GREEN_COL,
                  activebackground=BORDER, activeforeground=FG,
                  relief="flat", padx=8, pady=2).pack(side=tk.LEFT, padx=4)

        # Main pane: canvas (left) + sidebar (right)
        main = tk.Frame(self, bg=BG)
        main.pack(fill=tk.BOTH, expand=True, padx=16, pady=6)

        # ── canvas panel ─────────────────────────────────────
        cf = tk.Frame(main, bg=PANEL_BG,
                      highlightbackground=BORDER, highlightthickness=1)
        cf.pack(side=tk.LEFT, fill=tk.BOTH)

        self.canvas = tk.Canvas(cf, width=CANVAS_W, height=CANVAS_H,
                                bg="white", highlightthickness=0)
        self.canvas.pack()

        # Canvas event bindings
        self.canvas.bind("<Motion>",         self._on_mouse_move)
        self.canvas.bind("<Button-1>",       self._on_left_click)
        self.canvas.bind("<Button-3>",       self._on_right_click)
        self.canvas.bind("<ButtonPress-1>",  self._on_drag_start)
        self.canvas.bind("<B1-Motion>",      self._on_drag_motion)
        self.canvas.bind("<ButtonRelease-1>",self._on_drag_end)

        # Status label under canvas
        self.status_lbl = tk.Label(cf, text="",
                                   font=("Courier", 9),
                                   bg=PANEL_BG, fg=DIM,
                                   wraplength=CANVAS_W - 10)
        self.status_lbl.pack(pady=3)

        # Canvas control buttons
        btn_row = tk.Frame(cf, bg=PANEL_BG)
        btn_row.pack(pady=(0, 8))

        self.edit_btn = tk.Button(
            btn_row, text="Edit Mode",
            command=self._toggle_edit_mode,
            font=("Courier", 9, "bold"),
            bg=PANEL_BG, fg=YELLOW_COL,
            activebackground=BORDER, activeforeground=FG,
            relief="flat", padx=8, pady=3)
        self.edit_btn.pack(side=tk.LEFT, padx=4)

        tk.Button(btn_row, text="Reset",
                  command=self._reset_game,
                  font=("Courier", 9), bg=PANEL_BG, fg=DIM,
                  activebackground=BORDER, activeforeground=FG,
                  relief="flat", padx=8, pady=3).pack(side=tk.LEFT, padx=4)

        tk.Button(btn_row, text="Clear",
                  command=self._clear_board,
                  font=("Courier", 9), bg=PANEL_BG, fg=RED_COL,
                  activebackground=BORDER, activeforeground=FG,
                  relief="flat", padx=8, pady=3).pack(side=tk.LEFT, padx=4)

        # ── sidebar panel ─────────────────────────────────────
        sf = tk.Frame(main, bg=PANEL_BG,
                      highlightbackground=BORDER, highlightthickness=1,
                      width=320)
        sf.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 0))
        sf.pack_propagate(False)

        tk.Label(sf, text="ANALYSIS",
                 font=("Courier", 11, "bold"),
                 bg=PANEL_BG, fg=DIM).pack(pady=(10, 2))

        # Turn indicator
        self.turn_lbl = tk.Label(sf, text="",
                                 font=("Courier", 12, "bold"),
                                 bg=PANEL_BG, fg=GREEN_COL)
        self.turn_lbl.pack(pady=(0, 4))

        # Grundy value display
        gf = tk.Frame(sf, bg="#0a0a14",
                      highlightbackground=BORDER, highlightthickness=1)
        gf.pack(fill=tk.X, padx=10, pady=4)

        grow = tk.Frame(gf, bg="#0a0a14")
        grow.pack(fill=tk.X, padx=10, pady=8)
        tk.Label(grow, text="Grundy:", font=("Courier", 9),
                 bg="#0a0a14", fg=DIM).pack(side=tk.LEFT)
        self.grundy_lbl = tk.Label(grow, text="—",
                                   font=("Courier", 20, "bold"),
                                   bg="#0a0a14", fg=YELLOW_COL)
        self.grundy_lbl.pack(side=tk.LEFT, padx=(8, 20))

        self.winner_lbl = tk.Label(gf, text="",
                                   font=("Courier", 10, "bold"),
                                   bg="#0a0a14", fg=GREEN_COL)
        self.winner_lbl.pack(pady=(0, 8))

        # State display
        tk.Label(sf, text="Current state (edges):",
                 font=("Courier", 8), bg=PANEL_BG, fg=DIM).pack(
            anchor="w", padx=12, pady=(6, 0))
        self.state_lbl = tk.Label(sf, text="",
                                  font=("Courier", 8),
                                  bg=PANEL_BG, fg=FG,
                                  wraplength=295, justify=tk.LEFT)
        self.state_lbl.pack(anchor="w", padx=12)

        # Successors list
        tk.Label(sf, text="Successors (click edge on canvas to move):",
                 font=("Courier", 8), bg=PANEL_BG, fg=DIM).pack(
            anchor="w", padx=12, pady=(8, 0))

        list_frame = tk.Frame(sf, bg=PANEL_BG)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)

        scrollbar = tk.Scrollbar(list_frame, orient=tk.VERTICAL,
                                 bg=PANEL_BG)
        self.succ_list = tk.Text(
            list_frame, width=36, height=18,
            bg="#080810", fg=FG,
            font=("Courier", 9),
            relief="flat", wrap=tk.WORD,
            state=tk.DISABLED, padx=6, pady=6,
            yscrollcommand=scrollbar.set
        )
        scrollbar.config(command=self.succ_list.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.succ_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.succ_list.tag_config("opt",  foreground=GREEN_COL,
                                  font=("Courier", 9, "bold"))
        self.succ_list.tag_config("dim",  foreground=DIM)
        self.succ_list.tag_config("hdr",  foreground=YELLOW_COL,
                                  font=("Courier", 9, "bold"))
        self.succ_list.tag_config("zero", foreground=ORANGE_COL)

        # Edit-mode hint
        self.edit_hint_lbl = tk.Label(sf, text="",
                                      font=("Courier", 8),
                                      bg=PANEL_BG, fg=YELLOW_COL,
                                      wraplength=295, justify=tk.LEFT)
        self.edit_hint_lbl.pack(anchor="w", padx=12, pady=(4, 8))

    # ── preset management ────────────────────────────────────────

    def _on_preset_select(self, _event=None):
        pass  # selection handled on Load click

    def _on_preset_load(self, _event=None):
        idx = self.preset_menu.current()
        if idx >= 0:
            self._load_preset(idx)

    def _load_preset(self, idx: int):
        _, raw_edges = PRESETS[idx]
        state = canonical(raw_edges)
        pos = _layout_preset(state)
        self.state = state
        self.node_pos = pos
        self.move_count = 0
        self.hover_edge = None
        self.edit_mode = False
        self._update_edit_mode_ui()
        self._refresh()

    # ── edit mode ────────────────────────────────────────────────

    def _toggle_edit_mode(self):
        self.edit_mode = not self.edit_mode
        self.drag_start_node = None
        if self.drag_line_id:
            self.canvas.delete(self.drag_line_id)
            self.drag_line_id = None
        self._update_edit_mode_ui()
        self._draw()

    def _update_edit_mode_ui(self):
        if self.edit_mode:
            self.edit_btn.config(fg=ORANGE_COL)
            self.mode_lbl.config(text="[ EDIT ]", fg=YELLOW_COL)
            self.edit_hint_lbl.config(
                text="EDIT: click ground line = add ground node | "
                     "click canvas = add node | drag node->node = add edge | "
                     "right-click node = delete")
        else:
            self.edit_btn.config(fg=YELLOW_COL)
            self.mode_lbl.config(text="[ PLAY ]", fg=GREEN_COL)
            self.edit_hint_lbl.config(text="")

    def _clear_board(self):
        self.state = ()
        self.node_pos = {0: (CANVAS_W // 2, GROUND_Y)}
        self._next_node_id = 1
        self.move_count = 0
        self.hover_edge = None
        self._refresh()

    def _reset_game(self):
        """Re-load the currently selected preset."""
        idx = self.preset_menu.current()
        if idx >= 0:
            self._load_preset(idx)

    # ── node helpers (edit mode) ──────────────────────────────────

    def _node_at(self, x, y, radius=None) -> int | None:
        """Return the id of the node closest to (x, y) within radius, or None."""
        if radius is None:
            radius = NODE_R + 6
        best, best_d = None, radius * radius
        for nid, (nx, ny) in self.node_pos.items():
            d = (x - nx) ** 2 + (y - ny) ** 2
            if d <= best_d:
                best, best_d = nid, d
        return best

    def _edge_at(self, x, y, tol=6) -> int | None:
        """
        Return the index into self.state of the edge closest to (x, y),
        within tolerance *tol* pixels, or None.
        """
        best_i, best_d = None, tol + 1
        for i, (a, b) in enumerate(self.state):
            if a not in self.node_pos or b not in self.node_pos:
                continue
            ax, ay = self.node_pos[a]
            bx, by = self.node_pos[b]
            # distance from point to segment
            dx, dy = bx - ax, by - ay
            seg_len2 = dx * dx + dy * dy
            if seg_len2 == 0:
                d = math.hypot(x - ax, y - ay)
            else:
                t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / seg_len2))
                px, py = ax + t * dx, ay + t * dy
                d = math.hypot(x - px, y - py)
            if d < best_d:
                best_i, best_d = i, d
        return best_i

    # ── canvas event handlers ────────────────────────────────────

    def _on_mouse_move(self, event):
        if self.edit_mode:
            return
        ei = self._edge_at(event.x, event.y)
        if ei != self.hover_edge:
            self.hover_edge = ei
            self._draw()
            if ei is not None:
                a, b = self.state[ei]
                self.status_lbl.config(
                    text=f"Hover: edge ({a},{b}) — click to remove")
            else:
                self.status_lbl.config(text="")

    def _on_left_click(self, event):
        if self.edit_mode:
            self._edit_left_click(event)
            return
        # Play mode: click an edge to remove it
        ei = self._edge_at(event.x, event.y)
        if ei is not None:
            self._make_move(ei)

    def _on_right_click(self, event):
        if not self.edit_mode:
            return
        nid = self._node_at(event.x, event.y)
        if nid is not None and nid != 0:
            self._delete_node(nid)

    def _on_drag_start(self, event):
        if not self.edit_mode:
            return
        nid = self._node_at(event.x, event.y)
        if nid is not None:
            self.drag_start_node = nid

    def _on_drag_motion(self, event):
        if not self.edit_mode or self.drag_start_node is None:
            return
        if self.drag_line_id:
            self.canvas.delete(self.drag_line_id)
        sx, sy = self.node_pos[self.drag_start_node]
        self.drag_line_id = self.canvas.create_line(
            sx, sy, event.x, event.y,
            fill=YELLOW_COL, width=2, dash=(4, 4))

    def _on_drag_end(self, event):
        if not self.edit_mode:
            return
        if self.drag_line_id:
            self.canvas.delete(self.drag_line_id)
            self.drag_line_id = None
        if self.drag_start_node is None:
            return
        end_node = self._node_at(event.x, event.y)
        if end_node is not None and end_node != self.drag_start_node:
            self._add_edge(self.drag_start_node, end_node)
        self.drag_start_node = None

    # ── edit operations ──────────────────────────────────────────

    def _edit_left_click(self, event):
        x, y = event.x, event.y
        # If click is near an existing node, start drag (handled by drag events)
        if self._node_at(x, y) is not None:
            return
        # Click near ground line => add ground node (connected to node 0)
        if abs(y - GROUND_Y) <= 12:
            self._add_ground_node(x)
        else:
            # Add a floating node
            self._add_floating_node(x, y)

    def _add_ground_node(self, x: float):
        """Add a new node snapped to the ground line and connect it to node 0."""
        nid = self._next_node_id
        self._next_node_id += 1
        self.node_pos[nid] = (x, GROUND_Y)
        new_edge = (min(0, nid), max(0, nid))
        self.state = canonical(self.state + (new_edge,))
        # Update positions for new canonical state
        self._sync_node_pos_after_edit(new_edge, (x, GROUND_Y))
        self._refresh()

    def _add_floating_node(self, x: float, y: float):
        """Add an isolated node (no edges yet) at position (x, y)."""
        nid = self._next_node_id
        self._next_node_id += 1
        self.node_pos[nid] = (x, y)
        # Isolated node not connected to ground — just record position;
        # it won't appear in state until an edge is added.
        self._refresh()

    def _add_edge(self, a: int, b: int):
        """Add edge between existing nodes a and b."""
        new_edge = (min(a, b), max(a, b))
        # Avoid duplicate edges
        existing = set(self.state)
        if new_edge in existing:
            return
        self.state = canonical(self.state + (new_edge,))
        self._refresh()

    def _delete_node(self, nid: int):
        """Remove node and all its edges."""
        new_edges = tuple(
            e for e in self.state if nid not in e
        )
        self.state = canonical(new_edges)
        if nid in self.node_pos:
            del self.node_pos[nid]
        self._refresh()

    def _sync_node_pos_after_edit(self, new_edge, new_pos):
        """After an edit, keep node_pos consistent with current state."""
        # Positions survive canonicalisation as long as node ids match.
        # After canonical(), ids may shift; rebuild from scratch is safest
        # only if the state changed significantly.  For simple additions
        # we keep existing positions and just record the new one.
        pass   # node_pos is kept separately; _draw uses it directly.

    # ── game move ────────────────────────────────────────────────

    def _make_move(self, edge_index: int):
        if edge_index >= len(self.state):
            return
        rest = self.state[:edge_index] + self.state[edge_index + 1:]
        new_state = canonical(rest)

        # Reuse existing positions for surviving nodes, layout new ones
        old_pos = dict(self.node_pos)
        new_pos = _layout_preset(new_state)
        # Try to keep positions from before where node ids match
        merged = {}
        for nid in new_pos:
            if nid in old_pos:
                merged[nid] = old_pos[nid]
            else:
                merged[nid] = new_pos[nid]

        self.state = new_state
        self.node_pos = merged
        self.move_count += 1
        self.hover_edge = None
        self._refresh()

    # ── drawing ───────────────────────────────────────────────────

    def _draw(self):
        c = self.canvas
        c.delete("all")

        # Ground line (thick brown)
        c.create_line(20, GROUND_Y, CANVAS_W - 20, GROUND_Y,
                      fill=GROUND_COL, width=6)

        # Hatch marks below ground line to indicate "earth"
        for hx in range(30, CANVAS_W - 20, 20):
            c.create_line(hx, GROUND_Y, hx - 10, GROUND_Y + 14,
                          fill=GROUND_COL, width=1)

        # Draw edges
        for i, (a, b) in enumerate(self.state):
            if a not in self.node_pos or b not in self.node_pos:
                continue
            ax, ay = self.node_pos[a]
            bx, by = self.node_pos[b]

            is_hover = (i == self.hover_edge and not self.edit_mode)
            color = YELLOW_COL if is_hover else "#2d5a2d"
            width = 5 if is_hover else 3

            c.create_line(ax, ay, bx, by, fill=color, width=width,
                          capstyle=tk.ROUND, tags=("edge", f"edge_{i}"))

        # Draw nodes
        all_nodes = set()
        for a, b in self.state:
            all_nodes.add(a)
            all_nodes.add(b)
        # Also include node 0 always
        all_nodes.add(0)

        for nid in all_nodes:
            if nid not in self.node_pos:
                continue
            nx, ny = self.node_pos[nid]
            is_ground = (ny >= GROUND_Y - 4)
            outline = GROUND_COL if is_ground else "#3a7a3a"
            fill    = "#5c3a0a" if is_ground else "#1a4a1a"

            c.create_oval(nx - NODE_R, ny - NODE_R,
                          nx + NODE_R, ny + NODE_R,
                          fill=fill, outline=outline, width=2)
            label_color = "#d4a84b" if is_ground else "#69f0ae"
            c.create_text(nx, ny, text=str(nid),
                          font=("Courier", 8, "bold"),
                          fill=label_color)

    def _refresh(self):
        """Recompute analysis and redraw everything."""
        self._draw()
        self._update_sidebar()

    def _update_sidebar(self):
        state = self.state
        g = grundy(state)

        # Turn label
        if not state:
            self.turn_lbl.config(text="Game Over — no moves left",
                                 fg=ORANGE_COL)
        else:
            player = "First" if self.move_count % 2 == 0 else "Second"
            self.turn_lbl.config(text=f"{player} player to move",
                                 fg=GREEN_COL)

        # Grundy / winner
        self.grundy_lbl.config(text=str(g))
        if not state:
            prev = "Second" if self.move_count % 2 == 0 else "First"
            self.winner_lbl.config(
                text=f"{prev} player wins! (last move made)",
                fg=ORANGE_COL)
        elif g != 0:
            self.winner_lbl.config(
                text="First player wins from here",
                fg=GREEN_COL)
        else:
            self.winner_lbl.config(
                text="Second player wins from here",
                fg=RED_COL)

        # State label
        if state:
            self.state_lbl.config(text=str(state))
        else:
            self.state_lbl.config(text="(empty)")

        # Status
        if not self.edit_mode:
            if state:
                self.status_lbl.config(
                    text="Hover an edge to preview; click to remove it.")
            else:
                self.status_lbl.config(text="No edges remain.")

        # Successors list
        self.succ_list.config(state=tk.NORMAL)
        self.succ_list.delete("1.0", tk.END)

        if not state:
            self.succ_list.insert(tk.END, "No moves available.\n", "dim")
        else:
            # Build successor info
            succs = []
            for i, (a, b) in enumerate(state):
                rest = state[:i] + state[i + 1:]
                s = canonical(rest)
                sg = grundy(s)
                succs.append((i, a, b, s, sg))

            # Current player wants to move to Grundy 0 (losing for opponent)
            g_current = g
            # Optimal: move to a successor with Grundy 0
            has_winning = any(sg == 0 for _, _, _, _, sg in succs)

            self.succ_list.insert(tk.END,
                                  f"Remove edge → successor Grundy\n", "hdr")
            self.succ_list.insert(tk.END, "─" * 34 + "\n", "dim")

            for i, a, b, s, sg in succs:
                is_optimal = (sg == 0)
                line = f"  ({a},{b}) → G={sg}"
                if is_optimal and has_winning:
                    line += "  ← optimal"
                    self.succ_list.insert(tk.END, line + "\n", "opt")
                elif sg == 0:
                    self.succ_list.insert(tk.END, line + "\n", "zero")
                else:
                    self.succ_list.insert(tk.END, line + "\n")

            self.succ_list.insert(tk.END, "\n", "dim")
            self.succ_list.insert(tk.END,
                                  f"Current Grundy = {g}\n", "hdr")
            if g == 0:
                self.succ_list.insert(tk.END,
                                      "All moves lead to G>0.\n"
                                      "Any move loses for the mover.\n",
                                      "dim")
            else:
                self.succ_list.insert(tk.END,
                                      "Move to G=0 to win.\n", "dim")

            # XOR / nim-sum explanation for multi-stalk positions
            # (only show if there are multiple components rooted at ground)
            self._append_nim_hint(state)

        self.succ_list.config(state=tk.DISABLED)

    def _append_nim_hint(self, state: tuple):
        """Append a Nim-sum hint when the position decomposes into stalks."""
        # Find direct neighbours of node 0
        adj = _build_adjacency(state)
        ground_nb = sorted(adj.get(0, []))
        if len(ground_nb) < 2:
            return
        # Grundy of each component rooted at a ground-neighbour
        components = []
        for nb in ground_nb:
            # Build sub-state: edges reachable from nb not passing through 0
            sub_adj: dict = {}
            for a, b in state:
                if 0 in (a, b):
                    continue
                sub_adj.setdefault(a, set()).add(b)
                sub_adj.setdefault(b, set()).add(a)
            # BFS from nb in sub_adj
            reached = {nb}
            q = [nb]
            while q:
                n = q.pop()
                for m in sub_adj.get(n, []):
                    if m not in reached:
                        reached.add(m)
                        q.append(m)
            sub_edges = tuple(sorted(
                (min(a, b), max(a, b))
                for a, b in state
                if a in reached and b in reached
            ))
            # Stalk grundy = stalk length + 1 (the ground–nb edge itself)
            # Actually we compute directly including the ground–nb edge
            # by temporarily treating nb as the ground.
            # Easier: just get grundy of the whole sub-component including
            # the ground–nb edge.
            c_edges = sub_edges + ((0, nb),)
            cg = grundy(canonical(c_edges))
            components.append((nb, cg))

        parts = " XOR ".join(str(g) for _, g in components)
        result = 0
        for _, g in components:
            result ^= g
        self.succ_list.insert(
            tk.END,
            f"\nNim-sum: {parts} = {result}\n", "dim")


# ============================================================
# Entry point
# ============================================================

if __name__ == "__main__":
    _run_tests()
    app = GreenHackenbushApp()
    app.mainloop()
