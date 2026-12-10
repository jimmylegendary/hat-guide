"""Tiny SVG scene builder for the HAT Guide diagrams (diagram-design discipline, stdlib only).

Enforced at build time (violations raise, so a bad diagram can never be written):
  * every rect / path coordinate sits on the 4 px grid
  * connectors are orthogonal polylines with r=8 rounded corners
  * no connector runs through a node that is not its source or destination
  * no two connectors overlap, and parallel connectors stay >= 12 px apart
  * connector attach points on one node edge are >= 12 px apart
  * a label mask keeps 6-10 px from its own connector and never touches a node or another label
  * every text line fits its box (estimated here, re-measured in Chrome by qa_visuals.mjs)
Bilingual text is emitted twice (class ko / class en); CSS shows one of them.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from xml.sax.saxutils import escape

GRID = 4
R = 8  # corner radius for connectors


def g4(v: float) -> int:
    if abs(v - round(v)) > 1e-9 or int(round(v)) % GRID != 0:
        raise ValueError(f"coordinate {v} is off the 4px grid")
    return int(round(v))


def _is_cjk(ch: str) -> bool:
    o = ord(ch)
    return (0xAC00 <= o <= 0xD7A3) or (0x1100 <= o <= 0x11FF) or (0x3130 <= o <= 0x318F) or (0x4E00 <= o <= 0x9FFF) or (0x3000 <= o <= 0x303F) or (0xFF00 <= o <= 0xFFEF)


def est_w(text: str, px: float, mono: bool = False, bold: bool = False) -> float:
    """Conservative text width estimate in user units."""
    w = 0.0
    for ch in text:
        if _is_cjk(ch):
            w += 1.0
        elif mono:
            w += 0.62
        elif ch == " ":
            w += 0.32
        elif ch in "il.,:;'|!·":
            w += 0.34
        elif ch in "mwMW":
            w += 0.86
        elif ch.isupper():
            w += 0.70
        elif ch.isdigit():
            w += 0.60
        else:
            w += 0.56
    return w * px * (1.07 if bold else 1.03)


@dataclass
class Box:
    id: str
    x: int
    y: int
    w: int
    h: int
    kind: str = "backend"

    @property
    def r(self) -> int:
        return self.x + self.w

    @property
    def b(self) -> int:
        return self.y + self.h

    def side(self, side: str, k: int = 1, n: int = 1, off: int | None = None) -> tuple[int, int]:
        """k-th of n fanned attach points on a side ('l','r','t','b'), snapped to the 4px grid; off = explicit offset."""
        def snap(v):
            return int(round(v / GRID)) * GRID
        if side in "lr":
            pos = self.y + (off if off is not None else snap(self.h * k / (n + 1)))
            return (self.x if side == "l" else self.r, g4(pos))
        pos = self.x + (off if off is not None else snap(self.w * k / (n + 1)))
        return (g4(pos), self.y if side == "t" else self.b)


@dataclass
class Edge:
    pts: list[tuple[int, int]]
    cls: str
    dashed: bool
    head: str
    src: str | None
    dst: str | None
    id: int = 0


@dataclass
class Label:
    x: int
    y: int
    w: int
    h: int
    edge: int | None
    inside: bool = False


def bil(ko: str, en: str | None = None) -> tuple[str, str]:
    return (ko, en if en is not None else ko)


class Diagram:
    def __init__(self, slug: str, num: str, width: int, height: int, title: tuple[str, str], desc: tuple[str, str]):
        self.slug, self.num = slug, num
        self.W, self.H = g4(width), g4(height)
        self.title, self.desc = title, desc
        self.boxes: dict[str, Box] = {}
        self.edges: list[Edge] = []
        self.labels: list[Label] = []
        self.texts: list[tuple[str, int, int, str, str, bool, bool, float]] = []  # for fit checks
        self.layers = {"zone": [], "lane": [], "life": [], "edge": [], "node": [], "label": [], "misc": [], "legend": []}
        self.problems: list[str] = []
        self.focal = 0
        self.lifelines: list[tuple[int, int, int]] = []
        self.lane_bottom = 0

    # ── text ────────────────────────────────────────────────────────────
    def _t(self, x, y, ko, en, cls, anchor="start", mono=False, bold=False, px=12, extra=""):
        """Bilingual text pair. ko/en may be identical for language-neutral strings (emitted once)."""
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        if ko == en:
            return f'<text class="{cls}" x="{x}" y="{y}"{a}{extra}>{escape(ko)}</text>'
        return (f'<text class="{cls} ko" x="{x}" y="{y}"{a}{extra}>{escape(ko)}</text>'
                f'<text class="{cls} en" x="{x}" y="{y}"{a}{extra}>{escape(en)}</text>')

    def _fit(self, what: str, ko: str, en: str, px: float, avail: float, mono=False, bold=False):
        for lang, s in (("ko", ko), ("en", en)):
            w = est_w(s, px, mono, bold)
            if w > avail:
                self.problems.append(f"text too wide ({lang}) {w:.0f}>{avail:.0f}: {what}: {s!r}")

    # ── structure ───────────────────────────────────────────────────────
    def zone(self, x, y, w, h, label: tuple[str, str] | None = None, dashed=False, cls="zn"):
        x, y, w, h = g4(x), g4(y), g4(w), g4(h)
        d = " zd" if dashed else ""
        out = [f'<rect class="{cls}{d}" x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>']
        if label:
            ko, en = label
            self._fit("zone label", ko.upper(), en.upper(), 12, w - 24, mono=True)
            out.append(self._t(x + 12, y + 20, ko.upper() if ko.isascii() else ko, en.upper(), "zl", mono=True))
        self.layers["zone"].append("".join(out))

    def lane(self, y, h, label: tuple[str, str], x=0, w=None, lw=128):
        """Horizontal swimlane band with a left label cell."""
        x, y, h = g4(x), g4(y), g4(h)
        self.lane_bottom = max(self.lane_bottom, y + h)
        w = self.W - 2 * x if w is None else g4(w)
        out = [f'<rect class="ln" x="{x}" y="{y}" width="{w}" height="{h}"/>',
               f'<rect class="lc" x="{x}" y="{y}" width="{g4(lw)}" height="{h}"/>']
        ko, en = label
        # wrap the lane label on '\n'
        kos, ens = ko.split("\n"), en.split("\n")
        n = max(len(kos), len(ens))
        base = y + h // 2 - (n - 1) * 8 + 4
        base = base - base % 4
        for i in range(n):
            k = kos[i] if i < len(kos) else ""
            e = ens[i] if i < len(ens) else ""
            self._fit("lane label", k, e, 12, lw - 20, bold=True)
            out.append(self._t(x + 12, base + i * 16, k, e, "lt", px=12, bold=True))
        self.layers["lane"].append("".join(out))

    def box(self, id, x, y, w, h, kind="backend") -> Box:
        b = Box(id, g4(x), g4(y), g4(w), g4(h), kind)
        if id in self.boxes:
            raise ValueError(f"duplicate box id {id}")
        self.boxes[id] = b
        return b

    def node(self, id, x, y, w, h, name, sub=None, lines=None, kind="backend", tag=None, align="center",
             subs=None, shape="rect", badge=None, small=False, inset=24):
        """name: (ko,en). sub: mono string or (ko,en). lines: list of (ko,en) sans 12px lines. tag: (ko,en) small badge."""
        b = self.box(id, x, y, w, h, kind)
        if kind == "focal":
            self.focal += 1
        cls = {"backend": "nb", "store": "ns", "external": "nx", "input": "ni", "optional": "no", "focal": "nf",
               "artifact": "na", "danger": "nd", "ok": "nk", "chip": "nc", "plain": "np"}[kind]
        out = [f'<g class="node" data-id="{id}">']
        if shape == "doc":
            f = 12
            out.append(f'<path class="{cls}" d="M{b.x},{b.y} H{b.r - f} L{b.r},{b.y + f} V{b.b} H{b.x} Z"/>'
                       f'<path class="fold" d="M{b.r - f},{b.y} V{b.y + f} H{b.r}"/>')
        elif shape == "trap":
            out.append(f'<polygon class="{cls}" points="{b.x},{b.y} {b.r},{b.y} {b.r - inset},{b.b} {b.x + inset},{b.b}"/>')
        else:
            out.append(f'<rect class="{cls}" x="{b.x}" y="{b.y}" width="{b.w}" height="{b.h}" rx="6"/>')
        pad = 12
        left = align == "left"
        tx = b.x + pad if left else b.x + b.w // 2
        anc = "start" if left else "middle"
        avail = b.w - 2 * pad   # the tag straddles the top border, clear of the text rows
        rows = []   # (kind, ko, en)
        rows.append(("n2" if small else "nm", name[0], name[1]))
        for s in ([sub] if isinstance(sub, str) else (sub or [])):
            rows.append(("sb", s, s))
        if subs:
            for s in subs:
                rows.append(("sb", s[0], s[1]))
        for ln in (lines or []):
            rows.append(("tx", ln[0], ln[1]))
        # vertical layout on the 4px grid: 20px line for the name, 16px for the rest
        total = sum(20 if k == "nm" else 16 for k, _, _ in rows)
        top = b.y + (b.h - total) // 2
        y0 = top + 16
        y0 = int(round(y0 / GRID)) * GRID
        y = y0
        last = y0
        for k, ko, en in rows:
            px = 16 if k == "nm" else 12
            avail_k = avail - (2 * inset if shape == "trap" else 0) if False else avail
            self._fit(f"{id}.{k}", ko, en, px, avail_k, mono=(k == "sb"), bold=(k in ("nm", "n2")))
            out.append(self._t(tx, y, ko, en, k, anc, mono=(k == "sb"), bold=(k in ("nm", "n2"))))
            last = y
            y += 20 if k == "nm" else 16
        if y0 - 14 < b.y + 2 or last + 5 > b.b - 2:
            self.problems.append(f"{id}: text block {y0 - 14}..{last + 5} does not fit box {b.y}..{b.b}")
        if tag:
            ko, en = tag
            tw = int(max(est_w(ko, 12, bold=True), est_w(en, 12, bold=True))) + 16
            tw = tw + (-tw % 8)
            self._fit(f"{id}.tag", ko, en, 12, tw, bold=True)
            tgx = b.r - tw - 8
            out.append(f'<rect class="tg" x="{tgx}" y="{b.y - 8}" width="{tw}" height="16" rx="8"/>')
            out.append(self._t(tgx + tw // 2, b.y + 4, ko, en, "bd", "middle", bold=True))
            self.labels.append(Label(tgx, b.y - 8, tw, 16, None, inside=True))
        if badge:
            out.append(f'<circle class="bg" cx="{b.x}" cy="{b.y}" r="8"/>')
            out.append(f'<text class="bn" x="{b.x}" y="{b.y + 4}" text-anchor="middle">{escape(str(badge))}</text>')
        out.append("</g>")
        self.layers["node"].append("".join(out))
        return b

    # ── connectors ──────────────────────────────────────────────────────
    def edge(self, pts, cls="muted", dashed=False, head="filled", src=None, dst=None):
        pts = [(g4(x), g4(y)) for x, y in pts]
        for a, b in zip(pts, pts[1:]):
            if a[0] != b[0] and a[1] != b[1]:
                raise ValueError(f"diagonal connector segment {a}->{b} (edge {src}->{dst})")
        e = Edge(pts, cls, dashed, head, src, dst, id=len(self.edges))
        self.edges.append(e)
        return e

    def _path(self, pts):
        d = [f"M{pts[0][0]},{pts[0][1]}"]
        for i in range(1, len(pts) - 1):
            p0, p, p1 = pts[i - 1], pts[i], pts[i + 1]
            d_in = (_sgn(p[0] - p0[0]), _sgn(p[1] - p0[1]))
            d_out = (_sgn(p1[0] - p[0]), _sgn(p1[1] - p[1]))
            rr = min(R, abs(p[0] - p0[0]) + abs(p[1] - p0[1]), abs(p1[0] - p[0]) + abs(p1[1] - p[1]))
            rr = min(rr, R) if rr >= 4 else rr
            rr = rr / 2 if rr < 2 * R and (abs(p[0] - p0[0]) + abs(p[1] - p0[1]) < 2 * R or abs(p1[0] - p[0]) + abs(p1[1] - p[1]) < 2 * R) else R
            a = (p[0] - d_in[0] * rr, p[1] - d_in[1] * rr)
            b = (p[0] + d_out[0] * rr, p[1] + d_out[1] * rr)
            d.append(f"L{_n(a[0])},{_n(a[1])} Q{p[0]},{p[1]} {_n(b[0])},{_n(b[1])}")
        d.append(f"L{pts[-1][0]},{pts[-1][1]}")
        return " ".join(d)

    # ── labels (masked, with the mandatory gap) ─────────────────────────
    def label_h(self, edge: Edge, x_center, text: tuple[str, str], gap=8, above=True, seg=None, mono=True):
        """Masked label above/below a horizontal segment; the mask keeps `gap` (6-10) px from the stroke."""
        sg = seg if seg is not None else _first_h(edge.pts)
        y_line = sg[0][1]
        ko, en = text
        w = int(max(est_w(ko, 12, mono), est_w(en, 12, mono))) + 12
        w += (-w) % 8
        mh = 16
        x = g4(int(x_center - w / 2) - int(x_center - w / 2) % 4)
        y = g4(y_line - gap - mh if above else y_line + gap)
        lab = Label(x, y, w, mh, edge.id)
        self.labels.append(lab)
        self.layers["label"].append(f'<rect class="lm" x="{x}" y="{y}" width="{w}" height="{mh}" rx="4"/>'
                                    + self._t(x + w // 2, y + 12, ko, en, "el", "middle", mono=mono))
        return lab

    def label_v(self, edge: Edge, y_center, text: tuple[str, str], gap=8, right=True, seg=None, mono=True):
        """Masked label beside a vertical segment (never on it)."""
        sg = seg if seg is not None else _first_v(edge.pts)
        x_line = sg[0][0]
        ko, en = text
        w = int(max(est_w(ko, 12, mono), est_w(en, 12, mono))) + 12
        w += (-w) % 8
        mh = 16
        x = g4(x_line + gap if right else x_line - gap - w)
        y = g4(int(y_center) - 8 - (int(y_center) - 8) % 4)
        lab = Label(x, y, w, mh, edge.id)
        self.labels.append(lab)
        self.layers["label"].append(f'<rect class="lm" x="{x}" y="{y}" width="{w}" height="{mh}" rx="4"/>'
                                    + self._t(x + w // 2, y + 12, ko, en, "el", "middle", mono=mono))
        return lab

    def free_label(self, x, y, text: tuple[str, str], anchor="start", cls="tx", mono=False, bold=False, px=12, avail=None):
        ko, en = text
        if avail:
            self._fit("free label", ko, en, px, avail, mono, bold)
        self.layers["misc"].append(self._t(g4(x), g4(y), ko, en, cls, anchor, mono=mono, bold=bold))

    def raw(self, layer, svg):
        self.layers[layer].append(svg)

    def lifeline(self, x, y0, y1):
        self.lifelines.append((g4(x), g4(y0), g4(y1)))
        self.layers["life"].append(f'<line class="lf" x1="{g4(x)}" y1="{g4(y0)}" x2="{g4(x)}" y2="{g4(y1)}"/>')

    # ── legend ──────────────────────────────────────────────────────────
    def legend(self, y, items, x=32, label=True):
        """Horizontal legend strip that wraps; returns the canvas height it needs. items: (swatch, (ko,en))."""
        y = g4(y)
        out = [f'<line class="hr" x1="{x}" y1="{y - 12}" x2="{self.W - x}" y2="{y - 12}"/>']
        out.append(self._t(x, y + 12, "범례", "Legend", "ey", mono=True))
        start = x + 72
        cx, cy = start, y
        for kind, text in items:
            ko, en = text
            w = int(max(est_w(ko, 12), est_w(en, 12)))
            sw = 24 if kind.startswith("e-") else 20
            need = sw + 8 + w + 8
            if cx + need > self.W - x:
                cx, cy = start, cy + 24
            if kind.startswith("e-"):
                dash = " dash" if kind.endswith("-d") else ""
                k = kind[2:].replace("-d", "")
                out.append(f'<line class="ed e-{k}{dash}" x1="{cx}" y1="{cy + 8}" x2="{cx + 24}" y2="{cy + 8}"/>')
            else:
                cls = {"backend": "nb", "store": "ns", "external": "nx", "input": "ni", "optional": "no", "focal": "nf",
                       "artifact": "na", "danger": "nd", "ok": "nk", "chip": "nc"}[kind]
                out.append(f'<rect class="{cls}" x="{cx}" y="{cy + 4}" width="20" height="12" rx="4"/>')
            out.append(self._t(cx + sw + 8, cy + 12, ko, en, "lg"))
            cx = g4(cx + need + 20 + (-(need + 20) % 4))
        self.layers["legend"].append("".join(out))
        return cy + 28

    def finish(self, legend_items, y=None):
        """Place the legend under the content and fix the canvas height."""
        content_bottom = y if y is not None else self._content_bottom()
        self.H = g4(self.legend(content_bottom + 16, legend_items))
        return self

    def _content_bottom(self):
        b = max((bx.b for bx in self.boxes.values()), default=0)
        b = max(b, self.lane_bottom)
        for e in self.edges:
            b = max(b, max(p[1] for p in e.pts))
        for lab in self.labels:
            b = max(b, lab.y + lab.h)
        return b + (-b) % 4

    # ── geometry checks ─────────────────────────────────────────────────
    def check(self):
        P = self.problems
        boxes = list(self.boxes.values())
        segs = []  # (edge, (x1,y1),(x2,y2))
        for e in self.edges:
            for a, b in zip(e.pts, e.pts[1:]):
                segs.append((e, a, b))
        # 1. connectors through foreign nodes
        for e, a, b in segs:
            for bx in boxes:
                if bx.id in (e.src, e.dst) or bx.kind == "plain":
                    continue
                if _seg_hits(a, b, bx, 2):
                    P.append(f"connector {e.src}->{e.dst} passes through node {bx.id}")
        # 2. overlaps / spacing between connectors of different edges
        for i, (e1, a1, b1) in enumerate(segs):
            for e2, a2, b2 in segs[i + 1:]:
                if e1.id == e2.id:
                    continue
                o1, o2 = _orient(a1, b1), _orient(a2, b2)
                if o1 == o2:
                    c1 = a1[1] if o1 == "h" else a1[0]
                    c2 = a2[1] if o2 == "h" else a2[0]
                    lo = max(min(a1[0], b1[0]) if o1 == "h" else min(a1[1], b1[1]), min(a2[0], b2[0]) if o2 == "h" else min(a2[1], b2[1]))
                    hi = min(max(a1[0], b1[0]) if o1 == "h" else max(a1[1], b1[1]), max(a2[0], b2[0]) if o2 == "h" else max(a2[1], b2[1]))
                    if hi - lo > 8 and abs(c1 - c2) < 12:
                        P.append(f"connectors {e1.src}->{e1.dst} and {e2.src}->{e2.dst} run {abs(c1 - c2)}px apart over {hi - lo}px")
        # 3. attach points on one edge of a node must be >= 12 apart
        ends = {}
        for e in self.edges:
            for node_id, pt, nxt in ((e.src, e.pts[0], e.pts[1]), (e.dst, e.pts[-1], e.pts[-2])):
                if node_id and node_id in self.boxes:
                    bx = self.boxes[node_id]
                    s = _side_of(bx, pt)
                    if s:
                        ends.setdefault((node_id, s), []).append(pt)
        for (nid, s), pts in ends.items():
            key = 1 if s in "lr" else 0
            vals = sorted(p[key] for p in pts)
            for u, v in zip(vals, vals[1:]):
                if v - u < 12 and v != u:
                    P.append(f"attach points on {nid}.{s} are {v - u}px apart")
                if v == u:
                    P.append(f"two connectors share one attach point on {nid}.{s}")
        # 4. labels
        for lab in self.labels:
            lr = Box("label", lab.x, lab.y, lab.w, lab.h)
            if not lab.inside:
                for bx in boxes:
                    if bx.kind == "plain":
                        continue
                    if _rects_overlap(lr, bx, 0):
                        P.append(f"label at ({lab.x},{lab.y}) overlaps node {bx.id}")
                for e, a, b in segs:
                    if _seg_hits(a, b, lr, 0):
                        if e.id == lab.edge:
                            P.append(f"label at ({lab.x},{lab.y}) touches its own connector")
                        else:
                            P.append(f"label at ({lab.x},{lab.y}) touches connector {e.src}->{e.dst}")
                    elif e.id == lab.edge:
                        d = min(_seg_rect_gap(a, b, lr), 99)
                        if d < 6:
                            P.append(f"label at ({lab.x},{lab.y}) is only {d}px from its connector (need 6-10)")
            for other in self.labels:
                if other is lab:
                    continue
                if _rects_overlap(lr, Box("o", other.x, other.y, other.w, other.h), 0) and not (lab.inside != other.inside):
                    P.append(f"labels at ({lab.x},{lab.y}) and ({other.x},{other.y}) overlap")
        # 4b. labels must not sit over a lifeline (sequence anti-pattern)
        for lab in self.labels:
            if lab.inside:
                continue
            for lx, ly0, ly1 in self.lifelines:
                if lab.x - 2 <= lx <= lab.x + lab.w + 2 and not (lab.y + lab.h < ly0 or lab.y > ly1):
                    P.append(f"label at ({lab.x},{lab.y}) sits over the lifeline at x={lx}")
        # 5. bounds
        for bx in boxes:
            if bx.x < 0 or bx.y < 0 or bx.r > self.W or bx.b > self.H:
                P.append(f"node {bx.id} leaves the canvas")
        if self.focal > 2:
            P.append(f"{self.focal} focal (coral) nodes; the budget is 2")
        return P

    # ── output ──────────────────────────────────────────────────────────
    def render(self) -> str:
        s = self.slug
        tid, did = f"{s}-title", f"{s}-desc"
        title = f"{self.title[0]} / {self.title[1]}"
        desc = f"{self.desc[0]} {self.desc[1]}"
        marks = "".join(
            f'<marker id="{s}-a-{c}" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon class="mk m-{c}" points="0 0, 8 3, 0 6"/></marker>'
            for c in ("muted", "accent", "link", "danger", "ok"))
        marks += "".join(
            f'<marker id="{s}-o-{c}" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polyline class="mo m-{c}" points="0 0, 8 3, 0 6"/></marker>'
            for c in ("muted", "accent", "link"))
        edges = []
        for e in self.edges:
            dash = " dash" if e.dashed else ""
            cm = e.cls
            marker = ""
            if e.head == "filled":
                marker = f' marker-end="url(#{s}-a-{cm})"'
            elif e.head == "open":
                marker = f' marker-end="url(#{s}-o-{cm if cm in ("muted", "accent", "link") else "muted"})"'
            edges.append(f'<path class="ed e-{cm}{dash}" d="{self._path(e.pts)}"{marker}/>')
        body = (f'<rect class="bgr" width="{self.W}" height="{self.H}"/>'
                + "".join(self.layers["lane"]) + "".join(self.layers["zone"]) + "".join(self.layers["life"])
                + "".join(edges) + "".join(self.layers["label"]) + "".join(self.layers["node"])
                + "".join(self.layers["misc"]) + "".join(self.layers["legend"]))
        anchors = "".join(f'<rect id="{s}-{l}-{t}" width="0" height="0"/>' for l in ("ko", "en") for t in ("light", "dark"))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" class="hgd {s}" viewBox="0 0 {self.W} {self.H}" width="100%" '
                f'role="img" aria-labelledby="{tid} {did}" preserveAspectRatio="xMidYMid meet">'
                f'<title id="{tid}">{escape(title)}</title><desc id="{did}">{escape(desc)}</desc>'
                f'<defs>{marks}</defs><style>{css(s)}</style>{anchors}{body}</svg>\n')


def _n(v):
    return int(v) if abs(v - round(v)) < 1e-9 else round(v, 2)


def _sgn(v):
    return (v > 0) - (v < 0)


def _orient(a, b):
    return "h" if a[1] == b[1] else "v"


def _first_h(pts):
    for a, b in zip(pts, pts[1:]):
        if a[1] == b[1]:
            return (a, b)
    raise ValueError("no horizontal segment")


def _first_v(pts):
    for a, b in zip(pts, pts[1:]):
        if a[0] == b[0]:
            return (a, b)
    raise ValueError("no vertical segment")


def _seg_hits(a, b, r: Box, pad):
    x0, x1 = sorted((a[0], b[0]))
    y0, y1 = sorted((a[1], b[1]))
    return not (x1 < r.x - pad or x0 > r.r + pad or y1 < r.y - pad or y0 > r.b + pad)


def _seg_rect_gap(a, b, r: Box):
    x0, x1 = sorted((a[0], b[0]))
    y0, y1 = sorted((a[1], b[1]))
    dx = max(r.x - x1, 0, x0 - r.r)
    dy = max(r.y - y1, 0, y0 - r.b)
    return int(round((dx * dx + dy * dy) ** 0.5))


def _rects_overlap(a: Box, b: Box, pad):
    return not (a.r <= b.x - pad or b.r <= a.x - pad or a.b <= b.y - pad or b.b <= a.y - pad)


def _side_of(bx: Box, pt):
    x, y = pt
    if x == bx.x and bx.y <= y <= bx.b:
        return "l"
    if x == bx.r and bx.y <= y <= bx.b:
        return "r"
    if y == bx.y and bx.x <= x <= bx.r:
        return "t"
    if y == bx.b and bx.x <= x <= bx.r:
        return "b"
    return None


# ── stylesheet ──────────────────────────────────────────────────────────
LIGHT = dict(bg="#f6f7fb", surface="#ffffff", surface2="#eceff6", ink="#1b2133", muted="#465068", soft="#566078",
             rule="#cdd3e0", strong="#7a849a", accent="#b83c0a", atint="#fdece2", link="#1d4ed8", ltint="#e8efff",
             danger="#b42323", dtint="#fde8e8", ok="#1f7a45", otint="#e3f4ea")
DARK = dict(bg="#12151f", surface="#1b2030", surface2="#262c40", ink="#eef1f8", muted="#bac2d6", soft="#9ea8bf",
            rule="#38405a", strong="#6b7691", accent="#ff9d66", atint="#3a2a21", link="#8fb3ff", ltint="#1c2846",
            danger="#ff9494", dtint="#3d1d1d", ok="#6fd29a", otint="#15321f")


def _vars(t):
    return ";".join(f"--{k}:{v}" for k, v in t.items())


def css(s: str) -> str:
    r = f"svg.{s}"
    return f"""
{r}{{{_vars(LIGHT)};--sans:system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans KR","Noto Sans CJK KR","Apple SD Gothic Neo","Malgun Gothic",sans-serif;--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono","Noto Sans Mono CJK KR",monospace;display:block;max-width:100%;height:auto}}
@media (prefers-color-scheme:dark){{{r}{{{_vars(DARK)}}}}}
:root[data-theme="light"] {r},{r}[data-theme="light"],{r}:has(#{s}-ko-light:target),{r}:has(#{s}-en-light:target){{{_vars(LIGHT)}}}
:root[data-theme="dark"] {r},{r}[data-theme="dark"],{r}:has(#{s}-ko-dark:target),{r}:has(#{s}-en-dark:target){{{_vars(DARK)}}}
{r} .en{{display:none}}
{r}:lang(en) .ko{{display:none}}
{r}:lang(en) .en{{display:inline}}
{r}:has(#{s}-en-light:target) .ko,{r}:has(#{s}-en-dark:target) .ko{{display:none}}
{r}:has(#{s}-en-light:target) .en,{r}:has(#{s}-en-dark:target) .en{{display:inline}}
{r} .bgr{{fill:var(--bg)}}
{r} .nm{{font:600 16px var(--sans);fill:var(--ink)}}
{r} .n2{{font:600 12px var(--sans);fill:var(--ink)}}
{r} .sb{{font:400 12px var(--mono);fill:var(--muted)}}
{r} .tx{{font:400 12px var(--sans);fill:var(--muted)}}
{r} .ey{{font:500 12px var(--mono);letter-spacing:.08em;fill:var(--soft)}}
{r} .el{{font:400 12px var(--mono);fill:var(--muted)}}
{r} .bd{{font:600 12px var(--sans);fill:var(--ink)}}
{r} .bn{{font:700 12px var(--sans);fill:var(--surface)}}
{r} .zl{{font:500 12px var(--mono);letter-spacing:.06em;fill:var(--soft)}}
{r} .lt{{font:600 12px var(--sans);fill:var(--ink)}}
{r} .lg{{font:400 12px var(--sans);fill:var(--muted)}}
{r} .hd{{font:650 20px var(--sans);fill:var(--ink)}}
{r} .nb{{fill:var(--surface);stroke:var(--ink);stroke-width:1}}
{r} .ns{{fill:var(--surface2);stroke:var(--muted);stroke-width:1}}
{r} .nx{{fill:var(--bg);stroke:var(--strong);stroke-width:1}}
{r} .ni{{fill:var(--surface2);stroke:var(--soft);stroke-width:1}}
{r} .no{{fill:var(--bg);stroke:var(--muted);stroke-width:1;stroke-dasharray:4 3}}
{r} .nf{{fill:var(--atint);stroke:var(--accent);stroke-width:1.2}}
{r} .na{{fill:var(--ltint);stroke:var(--link);stroke-width:1}}
{r} .nd{{fill:var(--dtint);stroke:var(--danger);stroke-width:1;stroke-dasharray:4 3}}
{r} .nk{{fill:var(--otint);stroke:var(--ok);stroke-width:1}}
{r} .nc{{fill:var(--surface);stroke:var(--strong);stroke-width:.8}}
{r} .np{{fill:none;stroke:none}}
{r} .fold{{fill:none;stroke:var(--link);stroke-width:.8}}
{r} .tg{{fill:var(--surface);stroke:var(--muted);stroke-width:.8}}
{r} .bg{{fill:var(--ink)}}
{r} .zn{{fill:none;stroke:var(--rule);stroke-width:.8}}
{r} .zd{{stroke-dasharray:4 4}}
{r} .ln{{fill:none;stroke:var(--rule);stroke-width:.8}}
{r} .lc{{fill:var(--surface2);stroke:var(--rule);stroke-width:.8}}
{r} .hr{{stroke:var(--rule);stroke-width:.8}}
{r} .lf{{stroke:var(--strong);stroke-width:1;stroke-dasharray:3 3}}
{r} .ed{{fill:none;stroke-width:1.2}}
{r} .dash{{stroke-dasharray:5 4}}
{r} .e-muted{{stroke:var(--muted)}}{r} .e-accent{{stroke:var(--accent)}}{r} .e-link{{stroke:var(--link)}}{r} .e-danger{{stroke:var(--danger)}}{r} .e-ok{{stroke:var(--ok)}}
{r} .mk.m-muted{{fill:var(--muted)}}{r} .mk.m-accent{{fill:var(--accent)}}{r} .mk.m-link{{fill:var(--link)}}{r} .mk.m-danger{{fill:var(--danger)}}{r} .mk.m-ok{{fill:var(--ok)}}
{r} .mo{{fill:none;stroke-width:1.2}}{r} .mo.m-muted{{stroke:var(--muted)}}{r} .mo.m-accent{{stroke:var(--accent)}}{r} .mo.m-link{{stroke:var(--link)}}
{r} .lm{{fill:var(--bg)}}
""".strip()
