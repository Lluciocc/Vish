# undo_commands.py
#
# Copyright 2026 Lluciocc
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: GPL-3.0-or-later

from PySide6.QtGui import QUndoCommand


class AddNodeCommand(QUndoCommand):
    def __init__(self, view, node):
        super().__init__("Add Node")
        self.view = view
        self.graph = view.graph
        self.node = node
        self._done = False

    def redo(self):
        if not self._done:
            self.graph.add_node(self.node)
            self.view.add_node_item(self.node)
            self._done = True
            return
        self.graph.add_node(self.node)
        self.view.add_node_item(self.node)

    def undo(self):
        self.view.remove_node_item(self.node.id)


class RemoveNodeCommand(QUndoCommand):
    def __init__(self, view, node_id: str):
        super().__init__("Remove Node")
        self.view = view
        self.scene = view.scene()
        self.graph = view.graph
        self.node_id = node_id
        self.node = self.graph.nodes.get(node_id)
        self.edge_port_pairs = []
        self._captured = False

    def _capture(self):
        if self._captured or not self.node:
            return
        for port in self.node.inputs + self.node.outputs:
            for e in list(port.connected_edges):
                self.edge_port_pairs.append((e.source, e.target))
        self._captured = True

    def redo(self):
        self._capture()
        self.view.remove_node_item(self.node_id)

    def undo(self):
        if not self.node:
            return
        self.graph.add_node(self.node)
        self.view.add_node_item(self.node)
        for source_port, target_port in self.edge_port_pairs:
            edge = self.graph.add_edge(source_port, target_port)
            if edge:
                self.scene.add_core_edge(edge, self.view.node_items)


class AddEdgeCommand(QUndoCommand):
    def __init__(self, view, source_port, target_port):
        super().__init__("Add Connection")
        self.view = view
        self.scene = view.scene()
        self.graph = view.graph
        self.source_port = source_port
        self.target_port = target_port
        self.edge_id = None

    def redo(self):
        edge = self.graph.add_edge(self.source_port, self.target_port)
        if not edge:
            self.edge_id = None
            return
        self.edge_id = edge.id
        self.scene.add_core_edge(edge, self.view.node_items)

    def undo(self):
        if not self.edge_id:
            return
        self.view.remove_edge_item(self.edge_id)
        self.graph.remove_edge(self.edge_id)
        self.edge_id = None


class ChangeConnectionsCommand(QUndoCommand):
    def __init__(self, view, before, after):
        super().__init__("Change Connections")
        self.view = view
        self.graph = view.graph
        self.scene = view.graph_scene
        self.before = tuple(before)
        self.after = tuple(after)
        self._already_applied = True

    def redo(self):
        # The scene has already performed the user interaction when the command
        # is pushed. Avoid tearing down and recreating the same connections.
        if self._already_applied:
            self._already_applied = False
            return
        self._apply(self.after)

    def undo(self):
        self._apply(self.before)

    def _apply(self, connections):
        for edge_id in list(self.graph.edges):
            self.view.remove_edge_item(edge_id)
            self.graph.remove_edge(edge_id)

        for source_port, target_port in connections:
            if (
                source_port.node.id not in self.graph.nodes
                or target_port.node.id not in self.graph.nodes
            ):
                continue
            edge = self.graph.add_edge(source_port, target_port)
            if edge:
                self.scene.add_core_edge(edge, self.view.node_items)


class MoveItemsCommand(QUndoCommand):
    def __init__(self, view, node_positions, comment_geometries):
        node_count = len(node_positions)
        comment_count = len(comment_geometries)
        if node_count and not comment_count:
            label = "Move Node" if node_count == 1 else "Move Nodes"
        elif comment_count and not node_count:
            label = "Move Comment" if comment_count == 1 else "Move Comments"
        else:
            label = "Move Items"
        super().__init__(label)
        self.view = view
        self.graph = view.graph
        self.node_positions = node_positions
        self.comment_geometries = comment_geometries

    def redo(self):
        self._apply(use_new=True)

    def undo(self):
        self._apply(use_new=False)

    def _apply(self, use_new):
        state_index = 1 if use_new else 0

        for node_id, states in self.node_positions.items():
            pos = states[state_index]
            node = self.graph.nodes.get(node_id)
            item = self.view.node_items.get(node_id)
            if not node or not item:
                continue
            item.setPos(pos)
            node.x = pos.x()
            node.y = pos.y()
            self.view.graph_scene.update_edges_for_node(item)

        for comment, states in self.comment_geometries.items():
            if comment.scene() is not self.view.graph_scene:
                continue
            pos, rect = states[state_index]
            comment.setPos(pos)
            comment.setRect(rect)


