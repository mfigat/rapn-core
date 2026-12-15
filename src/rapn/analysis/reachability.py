"""Legacy structural Petri-net projection; time and resources are not analyzed.

This helper is not a reachability analysis of the full RAPN semantics.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from ..core.guards import eval_guard

# ---------------------------
# 1) Core PN (no time/resources), with guards & inhibitor arcs
# ---------------------------


@dataclass(frozen=True)
class CoreTransition:
    name: str
    input_arcs: dict[str, int]  # place -> weight
    output_arcs: dict[str, int]  # place -> weight
    inhibitor_arcs: dict[
        str, int
    ]  # place -> max_tokens (transition is disabled if marking[p] >= max_tokens)
    guard_fn: callable | None = None  # guard(marking: Dict[str,int]) -> bool


@dataclass
class CorePN:
    places: list[str]
    transitions: dict[str, CoreTransition]

    def enabled(self, M: dict[str, int], t: CoreTransition) -> bool:
        """Check inhibitor constraints, input tokens, and guard."""
        # inhibitor arcs
        for p, maxv in t.inhibitor_arcs.items():
            if M.get(p, 0) >= maxv:
                return False
        # input tokens
        for p, w in t.input_arcs.items():
            if M.get(p, 0) < w:
                return False
        # guard
        if t.guard_fn and not t.guard_fn(M):
            return False
        return True

    def fire(self, M: dict[str, int], t: CoreTransition) -> dict[str, int]:
        """Produce next marking by consuming inputs and producing outputs."""
        M2 = dict(M)
        for p, w in t.input_arcs.items():
            M2[p] = M2.get(p, 0) - w
        for p, w in t.output_arcs.items():
            M2[p] = M2.get(p, 0) + w
        return M2


# ---------------------------
# 2) Adapter: TPN -> CorePN
# ---------------------------


def from_tpn(sim) -> CorePN:
    """
    Build a CorePN from your PetriNetSimulator instance.
    We ignore:
      - time & stochasticity,
      - resource_rates/resource_limits,
      - action updates,
      - resource places and the _resource_error place.
    We keep:
      - "normal" places (token-carrying),
      - input/output arcs,
      - inhibitor arcs,
      - string guards over the projected marking.
    """

    resource_like = set(getattr(sim, "resource_places", [])) | {"_resource_error"}

    # Gather all non-resource places from the simulator's marking
    places = sorted(p for p in sim.marking.keys() if p not in resource_like)
    transitions: dict[str, CoreTransition] = {}

    for name, t in sim.transitions.items():
        # Keep only arcs to/from non-resource places
        in_arcs = {p: int(w) for p, w in t.input_arcs.items() if p not in resource_like}
        out_arcs = {
            p: int(w)
            for p, w in t.output_arcs.items()
            if p not in resource_like and p != "_resource_error"
        }
        inhib = {p: int(v) for p, v in t.inhibitor_arcs.items() if p not in resource_like}

        guard_fn = partial(eval_guard, t.guard) if getattr(t, "guard", None) else None

        transitions[name] = CoreTransition(
            name=name,
            input_arcs=in_arcs,
            output_arcs=out_arcs,
            inhibitor_arcs=inhib,
            guard_fn=guard_fn,
        )

    return CorePN(places=places, transitions=transitions)


# ---------------------------
# 3) Reachability Graph (BFS)
# ---------------------------


@dataclass
class RG:
    nodes: list[tuple[int, tuple[int, ...]]]  # (index, marking_tuple_in_place_order)
    edges: list[tuple[int, str, int]]  # (src_idx, transition_name, dst_idx)
    tuple2idx: dict[tuple[int, ...], int]  # canonical_marking_tuple -> node index


def canonical_tuple(places: list[str], M: dict[str, int]) -> tuple[int, ...]:
    """Marking as a canonical tuple aligned with the fixed place order."""
    return tuple(int(M.get(p, 0)) for p in places)


def generate_rg(
    net: CorePN,
    M0: dict[str, int],
    max_states: int | None = 50_000,
    max_depth: int | None = None,
) -> RG:
    """
    Breadth-first exploration from initial marking.
    Limits:
      - max_states: stop once this many nodes are discovered (prevents blow-up)
      - max_depth: stop exploring from nodes at this depth or beyond
    """
    from collections import deque

    start_tuple = canonical_tuple(net.places, M0)
    nodes: list[tuple[int, tuple[int, ...]]] = [(0, start_tuple)]
    edges: list[tuple[int, str, int]] = []
    tuple2idx: dict[tuple[int, ...], int] = {start_tuple: 0}

    Q = deque()
    Q.append((0, dict(M0), 0))  # (node_idx, marking, depth)

    while Q:
        idx, M, depth = Q.popleft()
        if max_depth is not None and depth >= max_depth:
            continue

        for tname, t in net.transitions.items():
            if net.enabled(M, t):
                M2 = net.fire(M, t)
                tup = canonical_tuple(net.places, M2)
                jdx = tuple2idx.get(tup)
                if jdx is None:
                    jdx = len(nodes)
                    tuple2idx[tup] = jdx
                    nodes.append((jdx, tup))
                    Q.append((jdx, M2, depth + 1))
                    edges.append((idx, tname, jdx))
                    if max_states and len(nodes) >= max_states:
                        return RG(nodes, edges, tuple2idx)
                else:
                    edges.append((idx, tname, jdx))

    return RG(nodes, edges, tuple2idx)


# ---------------------------
# 4) Exports: DOT, JSON, and Interactive HTML Viewer
# ---------------------------


def to_dot(net: CorePN, rg: RG) -> str:
    """Small DOT export for quick static previews."""
    lines = ["digraph RG {"]

    def label(tup: tuple[int, ...]) -> str:
        kv = [f"{p}={v}" for p, v in zip(net.places, tup, strict=False)]
        return "(" + ", ".join(kv) + ")"

    for idx, tup in rg.nodes:
        lines.append(f'  n{idx} [label="{idx}: {label(tup)}"];')
    for i, tname, j in rg.edges:
        lines.append(f'  n{i} -> n{j} [label="{tname}"];')
    lines.append("}")
    return "\n".join(lines)


def to_json(net: CorePN, rg: RG) -> dict:
    """JSON schema suitable for analysis and the HTML viewer."""
    return {
        "places": net.places,
        "nodes": [{"id": f"n{idx}", "idx": idx, "marking": list(tup)} for idx, tup in rg.nodes],
        "edges": [{"src": f"n{i}", "t": t, "dst": f"n{j}"} for i, t, j in rg.edges],
        "meta": {"count_nodes": len(rg.nodes), "count_edges": len(rg.edges)},
    }


def to_html_view(
    net: CorePN,
    rg: RG,
    title: str = "Reachability Graph Viewer",
    expand_all_confirm_threshold: int = 5000,
) -> str:
    """
    Self-contained HTML viewer (Cytoscape.js + Viz.js for SVG export).

    Node color states (computed against the FULL RG, independent of filters):
      - collapsed (blue): 0 visible outgoing edges on canvas (in 'default' mode),
      - partial   (purple): some but not all global successors are visible;
                            OR (in filtered modes) 0 visible edges while global successors exist,
      - expanded  (green): all global successors visible OR node has no global successors.

    Interactions:
      - Left-click node: expand its outgoing neighbors.
      - Right-click node: toggle only this node's label (full marking ↔ index).
      - Right-click background: toggle all node labels.
      - Right-click edge: toggle edge label between transition id and "p... -> t -> p...".
      - Controls: Go, Fit, Collapse all, Expand all, Toggle markings,
                  Transition subgraph, Marking subgraph,
                  Export SVG (Graphviz) for visible or full graph.
    """
    import json

    # ---- Prepare data for the viewer ----
    data = {
        "places": net.places,
        "nodes": [{"id": f"n{idx}", "idx": idx, "marking": list(tup)} for idx, tup in rg.nodes],
        "edges": [{"src": f"n{i}", "t": t, "dst": f"n{j}"} for i, t, j in rg.edges],
        "meta": {"count_nodes": len(rg.nodes), "count_edges": len(rg.edges)},
    }

    # Outgoing adjacency (objects) for expansion UI
    adj = {n["id"]: {"nodes": [], "edges": []} for n in data["nodes"]}
    node_by_id = {n["id"]: n for n in data["nodes"]}
    for e in data["edges"]:
        s, d = e["src"], e["dst"]
        if node_by_id[d] not in adj[s]["nodes"]:
            adj[s]["nodes"].append(node_by_id[d])
        adj[s]["edges"].append(e)

    # Transition I/O map (for right-click edge labels)
    trans_io = {
        tname: {
            "inputs": sorted(list(t.input_arcs.keys())),
            "outputs": sorted(list(t.output_arcs.keys())),
        }
        for tname, t in net.transitions.items()
    }

    # Pure ID-based successors (global) for robust coloring
    outs_by_id = {n["id"]: [] for n in data["nodes"]}
    for e in data["edges"]:
        outs_by_id[e["src"]].append(e["dst"])

    # Safe JSON embedding (avoid </script> issues)
    def safe_json(obj):
        return json.dumps(obj).replace("</", "<\\/")

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>{title}</title>
<meta name="viewport" content="width=device-width, initial-scale=1" />
<style>
  body {{ margin: 0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; }}
  header {{ padding: 10px 12px; border-bottom: 1px solid #ddd; display:flex; gap:10px; align-items:center; flex-wrap: wrap; }}
  #cy {{ width: 100vw; height: calc(100vh - 152px); display:block; }}
  input[type="text"], select {{ padding: 6px 8px; border: 1px solid #ccc; border-radius: 8px; }}
  button {{ padding: 6px 10px; border: 1px solid #ccc; border-radius: 8px; background:#f8f8f8; cursor:pointer; }}
  button:hover {{ background:#f0f0f0; }}
  .pill {{ font-size: 12px; padding: 2px 6px; border-radius: 999px; background: #eee; border:1px solid #ddd; }}
  .legend {{ display:flex; align-items:center; gap:8px; margin-left:auto; color:#666; }}
  .swatch {{ width:12px; height:12px; border-radius:3px; border:1px solid #999; display:inline-block; }}
  .group {{ display:flex; gap:8px; align-items:center; }}
</style>

<!-- Cytoscape core -->
<script src="https://cdn.jsdelivr.net/npm/cytoscape@3.26.0/dist/cytoscape.min.js"></script>

<!-- Viz.js (Graphviz in JS) -->
<script src="https://cdn.jsdelivr.net/npm/viz.js@2.1.2/viz.js"></script>
<script src="https://cdn.jsdelivr.net/npm/viz.js@2.1.2/full.render.js"></script>
</head>
<body>
<header>
  <strong>{title}</strong>
  <span class="pill">Nodes: {len(rg.nodes)}</span>
  <span class="pill">Edges: {len(rg.edges)}</span>

  <div class="group">
    <input id="nodeSearch" type="text" placeholder="Go to node index, e.g. 0 or 42" />
    <button id="goBtn">Go</button>
    <button id="fitBtn">Fit</button>
    <button id="collapseBtn">Collapse all</button>
    <button id="expandBtn">Expand all</button>
    <button id="toggleLabelsBtn">Toggle markings</button>
  </div>

  <div class="group">
    <input id="tFilter" type="text" placeholder="Transition label, e.g. t1" />
    <button id="filterBtn">Show t-subgraph</button>
    <button id="clearFilterBtn">Clear filter</button>
  </div>

  <div class="group">
    <label for="placeSelect" style="color:#555;">Place:</label>
    <select id="placeSelect"></select>
    <select id="opSelect">
      <option value="==">==</option>
      <option value="!=">!=</option>
      <option value="<">&lt;</option>
      <option value="<=">&le;</option>
      <option value=">">&gt;</option>
      <option value=">=">&ge;</option>
    </select>
    <input id="valueInput" type="text" placeholder="value, e.g. 5" style="width:90px;" />
    <button id="markingFilterBtn">Show marking-subgraph</button>
  </div>

  <div class="group">
    <button id="exportSvgGraphvizBtn">Export SVG (Graphviz)</button>
  </div>

  <div class="legend">
    <span>Legend:</span>
    <span class="swatch" style="background:#89CFF0;border-color:#2A73B7"></span><span>collapsed</span>
    <span class="swatch" style="background:#C7A0E8;border-color:#6A1B9A"></span><span>partial</span>
    <span class="swatch" style="background:#A6E3A1;border-color:#2E7D32"></span><span>expanded</span>
  </div>
</header>

<div id="cy"></div>

<!-- Safely embed the full RG context as JSON (not as code) -->
<script id="rg-ctx" type="application/json">
{{
  "DATA": {safe_json(data)},
  "ADJ": {safe_json(adj)},
  "TRANS_IO": {safe_json(trans_io)},
  "OUTS_MAP": {safe_json(outs_by_id)}
}}
</script>

<script>
  // Pull JSON context
  const CTX      = JSON.parse(document.getElementById('rg-ctx').textContent);
  const DATA     = CTX.DATA;
  const ADJ      = CTX.ADJ;
  const TRANS_IO = CTX.TRANS_IO;
  const OUTS_MAP = CTX.OUTS_MAP;
  const seedId   = "n0";

  // Mode influences purple color for 0-visible-edges-but-has-global-successors
  let currentMode = 'default';

  // Populate Places dropdown
  const placeSelect = document.getElementById('placeSelect');
  (DATA.places || []).forEach(p => {{
    const opt = document.createElement('option');
    opt.value = p; opt.textContent = p;
    placeSelect.appendChild(opt);
  }});

  // Labels
  let showMarkings = true;
  function buildFullLabel(n) {{ return n.idx + ": (" + DATA.places.map((p,i) => p + "=" + n.marking[i]).join(", ") + ")"; }}
  function buildIdxLabel(n)  {{ return "" + n.idx; }}

  function cyNode(n) {{
    return {{
      group: "nodes",
      data: {{ id: n.id, idx: n.idx, label: showMarkings ? buildFullLabel(n) : buildIdxLabel(n) }},
      classes: "collapsed"
    }};
  }}
  function cyEdge(e) {{
    return {{
      group: "edges",
      data: {{ id: e.src + "→" + e.t + "→" + e.dst, source: e.src, target: e.dst, label: e.t }},
    }};
  }}

  // Pretty I/O for transitions (edge right-click)
  function ioLabelForTransition(tName) {{
    const io = TRANS_IO[tName];
    if (!io) return tName;
    const left = (io.inputs || []).join(" ");
    const right = (io.outputs || []).join(" ");
    return (left ? left + " " : "") + "-> " + tName + " ->" + (right ? " " + right : "");
  }}

  // Init Cytoscape
  const cy = cytoscape({{
    container: document.getElementById('cy'),
    elements: [],
    style: [
      {{ selector: 'node.collapsed', style: {{ 'label': 'data(label)', 'text-wrap': 'wrap', 'text-max-width': '360px', 'font-size': 10, 'background-color': '#89CFF0', 'border-color': '#2A73B7', 'border-width': 1, 'color': '#111', 'text-valign': 'center', 'text-halign': 'center' }} }},
      {{ selector: 'node.partial',   style: {{ 'label': 'data(label)', 'text-wrap': 'wrap', 'text-max-width': '360px', 'font-size': 10, 'background-color': '#C7A0E8', 'border-color': '#6A1B9A', 'border-width': 1, 'color': '#111', 'text-valign': 'center', 'text-halign': 'center' }} }},
      {{ selector: 'node.expanded',  style: {{ 'label': 'data(label)', 'text-wrap': 'wrap', 'text-max-width': '360px', 'font-size': 10, 'background-color': '#A6E3A1', 'border-color': '#2E7D32', 'border-width': 1, 'color': '#111', 'text-valign': 'center', 'text-halign': 'center' }} }},
      {{ selector: 'edge',           style: {{ 'curve-style': 'bezier', 'target-arrow-shape': 'triangle', 'line-color': '#bbb', 'target-arrow-color': '#bbb', 'width': 1.2, 'label': 'data(label)', 'font-size': 9, 'text-background-color': '#fff', 'text-background-opacity': 0.8, 'text-background-padding': 1 }} }}
    ],
    layout: {{ name: 'cose', animate: false }},
    wheelSensitivity: 0.15,
    minZoom: 0.1,
    maxZoom: 4
  }});

  // Track visible elements
  const presentNodes = new Set();
  const presentEdges = new Set();
  const edgesIoMode  = new Set();

  // Node coloring based on VISIBLE edges vs GLOBAL successor count
  function updateNodeClass(id) {{
    const ele = cy.$id(id);
    if (ele.empty()) return;

    const outs = OUTS_MAP[id] || [];
    const total = outs.length;
    let visible = 0;
    for (const dst of outs) {{
      const hasEdge = cy.edges(`[source = "${{id}}"][target = "${{dst}}"]`).nonempty();
      if (hasEdge) visible += 1;
    }}

    ele.removeClass('collapsed partial expanded');
    if (total === 0) {{ ele.addClass('expanded'); return; }}
    if (visible === total) {{ ele.addClass('expanded'); return; }}
    if (visible === 0) {{
      if (currentMode === 'default') ele.addClass('collapsed');
      else ele.addClass('partial');  // in filtered modes, zero visible edges but has successors
      return;
    }}
    ele.addClass('partial');
  }}

  function recomputeAllNodeClasses() {{
    cy.nodes().forEach(n => updateNodeClass(n.id()));
  }}

  // Graph mutations
  function addNodeIfMissing(id) {{
    if (presentNodes.has(id)) return false;
    const n = DATA.nodes.find(x => x.id === id);
    if (!n) return false;
    cy.add(cyNode(n));
    presentNodes.add(id);
    return true;
  }}
  function addEdgeIfMissing(e) {{
    const eid = e.src + "→" + e.t + "→" + e.dst;
    if (presentEdges.has(eid)) return false;
    addNodeIfMissing(e.src);
    addNodeIfMissing(e.dst);
    cy.add(cyEdge(e));
    presentEdges.add(eid);
    return true;
  }}

  function expandNeighbors(id) {{
    const pack = ADJ[id];
    if (!pack) return;
    let changed = false;
    for (const n of pack.nodes) {{ if (addNodeIfMissing(n.id)) changed = true; }}
    for (const e of pack.edges) {{ if (addEdgeIfMissing(e)) changed = true; }}
    if (changed) cy.layout({{ name: 'cose', animate: false }}).run();
    recomputeAllNodeClasses();
  }}

  function focusNodeByIdx(idx) {{
    const id = "n" + idx;
    const ele = cy.$id(id);
    if (ele.nonempty()) {{
      cy.fit(ele, 50);
    }} else {{
      if (addNodeIfMissing(id)) {{
        expandNeighbors(id);
        cy.layout({{ name: 'cose', animate: false }}).run();
        const ele2 = cy.$id(id);
        if (ele2.nonempty()) cy.fit(ele2, 50);
      }}
    }}
  }}

  function collapseAll() {{
    currentMode = 'default';
    cy.elements().remove();
    presentNodes.clear();
    presentEdges.clear();
    edgesIoMode.clear();
    addNodeIfMissing(seedId);
    cy.layout({{ name: 'cose', animate: false }}).run();
    recomputeAllNodeClasses();
    cy.fit(cy.$id(seedId), 60);
  }}

  function expandAll() {{
    currentMode = 'default';
    const n = DATA.nodes.length;
    if (n > {expand_all_confirm_threshold}) {{
      const ok = confirm("This will render " + n + " nodes and " + DATA.edges.length + " edges. Continue?");
      if (!ok) return;
    }}
    for (const nd of DATA.nodes) addNodeIfMissing(nd.id);
    for (const e of DATA.edges) addEdgeIfMissing(e);
    cy.layout({{ name: 'cose', animate: false }}).run();
    recomputeAllNodeClasses();
    cy.fit(undefined, 60);
  }}

  // Label toggles
  function refreshAllLabels() {{
    cy.nodes().forEach(node => {{
      const id = node.id();
      const n = DATA.nodes.find(x => x.id === id);
      node.data('label', showMarkings ? buildFullLabel(n) : buildIdxLabel(n));
    }});
  }}
  function toggleAllLabels() {{ showMarkings = !showMarkings; refreshAllLabels(); }}
  function toggleNodeLabel(id) {{
    const node = cy.$id(id);
    if (node.nonempty()) {{
      const n = DATA.nodes.find(x => x.id === id);
      const full = buildFullLabel(n), idx = buildIdxLabel(n);
      node.data('label', node.data('label') === full ? idx : full);
    }}
  }}

  // Transition subgraph
  function showTransitionSubgraph(tLbl) {{
    currentMode = 'transition_filter';
    const edges = DATA.edges.filter(e => e.t === tLbl);
    if (edges.length === 0) {{ alert("No edges with label '" + tLbl + "'."); return; }}
    const nodesSet = new Set(); edges.forEach(e => {{ nodesSet.add(e.src); nodesSet.add(e.dst); }});

    cy.elements().remove();
    presentNodes.clear(); presentEdges.clear(); edgesIoMode.clear();

    for (const id of nodesSet) addNodeIfMissing(id);
    for (const e of edges)    addEdgeIfMissing(e);

    cy.layout({{ name: 'cose', animate: false }}).run();
    recomputeAllNodeClasses();
    cy.fit(undefined, 60);
  }}

  // Marking subgraph
  function cmp(a, op, b) {{
    if (op === '==') return a === b;
    if (op === '!=') return a !== b;
    if (op === '<')  return a <  b;
    if (op === '<=') return a <= b;
    if (op === '>')  return a >  b;
    if (op === '>=') return a >= b;
    return false;
  }}
  function showMarkingSubgraph(placeName, op, valueStr) {{
    currentMode = 'marking_filter';
    const idx = (DATA.places || []).indexOf(placeName);
    if (idx < 0) {{ alert("Unknown place: " + placeName); return; }}
    const v = parseInt(valueStr, 10);
    if (!Number.isFinite(v)) {{ alert("Provide an integer value."); return; }}

    const nodeIds = DATA.nodes.filter(n => cmp(n.marking[idx], op, v)).map(n => n.id);
    if (nodeIds.length === 0) {{ alert("No nodes satisfy: " + placeName + " " + op + " " + v); return; }}

    const allowed = new Set(nodeIds);
    const edges = DATA.edges.filter(e => allowed.has(e.src) && allowed.has(e.dst));

    cy.elements().remove();
    presentNodes.clear(); presentEdges.clear(); edgesIoMode.clear();

    for (const id of nodeIds) addNodeIfMissing(id);
    for (const e of edges)    addEdgeIfMissing(e);

    cy.layout({{ name: 'cose', animate: false }}).run();
    recomputeAllNodeClasses();
    cy.fit(undefined, 60);
  }}

  // Export helpers (Save Picker + fallback)
  async function saveTextWithPicker(defaultName, mime, text) {{
    if (window.showSaveFilePicker) {{
      try {{
        const handle = await window.showSaveFilePicker({{
          suggestedName: defaultName,
          types: [{{ description: 'SVG image', accept: {{ [mime]: ['.svg'] }} }}]
        }});
        const w = await handle.createWritable();
        await w.write(new Blob([text], {{ type: mime }}));
        await w.close();
        return true;
      }} catch (_) {{ /* fallback below */ }}
    }}
    const blob = new Blob([text], {{ type: mime }});
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement('a');
    a.href = url; a.download = defaultName;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => {{ URL.revokeObjectURL(url); a.remove(); }}, 1500);
    return true;
  }}

  // Build DOT from visible or full data, then export via Viz.js
  function buildDotFromVisible() {{
    const nodes = cy.nodes().map(n => n.id());
    const nodeSet = new Set(nodes);
    const edges = cy.edges().map(e => ({{
      src: e.data('source'),
      dst: e.data('target'),
      lbl: e.data('label') || ''
    }}));
    const nodeLines = nodes.map(id => {{
      const n = cy.$id(id);
      const safe = ('' + (n.data('label') || id)).replace(/"/g, '\\\\\"');
      return `  "${{id}}" [label="${{safe}}"];`;
    }});
    const edgeLines = edges
      .filter(e => nodeSet.has(e.src) && nodeSet.has(e.dst))
      .map(e => {{
        const safe = ('' + e.lbl).replace(/"/g, '\\\\\"');
        return `  "${{e.src}}" -> "${{e.dst}}" [label="${{safe}}"];`;
      }});
    return [
      'digraph RG {{',
      '  rankdir=LR;',
      '  node [shape=box, fontsize=10];',
      ...nodeLines,
      ...edgeLines,
      '}}'
    ].join('\\n');
  }}
  function buildDotFromAllData() {{
    const nodeLines = (DATA.nodes || []).map(n => {{
      const label = `${{n.idx}}: (` + DATA.places.map((p,i)=> `${{p}}=${{n.marking[i]}}`).join(', ') + ')';
      const safe = label.replace(/"/g, '\\\\\"');
      return `  "${{n.id}}" [label="${{safe}}"];`;
    }});
    const edgeLines = (DATA.edges || []).map(e => {{
      const safe = ('' + e.t).replace(/"/g, '\\\\\"');
      return `  "${{e.src}}" -> "${{e.dst}}" [label="${{safe}}"];`;
    }});
    return [
      'digraph RG {{',
      '  rankdir=LR;',
      '  node [shape=box, fontsize=10];',
      ...nodeLines,
      ...edgeLines,
      '}}'
    ].join('\\n');
  }}
  async function exportSvgGraphviz(useVisible=true) {{
    const dot = useVisible ? buildDotFromVisible() : buildDotFromAllData();
    try {{
      const viz = new Viz();
      const svgStr = await viz.renderString(dot, {{ engine: 'dot' }});
      await saveTextWithPicker(
        useVisible ? 'rg_visible.svg' : 'rg_full_graphviz.svg',
        'image/svg+xml;charset=utf-8',
        svgStr
      );
    }} catch (err) {{
      console.error('Graphviz export failed:', err);
      alert('Graphviz export failed. See console for details.');
    }}
  }}

  // Seed & interactions
  collapseAll();
  cy.on('tap', 'node',  evt => {{ expandNeighbors(evt.target.id()); }});
  cy.on('cxttap', 'node', evt => {{ toggleNodeLabel(evt.target.id()); }});
  cy.on('cxttap', evt => {{ if (evt.target === cy) toggleAllLabels(); }});
  cy.on('cxttap', 'edge', evt => {{
    const edge = evt.target;
    const id = edge.data('id'); // "src→t→dst"
    const parts = id.split("→");
    const tname = parts.length === 3 ? parts[1] : edge.data('label');
    if (edgesIoMode.has(id)) {{
      edge.data('label', tname);
      edgesIoMode.delete(id);
    }} else {{
      edge.data('label', ioLabelForTransition(tname));
      edgesIoMode.add(id);
    }}
  }});

  // Header controls
  document.getElementById('fitBtn').onclick      = () => cy.fit(undefined, 40);
  document.getElementById('collapseBtn').onclick = () => collapseAll();
  document.getElementById('expandBtn').onclick   = () => expandAll();
  document.getElementById('toggleLabelsBtn').onclick = () => toggleAllLabels();

  document.getElementById('goBtn').onclick = () => {{
    const val = (document.getElementById('nodeSearch').value || '').trim();
    if (!val) return;
    const idx = parseInt(val, 10);
    if (!Number.isFinite(idx)) return;
    focusNodeByIdx(idx);
  }};
  document.getElementById('nodeSearch').addEventListener('keydown', (e) => {{
    if (e.key === 'Enter') document.getElementById('goBtn').click();
  }});

  document.getElementById('filterBtn').onclick = () => {{
    const tLbl = (document.getElementById('tFilter').value || '').trim();
    if (!tLbl) return;
    showTransitionSubgraph(tLbl);
  }};
  document.getElementById('clearFilterBtn').onclick = () => collapseAll();

  document.getElementById('markingFilterBtn').onclick = () => {{
    const place = document.getElementById('placeSelect').value;
    const op    = document.getElementById('opSelect').value;
    const val   = (document.getElementById('valueInput').value || '').trim();
    if (!place || !op || !val) return;
    showMarkingSubgraph(place, op, val);
  }};

  // Export SVG (Graphviz)
  document.getElementById('exportSvgGraphvizBtn').onclick = () => {{
    // true -> export only what is currently visible; set to false for full RG
    exportSvgGraphviz(true);
  }};
</script>
</body>
</html>
"""
    return html


