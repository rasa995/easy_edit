# -*- coding: utf-8 -*-
"""Easy Edit: Reshape Tools, Edge Aligner and Multi Layer Edit in one
plugin. One "Easy Edit" toolbar holds the three tool buttons, each with its
own menu and dialogs as before; the Vector menu has one "Easy Edit" entry
with the three tools. The tools themselves are unchanged (see the reshape,
align and multilayer packages)."""

from qgis.core import Qgis
from qgis.PyQt.QtCore import QTimer
from qgis.PyQt.QtWidgets import QToolBar

from .align.align_edge_plugin import AlignEdgePlugin
from .multilayer.plugin import MultiLayerEditPlugin
from .reshape.reshape_plugin import ReshapeToolsPlugin

TITLE = "Easy Edit"
MENU = "&Easy Edit"

# the separate plugins Easy Edit replaces: installed folder -> name. Not
# "align_edge": that is a different plugin (Align Edge by another author).
OLD_PLUGINS = {
    "reshape_tools": "Reshape Tools",
    "edge_aligner": "Edge Aligner",
    "multi_layer_editing": "Multi Layer Edit",
}


class EasyEditPlugin:

    def __init__(self, iface):
        self.iface = iface
        self.toolbar = None
        self.reshape = None
        self.align = None
        self.multilayer = None

    @property
    def tools(self):
        return [t for t in (self.reshape, self.align, self.multilayer) if t is not None]

    def initGui(self):  # noqa: N802
        self.toolbar = QToolBar(TITLE, self.iface.mainWindow())
        self.toolbar.setObjectName("EasyEditToolbar")
        self.toolbar.setToolTip(TITLE)
        self.iface.addToolBar(self.toolbar)

        self.reshape = ReshapeToolsPlugin(self.iface, self.toolbar, MENU)
        self.align = AlignEdgePlugin(self.iface, self.toolbar, MENU)
        self.multilayer = MultiLayerEditPlugin(self.iface, self.toolbar, MENU)
        for tool in self.tools:
            tool.initGui()
        QTimer.singleShot(0, self._warn_old_plugins)   # once all plugins are loaded

    def unload(self):
        for tool in reversed(self.tools):
            tool.unload()
        self.reshape = self.align = self.multilayer = None
        if self.toolbar is not None:
            self.iface.mainWindow().removeToolBar(self.toolbar)
            self.toolbar.deleteLater()
            self.toolbar = None

    def _warn_old_plugins(self):
        try:
            from qgis.utils import active_plugins
        except ImportError:
            return
        names = sorted({OLD_PLUGINS[p] for p in active_plugins if p in OLD_PLUGINS})
        if names:
            self.iface.messageBar().pushMessage(
                TITLE, "{} {} also installed as separate plugin(s). Easy Edit contains "
                "them: uninstall the separate ones in Plugins > Manage and Install Plugins "
                "to avoid duplicate tools.".format(", ".join(names),
                                                   "is" if len(names) == 1 else "are"),
                Qgis.MessageLevel.Warning, 0)
