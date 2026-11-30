"""Local desktop interface for the Balkan Arms Trade Research workflow."""
from __future__ import annotations

import sys
import os
from pathlib import Path
from typing import Callable

from PySide6.QtCore import QThread, Signal, Qt, QStandardPaths
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFileDialog, QFormLayout, QGroupBox,
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow,
    QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QTabWidget,
    QVBoxLayout, QWidget,
)

from scripts import comtrade_pull, mirror_compare, opensanctions_filter

ROOT = Path(__file__).resolve().parent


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
        try:
            self.kwargs["log"] = self.log_line.emit
            if self.with_progress:
                self.kwargs["progress"] = self.progress.emit
            result = self.operation(*self.args, **self.kwargs)
            self.completed.emit(result)
        except Exception as exc:  # Do not put request URLs or credentials in UI errors.
            self.failed.emit(type(exc).__name__)
        finally:
            self.kwargs.pop("subscription_key", None)


class ResearchWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Balkan Arms Trade Research")
        self.resize(900, 720)
        self.task: TaskThread | None = None
        configured_root = os.environ.get("BALKAN_RESEARCH_HOME")
        documents = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation))
        self.data_root = Path(configured_root) if configured_root else documents / "BalkanArmsTradeResearch"
        os.environ["BALKAN_RESEARCH_HOME"] = str(self.data_root)

        root = QWidget()
        layout = QVBoxLayout(root)
        intro = QLabel(
            "Local research workspace · Public-source trade data and documented records\n"
            "Mirror-data gaps are leads for review, not evidence of illicit activity."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        data_row = QHBoxLayout()
        data_row.addWidget(QLabel("Local data folder:"))
        self.data_root_display = QLineEdit(str(self.data_root))
        self.data_root_display.setReadOnly(True)
        data_row.addWidget(self.data_root_display, 1)
        self.data_root_button = QPushButton("Choose folder…")
        self.data_root_button.clicked.connect(self._choose_data_root)
        data_row.addWidget(self.data_root_button)
        layout.addLayout(data_row)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_pull_tab(), "Collect data")
        self.tabs.addTab(self._build_mirror_tab(), "Compare mirrors")
        self.tabs.addTab(self._build_sanctions_tab(), "Optional context")
        layout.addWidget(self.tabs, 1)

        self.status = QLabel("Ready. Data files are saved locally in the selected research folder.")
        layout.addWidget(self.status)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setPlaceholderText("Activity and output paths will appear here.")
        self.log_view.setMaximumBlockCount(2000)
        layout.addWidget(self.log_view, 1)
        self.setCentralWidget(root)

    def _build_pull_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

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
        default_names = set(comtrade_pull.parse_list(comtrade_pull.DEFAULT_REPORTERS))
        for key in sorted(comtrade_pull.REPORTERS):
            item = QListWidgetItem(key.replace("_", " ").title())
            item.setData(Qt.ItemDataRole.UserRole, key)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if key in default_names else Qt.CheckState.Unchecked)
            self.reporters.addItem(item)
        reporter_layout.addWidget(self.reporters)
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

        key_group = QGroupBox("Optional Comtrade API key")
        key_layout = QVBoxLayout(key_group)
        self.api_key = QLineEdit()
        self.api_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key.setPlaceholderText("Leave blank to use the selected folder's .env or public preview")
        self.api_key.setToolTip("Used only for this run. The app does not save the key.")
        key_layout.addWidget(self.api_key)
        key_layout.addWidget(QLabel("The key is passed to the data request in memory and is not written to the repository."))
        layout.addWidget(key_group)

        self.pull_button = QPushButton("Collect Comtrade data")
        self.pull_button.clicked.connect(self._start_pull)
        layout.addWidget(self.pull_button)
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
        note = QLabel("This pairs exporter-reported exports with mirror imports by year, HS code, and partner. Missing values stay missing; discrepancies are not proof of diversion.")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.mirror_button = QPushButton("Create mirror comparison")
        self.mirror_button.clicked.connect(self._start_compare)
        layout.addWidget(self.mirror_button)
        layout.addStretch(1)
        return tab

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

    def _choose_data_root(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Choose local research folder", str(self.data_root))
        if path:
            self.data_root = Path(path)
            os.environ["BALKAN_RESEARCH_HOME"] = str(self.data_root)
            self.data_root_display.setText(str(self.data_root))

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

    def _start_task(self, operation: Callable, *args, with_progress: bool = False, **kwargs) -> None:
        if self.task and self.task.isRunning():
            return
        self._set_busy(True)
        self.progress_bar.setValue(0)
        self.status.setText("Working…")
        self.task = TaskThread(operation, *args, with_progress=with_progress, **kwargs)
        self.task.log_line.connect(self._append_log)
        self.task.progress.connect(self._set_progress)
        self.task.completed.connect(self._task_completed)
        self.task.failed.connect(self._task_failed)
        self.task.start()

    def _append_log(self, text: str) -> None:
        self.log_view.appendPlainText(text)

    def _set_progress(self, complete: int, total: int) -> None:
        self.progress_bar.setMaximum(max(total, 1))
        self.progress_bar.setValue(complete)

    def _task_completed(self, result: object) -> None:
        self._append_log(f"Completed: {result}")
        self.status.setText("Completed. Review the log for output paths and data limitations.")
        self._set_busy(False)

    def _task_failed(self, error_type: str) -> None:
        self._append_log(f"Operation failed ({error_type}). No credential or request detail was displayed.")
        self.status.setText("Operation failed. Check inputs and connectivity, then try again.")
        self._set_busy(False)

    def _set_busy(self, busy: bool) -> None:
        self.pull_button.setEnabled(not busy)
        self.mirror_button.setEnabled(not busy)
        self.sanctions_button.setEnabled(not busy)
        self.data_root_button.setEnabled(not busy)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Balkan Arms Trade Research")
    window = ResearchWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
