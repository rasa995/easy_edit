# -*- coding: utf-8 -*-
"""Layer actions of the plugin menu: Selected layers (a tick box per layer to
switch it on or off, see layer_filter), Selected features (per layer, a tick
box per name of the selected features with their number, to deselect them and
select them again), and Layer properties, Attribute table, Edit attributes,
Zoom to feature and Zoom to layer, for the layers with selected features.
With one such layer they are plain actions; with several, each opens a
submenu listing the layers to choose from."""

from qgis.core import (
    Qgis,
    QgsApplication,
    QgsExpression,
    QgsExpressionContext,
    QgsExpressionContextUtils,
    QgsFeatureRequest,
    QgsIconUtils,
)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import QCheckBox, QHBoxLayout, QWidget, QWidgetAction

try:  # Qt6
    from qgis.PyQt.QtGui import QAction
except ImportError:  # Qt5
    from qgis.PyQt.QtWidgets import QAction

FEATURE_LIMIT = 25  # selected features listed under Edit attributes per layer
GROUP_LIMIT = 50    # names listed under Selected features per layer
SCAN_LIMIT = 5000   # selected features read per layer to group them by name

HINT_SELECTED_LAYERS = (
    "Untick a layer to leave it out: its features are deselected and clicks or "
    "rectangles no longer select in it, so Start/Stop editing and the layer actions "
    "leave it out too (saved in the project). Tick it again to take it back; its "
    "selection is restored.")

HINT_SELECTED_FEATURES = (
    "The selected features of each layer by their map label (or display name), with "
    "the number of selected features of that name. Untick a name to deselect its "
    "features, tick it again to select them again.")


def add_selected_layers(menu, layer_filter, on_change):
    """The "Selected layers" submenu: a tick box per layer with selected
    features or switched off. The menu stays open while ticking; `on_change`
    is called after each change. Returns the menu action and a function that
    updates the tick boxes to the current selection."""
    layers = layer_filter.menu_layers()
    sub = menu.addMenu(QgsApplication.getThemeIcon("mActionSelectRectangle.svg"),
                       "Selected layers")
    sub.setToolTipsVisible(True)
    sub.setEnabled(bool(layers))
    sub.menuAction().setToolTip(HINT_SELECTED_LAYERS)
    boxes = []
    for layer in layers:
        box = QCheckBox()
        box.setIcon(QgsIconUtils.iconForLayer(layer))
        box.setChecked(not layer_filter.is_excluded(layer))
        box.setToolTip(HINT_SELECTED_LAYERS)
        _set_count_label(box, layer)
        box.toggled.connect(lambda on, lyr=layer, b=box: (
            layer_filter.set_included(lyr, on), _set_count_label(b, lyr), on_change()))
        _add_box(sub, box, layer.name())
        boxes.append((box, layer))

    def refresh():
        for box, layer in boxes:
            box.blockSignals(True)
            box.setChecked(not layer_filter.is_excluded(layer))
            box.blockSignals(False)
            _set_count_label(box, layer)
    return sub.menuAction(), refresh


def _set_count_label(box, layer):
    box.setText("{} ({})".format(layer.name(), layer.selectedFeatureCount()))


def _add_box(menu, box, text):
    """Put the tick box into `menu` as a widget, so the menu stays open while
    ticking."""
    holder = QWidget()
    row = QHBoxLayout(holder)
    row.setContentsMargins(8, 2, 12, 2)
    row.addWidget(box)
    action = QWidgetAction(menu)
    action.setDefaultWidget(holder)
    action.setText(text)    # for tests and accessibility
    menu.addAction(action)
    return action


