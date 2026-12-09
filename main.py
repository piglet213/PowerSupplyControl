import sys
import time
from collections import deque

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFrame, QHBoxLayout, QLabel, QLayout, QMainWindow,
    QMessageBox, QPushButton, QScrollArea, QSlider, QVBoxLayout, QWidget,
)

from power_supply import PowerSupply, list_gpib_resources


STYLE = """
QWidget { background: #101722; color: #e9f1fb; font-family: "Segoe UI"; font-size: 13px; }
QFrame#card { background: #182332; border: 1px solid #29394b; border-radius: 12px; }
QFrame#card QLabel { background: transparent; }
QLabel#eyebrow { color: #8297ad; font-size: 11px; font-weight: 700; }
QLabel#title { font-size: 25px; font-weight: 700; }
QLabel#subtitle, QLabel#hint { color: #90a2b5; }
QLabel#section { font-size: 15px; font-weight: 600; }
QLabel#value { color: #f3f8ff; font-size: 28px; font-weight: 700; }
QLabel#voltage { color: #68c9ff; font-size: 32px; font-weight: 700; }
QLabel#current { color: #65dec3; font-size: 32px; font-weight: 700; }
QLabel#status { color: #f0bf6a; font-weight: 600; }
QLineEdit { background: #101a26; border: 1px solid #364a60; border-radius: 7px;
            padding: 9px 10px; selection-background-color: #347fb3; }
QLineEdit:focus { border: 1px solid #68c9ff; }
QComboBox { background: #101a26; border: 1px solid #364a60; border-radius: 7px; padding: 3px; }
QComboBox QLineEdit { border: none; padding: 6px; }
QComboBox QAbstractItemView { background: #182332; color: #e9f1fb; selection-background-color: #36536d; }
QPushButton { background: #293d51; color: #e9f1fb; border: 1px solid #405770;
              border-radius: 7px; padding: 9px 16px; font-weight: 600; }
QPushButton:hover { background: #36536d; }
QPushButton#connect { background: #2579ad; border: 1px solid #338cc2; color: white; }
QPushButton#connect:hover { background: #328dc4; }
QPushButton#connected { background: #217f62; border: 1px solid #36a17e; color: white; }
QPushButton#connected:hover { background: #299774; }
QPushButton#outputOn { background: #a63e4e; border: 1px solid #ca5667; color: white; }
QPushButton#outputOn:hover { background: #bd4d5e; }
QSlider::groove:horizontal { height: 6px; background: #33475b; border-radius: 3px; }
QSlider::sub-page:horizontal { background: #60bdf0; border-radius: 3px; }
QSlider#currentSlider::sub-page:horizontal { background: #58d1b6; }
QSlider::handle:horizontal { background: #f3f8ff; border: 3px solid #60bdf0;
                             width: 15px; height: 15px; margin: -7px 0; border-radius: 10px; }
QSlider#currentSlider::handle:horizontal { border: 3px solid #58d1b6; }
"""


def label(text, name=None):
    widget = QLabel(text)
    if name:
        widget.setObjectName(name)
    return widget


