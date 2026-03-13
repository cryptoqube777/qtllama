"""Main Ollama Request Manager Application - Ollama PyQt6 App."""

import json
import os
import sys
import threading
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import ollama
import psutil
from PyQt6.QtCore import QSize, Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPalette
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from lib.database import Database
from lib.schemas import SCHEMA_ERROR, get_schema_json, get_schema_names
from lib.schemas import reload as reload_schemas
from lib.tools import TOOLS_ERROR, build_ollama_tool_spec, get_tool_names, get_tool_signature
from lib.tools import reload as reload_tools

# ─── Stylesheet ───────────────────────────────────────────────────────────────
APP_STYLE = """
QMainWindow, QDialog {
    background-color: #0d0d1a;
}
QWidget {
    background-color: #0d0d1a;
    color: #e0e0e0;
    font-family: 'Segoe UI', 'Inter', 'Helvetica Neue', sans-serif;
    font-size: 16px;
}
QSplitter::handle {
    background-color: #2d2d44;
    width: 2px;
}
/* Left pane */
#leftPane {
    background-color: #16213e;
    border-right: 1px solid #2d2d44;
}
/* Search input */
QLineEdit {
    background-color: #244d7a;
    border: 1px solid #2d2d44;
    border-radius: 6px;
    padding: 6px 10px;
    color: #e0e0e0;
    selection-background-color: #e94560;
}
QLineEdit:focus {
    border-color: #e94560;
}
/* List widget */
QListWidget {
    background-color: #16213e;
    border: none;
    outline: none;
}
QListWidget::item {
    padding: 8px 12px;
    border-bottom: 1px solid #2d2d44;
    color: #c0c0d0;
}
QListWidget::item:selected {
    background-color: #244d7a;
    color: #e94560;
    border-left: 3px solid #e94560;
}
QListWidget::item:hover {
    background-color: #1e2d4e;
}
/* Scroll area */
QScrollArea {
    border: none;
    background-color: #0d0d1a;
}
/* TextEdit */
QTextEdit {
    background-color: #244d7a;
    border: 1px solid #2d2d44;
    border-radius: 6px;
    padding: 6px;
    color: #e0e0e0;
    selection-background-color: #e94560;
}
QTextEdit:focus {
    border-color: #e94560;
}
/* ComboBox */
QComboBox {
    background-color: #244d7a;
    border: 1px solid #2d2d44;
    border-radius: 6px;
    padding: 5px 10px;
    color: #e0e0e0;
    min-height: 28px;
}
QComboBox:focus {
    border-color: #e94560;
}
QComboBox::drop-down {
    border: none;
    width: 20px;
}
QComboBox::down-arrow {
    width: 10px;
    height: 10px;
}
QComboBox QAbstractItemView {
    background-color: #244d7a;
    border: 1px solid #e94560;
    selection-background-color: #e94560;
    color: #e0e0e0;
}
/* Spinbox */
QSpinBox, QDoubleSpinBox {
    background-color: #244d7a;
    border: 1px solid #2d2d44;
    border-radius: 6px;
    padding: 4px 8px;
    color: #e0e0e0;
    min-height: 26px;
}
QSpinBox:focus, QDoubleSpinBox:focus {
    border-color: #e94560;
}
QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {
    background-color: #1e3a6e;
    border: none;
    width: 16px;
}
/* Buttons */
QPushButton {
    background-color: #244d7a;
    border: 1px solid #2d2d44;
    border-radius: 6px;
    padding: 6px 14px;
    color: #e0e0e0;
    min-height: 28px;
}
QPushButton:hover {
    background-color: #1e4070;
    border-color: #e94560;
}
QPushButton:pressed {
    background-color: #e94560;
    color: #fff;
}
#btnExecute {
    background-color: #e94560;
    color: #fff;
    border: none;
    font-weight: bold;
    font-size: 14px;
    padding: 8px 20px;
}
#btnExecute:hover {
    background-color: #ff5577;
}
#btnSave {
    background-color: #0f7a5a;
    color: #fff;
    border: none;
    font-weight: bold;
    font-size: 14px;
    padding: 8px 20px;
}
#btnSave:hover {
    background-color: #12a077;
}
#btnExport {
    background-color: #5a4a0f;
    color: #fff;
    border: none;
    font-weight: bold;
    font-size: 14px;
    padding: 8px 20px;
}
#btnExport:hover {
    background-color: #7a6612;
}
/* Checkbox */
QCheckBox {
    spacing: 6px;
    color: #c0c0d0;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid #2d2d44;
    border-radius: 4px;
    background-color: #244d7a;
}
QCheckBox::indicator:checked {
    background-color: #e94560;
    border-color: #e94560;
}
/* GroupBox */
QGroupBox {
    border: 1px solid #2d2d44;
    border-radius: 8px;
    margin-top: 14px;
    padding-top: 10px;
    color: #8888aa;
    font-size: 11px;
    letter-spacing: 0.5px;
    text-transform: uppercase;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 6px;
    color: #8888aa;
}
/* Table */
QTableWidget {
    background-color: #244d7a;
    border: 1px solid #2d2d44;
    border-radius: 6px;
    gridline-color: #2d2d44;
    color: #e0e0e0;
}
QHeaderView::section {
    background-color: #16213e;
    color: #8888aa;
    border: none;
    padding: 6px;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}
QTableWidget::item:selected {
    background-color: #e94560;
    color: #fff;
}
QTableWidget::item:alternate {
    background-color: #0a2850;
}
/* Labels */
QLabel {
    color: #c0c0d0;
}
#labelError {
    color: #ff4455;
    font-size: 11px;
}
#sectionTitle {
    color: #8888aa;
    font-size: 11px;
    letter-spacing: 0.5px;
    text-transform: uppercase;
    padding: 4px 0;
}
/* Scrollbar */
QScrollBar:vertical {
    background: #16213e;
    width: 8px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: #2d2d44;
    border-radius: 4px;
    min-height: 20px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
QScrollBar:horizontal {
    background: #16213e;
    height: 8px;
}
QScrollBar::handle:horizontal {
    background: #2d2d44;
    border-radius: 4px;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}
"""


