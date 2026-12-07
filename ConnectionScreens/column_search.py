from PyQt6 import QtCore, QtGui, QtWidgets


class ColumnSearchControls(QtCore.QObject):
    """Adds a multi-select field menu beside a table search input."""

    changed = QtCore.pyqtSignal()

    def __init__(self, line_edit, table):
        super().__init__(line_edit)
        self.line_edit = line_edit
        self.table = table
        self.columns = []
        self._syncing = False
        self.button = QtWidgets.QToolButton()
        self.button.setText("All fields ▾")
        self.button.setToolTip("Choose one or more columns to search")
        self.button.setMinimumWidth(105)
        self.button.setStyleSheet(
            "QToolButton { padding: 5px 8px; border: 1px solid #aeb8c4; "
            "border-radius: 4px; background: #f5f7fa; color: #172b4d; }"
            "QToolButton::menu-indicator { image: none; }"
        )
        self.menu = QtWidgets.QMenu(self.button)
        self.button.setMenu(self.menu)
        self.button.setPopupMode(QtWidgets.QToolButton.ToolButtonPopupMode.InstantPopup)
        self.all_action = QtGui.QAction("All fields", self.menu)
        self.all_action.setCheckable(True)
        self.all_action.setChecked(True)
        self.all_action.triggered.connect(self._toggle_all)
        self.menu.addAction(self.all_action)
        self.menu.addSeparator()
        self.field_actions = []
        self._place_button()
        self.line_edit.textChanged.connect(self.changed.emit)

    def _place_button(self):
        parent = self.line_edit.parentWidget()
        layout = parent.layout() if parent is not None else None
        index = layout.indexOf(self.line_edit) if layout is not None else -1

        if index >= 0:
            layout.removeWidget(self.line_edit)
            row = QtWidgets.QWidget(parent)
            row_layout = QtWidgets.QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(6)
            self.line_edit.setParent(row)
            row_layout.addWidget(self.line_edit, 1)
            row_layout.addWidget(self.button)
            layout.insertWidget(index, row)
            self._row_widget = row
            return

        geometry = self.line_edit.geometry()
        button_width = min(112, max(90, geometry.width() // 4))
        self.line_edit.setGeometry(
            geometry.x(), geometry.y(), max(120, geometry.width() - button_width - 6),
            geometry.height(),
        )
        self.button.setParent(parent)
        self.button.setGeometry(
            geometry.x() + geometry.width() - button_width,
            geometry.y(), button_width, geometry.height(),
        )
        self.button.show()

    def set_columns(self, columns):
        selected_names = {
            self.columns[index]
            for index in self.selected_columns()
            if index < len(self.columns)
        }
        if not self.field_actions:
            selected_names = set(map(str, columns))
        self._syncing = True
        self.columns = [str(column) for column in columns]
        self.menu.clear()
        self.all_action = QtGui.QAction("All fields", self.menu)
        self.all_action.setCheckable(True)
        self.all_action.setChecked(True)
        self.all_action.triggered.connect(self._toggle_all)
        self.menu.addAction(self.all_action)
        self.menu.addSeparator()
        self.field_actions = []
        for column_index, column_name in enumerate(self.columns):
            action = QtGui.QAction(column_name, self.menu)
            action.setCheckable(True)
            action.setChecked(column_name in selected_names)
            action.setData(column_index)
            action.toggled.connect(self._field_toggled)
            self.menu.addAction(action)
            self.field_actions.append(action)
        all_selected = bool(self.field_actions) and all(
            action.isChecked() for action in self.field_actions
        )
        self.all_action.setChecked(all_selected)
        self._syncing = False
        self._update_button_text()

    def selected_columns(self):
        return [action.data() for action in self.field_actions if action.isChecked()]

    def _toggle_all(self, checked):
        self._syncing = True
        for action in self.field_actions:
            action.setChecked(checked)
        self._syncing = False
        self._update_button_text()
        self.changed.emit()

    def _field_toggled(self, _checked):
        if self._syncing:
            return
        selected_count = sum(action.isChecked() for action in self.field_actions)
        if self.field_actions and selected_count == 0:
            # Keep at least one searchable field selected.
            self._syncing = True
            self.field_actions[0].setChecked(True)
            self._syncing = False
            selected_count = 1
        self._syncing = True
        self.all_action.setChecked(bool(self.field_actions) and selected_count == len(self.field_actions))
        self._syncing = False
        self._update_button_text()
        self.changed.emit()

    def _update_button_text(self):
        selected_count = len(self.selected_columns())
        if self.field_actions and selected_count == len(self.field_actions):
            label = "All fields"
        else:
            label = f"Fields ({selected_count})"
        self.button.setText(f"{label} ▾")


def filter_table_rows(table, search_text, column_indices):
    search_text = str(search_text or "").strip().casefold()
    for row in range(table.rowCount()):
        matches = not search_text
        if search_text:
            matches = any(
                item is not None and search_text in item.text().casefold()
                for column in column_indices
                if (item := table.item(row, column)) is not None
            )
        table.setRowHidden(row, not matches)
