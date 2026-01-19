"""
Stream Selector Dialog - Modal dialog for selecting LSL streams.
"""
from typing import List, Optional
try:
    from PyQt5 import QtWidgets, QtCore
except ImportError:
    from PySide2 import QtWidgets, QtCore

from ...core.stream_discovery import StreamInfoLite, discover_streams
from ...config.themes import DARK_THEME


class StreamSelectorDialog(QtWidgets.QDialog):
    """
    Dialog for discovering and selecting LSL streams.
    Shows stream details and allows filtering.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Select LSL Stream")
        self.setMinimumSize(500, 400)
        self.selected_stream: Optional[StreamInfoLite] = None
        self.streams: List[StreamInfoLite] = []
        self.setup_ui()

    def setup_ui(self):
        layout = QtWidgets.QVBoxLayout(self)

        # Header
        header = QtWidgets.QLabel("Available LSL Streams")
        header.setStyleSheet(f"font-size: 14px; font-weight: bold; color: {DARK_THEME['text']};")
        layout.addWidget(header)

        # Filter row
        filter_layout = QtWidgets.QHBoxLayout()
        filter_label = QtWidgets.QLabel("Filter:")
        filter_label.setStyleSheet(f"color: {DARK_THEME['text_secondary']};")
        self.filter_edit = QtWidgets.QLineEdit()
        self.filter_edit.setPlaceholderText("Type to filter streams...")
        self.filter_edit.textChanged.connect(self._filter_streams)

        self.type_combo = QtWidgets.QComboBox()
        self.type_combo.addItems(["All Types", "EEG", "Markers", "Audio", "Video"])
        self.type_combo.currentTextChanged.connect(self._filter_streams)

        filter_layout.addWidget(filter_label)
        filter_layout.addWidget(self.filter_edit, stretch=1)
        filter_layout.addWidget(self.type_combo)
        layout.addLayout(filter_layout)

        # Stream list
        self.stream_list = QtWidgets.QTreeWidget()
        self.stream_list.setHeaderLabels(["Name", "Type", "Channels", "Rate", "Host"])
        self.stream_list.setAlternatingRowColors(True)
        self.stream_list.itemSelectionChanged.connect(self._on_selection_changed)
        self.stream_list.itemDoubleClicked.connect(self._on_double_click)
        layout.addWidget(self.stream_list)

        # Stream details
        self.details_label = QtWidgets.QLabel("Select a stream to view details")
        self.details_label.setStyleSheet(f"""
            color: {DARK_THEME['text_secondary']};
            padding: 8px;
            background-color: {DARK_THEME['surface']};
            border-radius: 4px;
        """)
        self.details_label.setWordWrap(True)
        layout.addWidget(self.details_label)

        # Buttons
        button_layout = QtWidgets.QHBoxLayout()

        self.refresh_btn = QtWidgets.QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.refresh_streams)

        button_layout.addWidget(self.refresh_btn)
        button_layout.addStretch()

        self.cancel_btn = QtWidgets.QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)

        self.select_btn = QtWidgets.QPushButton("Select")
        self.select_btn.setEnabled(False)
        self.select_btn.clicked.connect(self.accept)
        self.select_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {DARK_THEME['primary']};
                color: white;
                padding: 8px 16px;
                border-radius: 4px;
            }}
            QPushButton:disabled {{
                background-color: {DARK_THEME['surface_light']};
                color: {DARK_THEME['text_disabled']};
            }}
        """)

        button_layout.addWidget(self.cancel_btn)
        button_layout.addWidget(self.select_btn)
        layout.addLayout(button_layout)

        # Initial refresh
        self.refresh_streams()

    def refresh_streams(self):
        """Discover and display available streams."""
        self.stream_list.clear()
        self.streams = discover_streams(timeout=2.0)

        for stream in self.streams:
            item = QtWidgets.QTreeWidgetItem([
                stream.name,
                stream.type,
                str(stream.channel_count),
                f"{stream.sample_rate:.1f} Hz" if stream.sample_rate else "Irregular",
                stream.hostname
            ])
            item.setData(0, QtCore.Qt.UserRole, stream)
            self.stream_list.addTopLevelItem(item)

        # Resize columns
        for i in range(self.stream_list.columnCount()):
            self.stream_list.resizeColumnToContents(i)

        self._update_status()

    def _filter_streams(self):
        """Filter displayed streams based on filter criteria."""
        filter_text = self.filter_edit.text().lower()
        type_filter = self.type_combo.currentText()

        for i in range(self.stream_list.topLevelItemCount()):
            item = self.stream_list.topLevelItem(i)
            stream = item.data(0, QtCore.Qt.UserRole)

            # Check name filter
            name_match = filter_text in stream.name.lower()

            # Check type filter
            type_match = type_filter == "All Types" or stream.type.upper() == type_filter.upper()

            item.setHidden(not (name_match and type_match))

    def _on_selection_changed(self):
        """Handle stream selection change."""
        items = self.stream_list.selectedItems()
        if items:
            stream = items[0].data(0, QtCore.Qt.UserRole)
            self.selected_stream = stream
            self.select_btn.setEnabled(True)

            # Update details
            details = f"""
            <b>Name:</b> {stream.name}<br>
            <b>Type:</b> {stream.type}<br>
            <b>Channels:</b> {stream.channel_count}<br>
            <b>Sample Rate:</b> {stream.sample_rate:.1f} Hz<br>
            <b>Source:</b> {stream.hostname}<br>
            <b>ID:</b> {stream.uid}
            """
            self.details_label.setText(details)
        else:
            self.selected_stream = None
            self.select_btn.setEnabled(False)
            self.details_label.setText("Select a stream to view details")

    def _on_double_click(self, item, column):
        """Handle double-click on stream item."""
        self.accept()

    def _update_status(self):
        """Update status after refresh."""
        count = self.stream_list.topLevelItemCount()
        if count == 0:
            self.details_label.setText("No LSL streams found. Make sure your EEG device is streaming.")
        else:
            self.details_label.setText(f"Found {count} stream(s). Select one to connect.")

    def get_selected_stream(self) -> Optional[StreamInfoLite]:
        """Get the selected stream info."""
        return self.selected_stream
