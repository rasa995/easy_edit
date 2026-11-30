# -*- coding: utf-8 -*-
"""Multi Layer Edit in Easy Edit: one button in the Easy Edit toolbar. Left
click switches the multi-layer selection tool on and off; right click on the
button, or on the map while the tool is on, opens the menu: Start editing,
Stop editing, Undo, Redo, "Selected layers" (switch layers on/off),
"Selected features" (deselect and select features by name) and the layer actions for the layers with selected features (see layer_menu)."""

import os

from qgis.core import QgsApplication, QgsVectorLayer
from qgis.PyQt.QtCore import Qt, QTimer
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import QMenu

try:  # Qt6
    from qgis.PyQt.QtGui import QAction
except ImportError:  # Qt5
    from qgis.PyQt.QtWidgets import QAction

from .layer_filter import LayerFilter
from .layer_menu import add_layer_actions, add_selected_features, add_selected_layers
from .select_tool import MultiLayerSelectTool
from .session import TITLE, EditSession, selected_layers


class MultiLayerEditPlugin:

    def __init__(self, iface, toolbar, menu):
        self.iface = iface
        self.easy_toolbar = toolbar     # the shared Easy Edit toolbar
        self.menu_name = menu           # the shared Easy Edit menu
        self.session = None
        self.menu = None
        self.action = None
        self.tool = None
        self.tb_undo = self.tb_redo = None

    def initGui(self):  # noqa: N802
        window = self.iface.mainWindow()
        self.session = EditSession(self.iface)
        self.layer_filter = LayerFilter()

        self.menu = QMenu(window)
        self.act_start = self._menu_action("Start editing", "mActionToggleEditing.svg",
                                           self.session.start_editing)
        self.act_stop = self._menu_action("Stop editing", "mActionSaveAllEdits.svg",
                                          self.session.stop_editing)
        self.menu.addSeparator()
        self.act_undo = self._menu_action("Undo", "mActionUndo.svg", self.session.undo)
        self.act_redo = self._menu_action("Redo", "mActionRedo.svg", self.session.redo)
        self.menu.addSeparator()
        self._selection_actions = []    # "Selected layers/features", rebuilt when the menu opens
        self._refreshers = []           # update their tick boxes after a tick
        self._layer_actions = []        # rebuilt when the menu opens and after a tick
        self.menu.aboutToShow.connect(self._update_menu)

        icon = QIcon(os.path.join(os.path.dirname(__file__), "icon.svg"))
        self.action = QAction(icon, TITLE, window)
        self.action.setCheckable(True)
        self.action.setToolTip("{}: select features in several layers at once (Shift adds, "
                               "Ctrl removes). Right click: start/stop editing the layers with "
                               "selected features, shared Undo/Redo, layer actions."
                               .format(TITLE))
        self.action.triggered.connect(self._toggle)

        self.easy_toolbar.addAction(self.action)
        self.iface.addPluginToVectorMenu(self.menu_name, self.action)
        button = self.easy_toolbar.widgetForAction(self.action)
        button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        button.customContextMenuRequested.connect(
            lambda pos: self.menu.exec(button.mapToGlobal(pos)))

        self.tool = MultiLayerSelectTool(self.iface.mapCanvas(), self.menu, self.layer_filter)
        self.tool.setAction(self.action)

        # Undo / Redo buttons next to it in the Easy Edit toolbar
        self.tb_undo = self._toolbar_action(
            "Undo", "mActionUndo.svg", lambda: self._undo_redo(-1),
            "Undo the last edit in all the layers it changed (shared Undo of Multi Layer "
            "Edit; e.g. a reshape of several layers in one step). Without a shared step: "
            "the Undo of the active layer, as QGIS' own Undo.")
        self.tb_redo = self._toolbar_action(
            "Redo", "mActionRedo.svg", lambda: self._undo_redo(1),
            "Redo the last undone edit in all the layers it changed (shared Redo of Multi "
            "Layer Edit). Without a shared step: the Redo of the active layer.")

    def _menu_action(self, text, theme_icon, slot):
        action = QAction(QgsApplication.getThemeIcon(theme_icon), text, self.menu)
        action.triggered.connect(slot)
        self.menu.addAction(action)
        return action

    def _toolbar_action(self, text, theme_icon, slot, tip):
        action = QAction(QgsApplication.getThemeIcon(theme_icon), text,
                         self.iface.mainWindow())
        action.setToolTip("{} ({})\n\n{}".format(text, TITLE, tip))
        action.triggered.connect(lambda _checked=False: slot())
        self.easy_toolbar.addAction(action)
        return action

    def _undo_redo(self, direction):
        """The shared Undo/Redo if it has a step; otherwise the undo stack of
        the active layer (as QGIS' own Undo/Redo)."""
        history = self.session.history
        if history.can_undo() if direction < 0 else history.can_redo():
            self.session.undo() if direction < 0 else self.session.redo()
            return
        layer = self.iface.activeLayer()
        stack = layer.undoStack() if isinstance(layer, QgsVectorLayer) \
            and layer.isEditable() else None
        if stack is not None and (stack.canUndo() if direction < 0 else stack.canRedo()):
            stack.undo() if direction < 0 else stack.redo()
            layer.triggerRepaint()
        else:
            self.session.undo() if direction < 0 else self.session.redo()  # "Nothing to …"

    def _update_menu(self):
        self.act_stop.setEnabled(bool(self.session.stoppable_layers()))
        self.act_undo.setEnabled(self.session.history.can_undo())
        self.act_redo.setEnabled(self.session.history.can_redo())
        self._remove(self._selection_actions)
        layers_action, layers_refresh = add_selected_layers(
            self.menu, self.layer_filter, self._on_selection_ticked)
        features_action, features_refresh = add_selected_features(
            self.menu, selected_layers(), self.layer_filter, self._on_selection_ticked)
        self._selection_actions = [layers_action, features_action]
        self._refreshers = [layers_refresh, features_refresh]
        self._rebuild_layer_actions()

    def _rebuild_layer_actions(self):
        self._remove(self._layer_actions)
        self._layer_actions = add_layer_actions(self.menu, self.iface, selected_layers())

    def _on_selection_ticked(self):
        # after the tick box's own signal: the other tick boxes and the layer
        # actions follow the selection
        QTimer.singleShot(0, self._after_selection_ticked)

    def _after_selection_ticked(self):
        if self.menu is not None:
            self.act_stop.setEnabled(bool(self.session.stoppable_layers()))
            for refresh in self._refreshers:
                refresh()
            self._rebuild_layer_actions()

    def _remove(self, actions):
        for action in actions:
            self.menu.removeAction(action)
            (action.menu() or action).deleteLater()

    def _toggle(self, checked):
        canvas = self.iface.mapCanvas()
        if checked:
            canvas.setMapTool(self.tool)
        elif canvas.mapTool() is self.tool:
            canvas.unsetMapTool(self.tool)

    def unload(self):
        canvas = self.iface.mapCanvas()
        if self.tool is not None and canvas.mapTool() is self.tool:
            canvas.unsetMapTool(self.tool)
        if self.session is not None:
            self.session.cleanup()
            self.session.deleteLater()
        if self.action is not None:
            self.iface.removePluginVectorMenu(self.menu_name, self.action)
            self.easy_toolbar.removeAction(self.action)
        for action in (self.tb_undo, self.tb_redo):
            if action is not None:
                self.easy_toolbar.removeAction(action)
                action.deleteLater()
        self.tb_undo = self.tb_redo = None
        if self.menu is not None:
            self.menu.deleteLater()
        self.tool = self.action = self.menu = self.session = None
