"""Local desktop interface for the Balkan Arms Trade Research workflow."""
from __future__ import annotations

import inspect
import os
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Callable

import pandas as pd
from PySide6.QtCore import (
    QAbstractTableModel, QSortFilterProxyModel, QThread, Signal, Qt, QStandardPaths,
    QUrl,
)
from PySide6.QtGui import QDesktopServices, QKeySequence, QPalette, QColor
from PySide6.QtWidgets import (
    QApplication, QAbstractItemView, QCheckBox, QComboBox, QDialog, QFileDialog,
    QFormLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPlainTextEdit,
    QProgressBar, QPushButton, QScrollArea, QTabWidget, QTableView, QVBoxLayout, QWidget,
)

from scripts import Cancelled, comtrade_pull, mirror_compare, opensanctions_filter

ROOT = Path(__file__).resolve().parent
APP_VERSION = "1.3.0"

CURRENCY_FIELDS = {
    "primaryvalue", "exportvalue", "mirrorimportvalue", "absolute_gap",
    "tradevalue", "fobvalue", "cifvalue",
}

FIELD_DESCRIPTIONS = {
    "period": "Annual reporting year. The value 2022 means trade reported for calendar year 2022.",
    "reportercode": "UN Comtrade numeric code for the country or area submitting this record. Use reporterDesc for its name.",
    "partnercode": "UN Comtrade numeric code for the trade partner. Partner code 0 means World, an aggregate rather than one country.",
    "exportercode": "Exporter’s UN Comtrade reporter code: the country that submitted the export (X) report. In this comparison, see reporterDesc for its name.",
    "importercode": "Importer’s UN Comtrade partner code in the exporter’s record. In this comparison, see partnerDesc for its name.",
    "cmdcode": "Commodity classification code (HS when the extract uses HS). Use cmdDesc for the exact description and classification revision. For example, HS 9306 is a broad ammunition and munitions heading, not one specific weapon or shipment.",
    "flowcode": "Trade direction as reported by the selected reporter: X = exports; M = imports.",
    "reporterdesc": "Name of the country or area that submitted the source record.",
    "partnerdesc": "Name of the trading partner assigned in the source record.",
    "cmddesc": "Commodity description supplied by Comtrade for the code and classification used in this record.",
    "primaryvalue": "UN Comtrade primary trade value in current U.S. dollars (USD), not inflation-adjusted. Imports use CIF value when available, otherwise FOB; exports use FOB. Country reporting practices may differ.",
    "exportvalue": "Exporter-reported export value, taken from the export record’s primaryValue, in current USD. It is the exporter’s declaration, generally FOB-valued.",
    "mirrorimportvalue": "Partner-reported mirror import value, taken from the import record’s primaryValue, in current USD. It may include freight and insurance (CIF) when reported.",
    "absolute_gap": "Absolute difference between exportValue and mirrorImportValue, in current USD. It is calculated only where the values are available.",
    "gap_pct_of_mirror_import": "Signed percentage difference: (exportValue − mirrorImportValue) ÷ mirrorImportValue × 100. Not defined when the mirror value is zero or missing.",
    "comparison_status": "Whether the comparison file contains both directional reports, only the exporter’s X record, or only the partner’s mirror M record. A missing side is not proof that no trade occurred.",
    "possibly_truncated": "True when the returned number of records reached the request cap. Review the manifest; completeness is not established by this flag alone.",
    "maxrecords": "Maximum rows requested for this individual API request, not the number of rows in the complete dataset.",
    "mode": "Retrieval route recorded for this request: public preview or key-backed final data.",
}

FIELD_LABELS = {
    "reportercode": "reporterCode", "partnercode": "partnerCode",
    "exportercode": "exporterCode", "importercode": "importerCode",
    "cmdcode": "cmdCode", "flowcode": "flowCode",
    "reporterdesc": "reporterDesc", "partnerdesc": "partnerDesc", "cmddesc": "cmdDesc",
    "primaryvalue": "primaryValue (USD)", "exportvalue": "exportValue (USD)",
    "mirrorimportvalue": "mirrorImportValue (USD)", "absolute_gap": "absolute_gap (USD)",
    "gap_pct_of_mirror_import": "gap_pct_of_mirror_import", "maxrecords": "maxRecords",
}


def _format_usd(value: object) -> str | None:
    """Format a numeric USD display value without changing the source cell."""
    raw = str(value).strip().replace(",", "")
    if not raw:
        return None
    try:
        amount = Decimal(raw)
    except (InvalidOperation, ValueError):
        return None
    if not amount.is_finite():
        return None
    rounded = f"{abs(amount):,.2f}"
    return f"-${rounded}" if amount < 0 else f"${rounded}"


