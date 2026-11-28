# -*- coding: utf-8 -*-
"""Layers switched off in "Selected layers" of the Multi Layer Edit menu.

A switched-off layer is left out of the multi-layer selection: its selected
features are deselected and clicks or rectangles of the selection tool no
longer select in it, so Start/Stop editing and the layer actions leave it
out too (e.g. a frame or grid layer that covers the whole map). The choice
is saved in the project. Switching a layer on again restores the selection
it had when it was switched off."""

from qgis.core import Qgis, QgsProject, QgsVectorLayer

SCOPE = "EasyEdit"
KEY = "multilayer_excluded_layers"


class LayerFilter:

    def __init__(self):
        self._saved = {}  # layer id -> ids of its selected features when switched off

    @staticmethod
    def excluded_ids():
        ids, _ok = QgsProject.instance().readListEntry(SCOPE, KEY)
        return set(ids or [])

    def is_excluded(self, layer):
        return layer.id() in self.excluded_ids()

    def menu_layers(self):
        """The layers listed under "Selected layers", in layer panel order:
        those with selected features and those switched off."""
        excluded = self.excluded_ids()
        root = QgsProject.instance().layerTreeRoot()
        return [lyr for lyr in root.layerOrder() if isinstance(lyr, QgsVectorLayer)
                and (lyr.selectedFeatureCount() or lyr.id() in excluded)]

    def set_included(self, layer, included):
        ids = self.excluded_ids()
        if included:
            ids.discard(layer.id())
            saved = self._saved.pop(layer.id(), None)
            if saved:
                existing = [fid for fid in saved if layer.getFeature(fid).isValid()]
                layer.selectByIds(existing, Qgis.SelectBehavior.AddToSelection)
        else:
            ids.add(layer.id())
            self._saved[layer.id()] = list(layer.selectedFeatureIds())
            layer.removeSelection()
        QgsProject.instance().writeEntry(SCOPE, KEY, sorted(ids))