def add_selected_features(menu, layers, layer_filter, on_change):
    """The "Selected features" submenu: a submenu per layer with selected
    features, "parcels (5)", and in it a tick box per name of its selected
    features (the label shown on the map, see label_expression) with their
    number, "Tela (3)".
    Unticking a name deselects its features, ticking selects them again; the
    menu stays open, and the names stay listed until the menu is opened
    again. `on_change` is called after each change. Returns the menu action
    and a function that updates the tick boxes to the current selection."""
    sub = menu.addMenu(QgsApplication.getThemeIcon("mActionIdentify.svg"),
                       "Selected features")
    sub.setToolTipsVisible(True)
    sub.setEnabled(bool(layers))
    sub.menuAction().setToolTip(HINT_SELECTED_FEATURES)
    entries = []    # (layer, its submenu, [(tick box, feature ids)])
    for layer in layers:
        layer_menu = sub.addMenu(QgsIconUtils.iconForLayer(layer), layer.name())
        layer_menu.setToolTipsVisible(True)
        groups, more = feature_groups(layer)
        boxes = []
        for name, ids in groups[:GROUP_LIMIT]:
            box = QCheckBox("{} ({})".format(name, len(ids)))
            box.setChecked(True)
            box.setToolTip(HINT_SELECTED_FEATURES)
            box.clicked.connect(lambda _checked=False, lyr=layer, b=box, i=ids: (
                select_group(lyr, i, b.checkState() != Qt.CheckState.Unchecked),
                on_change()))
            _add_box(layer_menu, box, name)
            boxes.append((box, ids))
        more += sum(len(ids) for _name, ids in groups[GROUP_LIMIT:])
        if more > 0:
            layer_menu.addAction("… {} more features (use the attribute table)"
                                 .format(more)).setEnabled(False)
        entries.append((layer, layer_menu, boxes))

    def refresh():
        for layer, layer_menu, boxes in entries:
            layer_menu.setTitle("{} ({})".format(layer.name(), layer.selectedFeatureCount()))
            selected = set(layer.selectedFeatureIds())
            excluded = layer_filter.is_excluded(layer)
            for box, ids in boxes:
                hits = sum(1 for fid in ids if fid in selected)
                box.blockSignals(True)
                if 0 < hits < len(ids):     # some deselected elsewhere, e.g. Ctrl+click
                    box.setCheckState(Qt.CheckState.PartiallyChecked)
                else:
                    box.setTristate(False)
                    box.setChecked(bool(hits))
                box.blockSignals(False)
                box.setEnabled(not excluded)
    refresh()
    return sub.menuAction(), refresh


def select_group(layer, ids, on):
    if on:
        layer.selectByIds(ids, Qgis.SelectBehavior.AddToSelection)
    else:
        layer.deselect(ids)


def feature_groups(layer):
    """The selected features of `layer` grouped by their map label (label_expression):
    [(name, sorted ids)] sorted by name, and the number of selected features
    not read (beyond SCAN_LIMIT)."""
    ids = sorted(layer.selectedFeatureIds())
    request = QgsFeatureRequest().setFilterFids(ids[:SCAN_LIMIT])
    request.setFlags(QgsFeatureRequest.Flag.NoGeometry)
    context, expression = _label_context(layer, label_expression(layer))
    groups = {}
    for feature in layer.getFeatures(request):
        groups.setdefault(_label(context, expression, feature), []).append(feature.id())
    ordered = sorted(groups.items(), key=lambda g: (g[0].casefold(), g[0]))
    return [(name, sorted(fids)) for name, fids in ordered], max(0, len(ids) - SCAN_LIMIT)


def add_layer_actions(menu, iface, layers):
    """Add the layer actions for `layers` to `menu`; returns what was added."""
    canvas = iface.mapCanvas()
    added = [
        _per_layer(menu, "Layer properties", "mActionOptions.svg", layers,
                   iface.showLayerProperties),
        _per_layer(menu, "Attribute table", "mActionOpenTable.svg", layers,
                   lambda lyr: iface.showAttributeTable(lyr, selected_filter(lyr))),
        _edit_attributes(menu, iface, layers),
        _action(menu, "Zoom to feature", "mActionZoomToSelected.svg",
                lambda: canvas.zoomToSelected(layers), bool(layers)),
        _per_layer(menu, "Zoom to layer", "mActionZoomToLayer.svg", layers,
                   lambda lyr: zoom_to_layer(canvas, lyr)),
    ]
    return added


def selected_filter(layer):
    """Expression that shows the selected features in the attribute table."""
    ids = ",".join(str(fid) for fid in sorted(layer.selectedFeatureIds()))
    return "$id IN ({})".format(ids)