class PasteCommand(QUndoCommand):
    def __init__(self, view, data: dict, scene_pos=None):
        super().__init__("Paste")
        self.view = view
        self.scene = view.scene()
        self.graph = view.graph
        self.node_factory = view.node_factory
        self.data = data
        self.scene_pos = scene_pos
        self.created_node_ids = []
        self.created_edge_ids = []
        self._id_map = {}

    def redo(self):
        self.created_node_ids.clear()
        self.created_edge_ids.clear()
        self._id_map.clear()

        nodes_data = self.data.get("nodes", [])
        if not nodes_data:
            return

        avg_x = sum(n.get("x", 0) for n in nodes_data) / len(nodes_data)
        avg_y = sum(n.get("y", 0) for n in nodes_data) / len(nodes_data)

        if self.scene_pos is not None:
            dx = self.scene_pos.x() - avg_x
            dy = self.scene_pos.y() - avg_y
        else:
            dx, dy = getattr(self.view, "paste_offset", (30, 30))

        for nd in nodes_data:
            node = self.node_factory(nd["type"])
            node.properties.update(nd.get("properties", {}))
            node.x = nd.get("x", 0) + dx
            node.y = nd.get("y", 0) + dy

            self.graph.add_node(node)
            self.view.add_node_item(node)

            self._id_map[nd["id"]] = node
            self.created_node_ids.append(node.id)

        for ed in self.data.get("edges", []):
            source_node = self._id_map.get(ed.get("source_node"))
            target_node = self._id_map.get(ed.get("target_node"))
            if not source_node or not target_node:
                continue

            source_i = ed.get("source_output_index")
            target_i = ed.get("target_input_index")
            if source_i is None or target_i is None:
                continue
            if source_i >= len(source_node.outputs) or target_i >= len(
                target_node.inputs
            ):
                continue

            source_port = source_node.outputs[source_i]
            target_port = target_node.inputs[target_i]

            edge = self.graph.add_edge(source_port, target_port)
            if edge:
                self.scene.add_core_edge(edge, self.view.node_items)
                self.created_edge_ids.append(edge.id)

    def undo(self):
        for eid in list(self.created_edge_ids):
            self.view.remove_edge_item(eid)
            self.graph.remove_edge(eid)
        self.created_edge_ids.clear()

        for nid in list(self.created_node_ids):
            self.view.remove_node_item(nid)
        self.created_node_ids.clear()
        self._id_map.clear()


class AddCommentCommand(QUndoCommand):
    def __init__(self, view, comment_item):
        super().__init__("Add Comment")
        self.view = view
        self.scene = view.scene()
        self.comment = comment_item

    def redo(self):
        if self.comment.scene() is None:
            self.scene.addItem(self.comment)
        if hasattr(self.comment, "bring_to_front_within_comments"):
            self.comment.bring_to_front_within_comments()

    def undo(self):
        if self.comment.scene() is self.scene:
            self.scene.removeItem(self.comment)


class RemoveCommentCommand(QUndoCommand):
    def __init__(self, view, comment_item):
        super().__init__("Remove Comment")
        self.view = view
        self.scene = view.scene()
        self.comment = comment_item
        self.pos = comment_item.pos()

    def redo(self):
        if self.comment.scene() is self.scene:
            self.scene.removeItem(self.comment)

    def undo(self):
        self.comment.setPos(self.pos)
        self.scene.addItem(self.comment)