def card():
    frame = QFrame()
    frame.setObjectName("card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(20, 17, 20, 17)
    layout.setSpacing(10)
    return frame, layout


class ReadingsGraph(QWidget):
    WINDOW_SECONDS = 60

    def __init__(self):
        super().__init__()
        self.samples = deque(maxlen=1200)
        self.source = None
        self.setMinimumHeight(200)
        self.setAccessibleName("Voltage and current history over the last 60 seconds")

    def add_sample(self, timestamp, voltage, current, source):
        if source != self.source:
            self.samples.clear()
            self.source = source
        self.samples.append((timestamp, voltage, current))
        while self.samples and self.samples[0][0] < timestamp - self.WINDOW_SECONDS:
            self.samples.popleft()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#182332"))
        font = painter.font()
        font.setPointSize(9)
        painter.setFont(font)
        left, right = 66, self.width() - 12
        pane_height = (self.height() - 40) / 2
        end = self.samples[-1][0] if self.samples else 0
        for index, (title, unit, color, baseline) in enumerate((
            ("Voltage", "V", "#68c9ff", 24.0),
            ("Current", "A", "#65dec3", 10.0),
        )):
            top = 20 + index * pane_height
            plot = QRectF(left, top, right - left, pane_height - 25)
            values = [sample[index + 1] for sample in self.samples]
            low = min(0.0, min(values, default=0.0))
            high = max(baseline, max(values, default=baseline) * 1.05)
            painter.setPen(QColor(color))
            painter.drawText(QRectF(0, top - 19, self.width(), 18), title)
            painter.setPen(QPen(QColor("#2b3d50"), 1))
            for fraction in (0.0, 0.5, 1.0):
                y = plot.top() + fraction * plot.height()
                painter.drawLine(plot.left(), y, plot.right(), y)
            for seconds in (60, 30, 0):
                x = plot.right() - seconds / self.WINDOW_SECONDS * plot.width()
                painter.drawLine(x, plot.top(), x, plot.bottom())
            painter.setPen(QColor("#90a2b5"))
            painter.drawText(QRectF(0, plot.top() - 8, left - 6, 18),
                             Qt.AlignmentFlag.AlignRight, f"{high:.1f} {unit}")
            painter.drawText(QRectF(0, plot.bottom() - 9, left - 6, 18),
                             Qt.AlignmentFlag.AlignRight, f"{low:.1f} {unit}")
            painter.save()
            painter.setClipRect(plot.adjusted(-2, -2, 2, 2))
            painter.setPen(QPen(QColor(color), 2))
            path = QPainterPath()
            for position, sample in enumerate(self.samples):
                x = plot.right() - (end - sample[0]) / self.WINDOW_SECONDS * plot.width()
                y = plot.bottom() - (sample[index + 1] - low) / (high - low) * plot.height()
                if position == 0:
                    path.moveTo(x, y)
                else:
                    path.lineTo(x, y)
            painter.drawPath(path)
            if self.samples:
                painter.drawEllipse(path.currentPosition(), 2, 2)
            painter.restore()
        painter.setPen(QColor("#90a2b5"))
        for fraction, text in ((0.0, "-60 s"), (0.5, "-30 s"), (1.0, "now")):
            x = left + fraction * (right - left)
            painter.drawText(QRectF(x - 25, self.height() - 20, 50, 20),
                             Qt.AlignmentFlag.AlignCenter, text)


class PowerSupplyApp(QMainWindow):
    def __init__(self, supply=None):
        super().__init__()
        self.ps = supply if supply is not None else PowerSupply()
        self.output_on = False
        self.ps.set_voltage(12.0)
        self.ps.set_current(2.0)
        self.setWindowTitle("Power Supply Control")
        self.resize(690, 1020)
        self.setMinimumSize(570, 740)
        self.setup_ui()
        self.update_readings()
        self.refresh_resources(initial=True)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_readings)
        self.timer.start(100)

    def setup_ui(self):
        container = QWidget()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(container)
        self.setCentralWidget(scroll)
        layout = QVBoxLayout(container)
        layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        layout.setContentsMargins(26, 22, 26, 22)
        layout.setSpacing(12)

        layout.addWidget(label("INSTRUMENT CONTROL", "eyebrow"))
        layout.addWidget(label("Power Supply", "title"))
        layout.addWidget(label("Control and monitor your output", "subtitle"))
        layout.addSpacing(4)

        connection, connection_layout = card()
        connection_layout.addWidget(label("Connection", "section"))
        row = QHBoxLayout()
        self.address = QComboBox()
        self.address.setEditable(True)
        self.address.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.address.setEditText("GPIB0::9::INSTR")
        self.address.lineEdit().setPlaceholderText("Select or enter VISA address")
        self.address.setAccessibleName("VISA resource address")
        self.address.setMinimumHeight(38)
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh_resources)
        self.connect_button = QPushButton("Connect")
        self.connect_button.setMinimumHeight(38)
        self.connect_button.setObjectName("connect")
        self.connect_button.clicked.connect(self.on_connect_click)
        row.addWidget(self.address, 1)
        row.addWidget(self.refresh_button)
        row.addWidget(self.connect_button)
        connection_layout.addLayout(row)
        self.discovery_status = label("", "hint")
        self.discovery_status.setWordWrap(True)
        connection_layout.addWidget(self.discovery_status)
        self.connection_status = label("SIMULATION  /  Not connected", "status")
        connection_layout.addWidget(self.connection_status)
        layout.addWidget(connection)

        output, output_layout = card()
        output_row = QHBoxLayout()
        output_text = QVBoxLayout()
        output_text.addWidget(label("Output control", "section"))
        self.output_hint = label("Last requested output: OFF", "hint")
        output_text.addWidget(self.output_hint)
        output_row.addLayout(output_text, 1)
        self.output_button = QPushButton("Turn output on")
        self.output_button.clicked.connect(self.toggle_output)
        output_row.addWidget(self.output_button)
        output_layout.addLayout(output_row)
        layout.addWidget(output)

        self.voltage_slider, self.voltage_target = self.add_control(
            layout, "Voltage", "V", 24, 12, self.on_voltage_change
        )
        self.current_slider, self.current_target = self.add_control(
            layout, "Current", "A", 10, 2, self.on_current_change
        )
        self.current_slider.setObjectName("currentSlider")

        monitor_row = QHBoxLayout()
        monitor_row.setSpacing(12)
        voltage_card, voltage_layout = card()
        voltage_layout.addWidget(label("VOLTAGE MONITOR", "eyebrow"))
        self.voltage_reading = label("0.00 V", "voltage")
        voltage_layout.addWidget(self.voltage_reading)
        monitor_row.addWidget(voltage_card)
        current_card, current_layout = card()
        current_layout.addWidget(label("CURRENT MONITOR", "eyebrow"))
        self.current_reading = label("0.000 A", "current")
        current_layout.addWidget(self.current_reading)
        monitor_row.addWidget(current_card)
        layout.addLayout(monitor_row)
        history_card, history_layout = card()
        heading = QHBoxLayout()
        heading.addWidget(label("Output history", "section"), 1)
        self.graph_source = label("SIMULATION / Last 60 s", "hint")
        heading.addWidget(self.graph_source)
        history_layout.addLayout(heading)
        self.graph = ReadingsGraph()
        history_layout.addWidget(self.graph, 1)
        layout.addWidget(history_card, 1)

    def add_control(self, parent, title, unit, maximum, initial, callback):
        frame, layout = card()
        heading = QHBoxLayout()
        heading.addWidget(label(f"{title} setpoint", "section"), 1)
        target = label(f"{initial:.2f} {unit}", "value")
        heading.addWidget(target)
        layout.addLayout(heading)
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(0, maximum * 100)
        slider.setValue(initial * 100)
        slider.valueChanged.connect(callback)
        layout.addWidget(slider)
        scale = QHBoxLayout()
        scale.addWidget(label(f"0 {unit}", "hint"))
        scale.addStretch()
        scale.addWidget(label(f"{maximum} {unit}", "hint"))
        layout.addLayout(scale)
        parent.addWidget(frame)
        return slider, target

    def on_voltage_change(self, value):
        voltage = value / 100
        self.voltage_target.setText(f"{voltage:.2f} V")
        self.ps.set_voltage(voltage)

    def on_current_change(self, value):
        current = value / 100
        self.current_target.setText(f"{current:.2f} A")
        self.ps.set_current(current)

    def toggle_output(self):
        self.output_on = not self.output_on
        self.ps.set_output(self.output_on)
        self.update_output()

    def update_output(self):
        state = "ON" if self.output_on else "OFF"
        self.output_hint.setText(f"Last requested output: {state}")
        self.output_button.setText("Turn output off" if self.output_on else "Turn output on")
        self.output_button.setObjectName("outputOn" if self.output_on else "")
        self.output_button.style().unpolish(self.output_button)
        self.output_button.style().polish(self.output_button)

    def on_connect_click(self):
        if self.ps.is_connected():
            success, message = self.ps.disconnect()
            if success:
                self.output_on = False
                self.ps.set_output(False)
                self.update_output()
        else:
            address = self.address.currentText().strip()
            if not address:
                QMessageBox.warning(self, "Connection", "Enter a VISA resource address.")
                return
            if self.output_on:
                self.ps.set_output(False)
                self.output_on = False
                self.update_output()
            success, message = self.ps.connect(address)
        if not success:
            QMessageBox.warning(self, "Connection", message)
        self.update_readings()

    def refresh_resources(self, checked=False, initial=False):
        if self.ps.is_connected():
            return
        previous = self.address.currentText()
        try:
            resources = list_gpib_resources()
        except Exception as error:
            self.discovery_status.setText(f"GPIB discovery failed: {error}")
            return
        self.address.clear()
        self.address.addItems(resources)
        if initial and resources and previous not in resources:
            self.address.setCurrentIndex(0)
        else:
            self.address.setEditText(previous)
        if resources:
            self.discovery_status.setText(f"Found {len(resources)} GPIB device(s). Select an address or enter one manually.")
        else:
            self.discovery_status.setText("No GPIB devices found. Enter an address manually or refresh.")

    def update_readings(self):
        connected = self.ps.is_connected()
        if connected:
            self.connection_status.setText(f"CONNECTED  /  {self.ps.get_idn()}")
        else:
            self.connection_status.setText("SIMULATION  /  Not connected")
        self.connect_button.setText("Disconnect" if connected else "Connect")
        style_name = "connected" if connected else "connect"
        if self.connect_button.objectName() != style_name:
            self.connect_button.setObjectName(style_name)
            self.connect_button.style().unpolish(self.connect_button)
            self.connect_button.style().polish(self.connect_button)
        self.address.setEnabled(not connected)
        self.refresh_button.setEnabled(not connected)
        voltage = self.ps.get_voltage()
        current = self.ps.get_current()
        self.voltage_reading.setText(f"{voltage:.2f} V")
        self.current_reading.setText(f"{current:.3f} A")
        source = ("hardware", self.address.currentText(), self.ps.get_idn()) if connected else ("simulation",)
        self.graph_source.setText(f"{'HARDWARE' if connected else 'SIMULATION'} / Last 60 s")
        self.graph.add_sample(time.monotonic(), voltage, current, source)

    def closeEvent(self, event):
        self.timer.stop()
        self.ps.close()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    window = PowerSupplyApp()
    window.show()
    sys.exit(app.exec())
