# -*- coding: utf-8 -*-
"""Edge Aligner in Easy Edit: button in the Easy Edit toolbar, menu entry,
map tool, "Align all within tolerance" dialog."""

import os

from qgis.PyQt.QtGui import QIcon

try:  # Qt6
    from qgis.PyQt.QtGui import QAction
except ImportError:  # Qt5
    from qgis.PyQt.QtWidgets import QAction

from .align_batch import BatchAlignDialog
from .align_tool import AlignEdgeMapTool
from .align_toolbar import AlignEdgeToolbar


class AlignEdgePlugin:

    def __init__(self, iface, toolbar, menu):
        self.iface = iface
        self.easy_toolbar = toolbar     # the shared Easy Edit toolbar
        self.menu_name = menu           # the shared Easy Edit menu
        self.action = None
        self.toolbar = None             # this tool's button and its menu
        self.tool = None
        self.batch_dialog = None

    def initGui(self):  # noqa: N802
        icon = QIcon(os.path.join(os.path.dirname(__file__), "icon.svg"))
        self.action = QAction(icon, "Edge Aligner", self.iface.mainWindow())
        self.action.setCheckable(True)
        self.action.setToolTip("Edge Aligner: move an edge onto a reference boundary")
        self.action.triggered.connect(self._toggle)

        self.toolbar = AlignEdgeToolbar(self.iface, self.action, self.easy_toolbar)
        self.iface.addPluginToVectorMenu(self.menu_name, self.action)

        self.tool = AlignEdgeMapTool(self.iface, self.toolbar)
        self.tool.setAction(self.action)
        self.toolbar.act_batch.triggered.connect(self._open_batch)

    def _open_batch(self):
        if self.batch_dialog is None:
            self.batch_dialog = BatchAlignDialog(self.iface, self.tool, self.toolbar,
                                                 self.iface.mainWindow())
        else:
            self.batch_dialog.refresh()
        self.batch_dialog.show()
        self.batch_dialog.raise_()
        self.batch_dialog.activateWindow()

    def _toggle(self, checked):
        canvas = self.iface.mapCanvas()
        if checked:
            self.toolbar.refresh_layers()
            canvas.setMapTool(self.tool)
        elif canvas.mapTool() is self.tool:
            canvas.unsetMapTool(self.tool)

    def unload(self):
        if self.batch_dialog is not None:
            self.batch_dialog.close()
            self.batch_dialog.deleteLater()
            self.batch_dialog = None
        canvas = self.iface.mapCanvas()
        if self.tool is not None:
            if canvas.mapTool() is self.tool:
                canvas.unsetMapTool(self.tool)
            self.tool.cleanup()
        if self.action is not None:
            self.iface.removePluginVectorMenu(self.menu_name, self.action)
        if self.toolbar is not None:
            self.toolbar.cleanup()
            self.toolbar.deleteLater()
        self.tool = None
        self.toolbar = None
        self.action = None
