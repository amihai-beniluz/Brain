# The CNS Connectome Atlas — A Complete Guide

You built a directed graph of the human central nervous system: 150 anatomical regions, 500+ signed and neurotransmitter-tagged connections, organized into 13 functional systems and 12 large-scale brain networks, all rendered as a navigable, physically-pinned 3D atlas in a single self-contained HTML file. This guide covers how to get the most out of it — as an explorer, a student, and as the developer who'll keep extending it.

---

## Table of Contents

1. [Quick Start](#quick-start)
2. [The Mental Model](#the-mental-model)
3. [Navigating the 3D Space](#navigating-the-3d-space)
4. [Reading a Node or Edge](#reading-a-node-or-edge)
5. [The Search Bar](#the-search-bar)
6. [Functional Systems — Isolating a Circuit](#functional-systems--isolating-a-circuit)
7. [The Brain State Engine](#the-brain-state-engine)
8. [Two Ways to Color the Brain: Region vs. Network](#two-ways-to-color-the-brain-region-vs-network)
9. [Guided Explorations Worth Trying](#guided-explorations-worth-trying)
10. [Extending the Atlas (Developer Guide)](#extending-the-atlas-developer-guide)
11. [How the Atlas Protects Itself](#how-the-atlas-protects-itself)
12. [Design Choices That Look Like Bugs But Aren't](#design-choices-that-look-like-bugs-but-arent)
13. [Troubleshooting](#troubleshooting)
14. [Appendix: Full Reference Tables](#appendix-full-reference-tables)

---

## Quick Start

```bash
# from the project root, with the venv active
pip install -r requirements.txt        # networkx — the only runtime dependency
python -m brain                        # builds the graph, runs every integrity check, writes the atlas
```

This prints a full build log — pathway construction, bilateral-symmetry enforcement, connectivity audits, per-system wiring reports — and ends with:

```
[+] 3D Atlas 'cns_complete_atlas.html' written (271 nodes, 521 edges).
[+] Success! The atlas has been generated: cns_complete_atlas.html
```

Open that file in any modern browser. It needs an internet connection once, to pull `d3` and `3d-force-graph` from the unpkg CDN — everything else (all node data, all 521 edges, every description) is embedded directly in the file. You can email it, put it on a USB stick, or host it anywhere; it's one HTML file, nothing else required.

If you're developing rather than just viewing, also run:

```bash
pip install -r requirements-dev.txt    # adds pytest
pytest                                 # 7 structural-integrity tests, should all pass
```

---

## The Mental Model

Before touching the viewer, it helps to know what you're looking at. The atlas models the nervous system at four layers simultaneously, and you can look at it through any of them:

| Layer | What it answers | Where you see it |
|---|---|---|
| **Region** | Where is this, anatomically? (Cortex, Diencephalon, Brainstem, Spinal Cord, Ventricles, Peripheral, Limbic) | Node color in the default view; the bottom-left legend |
| **Functional System** | What behavioral circuit is this part of? (Visual, Motor, Basal Ganglia, Cerebellar, Autonomic, ...) | The "Functional Systems" button panel, top-left |
| **Functional Network** | What large-scale brain network does this belong to? (Default Mode, Salience, Executive Control, ...) | The "Functional Networks" legend, top-right, and the "Networks" color mode |
| **Brain State** | How active is each network *right now*, in a given mental/physiological state? | The Brain State Engine dropdown, top-right |

A single node — say, the amygdala — has an anatomical location (Limbic region), belongs to a functional system (Limbic), and is tagged to a functional network (Salience). All three are true at once; the atlas just lets you choose which lens to look through.

Every connection also carries three pieces of real neurophysiology, visible on hover:
- **Tract name** — the actual white-matter pathway (e.g. "Pyramidal Decussation — Lateral CST")
- **Sign** — Excitatory (green), Inhibitory (red), or Modulatory (blue-grey)
- **Neurotransmitter** — Glutamate, GABA, Dopamine, Serotonin, ACh, and others

---

## Navigating the 3D Space

| Action | Control |
|---|---|
| Rotate | Left-click + drag |
| Zoom | Scroll wheel |
| Pan | Right-click + drag |
| Focus on a node | Click it |
| Clear focus | Click empty space, or hit "Show all / reset" |
| Return to the framed overview | "⟲ Reset View" button (bottom-center) |

All 271 nodes are **pinned** — physics cannot move them, and you cannot drag them. Their positions are real, MNI-inspired anatomical coordinates (scaled for visibility), not a force-directed layout guess. When you see V1 sitting posterior to the parietal cortex, that's actual anatomy, not a graph-drawing artifact.

The initial camera angle is deliberately tilted ~10% downward and pulled back 25% beyond the "perfect" framing, so you get an immediate sense of depth before you start exploring. Reset View always returns you to the tight, perfectly-centered framing computed from the live bounding box of all nodes — it recalculates every time, so it stays correct even if you add new regions.

---

## Reading a Node or Edge

**Hover a node** and the left panel shows its full name, its anatomical region (color-coded), its functional system, its one-line clinical/anatomical description, and its live (x, y, z) position.

**Hover an edge** and you get the tract name, direction (`Source → Target`), neurotransmitter, and Excitatory/Inhibitory/Modulatory tag, plus a short mechanistic description (e.g. *"GABAergic inhibitory projection hyperpolarizing and suppressing the postsynaptic neuron"*).

**Click a node** to lock that information in the panel and trigger **Focus + Context** highlighting: the clicked node, everything directly connected to it, and those connecting edges stay fully lit; everything else fades to near-invisible. This is the fastest way to trace one node's immediate wiring — click through a chain of nodes to walk a pathway step by step.

---

## The Search Bar

Top-center. Type any region name or abbreviation — "hippocampus," "PFC," "V1," "SNc" — and a dropdown appears live as you type (searches both full names and internal IDs). Use `↑`/`↓` to move through results, `Enter` to jump to the highlighted one (or the top result if you haven't moved the selector), `Esc` to dismiss.

Selecting a result flies the camera to that node, opens its detail panel, and applies the same Focus + Context highlighting as a direct click — so search is really just "click, but you don't have to find it by eye first." Useful the moment you know what you're looking for but it's buried behind fifty other nodes.

---

## Functional Systems — Isolating a Circuit

The panel on the left lists every functional system as a clickable button, with its node count:

- **Visual**, **Auditory**, **Motor**, **Somatosensory**, **Limbic**, **Autonomic**, **Basal Ganglia**, **Cerebellar**, **Higher Cortical**, **ARAS / Modulatory**, **Olfactory**, **Vestibular**, **Ventricular (CSF)**

Clicking one isolates that system: every member node stays lit, every internal connection (both endpoints inside the system) stays lit, and everything else dims. The detail panel switches to an educational write-up — a clinical-style paragraph explaining the circuit's function and what happens when it's damaged, followed by the full list of member node IDs.

This is the single best way to actually *learn* from the atlas rather than just admire it: pick a system, read the description, then rotate the (now-isolated) circuit in 3D to see its actual shape — which nodes are hubs, which pathways cross the midline, where the loops close.

Click **"Show all / reset"** (or empty space) to release the isolation.

---

## The Brain State Engine

This is the atlas's most distinctive feature: instead of a single static picture of "the brain," you can animate it through eight physiologically distinct states and watch activity flow change in real time.

Open the dropdown (top-right, "Brain State Engine") and pick a state:

| State | Dominant band | What it represents |
|---|---|---|
| **High Focus (Gamma)** | 30–100 Hz | Intense concentration, complex problem-solving |
| **Anxiety (Beta)** | 20–30 Hz | Hyper-vigilance, threat scanning |
| **Normal Awake** | 12–20 Hz | Routine daily function |
| **Relaxed (Alpha)** | 8–12 Hz | Light meditation, zoning out |
| **Twilight (Theta)** | 4–8 Hz | Hypnagogia, pre-sleep creativity |
| **Deep Sleep** | 0.5–4 Hz (Delta) | Physical restoration, glymphatic clearance |
| **REM Dreaming** | Mixed | Dreaming, muscle atonia, emotional intensity |
| **Lucid Dreaming** | Mixed | Dreaming with restored executive awareness |

Selecting a state assigns a 0–1 activity level to each of the 12 functional networks and smoothly animates (600ms ease) every edge's particle flow speed to match — edges inside a highly active network visibly speed up; edges in a quiet network slow down. The **Functional Networks legend** (below the state selector) animates in lockstep: each row's activity bar fills to match, and any network at ≥70% activity gets a pulsing dot so you can spot "what's firing" at a glance.

Try switching from **Normal Awake** to **Deep Sleep** and watch the CSF/Glymphatic network light up (waste clearance peaks during sleep) while the frontoparietal and executive-control networks go quiet. Or go from **Normal Awake** to **Anxiety (Beta)** and watch the Salience and Limbic networks spike.

Click any row in the Functional Networks legend to isolate that network the same way the Functional Systems panel isolates a system — full member-node highlighting plus a clinical description (e.g. click "SN" to read about the salience network and see exactly which nodes compose it).

---

## Two Ways to Color the Brain: Region vs. Network

Just above the network legend: **"Colour nodes by: Regions / Networks."**

- **Regions** (default): nodes colored by anatomical location, edges colored by sign (green/red/blue-grey). This is the anatomy-first view.
- **Networks**: nodes and edges tinted by their functional-network membership, with brightness scaled to that network's *current* activity level under the selected Brain State. This is the systems-neuroscience view — switch to it, then cycle through Brain States, to watch the color of the whole brain shift with cognitive/physiological state.

Both modes respect the current Focus + Context highlight, so you can isolate a system *and* switch to network coloring to see how a single functional circuit maps onto the large-scale networks.

---

## Guided Explorations Worth Trying

A few paths through the atlas that showcase what it's actually good for:

1. **Trace the pupillary light reflex.** Search "Retina," click it, then follow its lit connections to Pretectal, then to Posterior_Commissure, then bilaterally to EW, then to Ciliary_G, then to Eye_Muscles. You're watching a five-synapse reflex arc, including the bilateral consensual-response wiring, laid out in 3D.

2. **Watch the corticospinal decussation.** Search "M1," follow it down through Internal_Capsule → Cerebral_Peduncle → Medullary_Pyramid → Pyramidal_Decussation, and see the ~80/20 crossed/uncrossed split to the anterior horn — the anatomical basis of why a stroke on one side of the brain paralyzes the *opposite* side of the body.

3. **Isolate the Basal Ganglia system** and rotate it. Notice it splits into two separate hemispheric clusters with no direct bridge between them — that's not a bug (see below), it's the actual architecture: the left and right action-selection loops only talk to each other indirectly, through the cortex.

4. **Isolate the Cerebellar system** and find the Guillain-Mollaret triangle: Dentate → Red Nucleus → Inferior Olive → back to the cerebellar cortex → back to Dentate. A closed four-node loop responsible for motor timing and error correction.

5. **Flip through every Brain State with "Networks" coloring active** and just watch. It's the fastest way to build intuition for which networks trade off against each other (e.g. DMN vs. ECN, the classic anti-correlated pair).

---

## Extending the Atlas (Developer Guide)

The codebase is small and deliberately readable:

```
brain/
  data.py         Pure data: node metadata, region/system/network tables, brain states
  builder.py      CnsGraphBuilder — build_* pathway methods, validation/audit methods
  html_export.py  Serializes the graph + injects it into template.html
  template.html   All HTML/CSS/JS for the viewer (kept out of Python to avoid brace-escaping)
  __main__.py     Orchestrates: build every pathway → validate → export
tests/
  test_graph_integrity.py   7 structural-integrity tests (pytest)
```

### Adding a new region

1. Add an entry to `NODE_METADATA` in `data.py`: `(full_name, abbreviation, description)`.
2. Add coordinates to `anatomical_coords` in `data.py`: `(lateral, anterior_posterior, superior_inferior)` in MNI-ish units — look at a nearby existing structure for scale.
3. Add it to `NODE_NETWORK` — which of the 12 functional networks (DMN, SN, ECN, LIM, FPN, DAN, VAN, AUD, SMN, CB, ANS, CSF) it belongs to. This is required; the atlas asserts 100% node coverage.
4. In the relevant `build_*` method in `builder.py`, call `self.add_node_smart("Name", system_label, region, coords, is_bilateral=True)`.

### Adding a new connection

Use the four bilateral helpers on `CnsGraphBuilder` rather than raw `add_path_edge` — they exist specifically to prevent a bug class that has bitten this project before (ghost nodes from mismatched sidedness):

| Helper | Use for |
|---|---|
| `_bi(src, dst, ...)` | Ipsilateral: L→L and R→R |
| `_cross(src, dst, ...)` | Decussating: L→R and R→L |
| `_to_m(src, dst_mid, ...)` | Bilateral source converging on a midline target |
| `_from_m(src_mid, dst, ...)` | Midline source broadcasting to both sides |

**The rule that matters most:** if either endpoint is a midline node (listed in the `MIDLINE` frozenset in `data.py`), you must use `_to_m`/`_from_m`, never `_bi`/`_cross` — those assume both sides of both endpoints exist. Getting this wrong silently creates orphan `_L`/`_R` ghost nodes with no metadata (networkx auto-creates edge endpoints that don't exist yet). This exact mistake happened during this project's own development and was only caught because `pytest` failed on `test_no_ghost_sinks` — which is exactly why that test exists now.

### Before you commit

```bash
python -m brain   # rebuild — watch for [X] or [GHOST SINK] or [WARN] in the console
pytest             # must be 7/7 passing
```

---

## How the Atlas Protects Itself

Six checks run automatically on every build, and are also enforced as hard test assertions in `tests/test_graph_integrity.py`:

1. **Full connectivity** — the whole graph must be one connected component.
2. **Bilateral symmetry** — every `_L`/`_R` pair must mirror correctly in 3D space.
3. **Edge symmetry** — an edge on one side must have its mirror-image counterpart on the other.
4. **No forbidden edges** — a small blocklist of anatomically-impossible direct connections (e.g. olfactory bulb directly to the contralateral trigone).
5. **No ghost sinks** — every node must either have an outgoing edge or be an explicitly sanctioned terminal effector (a muscle, a gland, a fluid-drainage sink).
6. **Every node has real metadata** — catches nodes that were only ever created implicitly as an edge endpoint, never properly defined.

Additionally, `validate_system_connectivity()` audits each of the 13 functional systems' *internal* wiring and reports how many disconnected clusters it splits into — the only system expected to report more than one is Basal Ganglia (see below).

If you ever see `[X]`, `[WARN]`, or `[GHOST SINK]` in the build output for anything other than the expected Basal Ganglia split, something regressed — `pytest` will fail too, and tell you exactly which check.

---

## Design Choices That Look Like Bugs But Aren't

**The Basal Ganglia split into two islands (left and right) with no bridge between them.** This is intentional, not missing wiring. The basal ganglia are modeled as a reinforcement-learning-style gating/action-selection loop per hemisphere, trained by the dopaminergic reward-prediction-error signal (SNc/VTA) — there is no interhemispheric striatal commissure in real anatomy. The two hemispheres' selection loops only communicate indirectly, by closing through the cortex (the cortico-striato-thalamo-cortical loop). Contrast this with the Cerebellar system, which *is* bridged at the midline — by the Vermis, modeling it as a supervised predictive controller rather than a gating network.

**Some nodes appear in two functional systems.** A handful of anatomical hub structures (`Visceral_Organs`, `PVN`, `CN_III_VI_Nuclei`, `Thal_VL`, `TRN`) genuinely serve two circuits and are promoted into a second system via `SYSTEM_EXTRA_NODES` — e.g. the paraventricular nucleus is built as a Limbic node but is also counted as an internal Autonomic member, because it's the master neuroendocrine/autonomic hub. This is deliberate cross-listing, not miscategorization.

**Several white-matter tracts and decussation points (Internal Capsule, Medullary Pyramid, Pyramidal Decussation) are modeled as graph nodes, not just edge labels.** This is a conscious tradeoff: it lets the atlas give these landmark structures their own 3D position and hover tooltip, at the cost of technical purity (a strict connectome graph would model only gray-matter synaptic sites as nodes). If you ever see this flagged as an "error" by an external reviewer, it's a modeling choice, not a mistake.

**The ventral posterolateral thalamic nucleus appears as two separate nodes, `VPL` and `Thal_VPL`.** Anatomically these are the same nucleus; the atlas splits it into a touch/proprioception node (`VPL`, fed by the DCML pathway) and a pain/temperature node (`Thal_VPL`, fed by the spinothalamic tract) sitting at nearly identical coordinates. This mirrors how some texts distinguish VPL subdivisions by input modality, but it is a deliberate simplification for keeping each ascending pathway's wiring legible, not two anatomically distinct structures — don't expect to find a real VPL/VPLc split in a dissection.

---

## Troubleshooting

**The atlas opens to a blank/black page.** Check your internet connection — the viewer loads `d3` and `3d-force-graph` from the unpkg CDN on open. If you need a fully offline version, vendor those two scripts locally and update the `<script src>` tags in `template.html`.

**Search does nothing.** Open the browser console (F12) — a `[Search] DOM elements not found` error means the page didn't finish loading correctly; try a hard refresh.

**The graph looks empty or a region is missing after you add a new node.** Run `python -m brain` from the terminal, not just refresh the browser — the HTML file is a static export and only reflects the state of the graph at the last build.

**A newly added node doesn't animate with the Brain State Engine (particles move at a fixed "ambient" speed).** It's missing an entry in `NODE_NETWORK` in `data.py` — every node must be tagged to one of the 12 functional networks for the state engine to drive its edges.

**`pytest` fails after an edit.** Read the assertion message — it names the exact offending node or edge. The most common cause by far is using `_bi`/`_cross` against a node that turns out to be midline; switch to `_to_m`/`_from_m`.

---

## Appendix: Full Reference Tables

### Anatomical Regions (7)

| Region | Color |
|---|---|
| Cortex | `#E53935` (red) |
| Limbic | `#8E24AA` (purple) |
| Diencephalon | `#1E88E5` (blue) |
| Brainstem | `#F06292` (pink) |
| Spinal Cord | `#FFB300` (amber) |
| Ventricles | `#00E676` (green) |
| Peripheral | `#757575` (grey) |

### Functional Systems (13)

Visual · Auditory · Motor · Somatosensory · Limbic · Autonomic · Basal Ganglia · Cerebellar · Higher Cortical · ARAS / Modulatory · Olfactory · Vestibular · Ventricular (CSF)

### Functional Networks (12)

| Code | Name |
|---|---|
| DMN | Default Mode |
| SN | Salience |
| ECN | Executive Control |
| LIM | Limbic |
| FPN | Frontoparietal |
| DAN | Dorsal Attention |
| VAN | Ventral Attention / Somatosensory |
| AUD | Auditory / Language |
| SMN | Somatomotor |
| CB | Cerebellar |
| ANS | Autonomic / Arousal |
| CSF | CSF / Glymphatic |

### Brain States (8)

High Focus (Gamma) · Anxiety (Beta) · Normal Awake · Relaxed (Alpha) · Twilight (Theta) · Deep Sleep · REM Dreaming · Lucid Dreaming

### Edge Sign Convention

| Sign | Meaning | Color |
|---|---|---|
| `+1` | Excitatory | Green `#43A047` |
| `-1` | Inhibitory | Red `#E53935` |
| `0` | Modulatory | Blue-grey `#666688` |

---

*150 regions. 521 connections. One HTML file. Go explore.*