@dataclass(slots=True)
class Previous:
    model: Optional[str] = None
    num_ctx: Optional[int] = None


# ─── Worker Thread ────────────────────────────────────────────────────────────
class OllamaWorker(QThread):
    thinking_chunk = pyqtSignal(str)
    response_chunk = pyqtSignal(str)
    finished = pyqtSignal()
    error = pyqtSignal(str)

    def __init__(self, params: dict, previous: Optional[Previous] = None):
        super().__init__()
        self.params = params
        self._stop = False
        self.previous = previous

    def stop_previous(self):
        if self.previous is None:
            return
        if (
            self.previous.model != self.params["model"]
            or self.previous.num_ctx != self.params["num_ctx"]
        ):
            is_running = next(iter(_ for _ in ollama.ps().models if _ == self.previous.model), None)
            if is_running:
                ollama.generate(model=self.previous.model, prompt="", keep_alive=0)

    def run(self):
        self.stop_previous()
        try:
            p = self.params
            messages = []
            if p.get("system_prompt"):
                messages.append({"role": "system", "content": p["system_prompt"]})
            content = p.get("user_prompt", "")
            if p.get("image_path"):
                messages.append({"role": "user", "content": content, "images": [p["image_path"]]})
            else:
                messages.append({"role": "user", "content": content})

            options = {}
            for key in [
                "num_ctx",
                "num_predict",
                "top_k",
                "top_p",
                "temperature",
                "num_thread",
                "num_keep",
                "repeat_last_n",
                "repeat_penalty",
                "presence_penalty",
                "frequency_penalty",
            ]:
                if p.get(key) is not None:
                    options[key] = p[key]
            if p.get("f16_kv"):
                options["f16_kv"] = True
            if not p.get("keep_alive"):
                options["keep_alive"] = 0

            kwargs = {
                "model": p["model"],
                "messages": messages,
                "stream": p.get("stream", True),
                "think": p.get("think", True),
                "options": options,
            }
            if p.get("format") == "json":
                if p.get("output_schema_json"):
                    import json as _json

                    kwargs["format"] = _json.loads(p["output_schema_json"])
                else:
                    kwargs["format"] = "json"
            if p.get("tools"):
                kwargs["tools"] = p["tools"]

            if p.get("stream", True):
                for chunk in ollama.chat(**kwargs):
                    if self._stop:
                        break
                    msg = chunk.get("message", {})
                    thinking = msg.get("thinking", "")
                    content_part = msg.get("content", "")
                    if thinking:
                        self.thinking_chunk.emit(thinking)
                    if content_part:
                        self.response_chunk.emit(content_part)
            else:
                resp = ollama.chat(**kwargs)
                msg = resp.get("message", {})
                thinking = msg.get("thinking", "")
                content_part = msg.get("content", "")
                if thinking:
                    self.thinking_chunk.emit(thinking)
                if content_part:
                    self.response_chunk.emit(content_part)
        except Exception as e:
            self.error.emit(str(e))
        finally:
            self.finished.emit()

    def stop(self):
        self._stop = True


# ─── Add Tool Dialog ──────────────────────────────────────────────────────────
class AddToolDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Tool")
        self.setModal(True)
        self.setMinimumWidth(420)
        self.setStyleSheet(APP_STYLE)
        self.selected_tool = None
        self.param_widgets = {}
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        lbl = QLabel("Select Tool")
        lbl.setObjectName("sectionTitle")
        layout.addWidget(lbl)

        self.tool_combo = QComboBox()
        self.tool_combo.addItems(["-- select --"] + get_tool_names())
        self.tool_combo.currentTextChanged.connect(self._on_tool_selected)
        layout.addWidget(self.tool_combo)

        self.params_group = QGroupBox("Parameters")
        self.params_layout = QFormLayout(self.params_group)
        layout.addWidget(self.params_group)
        self.params_group.setVisible(False)

        btn_row = QHBoxLayout()
        self.btn_confirm = QPushButton("Confirm")
        self.btn_dismiss = QPushButton("Dismiss")
        self.btn_confirm.clicked.connect(self.accept)
        self.btn_dismiss.clicked.connect(self.reject)
        btn_row.addWidget(self.btn_confirm)
        btn_row.addWidget(self.btn_dismiss)
        layout.addLayout(btn_row)

    def _on_tool_selected(self, name: str):
        self.param_widgets = {}
        # Clear params layout
        while self.params_layout.rowCount() > 0:
            self.params_layout.removeRow(0)

        if name == "-- select --":
            self.params_group.setVisible(False)
            return

        sig = get_tool_signature(name)
        if sig is None:
            return
        self.selected_tool = name
        self.params_group.setVisible(True)

        for param_name, info in sig["params"].items():
            ann = info["annotation"]
            default = info["default"]
            if ann in ("int", "integer"):
                w = QSpinBox()
                w.setRange(-999999, 999999)
                if default is not None:
                    try:
                        w.setValue(int(default))
                    except Exception:
                        pass
            elif ann in ("float", "number"):
                w = QDoubleSpinBox()
                w.setRange(-999999.0, 999999.0)
                w.setDecimals(4)
                if default is not None:
                    try:
                        w.setValue(float(default))
                    except Exception:
                        pass
            elif ann in ("bool", "boolean"):
                w = QCheckBox()
                if default is not None:
                    w.setChecked(bool(default))
            else:
                w = QLineEdit()
                if default is not None:
                    w.setText(str(default))
            self.param_widgets[param_name] = w
            self.params_layout.addRow(param_name + ":", w)

    def get_result(self) -> Optional[Dict[str, Any]]:
        if not self.selected_tool:
            return None
        params = {}
        for name, w in self.param_widgets.items():
            if isinstance(w, QSpinBox):
                params[name] = w.value()
            elif isinstance(w, QDoubleSpinBox):
                params[name] = w.value()
            elif isinstance(w, QCheckBox):
                params[name] = w.isChecked()
            else:
                params[name] = w.text()
        return {"tool_name": self.selected_tool, "params": params}


