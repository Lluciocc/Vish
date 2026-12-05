# toolbar.py
#
# Copyright 2026 Ick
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

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QInputDevice
from PySide6.QtWidgets import QApplication, QHBoxLayout, QMenu, QPushButton, QToolButton

from core.config import Config, ConfigManager
from core.icons import Icon
from core.traduction import Traduction
from themes.theme_manager import Theme


def _is_touch_only_device():
    device_types = {device.type() for device in QInputDevice.devices()}
    return (
        QInputDevice.DeviceType.TouchScreen in device_types
        and QInputDevice.DeviceType.Mouse not in device_types
        and QInputDevice.DeviceType.TouchPad not in device_types
    )


def _with_touch_undo_history(toolbar, touch_only):
    toolbar = list(toolbar)
    if touch_only and "undo_history_button" not in toolbar:
        position = toolbar.index("stretch") if "stretch" in toolbar else len(toolbar)
        toolbar.insert(position, "undo_history_button")
    return toolbar


class Toolbar(QHBoxLayout):
    def __init__(self, editor):
        super().__init__()

        self.editor = editor
        self.setup_buttons()
        # icon name + type (also used as config identifier) | setup_button | traduction | signal
        self.TOOLS = {
            "generate_button": [
                self.generate_button,
                ("button_generate_bash", "Generate Bash"),
                self.editor.generate_bash,
            ],
            "save_button": [
                self.save_button,
                ("button_save", "Save"),
                self.editor.save_graph,
            ],
            "load_button": [
                self.load_button,
                ("button_load", "Load"),
                self.editor.load_graph,
            ],
            "run_bash_button": [
                self.run_bash_button,
                ("button_run_bash", "Run Bash Script"),
                self.editor.run_bash,
            ],
            "clipboard_button": [
                self.copy_button,
                ("button_copy_clipboard", "Copy to Clipboard"),
                self.copy_to_clipboard(),
            ],
            "hamburger_menu_button": [
                self.hamburger_button,
                ("more_options", "More options"),
            ],
            "settings_button": [
                self.settings_button,
                ("settings", "Settings"),
                self.editor.open_settings,
            ],
            "settings_action": [
                self.settings_action,
                ("settings", "Settings"),
                self.editor.open_settings,
            ],
            "keyboard_button": [
                self.keyboard_button,
                ("keyboard_shortcuts", "Keyboard Shortcuts"),
                self.editor.open_keyboard_shortcuts,
            ],
            "keyboard_action": [
                self.keyboard_action,
                ("keyboard_shortcuts", "Keyboard Shortcuts"),
                self.editor.open_keyboard_shortcuts,
            ],
            "fullscreen_button": [
                self.fullscreen_button,
                ("full_screen", "Full Screen"),
                self.editor.toggle_full_screen,
            ],
            "fullscreen_action": [
                self.fullscreen_action,
                ("full_screen", "Full Screen"),
                self.editor.toggle_full_screen,
            ],
            "about_button": [
                self.about_button,
                ("about", "About"),
                self.editor.open_about,
            ],
            "about_action": [
                self.about_action,
                ("about", "About"),
                self.editor.open_about,
            ],
            "layout_button": [
                self.layout_button,
                ("layout_options", "Layouts"),
            ],
            "undo_history_button": [
                self.undo_history_button,
                ("undo_history", "Undo History"),
            ],
            "layout_default_action": [
                self.layout_default_action,
                ("default_layout", "Default Layout"),
                self.set_layout_default,
            ],
            "layout_default_button": [
                self.layout_default_button,
                ("default_layout", "Default Layout"),
                self.set_layout_default,
            ],
            "layout_phone_action": [
                self.layout_phone_action,
                ("phone_layout", "Phone Layout"),
                self.set_layout_phone,
            ],
            "layout_phone_button": [
                self.layout_phone_button,
                ("phone_layout", "Phone Layout"),
                self.set_layout_phone,
            ],
            "layout_viewport_wide_action": [
                self.layout_viewport_wide_action,
                ("viewport_wide_layout", "Wide Graph-Viewport Layout"),
                self.set_layout_viewport_wide,
            ],
            "layout_viewport_wide_button": [
                self.layout_viewport_wide_button,
                ("viewport_wide_layout", "Wide Graph-Viewport Layout"),
                self.set_layout_viewport_wide,
            ],
            "layout_center_action": [
                self.layout_center_action,
                ("viewport_center_layout", "Center Graph-Viewport Layout"),
                self.set_layout_center,
            ],
            "layout_center_button": [
                self.layout_center_button,
                ("viewport_center_layout", "Center Graph-Viewport Layout"),
                self.set_layout_center,
            ],
            "layout_frame_action": [
                self.layout_frame_action,
                ("frame_layout", "Frame Layout"),
                self.set_layout_frame,
            ],
            "layout_frame_button": [
                self.layout_frame_button,
                ("frame_layout", "Frame Layout"),
                self.set_layout_frame,
            ],
            "mirror_horizontal_action": [
                self.layout_mirror_horizontal_action,
                ("mirror_layout_horizontal", "Mirror Layout Horizontal"),
                self.mirror_layout_horizontal,
            ],
            "mirror_horizontal_button": [
                self.layout_mirror_horizontal_button,
                ("mirror_layout_horizontal", "Mirror Layout Horizontal"),
                self.mirror_layout_horizontal,
            ],
            "mirror_vertical_action": [
                self.layout_mirror_vertical_action,
                ("mirror_layout_vertical", "Mirror Layout Vertical"),
                self.mirror_layout_vertical,
            ],
            "mirror_vertical_button": [
                self.layout_mirror_vertical_button,
                ("mirror_layout_vertical", "Mirror Layout Vertical"),
                self.mirror_layout_vertical,
            ],
        }
        self.setup_signals()
        self.apply_ui_texts()
        self._apply_theme()

        self.toolbar = _with_touch_undo_history(
            Config.TOOLBAR, _is_touch_only_device()
        )
        self.min_width = 0
        for button in self.toolbar:
            if button == "stretch":
                self.addStretch()
            elif button in self.TOOLS:
                self.min_width += self.TOOLS[button][0].sizeHint().width() + 8
                self.addWidget(self.TOOLS[button][0])

    def setup_buttons(self):
        self.generate_button = QPushButton()
        self.save_button = QPushButton()
        self.load_button = QPushButton()
        self.run_bash_button = QPushButton()
        self.copy_button = QPushButton()
        self.settings_button = QPushButton()
        self.keyboard_button = QPushButton()
        self.fullscreen_button = QPushButton()
        self.about_button = QPushButton()
        self.layout_default_button = QPushButton()
        self.layout_phone_button = QPushButton()
        self.layout_viewport_wide_button = QPushButton()
        self.layout_center_button = QPushButton()
        self.layout_frame_button = QPushButton()
        self.layout_mirror_horizontal_button = QPushButton()
        self.layout_mirror_vertical_button = QPushButton()

        self.undo_history_button = QToolButton()
        self.undo_history_button.setPopupMode(QToolButton.MenuButtonPopup)
        self.undo_history_button.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.undo_history_menu = QMenu(self.editor)
        self.undo_history_menu.setWindowFlags(
            self.undo_history_menu.windowFlags()
            | Qt.FramelessWindowHint
            | Qt.NoDropShadowWindowHint
        )
        self.undo_history_menu.setAttribute(Qt.WA_TranslucentBackground, True)
        self.undo_history_button.setMenu(self.undo_history_menu)
        self.undo_history_button.clicked.connect(self.editor.graph_view.undo)
        self.undo_history_menu.aboutToShow.connect(self._populate_undo_history)
        self.editor.graph_view.undo_stack.indexChanged.connect(
            self._update_undo_history_button
        )

        self.hamburger_button = QToolButton()
        self.hamburger_button.setText("☰")
        self.hamburger_button.setPopupMode(QToolButton.InstantPopup)
        self.more_menu = QMenu(self.editor)
        self.more_menu.setWindowFlags(
            self.more_menu.windowFlags()
            | Qt.FramelessWindowHint
            | Qt.NoDropShadowWindowHint
        )
        self.more_menu.setAttribute(Qt.WA_TranslucentBackground, True)

        self.settings_action = self.more_menu.addAction("")
        self.keyboard_action = self.more_menu.addAction("")
        self.fullscreen_action = self.more_menu.addAction("")
        self.about_action = self.more_menu.addAction("")

        self.hamburger_button.setMenu(self.more_menu)

        self.layout_button = QToolButton()
        self.layout_button.setText("Layouts")
        self.layout_button.setPopupMode(QToolButton.InstantPopup)

        self.layout_menu = QMenu(self.editor)
        self.layout_menu.setWindowFlags(
            self.layout_menu.windowFlags()
            | Qt.FramelessWindowHint
            | Qt.NoDropShadowWindowHint
        )
        self.layout_menu.setAttribute(Qt.WA_TranslucentBackground, True)

        self.layout_default_action = self.layout_menu.addAction("")
        self.layout_phone_action = self.layout_menu.addAction("")
        self.layout_viewport_wide_action = self.layout_menu.addAction("")
        self.layout_frame_action = self.layout_menu.addAction("")
        self.layout_center_action = self.layout_menu.addAction("")
        self.layout_menu.addSeparator()
        self.layout_mirror_horizontal_action = self.layout_menu.addAction("")
        self.layout_mirror_vertical_action = self.layout_menu.addAction("")

        self.layout_button.setMenu(self.layout_menu)

        self._update_undo_history_button()

    def _populate_undo_history(self):
        stack = self.editor.graph_view.undo_stack
        self.undo_history_menu.clear()

        undo_label = Traduction.get_trad("shortcut_undo", "Undo")
        redo_label = Traduction.get_trad("shortcut_redo", "Redo")

        for command_index in range(stack.index() - 1, -1, -1):
            action = self.undo_history_menu.addAction(
                f"{undo_label}: {stack.command(command_index).text()}"
            )
            action.triggered.connect(
                lambda checked=False, target=command_index: (
                    self.editor.graph_view.set_undo_index(target)
                )
            )

        if stack.index() and stack.index() < stack.count():
            self.undo_history_menu.addSeparator()

        for command_index in range(stack.index(), stack.count()):
            action = self.undo_history_menu.addAction(
                f"{redo_label}: {stack.command(command_index).text()}"
            )
            action.triggered.connect(
                lambda checked=False, target=command_index + 1: (
                    self.editor.graph_view.set_undo_index(target)
                )
            )

        if stack.count() == 0:
            action = self.undo_history_menu.addAction(
                Traduction.get_trad(
                    "empty_undo_history", "No actions to undo or redo"
                )
            )
            action.setEnabled(False)

    def _update_undo_history_button(self, _index=None):
        stack = self.editor.graph_view.undo_stack
        self.undo_history_button.setEnabled(stack.count() > 0)
        self.undo_history_button.setAccessibleName(
            Traduction.get_trad("undo_history", "Undo History")
        )
        if stack.canUndo():
            undo_label = Traduction.get_trad("shortcut_undo", "Undo")
            self.undo_history_button.setToolTip(f"{undo_label}: {stack.undoText()}")
        else:
            self.undo_history_button.setToolTip(
                Traduction.get_trad("undo_history", "Undo History")
            )

    def setup_signals(self):
        for items in self.TOOLS:
            if isinstance(self.TOOLS[items][0], QPushButton):
                self.TOOLS[items][0].clicked.connect(self.TOOLS[items][2])
            elif isinstance(self.TOOLS[items][0], QAction):
                self.TOOLS[items][0].triggered.connect(self.TOOLS[items][2])

    def set_layout_default(self):
        Config.LAYOUT[0] = "default"
        self.set_layout()

    def set_layout_phone(self):
        Config.LAYOUT[0] = "phone"
        self.set_layout()

    def set_layout_viewport_wide(self):
        Config.LAYOUT[0] = "viewport_wide"
        self.set_layout()

    def set_layout_frame(self):
        Config.LAYOUT[0] = "frame"
        self.set_layout()

    def set_layout_center(self):
        Config.LAYOUT[0] = "center"
        self.set_layout()

    def mirror_layout_horizontal(self):
        Config.LAYOUT[1] = not Config.LAYOUT[1]
        self.set_mirror_icon("mirror_horizontal_action")
        self.set_mirror_icon("mirror_horizontal_button")
        self.set_layout()

    def mirror_layout_vertical(self):
        Config.LAYOUT[2] = not Config.LAYOUT[2]
        self.set_mirror_icon("mirror_vertical_action")
        self.set_mirror_icon("mirror_vertical_button")
        self.set_layout()

    def set_layout(self):
        ConfigManager.save_config()
        self.editor.work_space.set_layout()

    def resize_buttons(self, width):
        if self.min_width > width:
            self.apply_ui_texts(False)
        else:
            self.apply_ui_texts()

    def copy_to_clipboard(self):
        return lambda: QApplication.clipboard().setText(
            self.editor.output_text.toPlainText()
        )

    def apply_ui_texts(self, text=True):
        for items in self.TOOLS:
            if items == "hamburger_menu_button":
                self.TOOLS[items][0].setToolTip(
                    Traduction.get_trad(*self.TOOLS[items][1])
                )
            elif isinstance(self.TOOLS[items][0], QPushButton):
                if text == True:
                    self.TOOLS[items][0].setText(
                        Traduction.get_trad(*self.TOOLS[items][1])
                    )
                    self.TOOLS[items][0].setToolTip("")
                else:
                    self.TOOLS[items][0].setText("")
                    self.TOOLS[items][0].setToolTip(
                        Traduction.get_trad(*self.TOOLS[items][1])
                    )
            else:
                self.TOOLS[items][0].setText(Traduction.get_trad(*self.TOOLS[items][1]))
        self._update_undo_history_button()

    def _apply_theme(self):
        for button in self.TOOLS:
            if not isinstance(self.TOOLS[button][0], QToolButton):
                self.TOOLS[button][0].setIcon(
                    Icon.load_icon("toolbar", button.rsplit("_", 1)[0])
                )
                if button.startswith("mirror_"):
                    self.set_mirror_icon(button)
                if isinstance(self.TOOLS[button][0], QPushButton):
                    self.TOOLS[button][0].setStyleSheet(pushbutton_style())
            elif isinstance(self.TOOLS[button][0], QToolButton):
                self.TOOLS[button][0].setStyleSheet(toolbutton_style())

        self.undo_history_button.setIcon(Icon.load_icon("toolbar", "undo_history"))

        self.more_menu.setStyleSheet(apply_menu_style())
        self.layout_menu.setStyleSheet(apply_menu_style())
        self.undo_history_menu.setStyleSheet(apply_menu_style())

    def set_mirror_icon(self, button):
        if button.startswith("mirror_horizontal_"):
            if Config.LAYOUT[1]:
                self.TOOLS[button][0].setIcon(
                    Icon.load_icon("toolbar", "layout_mirrored")
                )
            else:
                self.TOOLS[button][0].setIcon(
                    Icon.load_icon("toolbar", "layout_not_mirrored")
                )
        if button.startswith("mirror_vertical_"):
            if Config.LAYOUT[2]:
                self.TOOLS[button][0].setIcon(
                    Icon.load_icon("toolbar", "layout_mirrored")
                )
            else:
                self.TOOLS[button][0].setIcon(
                    Icon.load_icon("toolbar", "layout_not_mirrored")
                )