def zoom_to_layer(canvas, layer):
    extent = canvas.mapSettings().layerExtentToOutputExtent(layer, layer.extent())
    if not extent.isEmpty():
        extent.scale(1.05)
    canvas.setExtent(extent)
    canvas.refresh()


def feature_label(layer, feature):
    """The label `feature` shows on the map (label_expression)."""
    context, expression = _label_context(layer, label_expression(layer))
    return _label(context, expression, feature)


def label_expression(layer):
    """The expression of the labels shown on the map for `layer` (the label
    field, or the label expression; of rule-based labels, the first active
    rule), or its display expression when it has no labels."""
    labeling = layer.labeling() if layer.labelsEnabled() else None
    settings = None
    if labeling is not None:
        if labeling.type() == "rule-based":
            rules = [r for r in labeling.rootRule().descendants()
                     if r.active() and r.settings() is not None]
            settings = rules[0].settings() if rules else None
        else:
            settings = labeling.settings()
    if settings is None or not settings.fieldName:
        return layer.displayExpression()
    if settings.isExpression:
        return settings.fieldName
    return QgsExpression.quotedColumnRef(settings.fieldName)


def _label_context(layer, text=None):
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
    expression = QgsExpression(layer.displayExpression() if text is None else text)
    expression.prepare(context)
    return context, expression


def _label(context, expression, feature):
    context.setFeature(feature)
    value = expression.evaluate(context)
    text = "" if value is None else str(value)
    if text in ("", "NULL"):
        return "Feature {}".format(feature.id())
    return text


# ------------------------------------------------------------ helpers
def _action(menu, text, icon, slot, enabled=True):
    action = QAction(QgsApplication.getThemeIcon(icon), text, menu)
    action.triggered.connect(lambda _checked=False: slot())
    action.setEnabled(enabled)
    menu.addAction(action)
    return action


def _submenu(menu, text, icon, enabled=True):
    sub = menu.addMenu(QgsApplication.getThemeIcon(icon), text)
    sub.setEnabled(enabled)
    return sub


def _layer_entry(menu, layer, text, slot):
    entry = menu.addAction(QgsIconUtils.iconForLayer(layer), text)
    entry.triggered.connect(lambda _checked=False: slot())
    return entry


def _per_layer(menu, text, icon, layers, on_layer):
    """One layer: a plain action. Several: a submenu listing the layers."""
    if len(layers) == 1:
        return _action(menu, text, icon, lambda: on_layer(layers[0]))
    sub = _submenu(menu, text, icon, bool(layers))
    for layer in layers:
        _layer_entry(sub, layer, layer.name(), lambda lyr=layer: on_layer(lyr))
    return sub.menuAction()


def _edit_attributes(menu, iface, layers):
    """The feature form of a selected feature. One layer with one selected
    feature: a plain action. Otherwise submenus by layer, then by feature,
    named by the label they show on the map (label_expression)."""
    text, icon = "Edit attributes", "mActionFormView.svg"
    if len(layers) == 1 and layers[0].selectedFeatureCount() == 1:
        layer = layers[0]
        feature = next(layer.getFeatures(QgsFeatureRequest(layer.selectedFeatureIds()[0])))
        return _action(menu, text, icon, lambda: iface.openFeatureForm(layer, feature,
                                                                       False, False))
    sub = _submenu(menu, text, icon, bool(layers))
    for layer in layers:
        target = sub
        if len(layers) > 1 and layer.selectedFeatureCount() > 1:
            target = sub.addMenu(QgsIconUtils.iconForLayer(layer), layer.name())
        ids = sorted(layer.selectedFeatureIds())[:FEATURE_LIMIT]
        features = layer.getFeatures(QgsFeatureRequest().setFilterFids(ids))
        context, expression = _label_context(layer, label_expression(layer))
        for feature in sorted(features, key=lambda f: f.id()):
            label = layer.name() if target is sub and len(layers) > 1 \
                else _label(context, expression, feature)
            _layer_entry(target, layer, label,
                         lambda lyr=layer, f=feature: iface.openFeatureForm(lyr, f, False, False))
        more = layer.selectedFeatureCount() - FEATURE_LIMIT
        if more > 0:
            target.addAction("… {} more (use the attribute table)".format(more)).setEnabled(False)
    return sub.menuAction()