class CsvTableModel(QAbstractTableModel):
    """Read-only table model that keeps source text intact and sorts numbers naturally."""

    def __init__(self, frame: pd.DataFrame | None = None):
        super().__init__()
        self.frame = frame if frame is not None else pd.DataFrame()

    def rowCount(self, parent=None) -> int:
        return 0 if parent is not None and parent.isValid() else len(self.frame.index)

    def columnCount(self, parent=None) -> int:
        return 0 if parent is not None and parent.isValid() else len(self.frame.columns)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        value = self.frame.iat[index.row(), index.column()]
        column_name = str(self.frame.columns[index.column()])
        column_key = column_name.casefold()
        if role == Qt.ItemDataRole.DisplayRole:
            text = str(value)
            if not text:
                return "—"
            if column_key in CURRENCY_FIELDS:
                return _format_usd(text) or text
            return text
        if role == Qt.ItemDataRole.UserRole:
            text = str(value)
            try:
                return float(text.replace(",", ""))
            except (ValueError, TypeError):
                return text.casefold()
        if role == Qt.ItemDataRole.ToolTipRole:
            raw = str(value)
            description = FIELD_DESCRIPTIONS.get(column_key)
            companion = {
                "reportercode": "reporterDesc", "exportercode": "reporterDesc",
                "partnercode": "partnerDesc", "importercode": "partnerDesc",
                "cmdcode": "cmdDesc",
            }.get(column_key)
            if companion and companion in self.frame.columns:
                related = str(self.frame.at[index.row(), companion]).strip()
                if related:
                    description = f"{related}\n\n{description or ''}".strip()
            parts = [f"{column_name}: {raw}"]
            if description:
                parts.append(description)
            return "\n\n".join(parts)
        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal:
            if section >= len(self.frame.columns):
                return ""
            column_name = str(self.frame.columns[section])
            column_key = column_name.casefold()
            if role == Qt.ItemDataRole.ToolTipRole:
                return FIELD_DESCRIPTIONS.get(column_key, column_name)
            if role == Qt.ItemDataRole.DisplayRole:
                return f"{column_name} (USD)" if column_key in CURRENCY_FIELDS else column_name
            return None
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        return str(section + 1)

    def replace_frame(self, frame: pd.DataFrame) -> None:
        self.beginResetModel()
        self.frame = frame
        self.endResetModel()


class CopyableTableView(QTableView):
    def keyPressEvent(self, event) -> None:
        if event.matches(QKeySequence.StandardKey.Copy):
            indexes = self.selectionModel().selectedIndexes()
            if indexes:
                rows = {}
                for index in indexes:
                    rows.setdefault(index.row(), {})[index.column()] = str(index.data())
                columns = sorted({index.column() for index in indexes})
                copied = "\n".join(
                    "\t".join(row.get(column, "") for column in columns)
                    for _, row in sorted(rows.items())
                )
                QApplication.clipboard().setText(copied)
                return
        super().keyPressEvent(event)


def load_csv(path: str, *, log=print) -> pd.DataFrame:
    log(f"Loading CSV: {Path(path).name}")
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig", low_memory=False)


class TaskThread(QThread):
    log_line = Signal(str)
    progress = Signal(int, int)
    completed = Signal(object)
    failed = Signal(str)

    def __init__(self, operation: Callable, *args, with_progress: bool = False, **kwargs):
        super().__init__()
        self.operation = operation
        self.args = args
        self.kwargs = kwargs
        self.with_progress = with_progress

    def run(self) -> None:
        kwargs = dict(self.kwargs)
        try:
            kwargs["log"] = self.log_line.emit
            if self.with_progress:
                kwargs["progress"] = self.progress.emit
            try:
                params = inspect.signature(self.operation).parameters
            except (TypeError, ValueError):
                params = {}
            if "should_cancel" in params:
                kwargs["should_cancel"] = self.isInterruptionRequested
            result = self.operation(*self.args, **kwargs)
            self.completed.emit(result)
        except Cancelled:
            self.failed.emit("Cancelled")
        except SystemExit:
            self.failed.emit("SystemExit")
        except Exception as exc:
            # Do not put request URLs, exception text, or credentials in UI errors.
            self.failed.emit(type(exc).__name__)
        finally:
            kwargs.pop("subscription_key", None)
            self.kwargs.pop("subscription_key", None)


class ResearchWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"Balkan Arms Trade Research — v{APP_VERSION}")
        self.resize(1180, 860)
        self.setMinimumSize(960, 720)
        self.task: TaskThread | None = None
        configured_root = os.environ.get("BALKAN_RESEARCH_HOME")
        documents = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation))
        self.data_root = Path(configured_root) if configured_root else documents / "BalkanArmsTradeResearch"
        os.environ["BALKAN_RESEARCH_HOME"] = str(self.data_root)

        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(28, 22, 28, 24)
        layout.setSpacing(16)
        header = QHBoxLayout()
        title_block = QVBoxLayout()
        title = QLabel("Balkan Arms Trade Research")
        title.setObjectName("appTitle")
        subtitle = QLabel("A local workspace for public-source trade research")
        subtitle.setObjectName("appSubtitle")
        title_block.addWidget(title)
        title_block.addWidget(subtitle)
        header.addLayout(title_block, 1)
        badge = QLabel("LOCAL WORKSPACE")
        badge.setObjectName("localBadge")
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(header)

        intro = QLabel("Mirror-data differences are leads for review, not evidence of illicit activity.")
        intro.setObjectName("notice")
        intro.setWordWrap(True)
        layout.addWidget(intro)

        data_row = QHBoxLayout()
        data_row.addWidget(QLabel("Local data folder:"))
        self.data_root_display = QLineEdit(str(self.data_root))
        self.data_root_display.setReadOnly(True)
        self.data_root_display.setObjectName("dataRootDisplay")
        data_row.addWidget(self.data_root_display, 1)
        self.data_root_button = QPushButton("Choose folder…")
        self.data_root_button.clicked.connect(self._choose_data_root)
        data_row.addWidget(self.data_root_button)
        layout.addLayout(data_row)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_pull_tab(), "Collect data")
        self.tabs.addTab(self._build_mirror_tab(), "Compare mirrors")
        self.tabs.addTab(self._build_csv_tab(), "View CSV")
        self.tabs.addTab(self._build_sanctions_tab(), "Optional context")
        layout.addWidget(self.tabs, 1)

        self.status = QLabel("Ready. Data files are saved locally in the selected research folder.")
        self.status.setObjectName("statusText")
        layout.addWidget(self.status)
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        progress_row = QHBoxLayout()
        progress_row.addWidget(self.progress_bar, 1)
        self.cancel_button = QPushButton("Stop")
        self.cancel_button.setEnabled(False)
        self.cancel_button.setToolTip("Finish the current request, then halt. Partial files may be saved.")
        self.cancel_button.clicked.connect(self._cancel_task)
        progress_row.addWidget(self.cancel_button)
        layout.addLayout(progress_row)
        activity = QGroupBox("Activity")
        activity_layout = QVBoxLayout(activity)
        activity_actions = QHBoxLayout()
        activity_actions.addStretch(1)
        self.activity_popout_button = QPushButton("Open larger log ↗")
        self.activity_popout_button.clicked.connect(self._open_activity_popout)
        activity_actions.addWidget(self.activity_popout_button)
        activity_layout.addLayout(activity_actions)
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setPlaceholderText("Activity and output paths will appear here.")
        self.log_view.setMaximumBlockCount(2000)
        self.log_view.setMaximumHeight(170)
        activity_layout.addWidget(self.log_view)
        self.activity_popout: QDialog | None = None
        self.activity_popout_view: QPlainTextEdit | None = None
        layout.addWidget(activity)
        self.setCentralWidget(root)

    def _build_pull_tab(self) -> QWidget:
        tab = QWidget()
        outer_layout = QVBoxLayout(tab)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        scroll_area = QScrollArea()
        scroll_area.setObjectName("formScrollArea")
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QScrollArea.Shape.NoFrame)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(16)

        form = QFormLayout()
        self.years = QLineEdit("2022")
        self.years.setPlaceholderText("2022 or 2014:2023")
        form.addRow("Years", self.years)
        self.commodities = QLineEdit("9306")
        self.commodities.setPlaceholderText("Comma-separated HS codes, e.g. 9301,9306")
        form.addRow("HS codes", self.commodities)
        self.output_path = QLineEdit()
        self.output_path.setPlaceholderText("Leave blank to create a timestamped file in data/raw")
        output_row = QWidget()
        output_layout = QHBoxLayout(output_row)
        output_layout.setContentsMargins(0, 0, 0, 0)
        output_layout.addWidget(self.output_path, 1)
        choose_output = QPushButton("Choose CSV…")
        choose_output.clicked.connect(self._choose_output)
        output_layout.addWidget(choose_output)
        form.addRow("Output file", output_row)
        layout.addLayout(form)

        selector_row = QHBoxLayout()
        reporter_box = QGroupBox("Reporters")
        reporter_layout = QVBoxLayout(reporter_box)
        self.reporters = QListWidget()
        self.reporters.setMinimumHeight(190)
        self.reporters.setUniformItemSizes(True)
        default_names = set(comtrade_pull.parse_list(comtrade_pull.DEFAULT_REPORTERS))
        for key in sorted(comtrade_pull.REPORTERS):
            item = QListWidgetItem(key.replace("_", " ").title())
            item.setData(Qt.ItemDataRole.UserRole, key)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if key in default_names else Qt.CheckState.Unchecked)
            self.reporters.addItem(item)
        reporter_layout.addWidget(self.reporters)
        reporter_actions = QHBoxLayout()
        select_default = QPushButton("Select defaults")
        select_default.clicked.connect(self._select_default_reporters)
        clear_reporters = QPushButton("Clear")
        clear_reporters.clicked.connect(self._clear_reporters)
        reporter_actions.addWidget(select_default)
        reporter_actions.addWidget(clear_reporters)
        reporter_layout.addLayout(reporter_actions)
        selector_row.addWidget(reporter_box, 1)

        flow_box = QGroupBox("Trade flows")
        flow_layout = QVBoxLayout(flow_box)
        self.export_check = QCheckBox("Exports (X)")
        self.export_check.setChecked(True)
        self.import_check = QCheckBox("Imports (M)")
        self.import_check.setChecked(True)
        flow_layout.addWidget(self.export_check)
        flow_layout.addWidget(self.import_check)
        flow_layout.addStretch(1)
        selector_row.addWidget(flow_box)
        layout.addLayout(selector_row, 1)
        reporter_box.setMinimumHeight(300)
        flow_box.setMinimumHeight(300)

        key_group = QGroupBox("Optional Comtrade API key")
        key_layout = QVBoxLayout(key_group)
        self.api_key = QLineEdit()
        self.api_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key.setPlaceholderText("Leave blank to use the selected folder's .env or public preview")
        self.api_key.setToolTip("Used only for this run. The app does not save the key.")
        key_layout.addWidget(self.api_key)
        self.api_mode_status = QLabel()
        self.api_mode_status.setObjectName("apiModeStatus")
        self.api_mode_status.setWordWrap(True)
        key_layout.addWidget(self.api_mode_status)
        key_note = QLabel("Keys are only used in memory. Put SUBSCRIPTION_KEY=your_key in a .env file inside the selected local data folder, or enter a key for one run. Never share a key in chat or commit it to GitHub.")
        key_note.setWordWrap(True)
        key_note.setObjectName("mutedText")
        key_layout.addWidget(key_note)
        key_actions = QHBoxLayout()
        key_actions.addStretch(1)
        check_key = QPushButton("Check key status")
        check_key.clicked.connect(lambda: self._update_api_mode_status())
        key_actions.addWidget(check_key)
        open_data_folder = QPushButton("Open data folder")
        open_data_folder.clicked.connect(self._open_data_folder)
        key_actions.addWidget(open_data_folder)
        key_layout.addLayout(key_actions)
        key_group.setMinimumHeight(170)
        layout.addWidget(key_group)

        collection_help = QLabel(
            "What this shows: each row is a country’s annual customs report for a partner and HS code. "
            "X means the selected reporter reported exports; M means it reported imports. These are aggregate trade records, "
            "not vessel, container, or shipment tracking. No returned rows do not prove zero trade."
        )
        collection_help.setWordWrap(True)
        collection_help.setObjectName("notice")
        layout.addWidget(collection_help)
        self.api_key.textChanged.connect(lambda _text: self._update_api_mode_status())
        self._update_api_mode_status()

        self.pull_button = QPushButton("Collect Comtrade data")
        self.pull_button.setObjectName("primaryButton")
        self.pull_button.clicked.connect(self._start_pull)
        layout.addWidget(self.pull_button)
        layout.addStretch(1)
        scroll_area.setWidget(content)
        outer_layout.addWidget(scroll_area)
        return tab

    def _build_mirror_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        form = QFormLayout()
        self.mirror_input = QLineEdit()
        choose_input = QPushButton("Choose Comtrade CSV…")
        choose_input.clicked.connect(self._choose_input)
        input_row = QWidget()
        input_layout = QHBoxLayout(input_row)
        input_layout.setContentsMargins(0, 0, 0, 0)
        input_layout.addWidget(self.mirror_input, 1)
        input_layout.addWidget(choose_input)
        form.addRow("Input file", input_row)
        self.mirror_output = QLineEdit()
        self.mirror_output.setPlaceholderText("Leave blank for data/processed/mirror_comparison.csv")
        form.addRow("Output file", self.mirror_output)
        layout.addLayout(form)
        note = QLabel("What this shows: exporter-reported exports (X) paired with the partner’s importer-reported imports (M) for the same year, HS code, and country pair. Both reports, one-sided reports, and value gaps are reporting patterns to investigate. Gaps can reflect timing, valuation, routing, classification, or reporting practices; they are not proof of diversion.")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.mirror_button = QPushButton("Create mirror comparison")
        self.mirror_button.setObjectName("primaryButton")
        self.mirror_button.clicked.connect(self._start_compare)
        layout.addWidget(self.mirror_button)
        layout.addStretch(1)
        return tab

    def _build_csv_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        file_group = QGroupBox("Choose a local CSV")
        file_layout = QVBoxLayout(file_group)
        picker = QHBoxLayout()
        self.csv_path = QLineEdit()
        self.csv_path.setPlaceholderText("Select a CSV to inspect")
        browse = QPushButton("Browse…")
        browse.clicked.connect(self._choose_view_csv)
        picker.addWidget(self.csv_path, 1)
        picker.addWidget(browse)
        self.recent_csv = QComboBox()
        self.recent_csv.setMinimumWidth(260)
        self.recent_csv.currentIndexChanged.connect(self._recent_csv_selected)
        refresh = QPushButton("Refresh files")
        refresh.clicked.connect(self._refresh_csv_list)
        self.open_csv_button = QPushButton("Open CSV")
        self.open_csv_button.setObjectName("primaryButton")
        self.open_csv_button.clicked.connect(self._start_csv_load)
        recent_row = QHBoxLayout()
        recent_row.addWidget(QLabel("Recent project CSVs"))
        recent_row.addWidget(self.recent_csv, 1)
        recent_row.addWidget(refresh)
        recent_row.addWidget(self.open_csv_button)
        file_layout.addLayout(picker)
        file_layout.addLayout(recent_row)
        layout.addWidget(file_group)

        tools_row = QHBoxLayout()
        self.csv_search = QLineEdit()
        self.csv_search.setPlaceholderText("Search all columns…")
        self.csv_search.setClearButtonEnabled(True)
        self.csv_search.setEnabled(False)
        self.csv_search.textChanged.connect(self._filter_csv)
        tools_row.addWidget(self.csv_search, 1)
        self.csv_summary = QLabel("Choose a CSV to see its rows and columns.")
        self.csv_summary.setObjectName("tableSummary")
        tools_row.addWidget(self.csv_summary)
        self.csv_popout_button = QPushButton("Open larger table ↗")
        self.csv_popout_button.clicked.connect(self._open_csv_popout)
        tools_row.addWidget(self.csv_popout_button)
        guide_button = QPushButton("Field & code guide")
        guide_button.clicked.connect(self._open_data_guide)
        tools_row.addWidget(guide_button)
        layout.addLayout(tools_row)

        self.csv_table = CopyableTableView()
        self.csv_table.setAlternatingRowColors(True)
        self.csv_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.csv_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.csv_table.setSortingEnabled(True)
        self.csv_table.setWordWrap(False)
        self.csv_table.verticalHeader().setDefaultSectionSize(30)
        self.csv_table.verticalHeader().setVisible(False)
        self.csv_model = CsvTableModel()
        self.csv_proxy = QSortFilterProxyModel(self)
        self.csv_proxy.setSourceModel(self.csv_model)
        self.csv_proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.csv_proxy.setFilterKeyColumn(-1)
        self.csv_proxy.setSortRole(Qt.ItemDataRole.UserRole)
        self.csv_table.setModel(self.csv_proxy)
        self.csv_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.csv_table.horizontalHeader().setStretchLastSection(True)
        self.csv_table.setSortingEnabled(True)
        self.csv_popout: QDialog | None = None
        self.csv_popout_table: CopyableTableView | None = None
        self.csv_popout_search: QLineEdit | None = None
        self.csv_popout_summary: QLabel | None = None
        layout.addWidget(self.csv_table, 1)

        note = QLabel("Money columns show current U.S. dollars in this viewer; the CSV file keeps the original numeric values. Hover over a cell or column heading for its definition, or open Field & code guide. Blank means not reported in this file, not zero.")
        note.setObjectName("mutedText")
        note.setWordWrap(True)
        layout.addWidget(note)
        self._refresh_csv_list()
        return tab

    def _open_csv_popout(self) -> None:
        if self.csv_popout is not None:
            self.csv_popout.show()
            self.csv_popout.raise_()
            self.csv_popout.activateWindow()
            return

        dialog = QDialog(self, Qt.WindowType.Window)
        dialog.setWindowTitle("CSV Viewer — Balkan Arms Trade Research")
        dialog.setMinimumSize(900, 600)
        dialog.resize(1400, 850)
        dialog.setStyleSheet("QTableView { font-size: 12pt; } QHeaderView::section { font-size: 11pt; padding: 10px; }")
        layout = QVBoxLayout(dialog)
        heading = QLabel("CSV data viewer")
        heading.setObjectName("appTitle")
        layout.addWidget(heading)

        controls = QHBoxLayout()
        search = QLineEdit()
        search.setPlaceholderText("Search all columns…")
        search.setClearButtonEnabled(True)
        search.setText(self.csv_search.text())
        search.textChanged.connect(self.csv_search.setText)
        controls.addWidget(search, 1)
        summary = QLabel(self.csv_summary.text())
        summary.setObjectName("tableSummary")
        controls.addWidget(summary)
        layout.addLayout(controls)

        table = CopyableTableView()
        table.setModel(self.csv_proxy)
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        table.setSortingEnabled(True)
        table.setWordWrap(False)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(38)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(table, 1)
        note = QLabel("Select cells and press Ctrl+C to copy them with tabs between columns.")
        note.setObjectName("mutedText")
        layout.addWidget(note)

        self.csv_search.textChanged.connect(lambda text: search.setText(text) if search.text() != text else None)
        self.csv_popout = dialog
        self.csv_popout_table = table
        self.csv_popout_search = search
        self.csv_popout_summary = summary
        dialog.finished.connect(self._csv_popout_closed)
        dialog.showMaximized()

    def _open_data_guide(self) -> None:
        rows = [(FIELD_LABELS.get(name, name), meaning) for name, meaning in FIELD_DESCRIPTIONS.items()]
        frame = self.csv_model.frame
        code_pairs = (
            ("cmdCode", "cmdDesc", "HS commodity"),
            ("reporterCode", "reporterDesc", "reporter country"),
            ("exporterCode", "reporterDesc", "exporter country"),
            ("partnerCode", "partnerDesc", "partner country"),
            ("importerCode", "partnerDesc", "importer country"),
        )
        seen: set[tuple[str, str, str]] = set()
        for code_column, description_column, label in code_pairs:
            if code_column not in frame.columns or description_column not in frame.columns:
                continue
            pairs = frame[[code_column, description_column]].drop_duplicates().head(300)
            for code, description in pairs.itertuples(index=False, name=None):
                code, description = str(code).strip(), str(description).strip()
                if code and description and (code_column, code, description) not in seen:
                    rows.append((f"{label}: {code}", description))
                    seen.add((code_column, code, description))

        dialog = QDialog(self, Qt.WindowType.Window)
        dialog.setWindowTitle("Field and code guide — Balkan Arms Trade Research")
        dialog.setMinimumSize(820, 520)
        dialog.resize(1040, 700)
        layout = QVBoxLayout(dialog)
        heading = QLabel("Understand the fields and codes")
        heading.setObjectName("appTitle")
        layout.addWidget(heading)
        note = QLabel(
            "Values are reported trade amounts in current USD, not inflation-adjusted dollars or a verified price per item. Import values use CIF when available, otherwise FOB; "
            "exports generally use FOB. That difference can contribute to mirror gaps. Country and HS codes identify classifications; "
            "they do not identify a named shipment. For codes in the open CSV, this guide includes the descriptions supplied alongside them."
        )
        note.setWordWrap(True)
        note.setObjectName("notice")
        layout.addWidget(note)
        links = QLabel(
            '<a href="https://unstats.un.org/unsd/classifications/Econ/Detail/EN/32/9306">Official UN Statistics HS 9306 description</a>'
            ' &nbsp;·&nbsp; <a href="https://comtradeapi.un.org/files/v1/app/reference/Reporters.json">UN Comtrade numeric country codes</a>'
            ' &nbsp;·&nbsp; <a href="https://uncomtrade.org/docs/conversion-factors-and-current-constant-value/">USD and current-dollar values</a>'
            ' &nbsp;·&nbsp; <a href="https://uncomtrade.org/docs/trade-valuation/">CIF / FOB valuation</a>'
        )
        links.setOpenExternalLinks(True)
        links.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        layout.addWidget(links)

        search = QLineEdit()
        search.setPlaceholderText("Search fields, codes, country names, or descriptions…")
        search.setClearButtonEnabled(True)
        layout.addWidget(search)
        table = CopyableTableView()
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        table.verticalHeader().setVisible(False)
        model = CsvTableModel(pd.DataFrame(rows, columns=["Field or code", "Meaning"]))
        proxy = QSortFilterProxyModel(dialog)
        proxy.setSourceModel(model)
        proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        proxy.setFilterKeyColumn(-1)
        table.setModel(proxy)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(table, 1)
        search.textChanged.connect(proxy.setFilterFixedString)
        dialog.showMaximized()

    def _csv_popout_closed(self, _result: int) -> None:
        self.csv_popout = None
        self.csv_popout_table = None
        self.csv_popout_search = None
        self.csv_popout_summary = None

    def _open_activity_popout(self) -> None:
        if self.activity_popout is not None:
            self.activity_popout.show()
            self.activity_popout.raise_()
            self.activity_popout.activateWindow()
            return
        dialog = QDialog(self, Qt.WindowType.Window)
        dialog.setWindowTitle("Activity Log — Balkan Arms Trade Research")
        dialog.setMinimumSize(700, 450)
        dialog.resize(1000, 700)
        dialog.setStyleSheet("QPlainTextEdit { font-size: 12pt; }")
        layout = QVBoxLayout(dialog)
        heading = QLabel("Activity log")
        heading.setObjectName("appTitle")
        layout.addWidget(heading)
        view = QPlainTextEdit()
        view.setReadOnly(True)
        view.setMaximumBlockCount(2000)
        view.setPlainText(self.log_view.toPlainText())
        layout.addWidget(view, 1)
        self.activity_popout = dialog
        self.activity_popout_view = view
        dialog.finished.connect(self._activity_popout_closed)
        dialog.showMaximized()

    def _activity_popout_closed(self, _result: int) -> None:
        self.activity_popout = None
        self.activity_popout_view = None

    def _build_sanctions_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        note = QLabel(
            "Optional background lookup: download OpenSanctions' current targets CSV and filter its country-code field. "
            "This list includes sanctions, PEP, and other records. A match does not establish any arms-trade connection. "
            "Check the dataset's current terms before use or publication. Files remain local."
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        self.sanctions_button = QPushButton("Download and filter local copy")
        self.sanctions_button.clicked.connect(self._start_sanctions)
        layout.addWidget(self.sanctions_button)
        layout.addStretch(1)
        return tab

    def _choose_output(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Save Comtrade data", str(self.data_root / "data" / "raw"), "CSV files (*.csv)")
        if path:
            self.output_path.setText(path)

    def _choose_input(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Choose Comtrade CSV", str(self.data_root / "data" / "raw"), "CSV files (*.csv)")
        if path:
            self.mirror_input.setText(path)

    def _choose_view_csv(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Choose CSV to view", str(self.data_root / "data"), "CSV files (*.csv)")
        if path:
            self.csv_path.setText(path)

    def _refresh_csv_list(self) -> None:
        if not hasattr(self, "recent_csv"):
            return
        self.recent_csv.blockSignals(True)
        self.recent_csv.clear()
        self.recent_csv.addItem("Choose a recent project file…", "")
        search_roots = [self.data_root / "data" / "raw", self.data_root / "data" / "processed"]
        files = []
        for folder in search_roots:
            if folder.exists():
                files.extend(folder.glob("*.csv"))
        files.sort(key=lambda item: item.stat().st_mtime, reverse=True)
        for path in files[:100]:
            label = f"{path.parent.name}  ·  {path.name}"
            self.recent_csv.addItem(label, str(path))
        self.recent_csv.blockSignals(False)
        if not files:
            self.csv_summary.setText("No CSV files found in this project's data folders yet.")

    def _recent_csv_selected(self, index: int) -> None:
        path = self.recent_csv.itemData(index)
        if path:
            self.csv_path.setText(path)

    def _start_csv_load(self) -> None:
        path = Path(self.csv_path.text().strip())
        if not path.is_file():
            QMessageBox.warning(self, "Choose a CSV", "Select an existing CSV file first.")
            return
        if path.stat().st_size > 300 * 1024 * 1024:
            answer = QMessageBox.question(
                self, "Large CSV", "This file is over 300 MB and may use substantial memory. Load it anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        self._start_task(load_csv, str(path), on_success=self._csv_loaded)

    def _csv_loaded(self, frame: pd.DataFrame) -> None:
        self.csv_model.replace_frame(frame)
        self.csv_search.clear()
        self.csv_search.setEnabled(True)
        self.csv_table.setSortingEnabled(False)
        self.csv_table.setSortingEnabled(True)
        for column, name in enumerate(frame.columns):
            width = min(360, max(130, len(str(name)) * 11 + 32))
            self.csv_table.setColumnWidth(column, width)
            if self.csv_popout_table is not None:
                self.csv_popout_table.setColumnWidth(column, max(width, 180))
        self._update_csv_summary()
        self.status.setText(f"Loaded {len(frame):,} rows from {Path(self.csv_path.text()).name}.")

    def _filter_csv(self, text: str) -> None:
        self.csv_proxy.setFilterFixedString(text)
        self._update_csv_summary()

    def _update_csv_summary(self) -> None:
        total_rows = self.csv_model.rowCount()
        visible_rows = self.csv_proxy.rowCount()
        columns = self.csv_model.columnCount()
        message = f"{total_rows:,} rows × {columns:,} columns"
        if self.csv_search.text():
            message += f"  ·  {visible_rows:,} matches"
        self.csv_summary.setText(message)
        if self.csv_popout_summary is not None:
            self.csv_popout_summary.setText(message)

    def _select_default_reporters(self) -> None:
        default_names = set(comtrade_pull.parse_list(comtrade_pull.DEFAULT_REPORTERS))
        for index in range(self.reporters.count()):
            item = self.reporters.item(index)
            item.setCheckState(Qt.CheckState.Checked if item.data(Qt.ItemDataRole.UserRole) in default_names else Qt.CheckState.Unchecked)

    def _clear_reporters(self) -> None:
        for index in range(self.reporters.count()):
            self.reporters.item(index).setCheckState(Qt.CheckState.Unchecked)

    def _choose_data_root(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Choose local research folder", str(self.data_root))
        if path:
            self.data_root = Path(path)
            os.environ["BALKAN_RESEARCH_HOME"] = str(self.data_root)
            self.data_root_display.setText(str(self.data_root))
            self._refresh_csv_list()
            self._update_api_mode_status()

    def _open_data_folder(self) -> None:
        self.data_root.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.data_root)))

    def _update_api_mode_status(self, override_source: str | None = None) -> None:
        typed = self.api_key.text().strip() if hasattr(self, "api_key") else ""
        _key, source = comtrade_pull.resolve_subscription_key(
            typed or None, self.data_root / ".env",
        )
        if override_source:
            source = override_source
        if source == "no key detected":
            self.api_mode_status.setProperty("mode", "preview")
            self.api_mode_status.setText(
                "PUBLIC PREVIEW — this run will request up to 500 rows per query and may return incomplete data. "
                f"No key found. Expected key file: {self.data_root / '.env'}"
            )
        else:
            self.api_mode_status.setProperty("mode", "key")
            self.api_mode_status.setText(
                "KEY-BACKED MODE — this run will use Comtrade’s final-data endpoint, requesting up to 100,000 rows per query. "
                f"Key source: {source}. Access depends on key validity and subscription entitlements; a response at the cap may be truncated."
            )
        self.api_mode_status.style().unpolish(self.api_mode_status)
        self.api_mode_status.style().polish(self.api_mode_status)

    def _selected_reporters(self) -> list[str]:
        return [self.reporters.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.reporters.count())
                if self.reporters.item(i).checkState() == Qt.CheckState.Checked]

    def _start_pull(self) -> None:
        try:
            years = comtrade_pull.parse_years(self.years.text())
            reporters = self._selected_reporters()
            codes = comtrade_pull.parse_list(self.commodities.text())
            flows = (["X"] if self.export_check.isChecked() else []) + (["M"] if self.import_check.isChecked() else [])
            if not reporters or not codes or not flows:
                raise ValueError("Select at least one reporter, HS code, and trade flow.")
            if any(not code.isdigit() for code in codes):
                raise ValueError("HS codes must contain digits only.")
        except ValueError as exc:
            QMessageBox.warning(self, "Check selections", str(exc))
            return
        key = self.api_key.text()
        self.api_key.clear()
        output = self.output_path.text().strip() or None
        if output and not Path(output).suffix:
            output += ".csv"
            self.output_path.setText(output)
        self._update_api_mode_status("entered for this run" if key.strip() else None)
        self._start_task(
            comtrade_pull.run_pull, years=years, reporter_names=reporters,
            commodity_codes=codes, flows=flows, output=output,
            subscription_key=key or None, env_file=self.data_root / ".env",
            sleep_seconds=1.1, with_progress=True,
        )

    def _start_compare(self) -> None:
        path = self.mirror_input.text().strip()
        if not path:
            QMessageBox.warning(self, "Choose input", "Select a Comtrade CSV first.")
            return
        output = self.mirror_output.text().strip() or None
        self._start_task(mirror_compare.run_compare, path, output)

    def _start_sanctions(self) -> None:
        self._start_task(opensanctions_filter.run_filter)

    def _start_task(self, operation: Callable, *args, with_progress: bool = False, on_success=None, **kwargs) -> None:
        if self.task and self.task.isRunning():
            QMessageBox.information(self, "Job running", "Wait for the current job to finish, or click Stop.")
            return
        self._set_busy(True)
        self.progress_bar.setValue(0)
        self.status.setText("Working…")
        self.task_success_handler = on_success
        self.task = TaskThread(operation, *args, with_progress=with_progress, **kwargs)
        self.task.log_line.connect(self._append_log)
        self.task.progress.connect(self._set_progress)
        self.task.completed.connect(self._task_completed)
        self.task.failed.connect(self._task_failed)
        self.task.start()

    def _cancel_task(self) -> None:
        if not self.task or not self.task.isRunning():
            return
        self.task.requestInterruption()
        self.cancel_button.setEnabled(False)
        self.status.setText("Stopping… the current request will finish, then the job will halt.")
        self._append_log("Stop requested. The current network request may still finish.")

    def closeEvent(self, event) -> None:
        if self.task and self.task.isRunning():
            answer = QMessageBox.question(
                self,
                "Job running",
                "A job is still running. Stop it and exit?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self.task.requestInterruption()
            self.status.setText("Stopping before exit…")
            if not self.task.wait(10000):
                QMessageBox.warning(
                    self,
                    "Still working",
                    "The job has not finished stopping. Wait a moment, then close again.",
                )
                event.ignore()
                return
        if self.csv_popout is not None:
            self.csv_popout.close()
        if self.activity_popout is not None:
            self.activity_popout.close()
        event.accept()

    def _append_log(self, text: str) -> None:
        self.log_view.appendPlainText(text)
        if self.activity_popout_view is not None:
            self.activity_popout_view.appendPlainText(text)

    def _set_progress(self, complete: int, total: int) -> None:
        self.progress_bar.setMaximum(max(total, 1))
        self.progress_bar.setValue(complete)

    def _task_completed(self, result: object) -> None:
        self._append_log(f"Completed: {result}")
        if self.task_success_handler:
            self.task_success_handler(result)
            self.task_success_handler = None
        else:
            self.status.setText("Completed. Review the log for output paths and data limitations.")
        self._set_busy(False)
        self._update_api_mode_status()

    def _task_failed(self, error_type: str) -> None:
        if error_type == "Cancelled":
            self._append_log("Stopped by user. Partial output may have been saved; review the log for paths.")
            self.status.setText("Stopped. Review the log if partial files were written.")
        elif error_type == "ValueError":
            self._append_log("Operation failed (ValueError). Check that the input file has the required columns.")
            self.status.setText("Operation failed. Check the selected file and try again.")
        else:
            self._append_log(f"Operation failed ({error_type}). No credential or request detail was displayed.")
            self.status.setText("Operation failed. Check inputs and connectivity, then try again.")
        self._set_busy(False)
        self._update_api_mode_status()

    def _set_busy(self, busy: bool) -> None:
        self.pull_button.setEnabled(not busy)
        self.mirror_button.setEnabled(not busy)
        self.sanctions_button.setEnabled(not busy)
        self.data_root_button.setEnabled(not busy)
        if hasattr(self, "open_csv_button"):
            self.open_csv_button.setEnabled(not busy)
        if hasattr(self, "cancel_button"):
            self.cancel_button.setEnabled(busy)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Balkan Arms Trade Research")
    app.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#111827"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#e5e7eb"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#0b1220"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#172235"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#1f2937"))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#f9fafb"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#e5e7eb"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#243247"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#e5e7eb"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#2563eb"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#94a3b8"))
    app.setPalette(palette)
    app.setStyleSheet("""
        QWidget { background: #111827; color: #e5e7eb; font-size: 10pt; }
        QMainWindow, QTabWidget::pane, QScrollArea, QScrollArea > QWidget > QWidget { background: #111827; }
        QLabel#appTitle { font-size: 22pt; font-weight: 700; color: #f8fafc; }
        QLabel#appSubtitle, QLabel#mutedText { color: #a8b4c7; }
        QLabel#notice { background: #17283d; color: #c5dcfa; border-left: 4px solid #60a5fa; padding: 10px 14px; border-radius: 5px; }
        QLabel#apiModeStatus { padding: 10px 12px; border-radius: 6px; font-weight: 700; }
        QLabel#apiModeStatus[mode="preview"] { background: #3a2a12; color: #fde68a; border: 1px solid #a16207; }
        QLabel#apiModeStatus[mode="key"] { background: #12352b; color: #a7f3d0; border: 1px solid #15803d; }
        QLabel#localBadge { background: #12352b; color: #86efac; font-size: 8pt; font-weight: 700; padding: 7px 12px; border-radius: 10px; }
        QLabel#statusText { color: #cbd5e1; padding: 2px 0; }
        QLabel#tableSummary { color: #cbd5e1; font-weight: 600; padding-left: 12px; }
        QTabWidget::pane { border: 1px solid #334155; border-radius: 8px; top: -1px; }
        QTabBar::tab { background: transparent; color: #a8b4c7; padding: 11px 18px; margin-right: 4px; border-bottom: 3px solid transparent; font-weight: 600; }
        QTabBar::tab:selected { color: #f8fafc; border-bottom: 3px solid #60a5fa; }
        QGroupBox { background: #172235; border: 1px solid #334155; border-radius: 8px; margin-top: 14px; padding: 14px; font-weight: 600; }
        QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; color: #dbeafe; background: #172235; }
        QLineEdit, QComboBox, QListWidget, QPlainTextEdit, QTableView { background: #0b1220; color: #e5e7eb; border: 1px solid #475569; border-radius: 5px; padding: 7px; selection-background-color: #1d4ed8; selection-color: #ffffff; }
        QLineEdit { min-height: 22px; }
        QLineEdit:focus, QComboBox:focus { border: 1px solid #60a5fa; }
        QListWidget::item { min-height: 28px; padding: 2px 4px; }
        QCheckBox { spacing: 8px; }
        QCheckBox::indicator { width: 17px; height: 17px; }
        QPushButton { background: #243247; color: #e5e7eb; border: 1px solid #475569; border-radius: 5px; padding: 8px 13px; font-weight: 600; }
        QPushButton:hover { background: #334155; }
        QPushButton:disabled { color: #8492a6; background: #1b2637; border-color: #334155; }
        QPushButton#primaryButton { background: #1d4ed8; color: #ffffff; border: 1px solid #3b82f6; padding: 10px 16px; }
        QPushButton#primaryButton:hover { background: #2563eb; }
        QProgressBar { background: #263449; border: none; border-radius: 3px; height: 6px; }
        QProgressBar::chunk { background: #60a5fa; border-radius: 3px; }
        QHeaderView::section { background: #1e293b; color: #dbeafe; border: none; border-right: 1px solid #334155; border-bottom: 1px solid #334155; padding: 8px; font-weight: 700; }
        QTableView { gridline-color: #334155; alternate-background-color: #111c2e; padding: 0; }
        QScrollBar:vertical, QScrollBar:horizontal { background: transparent; width: 13px; height: 13px; margin: 0; }
        QScrollBar::handle:vertical, QScrollBar::handle:horizontal { background: #475569; min-height: 28px; min-width: 28px; border-radius: 5px; }
        QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover { background: #64748b; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical, QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; height: 0; }
    """)
    window = ResearchWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
