# -*- coding: utf-8 -*-
"""Integration tests of Easy Edit as a whole: one toolbar with the three tool
buttons, the menu entries, switching between the tools, settings kept from
the separate plugins, the warning about the separate plugins, and grouped
Undo/Redo of Multi Layer Edit after a Reshape and an Edge Aligner edit.

Run with the Python of QGIS (skipped without QGIS), from the plugin folder:

    "C:\\Program Files\\QGIS 3.44.x\\bin\\python-qgis-ltr.bat" -m unittest discover -s tests
    "C:\\Program Files\\QGIS 4.x\\bin\\python-qgis.bat" -m unittest discover -s tests
"""

import importlib
import os
import sys
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from qgis.core import (
        Qgis,
        QgsApplication,
        QgsCoordinateReferenceSystem,
        QgsFeature,
        QgsGeometry,
        QgsPointXY,
        QgsProject,
        QgsRectangle,
        QgsSettings,
        QgsVectorLayer,
    )
    from qgis.gui import QgsAdvancedDigitizingDockWidget, QgsMapCanvas
    from qgis.PyQt.QtCore import QCoreApplication, QEvent, QObject, Qt, pyqtSignal
    from qgis.PyQt.QtWidgets import QMainWindow, QToolBar
    HAVE_QGIS = True
except ImportError:
    HAVE_QGIS = False

PLUGIN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = None
CRS = "EPSG:3857"
A = "Polygon((0 0, 10 0, 10 10, 0 10, 0 0))"
B = "Polygon((10 0, 20 0, 20 10, 10 10, 10 0))"
REF = "Polygon((10.5 -5, 20 -5, 20 15, 10.5 15, 10.5 -5))"
BULGE = [(10, 2), (13, 4), (13, 6), (10, 8)]        # pushes the edge x=10 into B


def plugin_package():
    sys.path.insert(0, os.path.dirname(PLUGIN_DIR))
    try:
        return importlib.import_module(os.path.basename(PLUGIN_DIR))
    finally:
        sys.path.pop(0)


def polygon_layer(name, wkt, editable=False):
    lyr = QgsVectorLayer("Polygon?crs={}".format(CRS), name, "memory")
    f = QgsFeature()
    f.setGeometry(QgsGeometry.fromWkt(wkt))
    lyr.dataProvider().addFeatures([f])
    QgsProject.instance().addMapLayer(lyr)
    if editable:
        lyr.startEditing()
    return lyr


def wkt(*layers):
    return [f.geometry().asWkt() for lyr in layers for f in lyr.getFeatures()]


def process_events():
    for _ in range(3):
        QCoreApplication.processEvents()


if HAVE_QGIS:
    class MessageBar:
        def __init__(self):
            self.messages = []

        def pushMessage(self, _title, text, level=None, duration=None):  # noqa: N802
            self.messages.append((text, level))

    class Iface(QObject):
        """All the QGIS interface the three tools use."""
        currentLayerChanged = pyqtSignal(object)

        def __init__(self):
            super().__init__()
            self.window = QMainWindow()
            self.canvas = QgsMapCanvas(self.window)
            self.window.setCentralWidget(self.canvas)
            self.window.resize(800, 400)
            self.window.show()
            process_events()
            self.canvas.setDestinationCrs(QgsCoordinateReferenceSystem(CRS))
            self.canvas.setExtent(QgsRectangle(-10, -10, 30, 20))
            self.cad = QgsAdvancedDigitizingDockWidget(self.canvas, self.window)
            self.bar = MessageBar()
            self.menu_entries = []          # (menu, action text) added and not removed

        def mapCanvas(self):  # noqa: N802
            return self.canvas

        def mainWindow(self):  # noqa: N802
            return self.window

        def messageBar(self):  # noqa: N802
            return self.bar

        def cadDockWidget(self):  # noqa: N802
            return self.cad

        def activeLayer(self):  # noqa: N802
            return None

        def statusBarIface(self):  # noqa: N802
            raise AttributeError("no status bar in tests")

        def addToolBar(self, toolbar):  # noqa: N802
            self.window.addToolBar(toolbar)

        def addPluginToVectorMenu(self, menu, action):  # noqa: N802
            self.menu_entries.append((menu, action.text()))

        def removePluginVectorMenu(self, menu, action):  # noqa: N802
            self.menu_entries.remove((menu, action.text()))