# --------------------------------------------------------------------
# 5) Convenience: generate + save DOT / JSON / HTML in one call
# --------------------------------------------------------------------


def generate_and_save_rg(
    net: CorePN,
    M0: dict[str, int],
    out_dir: str | Path = ".",
    out_prefix: str = "rg",
    max_states: int | None = 150_000,
    max_depth: int | None = 50_000,
    html_title: str = "PN Reachability Graph",
    save_dot: bool = True,
    save_json: bool = True,
    save_html: bool = True,
) -> dict:
    """
    End-to-end helper:
      1) build reachability graph with BFS (bounded by max_states/max_depth),
      2) save to DOT/JSON/HTML (expand-on-click viewer),
      3) return a summary dict with paths and counts.

    Returns:
      {
        "rg": RG,
        "paths": {"dot": Path|None, "json": Path|None, "html": Path|None},
        "counts": {"nodes": int, "edges": int},
      }
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1) Generate reachability graph
    rg = generate_rg(net, M0, max_states=max_states, max_depth=max_depth)

    paths = {"dot": None, "json": None, "html": None}

    # 2) DOT
    if save_dot:
        dot_path = out_dir / f"{out_prefix}.dot"
        dot_path.write_text(to_dot(net, rg), encoding="utf-8")
        paths["dot"] = dot_path

    # 3) JSON
    if save_json:
        json_path = out_dir / f"{out_prefix}.json"
        json_path.write_text(json.dumps(to_json(net, rg), indent=2), encoding="utf-8")
        paths["json"] = json_path

    # 4) Interactive HTML viewer
    if save_html:
        html_path = out_dir / f"{out_prefix}_viewer.html"
        html_path.write_text(to_html_view(net, rg, title=html_title), encoding="utf-8")
        paths["html"] = html_path

    info = {
        "rg": rg,
        "paths": paths,
        "counts": {"nodes": len(rg.nodes), "edges": len(rg.edges)},
    }

    # Optional: brief console message (can be removed if you prefer silent)
    msg_parts = []
    if paths["dot"]:
        msg_parts.append(str(paths["dot"]))
    if paths["json"]:
        msg_parts.append(str(paths["json"]))
    if paths["html"]:
        msg_parts.append(str(paths["html"]))
    if msg_parts:
        print("Saved:", ", ".join(msg_parts))

    return info


# Example usage:
# Assuming you already built `core` and M0:
# core = from_tpn(sim)
# M0 = {p: sim.marking.get(p, 0) for p in core.places}

# result = generate_and_save_rg(
#     net=core,
#     M0=M0,
#     out_dir=".",
#     out_prefix="rg",
#     max_states=150_000,
#     max_depth=50_000,
#     html_title="PN Reachability Graph"
# )

# # Access what you need:
# print("Nodes:", result["counts"]["nodes"], "Edges:", result["counts"]["edges"])
# print("DOT:",  result["paths"]["dot"])
# print("JSON:", result["paths"]["json"])
# print("HTML:", result["paths"]["html"])
