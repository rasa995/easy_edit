# Easy Edit (QGIS 3.44 – 4.x)

Three editing tools in one plugin, in one toolbar:

| Button | Tool | What it does |
|---|---|---|
| 1 | **Reshape Tools** | One reshape line changes the features of all line and polygon layers in edit mode; shared boundaries move together (like ArcGIS Pro's Reshape with map topology). |
| 2 | **Edge Aligner** | One click moves an edge onto the nearest reference boundary; batch alignment with *Align all within tolerance*. |
| 3 | **Multi Layer Edit** | Selects features in several layers at once, starts/stops editing exactly those layers, and undoes/redoes an edit that changed several layers in one step. |
| 4, 5 | **Undo**, **Redo** | The shared Undo/Redo of Multi Layer Edit: takes back (applies again) the last edit in all the layers it changed. Without a shared step, the Undo/Redo of the active layer (as QGIS' own). |

Easy Edit replaces the separate plugins *Reshape Tools* (0.1.4), *Edge Aligner*
(0.8.2) and *Multi Layer Edit* (0.3.0). The tools work exactly as in those
plugins; each keeps its own button, drop-down or right-click menu and dialogs.
Built on QGIS core only (no third-party libraries).

## Install
Add the plugin repository once and get updates from the Plugin Manager
(Plugins > Manage and Install Plugins > Settings > Add…):

    https://raw.githubusercontent.com/rasa995/easy_edit/main/plugins.xml

Or: Plugins > Manage and Install Plugins > Install from ZIP > `easy_edit.<version>.zip`.

The **Easy Edit** toolbar appears with the three tool buttons and Undo/Redo (View > Toolbars shows
or hides it), and **Vector > Easy Edit** lists the three tools.

**Coming from the separate plugins:** uninstall *Reshape Tools*, *Edge
Aligner* and *Multi Layer Edit* in the Plugin Manager, otherwise their buttons
appear twice (Easy Edit reminds you in the message bar while they are still
installed). Your settings are kept: Reshape Tools' mode and options, Edge
Aligner's mode, tolerance, options and the reference layers saved in your
projects.

## Using the tools together
Clicking a button switches to that tool, as with the QGIS tools. The tools
combine well:

1. **Multi Layer Edit**: select features in the layers you want to edit (e.g.
   two polygons of two layers that share a boundary) and right click > *Start
   editing*.
2. **Reshape Tools** or **Edge Aligner**: edit. Both change all layers in edit
   mode that share the boundary, in one action.
3. **Undo** in the Easy Edit toolbar (or Multi Layer Edit: right click >
   *Undo*) takes that action back in all those layers at once, **Redo**
   applies it again. (QGIS' own Undo works per layer.)
4. **Multi Layer Edit**: right click > *Stop editing* for the layers with
   selected features.

## Reshape Tools

Reshape with topology: one reshape line changes the features of **all line and
polygon layers in edit mode**, and boundaries they share move together, like
ArcGIS Pro's Reshape tool with map topology. Built on QGIS core only (no
third-party libraries).

The standard QGIS Reshape Features tool changes one layer only, and with
topological editing on it just adds vertices to the neighbours. Reshape Tools
moves the shared boundary in every layer.

### Button and settings
The **Reshape (multi-layer)** button is the first button of the Easy Edit toolbar (one icon with a
drop-down arrow, like the Vertex Tool button). Click the icon to switch the tool
on and off; click the arrow **▾** for the settings:

- **Mode ▸** – *Topological* or *Independent* (see below).
- **Layers** – shows how many line/polygon layers are in edit mode; all of them
  take part.
- **Options ▸** – *Reshape lines with a single intersection*, *Pull
  neighbouring polygons along*, *Refuse new gaps
  and overlaps within a layer*, *Show preview while drawing*, and the
  *Shared-edge tolerance*.
- **Help…**

### Use
1. Toggle editing on every layer that should change (lines and/or polygons).
2. Switch the tool on and draw the reshape line: left click adds a vertex,
   **right click** or **Enter** applies, **Backspace** removes the last vertex,
   **Esc** cancels. Snapping and the Advanced Digitizing panel work as with the
   QGIS digitizing tools.
3. While you draw, the stretch that will be replaced (dashed orange), the new
   boundary (magenta) and the area in between (shaded) are shown. An info box
   next to the cursor names the layers and the number of features that will
   change, or, in orange, why the reshape would be refused.
4. Where there is another possible result (see the polygon rules below), the
   box shows "Result 1 of 2": **Tab** / **Shift+Tab** switches to the other one.
5. Undo with Ctrl+Z (one edit command per changed layer; QGIS undo is per layer).

### Reshape rules (as ArcGIS Pro)
- The feature takes the shape of the reshape line **between the first and the
  last place where the line crosses or touches it**. The rest of the line is
  ignored, so you can start and end a little beyond the boundary.
- **Polygons** need two contacts. Where the line runs **outside** the polygon,
  the polygon grows. Where it runs **inside**, the polygon is cut and the piece
  with the **greatest perimeter** is kept. Tab shows the other result (ArcGIS:
  "choose result on finish").
- **Lines** touched twice or more: the part between the first and last contact
  is replaced. Touched **once** (option *Reshape lines with a single
  intersection*, on by default): the **shorter side** of the line is replaced by
  the longer tail of the reshape line. Start the reshape line on a line's end
  to **extend** it.

### Topological mode (default)
- The feature the reshape line spans the furthest is reshaped by the rules
  above. If features are **selected** (in layers in edit mode), only they are
  considered for this, as in ArcGIS Pro. Otherwise features of the **active
  layer** come first, then polygons, the **smaller polygon** first (a large
  background polygon is rarely the one meant), then growing results. Tab
  switches to the other candidates.
- The same boundary in the other layers in edit mode moves with it: polygons
  lying on the **same side** (e.g. the same polygon in a layer on top) and lines
  running along the boundary.
- If features are **selected**, only the selected polygons change: e.g. of two
  identical polygons in two layers on top of each other, select the one to
  reshape and the other keeps its shape (select both to reshape both). Lines
  along the boundary still follow. The info box says so while drawing.
- **Neighbours on the other side** of the boundary keep their shape, as in
  ArcGIS Pro. This can leave a gap or an overlap with them.
- With the option **Pull neighbouring polygons along** (Options menu, off by
  default; independent of QGIS topological editing), the neighbours on the other side move too (one grows, its
  neighbour shrinks), so shared boundaries stay identical, and the nodes below
  apply.
- **Nodes** (option *Pull neighbouring polygons along* on): where a neighbour's shared part ends partway along the stretch, or
  a line ends on or crosses it at a vertex, that point moves onto the new
  boundary at the same relative position along the stretch (e.g. at 40 % of
  the old stretch → at 40 % of the new one). The connected edges stretch from
  there and stay connected. ArcGIS Pro's help only says that shared edges
  "update and remain contiguous", so this rule is the plugin's own choice.
- Features in layers **not** in edit mode never change. If they share the
  stretch, they are named in the message bar.
- Features that the reshape line crosses but that do not share the replaced
  boundary stay as they are; the info box counts them. The Independent mode
  reshapes them.

### Independent mode
Every feature of the layers in edit mode that the reshape line crosses is
reshaped on its own, by the rules above, as if the standard Reshape tool were
used in each layer (only the selected ones, if features are selected). Use it
for layers on top of each other that do not share their boundaries.

As in Topological mode, a polygon on the **other side** of the replaced
boundary (the neighbour) keeps its shape unless *Pull neighbouring polygons
along* is ticked. Which side is reshaped follows the same order (selection, active layer,
smaller polygon first); **Tab** switches to the other side.

### Safety rules
- Nothing is written if a changed geometry would become invalid, or would fold
  back onto itself (a spike of zero width).
- With *Refuse new gaps and overlaps within a layer* (on by default) and *Pull
  neighbouring polygons along* on, nothing is written if a polygon would get a new
  overlap with another polygon of its layer, or leave a new enclosed gap.
  Without that option the neighbours are left alone on purpose, so this
  check is not made.
- All or nothing across layers: if writing fails in one layer, the layers
  already written are taken back.
- A feature changed or deleted between preview and writing is not overwritten.

### Z/M, curve layers and CRSs
- **Z/M values** are kept. Existing vertices keep their own values; new vertices
  get values interpolated along the feature's original boundary.
- **Curve layers** (CompoundCurve, CurvePolygon, MultiCurve, MultiSurface) are
  supported if the feature has only straight segments; it is written back as the
  layer's curve type. Features with real arcs are not changed.
- Layers may use different CRSs. The reshape line is transformed into each
  layer's CRS. Only layers with the **same CRS** share boundaries with each other.

### Current limitations
- In Topological mode, the reshape line must start and end on the boundary of
  one feature (the one it spans the furthest). A line that runs from one
  feature's edge to another feature's edge is not routed through the boundary
  network.
- A polygon is reshaped on one ring (exterior or hole) per reshape line.
- Features with arcs (circular strings) are not supported.

## Edge Aligner

Interactive editing tool that moves an edge onto the boundary of a reference
feature. Built on QGIS core only (no third-party libraries).

### Button and settings
The **Edge Aligner** button is the second button of the Easy Edit toolbar (like the Vertex Tool
button: one icon with a drop-down arrow).
Click the icon to switch the map tool on and off; click the arrow **▾** to open
the settings:

- **Mode ▸** – *Clicked edge* or *Selected features → clicked reference*.
- **References ▸** – checkable list of all line and polygon layers, with the
  buttons All / None / Lines / Polygons. The entry shows how many are ticked.
- **Tolerance** – max. movement, in the unit of the layers being edited (shown behind
  the value; no unit is shown if the edited layers use different units).
- **Options ▸** – *Prefer a reference from another layer*, *Follow references
  through junctions*, *Move coincident features of other layers*, and the
  *Shared-edge tolerance*.
- **Align all within tolerance…** – batch alignment to a base layer (see below).
- **Help…** – short instructions for the current mode.

Results and errors appear in the message bar; while hovering, an info box next
to the cursor describes what the click will do.

### Use
1. Toggle editing on the layer(s) you want to change (lines and/or polygons).
2. Under **▾ > References**, tick the **reference layers**. They are never modified.
   A layer may be both edited and reference (within-layer alignment).
   To align polygons to lines (and lines to polygons), tick **both** the line and
   the polygon layer. With "Prefer a reference from another layer" on (default),
   a clicked polygon edge goes to the nearest line, a clicked line goes to the
   nearest polygon boundary. The clicked feature is always the one that moves.
3. Set the **max. movement (tolerance)** in layer map units (e.g. metres): the
   largest distance any point of the edge may move. It must be at least as large
   as the widest gap between the edge and the reference along the stretch.
4. Activate the tool and choose a mode:
   - **Clicked edge** – click the edge to move. While you hover, a preview shows
     the whole stretch that will move (solid magenta), the part of the
     reference it will be moved onto (dashed orange) and the area in between
     (shaded). An info box next to the cursor names the features that will move
     (including coincident ones that move along), the reference, the largest
     movement and the area between the edges – or, in orange, why the click
     would not align anything or would be refused. The click is computed in full
     for the box (nothing is written), so it says exactly what the click will do.
     Where several reference boundaries are within the tolerance, the box shows
     "Reference 1 of N": press **Tab** / **Shift+Tab** to pick another one; the
     click then uses that one. Moving to another edge starts again with the
     default choice.
     Where two polygons share the clicked edge, the polygon on the side you
     click (the one containing the click point) is the one that moves; the
     same applies to the reference. Click slightly inside the polygon you mean.
     Where a line lies exactly on a polygon edge, the polygon edge is the one that
     is moved; the line follows only along its coincident part. A line is moved
     on its own only when you click it where no polygon edge lies under it. Note
     that a clicked line without a cut point on one side is moved up to its last
     vertex within the tolerance, so with a large tolerance that can be the
     whole line.
     The part of the edge between the nearest points (on both sides of the click)
     where it cuts or touches the reference is replaced by that part of the
     reference. Where the edge does not cut the reference on a side (e.g. a line
     end), the part ends at the last vertex within the tolerance.
     With "Follow references through junctions" (default on), a reference
     line that meets other lines at a junction (e.g. a fault that forks) can be
     continued onto the connecting lines; the continuation that allows the
     longest stretch within the tolerance is used. In addition, the boundaries
     of all ticked reference features near the stretch are combined: where the
     edge has to follow one feature to a corner and then another one (e.g. a
     line crossing a small area bounded by two polygons), it follows both. The
     combined boundaries are used when the single nearest reference cannot align
     the stretch, or when another reference boundary meets the edge closer to the
     click; the stretch then ends there (like at a node). References are never
     changed by this.
   - **Selected features → clicked reference** – select the features, then click
     the reference boundary. All stretches of the selected features within the
     tolerance of that boundary are aligned.
5. Undo with Ctrl+Z (one edit command per changed layer; QGIS undo is per layer).

### Align all within tolerance
For many small gaps at once, open **▾ > Align all within tolerance…**:
1. Choose the **base layer** – the layer treated as correct. It is never changed.
2. The **layers to align** are all other line/polygon layers in edit mode.
3. Choose the **area** (current map view or whole layers) and the **tolerance**.
4. **Scan** lists every feature with a stretch within the tolerance of a base
   layer boundary, with the number of stretches and the largest movement.
   Nothing is changed yet. Double-click a row to zoom to the feature.
5. **Align ticked** aligns each ticked row exactly as *Selected features* mode
   would (that feature selected, that base boundary clicked): read again from
   the layer at that moment, with the same safety rules, coincident features
   moving along, and one undo step per row. Rows that are refused keep the
   reason in the *Result* column; the others carry on.
### Coincident features
With "Move coincident features of other layers" on, every feature whose
boundary shares the moved stretch (within the shared-edge tolerance, default
0.001) moves with it, including lines that only end on the stretch. Vertices are
made identical on both sides, so shared boundaries stay coincident.
Where the stretch passes a node (a corner where a neighbour's shared part ends,
e.g. where two neighbours meet) and the edited polygon shrinks there, the node
keeps its position: the neighbours are connected straight from the node to the
new edge, so their common boundary beyond the node is not changed.
Only layers that are **in edit mode** move along. Coincident features of layers
that are not in edit mode stay unchanged and are listed in the message bar, so
put every layer that should follow in edit mode first.

### Safety rules
- If any changed geometry would become invalid (e.g. a sliver collapsing), the
  whole operation is cancelled and nothing is written.
- The same applies if a changed boundary would fold back onto itself (a spike
  of zero width, which GEOS still reports as valid), and – with "Move coincident
  features" on – if a changed polygon would get a new overlap with another
  polygon of its layer, or leave a new enclosed gap between polygons of its
  layer. Growing or closing an existing gap is allowed. The message names the
  feature and the position.
- Vertices closer than the shared-edge tolerance to a vertex of the new edge are
  merged, so no near-duplicate vertices are written.
- Stretches already aligned, or whose reference deviates more than 5 × tolerance,
  are left unchanged.
- All or nothing across layers: if writing fails in one layer (or raises an
  error), the layers already written are taken back.
- A feature that was changed or deleted between reading and writing is not
  overwritten; nothing is written and you are asked to try again.
- Features whose boundary coincides with the reference at the click position
  stay fixed as well (e.g. both polygons along a shared reference boundary).
- On failure, the reference that was used flashes orange and is named in the
  message bar.

### Z/M, curve layers and CRSs
- **Z/M values** are kept. Vertices the feature already had keep their own Z/M;
  new vertices get values interpolated along the feature's original edge (never
  taken from the reference). Unknown values stay unknown.
- **Curve layers** (CompoundCurve, CurvePolygon, MultiCurve, MultiSurface) are
  supported as long as the feature has only straight segments; it is written
  back as the layer's curve type. Features with real arcs are not changed.
- **Reference layers may use another CRS** than the edited layers: they are
  reprojected on the fly (they are never written, so no stored vertex shifts).
  Layers that move along as coincident features, and the layers of the selected
  features in *Selected features* mode, must use the same CRS as the edited
  feature.

### Current limitations
- Features with arcs (circular strings) are not supported (reported, not changed).
- Without "Follow references through junctions", one reference feature per
  click (one polygon ring, or a chain of line features joined end to end).
- Vertices are not added to the reference feature where the aligned edge starts
  or ends on one of its segments.

## Multi Layer Edit

Select features in **several layers at once**, put exactly those layers into
edit mode together, and **undo/redo an edit that changed several layers in one
step**, like choosing the layers to edit together in ArcGIS Pro. Built on QGIS
core only (no third-party libraries).

The standard QGIS selection tool selects in the active layer only, so two
polygons of two layers that share a boundary cannot be selected together, and
after a topological vertex move every layer has to be undone on its own.

### Button and settings
The **Multi Layer Edit** button is the third button of the Easy Edit toolbar.
The **Undo** and **Redo** buttons next to it are the shared Undo/Redo (see
below); when the shared history has no step (e.g. the layers were not put
into edit mode with Multi Layer Edit), they undo/redo the active layer, as
QGIS' own Undo/Redo.

### Use
- **Left click on the icon** switches the multi-layer selection tool on and off.
- **Right click on the map** while the tool is on (or right click on the icon at
  any time) opens the menu:
  - **Start editing** – puts the layers with selected features into edit mode.
  - **Stop editing** – takes the layers with selected features out of edit
    mode, one or several; the other layers stay in edit mode. If any of them
    has changes, it asks **once** whether to save or discard them for all of
    them (or cancel).
  - **Undo** / **Redo** – the shared history (see below).
  - **Selected layers ▸** – a tick box per layer with selected features, to
    switch layers on and off (see below).
  - **Selected features ▸** – per layer, the selected features by name, with
    a tick box to deselect and select them again (see below).
  - **Layer properties**, **Attribute table**, **Edit attributes**, **Zoom to
    feature**, **Zoom to layer** – for the layers with selected features (see
    below).

#### Selected layers
Lists the layers with selected features, in layer panel order, each with a
tick box and the number of its selected features, e.g. *GeolEinheit (3)*.
Use it for layers that get selected with everything else, such as a clip
frame or a map grid covering the whole map:

- **Untick** a layer to leave it out: its features are deselected, and clicks
  and rectangles of the selection tool no longer select in it. So *Start
  editing*, *Stop editing* and the layer actions leave it out too. It stays in
  the list (unticked), so you can switch it on again.
- **Tick** it again to take it back: the selection it had is restored, and the
  tool selects in it again.
- The menu stays open while you tick, so you can switch several layers in a
  row; the layer actions below follow at once.
- The layers you switch off are saved in the **project**, so they stay off
  when you open it again.
- A tick box does not change edit mode: a layer already in edit mode stays in
  it.

#### Selected features
Lists the layers with selected features, in layer panel order, each as a
submenu with its number of selected features, e.g. *Flur (3)*. In it, the
selected features of that layer by **name**: the **label** they show on the
map (the label field or label expression of the layer; with rule-based labels,
the first active rule), each with a tick box and the number of selected
features with that label — e.g. *W,G,g (2)* when two polygons labelled W,G,g
are selected and *olW (1)*. A layer without labels uses its display name
(*Layer properties ▸ Display*) instead.

```
Selected features ▸  GeolEinheit (3)  ▸  ☑ W,G,g (2)
                                         ☑ olW (1)
                     parcels (1)      ▸  ☑ Feature 7 (1)
```

- **Untick** a name to deselect its features (all features with that name);
  **tick** it again to select them again. The other names and layers are not
  changed.
- The menu stays open while you tick; the layer count, *Selected layers* and
  the layer actions follow at once. An unticked name stays listed until you
  open the menu again.
- A name whose features are only partly selected (e.g. one of them removed
  with Ctrl+click) shows a partly filled tick box; ticking it selects all of
  them again.
- Features with an empty label (or display name) are listed as
  *Feature &lt;id&gt;*. Up to 50
  names per layer are listed; for more, use the attribute table.
- The names of a layer switched off under *Selected layers* are greyed out.

#### Layer actions
They work on the **layers with selected features**, in layer panel order:

| Action | One layer | Several layers |
|---|---|---|
| Layer properties | opens its properties | submenu: choose the layer |
| Attribute table | opens its table, showing the selected features | submenu: choose the layer |
| Edit attributes | opens the feature form of the selected feature (not modal, the map stays usable); with several selected features, a submenu lists them by their map label (or display name) | submenu: choose the layer, then the feature if the layer has several |
| Zoom to feature | zooms to the selected features | zooms to the selected features of all of them |
| Zoom to layer | zooms to the layer | submenu: choose the layer |

Edit attributes lists up to 25 features per layer; for more, use the attribute
table. Without a selection these actions are disabled.

#### Selecting
The tool works on all **visible vector layers** at the same time:

| Action | Result |
|---|---|
| Click | In every layer, the feature under the cursor (the closest one within a few pixels; of several, the smallest). A click on a shared boundary selects both neighbours. |
| Drag a rectangle | Every feature the rectangle touches, in every layer. |
| **Shift** + click / drag | Adds to the selection. |
| **Ctrl** + click / drag | Removes from the selection. |
| Click / drag without a modifier | Replaces the selection; in all other layers it is cleared. |
| Click on empty space | Clears the selection. |
| Esc while dragging | Cancels the rectangle. |

Layers that are hidden, or outside their scale range, are not selected.

#### Editing
1. Select features in the layers you want to edit (e.g. two polygons of two
   layers that share a boundary).
2. Right click > **Start editing**. The layers with selected features go into
   edit mode together. You can start editing more layers later the same way.
3. Edit with the QGIS tools or your own plugins, e.g. the Vertex Tool with
   topological editing and snapping on. **The plugin never moves features or
   changes anything itself.**
4. Right click > **Undo** / **Redo** as needed.
5. Select features in the layers you are done with and right click > **Stop
   editing**: save or discard for all of them at once. Layers without selected
   features stay in edit mode, so you can stop some layers and go on editing
   the others.

### Shared Undo / Redo
QGIS keeps a separate undo stack per layer. The plugin builds a shared
history on top of these stacks for the layers it put into edit mode: the
edit commands one user action pushes into several of them (all commands
pushed before QGIS goes back to waiting for input, e.g. a topological vertex
move that changes two layers) form **one step**. One **Undo** takes this step
back in all of those layers, one **Redo** applies it again in all of them.
A new edit after an Undo drops the steps that could be redone, as usual.

When you **stop editing some of the layers**, the others keep their shared
history, except for what can no longer be undone or redone in full: a step
that also changed a stopped layer is never undone in only some of its layers
(that would break shared boundaries). So Undo goes back as far as the last
step that changed a stopped layer, and Redo goes forward until the first such
step.

The history must match the layers' own undo stacks. When it no longer does,
it is **reset** and the message bar says why. Undo/Redo then start again
from there; the edits themselves are kept. This happens when:
- you use the layer-level Undo/Redo of QGIS (Ctrl+Z, Edit menu) on one of
  these layers,
- you save one of these layers with the QGIS *Save Layer Edits* button (QGIS
  clears its undo stack).

If one of these layers leaves edit mode in another way (e.g. the QGIS *Toggle
Editing* button) or is removed, the steps that changed it are dropped as
above, and the message bar says so.

Layers that are in edit mode but were not started with the plugin are not
part of the shared history.

### Notes
- Stop editing only affects layers with selected features. Without a
  selection in a layer in edit mode it is disabled. If saving fails in a
  layer, it stays in edit mode and the error is shown.
- Layers in a transaction group (*automatic transaction mode*) are started and
  stopped together by QGIS anyway.


## Tests
From the plugin folder, with the Python of QGIS (skipped without QGIS):

    "C:\Program Files\QGIS 3.44.x\bin\python-qgis-ltr.bat" -m unittest discover -s tests
    "C:\Program Files\QGIS 4.x\bin\python-qgis.bat" -m unittest discover -s tests

`tests/gui_test_qgis.py` runs inside the QGIS application itself (real mouse
events, the real Vertex Tool, the Easy Edit toolbar and menu; instructions at
the top of the file). The `tests` folder is not included in the release ZIP.

## License
Author: Rasa.H. MIT License. No third-party code included.