def apply_menu_style() -> str:
    return f"""
        QMenu {{
            background: {Theme.get_color("TOOLBAR-MENU_BACKGROUND")};
            color: {Theme.get_color("TOOLBAR-MENU_TEXT")};
            border-radius: 12px;
            padding: 8px;
            border: 1px solid {Theme.get_color("TOOLBAR-MENU_BORDER")};
            font-size: 14px;
        }}
        QMenu::icon {{
            padding: 0px 0px 0px 15px;
        }}
        QMenu::item {{
            padding: 10px 5px 10px 15px;
            border-radius: 8px;
            min-width: 150px;
        }}
        QMenu::item:selected {{
            background: {Theme.get_color("TOOLBAR-MENU_ITEM_SELECTION")};
        }}
        QMenu::separator {{
                background: {Theme.get_color("TOOLBAR-MENU_ITEM_SEPARATOR")};
        }}
    """


def toolbutton_style() -> str:
    return f"""
            QToolButton {{
                color: {Theme.get_color("TOOLBAR-TOOLBUTTON_TEXT")};
                border: 1px solid {Theme.get_color("TOOLBAR-TOOLBUTTON_BORDER")};
                font-size: 15px;
                padding: 4px 8px;
                border-radius: 5px;
            }}
            QToolButton:hover {{
                background: {Theme.get_color("TOOLBAR-TOOLBUTTON_BACKGROUND_HOVER")};
                border: 1px solid {Theme.get_color("TOOLBAR-TOOLBUTTON_BORDER_HOVER")};
            }}
            QToolButton:pressed {{
                background: {Theme.get_color("TOOLBAR-TOOLBUTTON_BACKGROUND_PRESSED")};
            }}
            QToolButton::menu-indicator {{
                image: none;
            }}
        """


def pushbutton_style() -> str:
    return f"""
            QPushButton {{
                color: {Theme.get_color("TOOLBAR-PUSHBUTTON_TEXT")};
                border: 1px solid {Theme.get_color("TOOLBAR-PUSHBUTTON_BORDER")};
                border-radius: 5px;
                min-width: 26px;
                min-height: 26px;
                padding: 3px 5px;
                background: {Theme.get_color("TOOLBAR-PUSHBUTTON_BACKGROUND")};
                outline: none;
            }}
            QPushButton:hover {{
                border-color: {Theme.get_color("TOOLBAR-PUSHBUTTON_BORDER_HOVER")};
                background: {Theme.get_color("TOOLBAR-PUSHBUTTON_BACKGROUND_HOVER")};
            }}
            QPushButton:pressed {{
                background: {Theme.get_color("TOOLBAR-PUSHBUTTON_BACKGROUND_PRESSED")};
            }}
        """