# ─── Validated Field ──────────────────────────────────────────────────────────
class ValidatedSpinBox(QWidget):
    def __init__(
        self,
        is_double=False,
        min_val=0,
        max_val=999999,
        decimals=2,
        default=None,
        allow_empty=True,
        parent=None,
    ):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setSpacing(2)
        layout.setContentsMargins(0, 0, 0, 0)
        self._allow_empty = allow_empty

        if is_double:
            self.spin = QDoubleSpinBox()
            self.spin.setRange(min_val, max_val)
            self.spin.setDecimals(decimals)
            if default is not None:
                self.spin.setValue(default)
        else:
            self.spin = QSpinBox()
            self.spin.setRange(min_val, max_val)
            if default is not None:
                self.spin.setValue(default)

        self.spin.setSpecialValueText("" if allow_empty else "")
        layout.addWidget(self.spin)

        self.err_lbl = QLabel("Invalid value")
        self.err_lbl.setObjectName("labelError")
        self.err_lbl.setVisible(False)
        layout.addWidget(self.err_lbl)

    def value(self):
        return self.spin.value()

    def setValue(self, v):
        if v is not None:
            self.spin.setValue(v)

    def setRange(self, mn, mx):
        self.spin.setRange(mn, mx)

    def show_error(self, msg="Invalid value"):
        self.err_lbl.setText(msg)
        self.err_lbl.setVisible(True)

    def hide_error(self):
        self.err_lbl.setVisible(False)