@unittest.skipUnless(HAVE_QGIS, "QGIS is not available")
class EasyEdit(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        global APP  # pylint: disable=global-statement
        if QgsApplication.instance() is None:
            APP = QgsApplication([], True)
            APP.initQgis()
        cls.pkg = plugin_package()
        cls.reshape_tool_mod = importlib.import_module(cls.pkg.__name__ + ".reshape.reshape_tool")
        cls.plugin_mod = importlib.import_module(cls.pkg.__name__ + ".plugin")

    def setUp(self):
        QgsProject.instance().clear()
        self.iface = Iface()
        self.easy = self.pkg.classFactory(self.iface)
        self.easy.initGui()

    def tearDown(self):
        if self.easy.toolbar is not None:
            self.easy.unload()
        QgsProject.instance().clear()

    def buttons(self):
        return [self.easy.toolbar.widgetForAction(a) for a in self.easy.toolbar.actions()]

    # ------------------------------------------------------------ one toolbar
    def test_one_toolbar_with_three_tools_undo_and_redo(self):
        bars = [tb for tb in self.iface.window.findChildren(QToolBar)
                if tb.objectName() == "EasyEditToolbar"]
        self.assertEqual(len(bars), 1)
        self.assertEqual(bars[0].windowTitle(), "Easy Edit")
        ml = self.easy.multilayer
        self.assertEqual(self.buttons(), [
            self.easy.reshape.toolbar.btn_tool,
            self.easy.align.toolbar.btn_tool,
            self.easy.toolbar.widgetForAction(ml.action),
            self.easy.toolbar.widgetForAction(ml.tb_undo),
            self.easy.toolbar.widgetForAction(ml.tb_redo)])
        self.assertEqual([ml.tb_undo.text(), ml.tb_redo.text()], ["Undo", "Redo"])

    def test_each_button_keeps_its_menu(self):
        reshape_menu = [a.text() for a in self.easy.reshape.toolbar.btn_tool.menu().actions()]
        self.assertTrue(any(t.startswith("Mode") for t in reshape_menu), reshape_menu)
        self.assertIn("Help…", reshape_menu)
        align_menu = [a.text() for a in self.easy.align.toolbar.btn_tool.menu().actions()]
        self.assertIn("Align all within tolerance…", align_menu)
        ml_button = self.easy.toolbar.widgetForAction(self.easy.multilayer.action)
        self.assertEqual(ml_button.contextMenuPolicy(), Qt.ContextMenuPolicy.CustomContextMenu)

    def test_one_menu_entry_per_tool(self):
        self.assertEqual(self.iface.menu_entries, [
            ("&Easy Edit", "Reshape (multi-layer)"), ("&Easy Edit", "Edge Aligner"),
            ("&Easy Edit", "Multi Layer Edit")])

    def test_unload_removes_everything(self):
        self.easy.unload()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.assertEqual(self.iface.menu_entries, [])
        self.assertEqual([tb for tb in self.iface.window.findChildren(QToolBar)
                          if tb.objectName() == "EasyEditToolbar"], [])

    def test_switching_between_the_tools(self):
        canvas = self.iface.canvas
        tools = (self.easy.reshape, self.easy.align, self.easy.multilayer)
        for active in tools:
            active.action.trigger()
            self.assertIs(canvas.mapTool(), active.tool)
            self.assertEqual([t.action.isChecked() for t in tools],
                             [t is active for t in tools])

    # ------------------------------------------------------------ settings and old plugins
    def test_settings_of_the_separate_plugins_are_kept(self):
        s = QgsSettings()
        keys = {"ReshapeTools/mode": self.reshape_tool_mod.MODE_INDEPENDENT,
                "EdgeAligner/tolerance": 3.5}
        saved = {k: s.value(k) for k in keys}
        try:
            self.easy.unload()
            for k, v in keys.items():
                s.setValue(k, v)
            self.easy = self.pkg.classFactory(self.iface)
            self.easy.initGui()
            self.assertEqual(self.easy.reshape.toolbar.mode(),
                             self.reshape_tool_mod.MODE_INDEPENDENT)
            self.assertEqual(self.easy.align.toolbar.sp_tol.value(), 3.5)
        finally:
            for k, v in saved.items():
                if v is None:
                    s.remove(k)
                else:
                    s.setValue(k, v)

    def test_warns_when_the_separate_plugins_are_loaded(self):
        with mock.patch("qgis.utils.active_plugins",
                        ["reshape_tools", "align_edge", "edge_aligner", "processing"]):
            self.easy._warn_old_plugins()
        text, level = self.iface.bar.messages[-1]
        self.assertIn("Edge Aligner, Reshape Tools are also installed", text)
        self.assertEqual(level, Qgis.MessageLevel.Warning)

    def test_no_warning_without_the_separate_plugins(self):
        # align_edge is another author's plugin (Align Edge), not Edge Aligner
        with mock.patch("qgis.utils.active_plugins", ["processing", "align_edge"]):
            self.easy._warn_old_plugins()
        self.assertEqual(self.iface.bar.messages, [])

    # ------------------------------------------------------------ tools together
    def start_group(self, *layers):
        for lyr in layers:
            lyr.selectAll()
        self.easy.multilayer.act_start.trigger()
        self.assertTrue(all(lyr.isEditable() for lyr in layers))

    def test_grouped_undo_after_a_reshape(self):
        la, lb = polygon_layer("parcels", A), polygon_layer("landuse", B)
        self.start_group(la, lb)
        before = wkt(la, lb)
        tb = self.easy.reshape.toolbar
        tb.act_topo.setChecked(True)
        tb.act_pull.setChecked(True)                 # the neighbour follows
        tool = self.easy.reshape.tool
        tool.points = [QgsPointXY(x, y) for x, y in BULGE]
        tool.alt = 0
        tool.finish()
        process_events()
        reshaped = wkt(la, lb)
        self.assertNotEqual(reshaped[0], before[0])
        self.assertNotEqual(reshaped[1], before[1])
        history = self.easy.multilayer.session.history
        self.assertEqual(len(history._steps), 1)
        self.assertTrue(history.undo())              # one Undo: both layers
        self.assertEqual(wkt(la, lb), before)
        self.assertTrue(history.redo())              # one Redo: both layers
        self.assertEqual(wkt(la, lb), reshaped)

    def test_grouped_undo_after_an_edge_alignment(self):
        la, copy = polygon_layer("parcels", A), polygon_layer("copy", A)
        ref = polygon_layer("ref", REF)
        self.start_group(la, copy)
        before = wkt(la, copy)
        tb = self.easy.align.toolbar
        tb.refresh_layers()
        for i in range(tb.lst.count()):
            item = tb.lst.item(i)
            on = item.data(Qt.ItemDataRole.UserRole) == ref.id()
            item.setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
        tb.act_edge.setChecked(True)
        self.easy.align.tool._align_clicked_edge(QgsPointXY(10, 5), tb.current_settings(), 0)
        process_events()
        aligned = wkt(la, copy)
        self.assertTrue(all("10.5" in w for w in aligned), aligned)   # both moved
        history = self.easy.multilayer.session.history
        self.assertEqual(len(history._steps), 1)
        self.assertTrue(history.undo())
        self.assertEqual(wkt(la, copy), before)
        self.assertTrue(history.redo())
        self.assertEqual(wkt(la, copy), aligned)


if __name__ == "__main__":
    unittest.main()
