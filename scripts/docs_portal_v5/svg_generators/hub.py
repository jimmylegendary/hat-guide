"""Shared layout for the ecosystem interface diagrams 08-13: one centre product, its callers above, its callees below.

Every connector is a straight vertical run between a peer row and the centre, so labels sit beside the run in
the band between the rows and never cross a node. A request and its reply are two parallel runs 24 px apart:
the request label sits left of its run, the reply label right of its run, at different heights.
"""
from svggen import Diagram, bil

W = 960
X0 = 32
SPAN = W - 2 * X0            # 896
TOP = 56                     # first row (the eyebrow sits at y=28)
PEER_H = 88
BAND = 104                   # vertical band between a peer row and the centre; labels live here
TAG_ROOM = 128               # right-hand room kept free above a tagged centre so no connector hides under its tag

DESIGN = bil('설계 계약', 'Design contract')
ROADMAP = bil('로드맵', 'Roadmap')
LEGEND_DESIGN = ('optional', bil('설계 계약 — 고정 커밋에 구현이 없다', 'Design contract — not implemented at the pinned commits'))


def _row(n, span):
    """Peer width and gap for n peers across span, both on the 4 px grid."""
    for gap in (40, 32, 24, 16):
        rest = span - gap * (n - 1)
        if rest % (4 * n) == 0:
            return rest // n, gap
    raise ValueError(f'no grid layout for {n} peers across {span}px')


def _snap(v):
    return v - v % 4


def _place(d, peers, y, span):
    """Draw one row of peers; return [(peer, box)]."""
    if not peers:
        return []
    pw, gap = _row(len(peers), span)
    out = []
    for i, p in enumerate(peers):
        px = X0 + i * (pw + gap)
        b = d.node(p['id'], px, y, pw, PEER_H, p['name'], lines=p['lines'], kind=p.get('kind', 'backend'),
                   tag=p.get('tag'), badge=p.get('badge'))
        out.append((p, b))
    return out


def _runs(p, b, below):
    """Attach x for the request run (xa) and the reply run (xb) of one peer."""
    cx = _snap(b.x + b.w // 2)
    if below and p.get('tag'):
        cx -= 36                  # keep both runs clear of the tag on the peer's top-right corner
    cx += p.get('shift', 0)
    if p.get('dir', 'one') == 'bidir':
        return cx - 12, cx + 12
    return cx, None


def build_hub(slug, num, title, desc, eyebrow, center, callers, callees, legend, center_h=112):
    """callers: peers above the centre (their request runs point down into it).
    callees: peers below the centre (requests run from the centre down to them).
    A peer dict: id, name, lines, kind, tag, dir ('one' | 'bidir' | 'up'), ecls, ecls2, dashed, label, label2, shift."""
    top_span = SPAN - TAG_ROOM if center.get('tag') else SPAN
    cy = TOP + PEER_H + BAND
    by = cy + center_h + BAND
    d = Diagram(slug, num, W, by + PEER_H + 8, title, desc)
    d.free_label(X0, 28, eyebrow, cls='ey', mono=True, avail=SPAN - 32)

    cbox = d.node(center['id'], X0, cy, SPAN, center_h, center['name'], lines=center['lines'],
                  kind=center.get('kind', 'focal'), tag=center.get('tag'), badge=center.get('badge'))
    top = _place(d, callers, TOP, top_span)
    bot = _place(d, callees, by, SPAN)

    for p, b in top:
        xa, xb = _runs(p, b, below=False)
        ya, yb = b.b, cbox.y
        cls, dashed = p.get('ecls', 'muted'), p.get('dashed', False)
        if p.get('dir') == 'up':          # the centre writes to this peer
            e = d.edge([(xa, yb), (xa, ya)], cls=cls, dashed=dashed, src=center['id'], dst=p['id'])
            d.label_v(e, ya + 52, p['label'], right=True)
            continue
        e = d.edge([(xa, ya), (xa, yb)], cls=cls, dashed=dashed, src=p['id'], dst=center['id'])
        if xb is None:
            d.label_v(e, ya + 52, p['label'], right=p.get('label_right', True))
            continue
        d.label_v(e, ya + 32, p['label'], right=False)
        e2 = d.edge([(xb, yb), (xb, ya)], cls=p.get('ecls2', 'ok'), dashed=True, src=center['id'], dst=p['id'])
        d.label_v(e2, ya + 72, p['label2'], right=True)

    for p, b in bot:
        xa, xb = _runs(p, b, below=True)
        ya, yb = cbox.b, b.y
        cls, dashed = p.get('ecls', 'muted'), p.get('dashed', False)
        if p.get('dir') == 'up':          # this peer feeds the centre
            e = d.edge([(xa, yb), (xa, ya)], cls=cls, dashed=dashed, src=p['id'], dst=center['id'])
            d.label_v(e, ya + 52, p['label'], right=True)
            continue
        e = d.edge([(xa, ya), (xa, yb)], cls=cls, dashed=dashed, src=center['id'], dst=p['id'])
        if xb is None:
            d.label_v(e, ya + 52, p['label'], right=p.get('label_right', True))
            continue
        d.label_v(e, ya + 32, p['label'], right=False)
        e2 = d.edge([(xb, yb), (xb, ya)], cls=p.get('ecls2', 'ok'), dashed=True, src=p['id'], dst=center['id'])
        d.label_v(e2, ya + 72, p['label2'], right=True)

    d.finish(legend)
    return d