# ─── Save Title Dialog ────────────────────────────────────────────────────────
class SaveTitleDialog(QDialog):
    def __init__(self, existing_title: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Save Query")
        self.setModal(True)
        self.setFixedWidth(400)
        self.setStyleSheet(APP_STYLE)
        self._build_ui(existing_title)

    def _build_ui(self, existing_title: str):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        lbl = QLabel("Query Title")
        lbl.setObjectName("sectionTitle")
        layout.addWidget(lbl)

        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Enter a unique title for this query...")
        self.title_input.setText(existing_title)
        self.title_input.selectAll()
        self.title_input.textChanged.connect(self._on_text_changed)
        layout.addWidget(self.title_input)

        self.err_lbl = QLabel("Title cannot be empty")
        self.err_lbl.setObjectName("labelError")
        self.err_lbl.setVisible(False)
        layout.addWidget(self.err_lbl)

        layout.addStretch()

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        self.btn_save = QPushButton("💾  Save")
        self.btn_save.setObjectName("btnSave")
        self.btn_save.clicked.connect(self._on_save)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_row.addStretch()
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(self.btn_save)
        layout.addLayout(btn_row)

        # Allow Enter key to confirm
        self.title_input.returnPressed.connect(self._on_save)

    def _on_text_changed(self, text: str):
        self.err_lbl.setVisible(not text.strip())

    def _on_save(self):
        if not self.title_input.text().strip():
            self.err_lbl.setVisible(True)
            self.title_input.setFocus()
            return
        self.accept()

    def get_title(self) -> str:
        return self.title_input.text().strip()


# ─── Main Window ──────────────────────────────────────────────────────────────
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Ollama Request Manager")
        self.resize(1400, 900)
        self.db = Database()
        self.worker: Optional[OllamaWorker] = None
        self.tools_data: List[Dict] = []  # {tool_name, params}
        self.current_request_id: Optional[int] = None
        self.previous = None
        self._build_ui()
        self._refresh_models()
        self._refresh_request_list()
        self.init_errors = []
        if TOOLS_ERROR:
            self.init_errors.append(TOOLS_ERROR)
        if SCHEMA_ERROR:
            self.init_errors.append(SCHEMA_ERROR)
        if self.init_errors:
            QTimer.singleShot(0, self._show_tools_error)

    def _show_tools_error(self):
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Critical)
        msg.setWindowTitle("Tools/schemas load Error")
        msg.setText("Failed to load due to a duplicate names.")
        msg.setInformativeText("Fix the duplicate names and restart.")
        msg.setDetailedText("\n".join(self.init_errors))
        msg.exec()
        sys.exit(1)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(2)
        root.addWidget(splitter)

        # ── Left pane ──
        left = QWidget()
        left.setObjectName("leftPane")
        left.setMinimumWidth(220)
        left.setMaximumWidth(320)
        lv = QVBoxLayout(left)
        lv.setContentsMargins(10, 10, 10, 10)
        lv.setSpacing(8)

        lbl_requests = QLabel("SAVED REQUESTS")
        lbl_requests.setObjectName("sectionTitle")
        lv.addWidget(lbl_requests)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍  Search requests...")
        self.search_input.textChanged.connect(self._on_search)
        lv.addWidget(self.search_input)

        self.request_list = QListWidget()
        self.request_list.itemDoubleClicked.connect(self._on_request_selected)
        self.request_list.keyPressEvent = self._request_list_key_press
        lv.addWidget(self.request_list)

        btn_new = QPushButton("＋  New Request")
        btn_new.clicked.connect(self._clear_form)
        lv.addWidget(btn_new)

        splitter.addWidget(left)

        # ── Right pane (scrollable) ──
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        right = QWidget()
        rv = QVBoxLayout(right)
        rv.setContentsMargins(20, 16, 20, 20)
        rv.setSpacing(14)
        scroll.setWidget(right)
        splitter.addWidget(scroll)
        splitter.setSizes([260, 1140])

        # Title field at the top
        title_row = QHBoxLayout()
        title_lbl = QLabel("Title:")
        title_lbl.setFixedWidth(80)
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Request title (required for saving)...")
        title_row.addWidget(title_lbl)
        title_row.addWidget(self.title_input)
        rv.addLayout(title_row)

        # ── Prompts group ──
        prompts_group = QGroupBox("Prompts")
        pg = QVBoxLayout(prompts_group)
        pg.setSpacing(8)
        pg.addWidget(QLabel("System Prompt"))
        self.system_prompt = QTextEdit()
        self.system_prompt.setPlaceholderText("Optional system prompt...")
        self.system_prompt.setMinimumHeight(200)
        self.system_prompt.textChanged.connect(self._calc_num_keep)
        pg.addWidget(self.system_prompt)
        pg.addWidget(QLabel("User Prompt"))
        self.user_prompt = QTextEdit()
        self.user_prompt.setPlaceholderText("User prompt...")
        self.user_prompt.setMinimumHeight(200)
        pg.addWidget(self.user_prompt)
        rv.addWidget(prompts_group)

        # ── Model + options ──
        model_group = QGroupBox("Model")
        mg = QVBoxLayout(model_group)
        model_row = QHBoxLayout()
        self.model_combo = QComboBox()
        self.model_combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.model_combo.currentTextChanged.connect(self._on_model_changed)
        btn_refresh_models = QPushButton("⟳")
        btn_refresh_models.setFixedWidth(36)
        btn_refresh_models.setToolTip("Refresh models")
        btn_refresh_models.clicked.connect(self._refresh_models)
        model_row.addWidget(QLabel("Model:"))
        model_row.addWidget(self.model_combo, 1)
        model_row.addWidget(btn_refresh_models)
        mg.addLayout(model_row)
        rv.addWidget(model_group)

        # ── Checkboxes ──
        checks_group = QGroupBox("Options")
        cg = QHBoxLayout(checks_group)
        self.chk_think = QCheckBox("Think")
        self.chk_think.setChecked(True)
        self.chk_stream = QCheckBox("Stream")
        self.chk_stream.setChecked(True)
        self.chk_f16kv = QCheckBox("f16_kv")
        self.chk_f16kv.setChecked(True)
        self.chk_keep_alive = QCheckBox("Keep Alive")
        self.chk_keep_alive.setChecked(True)
        for chk in [self.chk_think, self.chk_stream, self.chk_f16kv, self.chk_keep_alive]:
            cg.addWidget(chk)
        cg.addStretch()
        rv.addWidget(checks_group)

        # ── Param groups grid ──
        params_outer = QHBoxLayout()
        params_outer.setSpacing(12)

        # Group 1
        g1 = QGroupBox("Inference Parameters")
        g1l = QFormLayout(g1)
        g1l.setSpacing(8)
        self.num_ctx = self._make_spin(0, 1048576, default=4096, allow_empty=False)
        self.num_predict = self._make_spin(1, 99999, default=200)
        self.top_k = self._make_spin(0, 1000, default=40)
        self.top_p = self._make_dspin(0.0, 1.0, default=0.9)
        self.temperature = self._make_dspin(0.0, 10.0, default=0.6)
        g1l.addRow("num_ctx:", self.num_ctx)
        g1l.addRow("num_predict:", self.num_predict)
        g1l.addRow("top_k:", self.top_k)
        g1l.addRow("top_p:", self.top_p)
        g1l.addRow("temperature:", self.temperature)
        params_outer.addWidget(g1)

        # Group 2
        g2 = QGroupBox("Sampling Parameters")
        g2l = QFormLayout(g2)
        g2l.setSpacing(8)
        self.num_thread = self._make_spin(1, 256, default=self._cpu_cores())
        self.num_keep = self._make_spin(0, 99999, allow_empty=True)
        self.repeat_last_n = self._make_spin(0, 99999, default=64)
        self.repeat_penalty = self._make_dspin(0.0, 10.0, default=1.1)
        self.presence_penalty = self._make_dspin(-2.0, 2.0, default=0.1)
        self.frequency_penalty = self._make_dspin(-2.0, 2.0, default=0.1)
        g2l.addRow("num_thread:", self.num_thread)
        g2l.addRow("num_keep:", self.num_keep)
        g2l.addRow("repeat_last_n:", self.repeat_last_n)
        g2l.addRow("repeat_penalty:", self.repeat_penalty)
        g2l.addRow("presence_penalty:", self.presence_penalty)
        g2l.addRow("frequency_penalty:", self.frequency_penalty)
        params_outer.addWidget(g2)
        rv.addLayout(params_outer)

        # ── Image picker ──
        img_group = QGroupBox("Image")
        igl = QHBoxLayout(img_group)
        self.image_path_label = QLabel("No image selected")
        self.image_path_label.setStyleSheet("color: #666688;")
        btn_pick_image = QPushButton("📎  Browse...")
        btn_pick_image.clicked.connect(self._pick_image)
        btn_clear_img = QPushButton("✕")
        btn_clear_img.setFixedWidth(30)
        btn_clear_img.clicked.connect(self._clear_image)
        igl.addWidget(self.image_path_label, 1)
        igl.addWidget(btn_pick_image)
        igl.addWidget(btn_clear_img)
        self.image_path = None
        rv.addWidget(img_group)

        # ── Output format ──
        output_group = QGroupBox("Output")
        ogl = QVBoxLayout(output_group)
        fmt_row = QHBoxLayout()
        fmt_row.addWidget(QLabel("Format:"))
        self.output_format = QComboBox()
        self.output_format.addItems(["text", "json"])
        self.output_format.currentTextChanged.connect(self._on_format_changed)
        fmt_row.addWidget(self.output_format)
        fmt_row.addStretch()
        ogl.addLayout(fmt_row)

        self.json_schema_widget = QWidget()
        jsw_layout = QVBoxLayout(self.json_schema_widget)
        jsw_layout.setContentsMargins(0, 0, 0, 0)
        schema_row = QHBoxLayout()
        schema_row.addWidget(QLabel("Schema:"))
        self.schema_combo = QComboBox()
        self.schema_combo.addItems(["-- none --"] + get_schema_names())
        self.schema_combo.currentTextChanged.connect(self._on_schema_selected)
        btn_refresh_schema = QPushButton("⟳")
        btn_refresh_schema.setFixedWidth(36)
        btn_refresh_schema.clicked.connect(self._refresh_schemas)
        schema_row.addWidget(self.schema_combo, 1)
        schema_row.addWidget(btn_refresh_schema)
        jsw_layout.addLayout(schema_row)
        self.schema_preview = QTextEdit()
        self.schema_preview.setReadOnly(True)
        self.schema_preview.setMinimumHeight(220)
        self.schema_preview.setPlaceholderText("Schema JSON will appear here...")
        jsw_layout.addWidget(self.schema_preview)
        self.json_schema_widget.setVisible(False)
        ogl.addWidget(self.json_schema_widget)
        rv.addWidget(output_group)

        # ── Tools group ──
        tools_group = QGroupBox("Tools")
        tgl = QVBoxLayout(tools_group)
        tools_btn_row = QHBoxLayout()
        btn_add_tool = QPushButton("＋  Add Tool")
        btn_add_tool.clicked.connect(self._add_tool)
        btn_refresh_tools = QPushButton("⟳")
        btn_refresh_tools.setFixedWidth(36)
        btn_refresh_tools.setToolTip("Refresh tools from ./tools/ directory")
        btn_refresh_tools.clicked.connect(self._refresh_tools)
        tools_btn_row.addWidget(btn_add_tool)
        tools_btn_row.addWidget(btn_refresh_tools)
        tgl.addLayout(tools_btn_row)
        self.tools_table = QTableWidget(0, 3)
        self.tools_table.setHorizontalHeaderLabels(["Tool Name", "Parameters", ""])
        self.tools_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )
        self.tools_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tools_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.tools_table.setColumnWidth(2, 36)
        self.tools_table.setMinimumHeight(120)
        self.tools_table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.tools_table.verticalHeader().setVisible(False)
        self.tools_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tools_table.setAlternatingRowColors(True)
        tgl.addWidget(self.tools_table)
        rv.addWidget(tools_group)

        # ── Response group ──
        resp_group = QGroupBox("Response")
        rgl = QVBoxLayout(resp_group)
        rgl.addWidget(QLabel("Thinking"))
        self.thinking_area = QTextEdit()
        self.thinking_area.setReadOnly(True)
        self.thinking_area.setMinimumHeight(200)
        self.thinking_area.setStyleSheet(
            "color: #aaaacc; font-style: italic; background-color: #0a2040;"
        )
        rgl.addWidget(self.thinking_area)
        rgl.addWidget(QLabel("Response"))
        self.response_area = QTextEdit()
        self.response_area.setReadOnly(True)
        self.response_area.setMinimumHeight(200)
        rgl.addWidget(self.response_area)
        rv.addWidget(resp_group)

        # ── Action buttons ──
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.btn_execute = QPushButton("▶  Execute Query")
        self.btn_execute.setObjectName("btnExecute")
        self.btn_execute.clicked.connect(self._execute_query)
        self.btn_save = QPushButton("💾  Save Query")
        self.btn_save.setObjectName("btnSave")
        self.btn_save.clicked.connect(self._save_query)
        self.btn_export = QPushButton("📤  Export Query")
        self.btn_export.setObjectName("btnExport")
        self.btn_export.clicked.connect(self._export_query)
        btn_row.addWidget(self.btn_execute)
        btn_row.addWidget(self.btn_save)
        btn_row.addWidget(self.btn_export)
        rv.addLayout(btn_row)
        rv.addStretch()

    # ── Helpers ──
    def _make_spin(self, mn=0, mx=999999, default=None, allow_empty=True) -> QSpinBox:
        s = QSpinBox()
        s.setRange(mn, mx)
        if allow_empty:
            s.setSpecialValueText(" ")
            s.setMinimum(mn - 1 if mn > -999 else mn)
        if default is not None:
            s.setValue(default)
        elif allow_empty:
            s.setValue(s.minimum())
        return s

    def _make_dspin(self, mn=0.0, mx=10.0, default=None, decimals=4) -> QDoubleSpinBox:
        s = QDoubleSpinBox()
        s.setRange(mn, mx)
        s.setDecimals(decimals)
        if default is not None:
            s.setValue(default)
        return s

    def _cpu_cores(self) -> int:
        try:
            import psutil

            return psutil.cpu_count(logical=False) or 4
        except Exception:
            return 4

    def _spin_value(self, spin: QSpinBox):
        """Return None if spin is at its special-value min, else value."""
        if spin.specialValueText() and spin.value() == spin.minimum():
            return None
        return spin.value()

    # ── Events ──
    def _on_search(self, text: str):
        results = self.db.search_fts(text)
        self._populate_request_list(results)

    def _populate_request_list(self, items: List[dict]):
        self.request_list.clear()
        for item in items:
            li = QListWidgetItem(f"{item['title']}\n{item['model']}")
            li.setData(Qt.ItemDataRole.UserRole, item["id"])
            self.request_list.addItem(li)

    def _refresh_request_list(self):
        items = self.db.get_all_titles()
        self._populate_request_list(items)

    def _on_request_selected(self, item: QListWidgetItem):
        req_id = item.data(Qt.ItemDataRole.UserRole)
        data = self.db.get_request_by_id(req_id)
        if data:
            self._load_form(data)
            self.current_request_id = req_id

    def _request_list_key_press(self, event):
        if event.key() == Qt.Key.Key_Delete:
            self._delete_selected_request()
        else:
            QListWidget.keyPressEvent(self.request_list, event)

    def _delete_selected_request(self):
        item = self.request_list.currentItem()
        if not item:
            return
        req_id = item.data(Qt.ItemDataRole.UserRole)
        title = item.text().split("\n")[0]
        reply = QMessageBox.question(
            self,
            "Confirm Deletion",
            f'Delete request "{title}"?\n\nThis cannot be undone.',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            ok, msg = self.db.delete_request(req_id)
            if ok:
                if self.current_request_id == req_id:
                    self._clear_form()
                self._refresh_request_list()
            else:
                QMessageBox.critical(self, "Delete Error", msg)

    def _on_model_changed(self, model_name: str):
        pass  # num_ctx uses a fixed default of 4096

    def _on_format_changed(self, fmt: str):
        self.json_schema_widget.setVisible(fmt == "json")

    def _on_schema_selected(self, name: str):
        if name == "-- none --":
            self.schema_preview.clear()
            return
        json_str = get_schema_json(name)
        if json_str:
            self.schema_preview.setPlainText(json_str)

    def _refresh_models(self):
        self.model_combo.clear()
        try:
            resp = ollama.list()
            models = resp.get("models", [])
            names = [m.get("name", m.get("model", "")) for m in models]
            self.model_combo.addItems(sorted(names))
        except Exception:
            self.model_combo.addItem("(Ollama unavailable)")

    def _refresh_schemas(self):
        reload_schemas()  # re-scan ./schemas/ directory
        current = self.schema_combo.currentText()
        self.schema_combo.clear()
        self.schema_combo.addItems(["-- none --"] + get_schema_names())
        idx = self.schema_combo.findText(current)
        if idx >= 0:
            self.schema_combo.setCurrentIndex(idx)

    def _refresh_tools(self):
        reload_tools()  # re-scan ./tools/ directory
        # Rebuild the tool combo in the AddToolDialog next time it opens —
        # nothing to update in the main window itself besides a status hint.
        pass

    def _pick_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Image", "", "Images (*.png *.jpg *.jpeg *.gif *.webp)"
        )
        if path:
            self.image_path = path
            self.image_path_label.setText(os.path.basename(path))
            self.image_path_label.setStyleSheet("color: #80d0c0;")

    def _clear_image(self):
        self.image_path = None
        self.image_path_label.setText("No image selected")
        self.image_path_label.setStyleSheet("color: #666688;")

    def _calc_num_keep(self):
        text = self.system_prompt.toPlainText()
        if text.strip():
            tokens = max(1, len(text) // 4)
            self.num_keep.setValue(tokens)
        else:
            # set to special-empty
            if self.num_keep.specialValueText():
                self.num_keep.setValue(self.num_keep.minimum())

    def _add_tool(self):
        dlg = AddToolDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            result = dlg.get_result()
            if result:
                existing = [t["tool_name"] for t in self.tools_data]
                if result["tool_name"] in existing:
                    QMessageBox.warning(
                        self,
                        "Duplicate Tool",
                        f"'{result['tool_name']}' is already in the tools list.",
                    )
                    return
                self.tools_data.append(result)
                self._refresh_tools_table()

    def _refresh_tools_table(self):
        self.tools_table.setRowCount(0)
        for i, tool in enumerate(self.tools_data):
            self.tools_table.insertRow(i)
            self.tools_table.setItem(i, 0, QTableWidgetItem(tool["tool_name"]))
            params_str = ", ".join(f"{k}={v}" for k, v in tool["params"].items())
            self.tools_table.setItem(i, 1, QTableWidgetItem(params_str))
            btn_del = QPushButton("✕")
            btn_del.setFixedWidth(32)
            btn_del.clicked.connect(lambda _, idx=i: self._remove_tool(idx))
            self.tools_table.setCellWidget(i, 2, btn_del)

    def _remove_tool(self, idx: int):
        if 0 <= idx < len(self.tools_data):
            self.tools_data.pop(idx)
            self._refresh_tools_table()

    def _collect_form(self) -> dict:
        data = {
            "title": self.title_input.text().strip(),
            "model": self.model_combo.currentText(),
            "system_prompt": self.system_prompt.toPlainText() or None,
            "user_prompt": self.user_prompt.toPlainText(),
            "think": self.chk_think.isChecked(),
            "stream": self.chk_stream.isChecked(),
            "f16_kv": self.chk_f16kv.isChecked(),
            "keep_alive": self.chk_keep_alive.isChecked(),
            "num_ctx": self._spin_value(self.num_ctx),
            "num_predict": self.num_predict.value(),
            "top_k": self.top_k.value(),
            "top_p": self.top_p.value(),
            "temperature": self.temperature.value(),
            "num_thread": self.num_thread.value(),
            "num_keep": self._spin_value(self.num_keep),
            "repeat_last_n": self.repeat_last_n.value(),
            "repeat_penalty": self.repeat_penalty.value(),
            "presence_penalty": self.presence_penalty.value(),
            "frequency_penalty": self.frequency_penalty.value(),
            "output_format": self.output_format.currentText(),
            "image_path": self.image_path,
        }
        schema_name = self.schema_combo.currentText()
        if schema_name != "-- none --":
            data["output_schemas"] = schema_name
            data["output_schema_json"] = self.schema_preview.toPlainText()
        else:
            data["output_schemas"] = None
            data["output_schema_json"] = None
        if self.tools_data:
            data["tools"] = json.dumps(
                [build_ollama_tool_spec(t["tool_name"], t["params"]) for t in self.tools_data]
            )
            data["tools_list"] = [
                build_ollama_tool_spec(t["tool_name"], t["params"]) for t in self.tools_data
            ]
        else:
            data["tools"] = None
            data["tools_list"] = None
        data["format"] = data["output_format"]
        return data

    def _load_form(self, data: dict):
        self.title_input.setText(data.get("title", ""))
        idx = self.model_combo.findText(data.get("model", ""))
        if idx >= 0:
            self.model_combo.setCurrentIndex(idx)
        self.system_prompt.setPlainText(data.get("system_prompt") or "")
        self.user_prompt.setPlainText(data.get("user_prompt") or "")
        self.chk_think.setChecked(bool(data.get("think", True)))
        self.output_format.setCurrentText(data.get("output_format", "text"))

        def set_spin(spin, val):
            if val is not None:
                spin.setValue(val)
            elif spin.specialValueText():
                spin.setValue(spin.minimum())

        set_spin(self.num_ctx, data.get("num_ctx"))
        set_spin(self.num_keep, data.get("num_keep"))
        if data.get("num_predict") is not None:
            self.num_predict.setValue(data["num_predict"])
        if data.get("top_k") is not None:
            self.top_k.setValue(data["top_k"])
        if data.get("top_p") is not None:
            self.top_p.setValue(data["top_p"])
        if data.get("temperature") is not None:
            self.temperature.setValue(data["temperature"])
        if data.get("num_thread") is not None:
            self.num_thread.setValue(data["num_thread"])
        if data.get("repeat_last_n") is not None:
            self.repeat_last_n.setValue(data["repeat_last_n"])
        if data.get("repeat_penalty") is not None:
            self.repeat_penalty.setValue(data["repeat_penalty"])
        if data.get("presence_penalty") is not None:
            self.presence_penalty.setValue(data["presence_penalty"])
        if data.get("frequency_penalty") is not None:
            self.frequency_penalty.setValue(data["frequency_penalty"])

        if data.get("output_schemas"):
            idx_s = self.schema_combo.findText(data["output_schemas"])
            if idx_s >= 0:
                self.schema_combo.setCurrentIndex(idx_s)

        self.tools_data = []
        if data.get("tools"):
            try:
                raw = json.loads(data["tools"])
                for t in raw:
                    fn = t.get("function", {})
                    self.tools_data.append({"tool_name": fn.get("name", ""), "params": {}})
            except Exception:
                pass
        self._refresh_tools_table()

    def _clear_form(self):
        self.current_request_id = None
        self.title_input.clear()
        self.system_prompt.clear()
        self.user_prompt.clear()
        self.thinking_area.clear()
        self.response_area.clear()
        self.tools_data = []
        self._refresh_tools_table()
        self.image_path = None
        self.image_path_label.setText("No image selected")

    def _execute_query(self):
        data = self._collect_form()
        if not data["model"] or data["model"] == "(Ollama unavailable)":
            QMessageBox.warning(self, "No Model", "Please select a valid model.")
            return
        if not data["user_prompt"].strip():
            QMessageBox.warning(self, "Empty Prompt", "User prompt is required.")
            return

        self.thinking_area.clear()
        self.response_area.clear()
        self.btn_execute.setEnabled(False)
        self.btn_execute.setText("⏹  Stop")
        self.btn_execute.clicked.disconnect()
        self.btn_execute.clicked.connect(self._stop_query)

        params = {
            "model": data["model"],
            "system_prompt": data["system_prompt"],
            "user_prompt": data["user_prompt"],
            "think": data["think"],
            "stream": data["stream"],
            "f16_kv": data["f16_kv"],
            "keep_alive": data["keep_alive"],
            "num_ctx": data["num_ctx"],
            "num_predict": data["num_predict"],
            "top_k": data["top_k"],
            "top_p": data["top_p"],
            "temperature": data["temperature"],
            "num_thread": data["num_thread"],
            "num_keep": data["num_keep"],
            "repeat_last_n": data["repeat_last_n"],
            "repeat_penalty": data["repeat_penalty"],
            "presence_penalty": data["presence_penalty"],
            "frequency_penalty": data["frequency_penalty"],
            "format": data["output_format"],
            "output_schema_json": data.get("output_schema_json"),
            "tools": data.get("tools_list"),
            "image_path": data.get("image_path"),
        }
        self.worker = OllamaWorker(params, self.previous)
        self.previous = Previous(model=params["model"], num_ctx=params["num_ctx"])
        self.worker.thinking_chunk.connect(lambda t: self.thinking_area.insertPlainText(t))
        self.worker.response_chunk.connect(lambda t: self.response_area.insertPlainText(t))
        self.worker.finished.connect(self._on_query_finished)
        self.worker.error.connect(
            lambda e: (self.response_area.setPlainText(f"Error: {e}"), self._on_query_finished())
        )
        self.worker.start()

    def _stop_query(self):
        if self.worker:
            self.worker.stop()

    def _on_query_finished(self):
        self.btn_execute.setEnabled(True)
        self.btn_execute.setText("▶  Execute Query")
        self.btn_execute.clicked.disconnect()
        self.btn_execute.clicked.connect(self._execute_query)

    def _export_query(self):
        data = self._collect_form()
        if not data.get("model"):
            QMessageBox.warning(self, "Missing Model", "Please select a model before exporting.")
            return
        if not data.get("user_prompt", "").strip():
            QMessageBox.warning(self, "Missing Prompt", "User prompt is required before exporting.")
            return

        # Build Ollama-format request payload
        messages = []
        if data.get("system_prompt"):
            messages.append({"role": "system", "content": data["system_prompt"]})
        messages.append({"role": "user", "content": data["user_prompt"]})

        options = {}
        for key in [
            "num_ctx",
            "num_predict",
            "top_k",
            "top_p",
            "temperature",
            "num_thread",
            "num_keep",
            "repeat_last_n",
            "repeat_penalty",
            "presence_penalty",
            "frequency_penalty",
        ]:
            if data.get(key) is not None:
                options[key] = data[key]
        if data.get("f16_kv"):
            options["f16_kv"] = True
        if not data.get("keep_alive"):
            options["keep_alive"] = 0

        payload = {
            "model": data["model"],
            "messages": messages,
            "stream": data.get("stream", True),
            "think": data.get("think", True),
            "options": options,
        }
        if data.get("output_format") == "json":
            if data.get("output_schema_json"):
                try:
                    payload["format"] = json.loads(data["output_schema_json"])
                except Exception:
                    payload["format"] = "json"
            else:
                payload["format"] = "json"
        if data.get("tools_list"):
            payload["tools"] = data["tools_list"]

        # Suggest filename from title or model
        default_name = (data.get("title") or data["model"]).replace(" ", "_") + ".json"
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Query", default_name, "JSON Files (*.json)"
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, ensure_ascii=False)
            QMessageBox.information(self, "Exported", f"Query exported to:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", str(e))

    def _save_query(self):
        data = self._collect_form()

        # If title is missing, prompt via dialog
        if not data.get("title"):
            dlg = SaveTitleDialog(existing_title="", parent=self)
            if dlg.exec() != QDialog.DialogCode.Accepted:
                return
            title = dlg.get_title()
            self.title_input.setText(title)
            data["title"] = title

        if not data.get("model"):
            QMessageBox.warning(self, "Missing Model", "Please select a model.")
            return
        if not data.get("user_prompt", "").strip():
            QMessageBox.warning(self, "Missing Prompt", "User prompt is required.")
            return

        # Keep only DB fields
        db_fields = {
            "title",
            "model",
            "system_prompt",
            "user_prompt",
            "think",
            "num_ctx",
            "num_thread",
            "num_keep",
            "num_predict",
            "top_k",
            "top_p",
            "repeat_last_n",
            "temperature",
            "repeat_penalty",
            "presence_penalty",
            "frequency_penalty",
            "output_format",
            "output_schemas",
            "tools",
        }
        save_data = {k: v for k, v in data.items() if k in db_fields}
        ok, msg = self.db.save_request(save_data)
        if ok:
            QMessageBox.information(self, "Saved", msg)
            self._refresh_request_list()
        else:
            QMessageBox.critical(self, "Error", msg)


# ─── Entry Point ──────────────────────────────────────────────────────────────
def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLE)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
