import os
import unittest
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from main import PowerSupplyApp, ReadingsGraph
from power_supply import list_gpib_resources


class FakeSupply:
    def __init__(self):
        self.connected = False
        self.voltages = []
        self.currents = []
        self.outputs = []
        self.closed = False

    def set_voltage(self, value):
        self.voltages.append(value)

    def set_current(self, value):
        self.currents.append(value)

    def set_output(self, value):
        self.outputs.append(value)

    def is_connected(self):
        return self.connected

    def connect(self, address):
        self.connected = True
        self.address = address
        return True, "Connected"

    def disconnect(self):
        self.connected = False
        return True, "Disconnected"

    def get_idn(self):
        return "Test instrument"

    def get_voltage(self):
        return 12.345

    def get_current(self):
        return 1.2345

    def close(self):
        self.closed = True


class PowerSupplyUITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = QApplication.instance() or QApplication([])

    def setUp(self):
        self.discovery = patch("main.list_gpib_resources", return_value=[])
        self.discovery.start()
        self.addCleanup(self.discovery.stop)
        self.supply = FakeSupply()
        self.window = PowerSupplyApp(self.supply)

    def tearDown(self):
        self.window.close()

    def test_controls_and_readings(self):
        self.assertIn("SIMULATION", self.window.connection_status.text())
        self.assertEqual(self.window.voltage_reading.text(), "12.35 V")
        self.assertEqual(self.window.current_reading.text(), "1.234 A")
        self.window.voltage_slider.setValue(2400)
        self.window.current_slider.setValue(0)
        self.assertEqual(self.supply.voltages, [12.0, 24.0])
        self.assertEqual(self.supply.currents, [2.0, 0.0])
        self.assertEqual(self.window.voltage_target.text(), "24.00 V")
        self.window.toggle_output()
        self.assertEqual(self.supply.outputs, [True])
        self.assertIn("ON", self.window.output_hint.text())

    def test_connection_transitions_clear_simulated_output(self):
        self.window.toggle_output()
        self.window.on_connect_click()
        self.assertEqual(self.supply.address, "GPIB0::9::INSTR")
        self.assertEqual(self.supply.outputs, [True, False])
        self.assertIn("CONNECTED", self.window.connection_status.text())
        self.assertEqual(self.window.connect_button.objectName(), "connected")
        self.assertFalse(self.window.refresh_button.isEnabled())
        self.assertFalse(self.window.address.isEnabled())
        self.window.toggle_output()
        self.window.on_connect_click()
        self.assertEqual(self.supply.outputs, [True, False, True, False])
        self.assertIn("SIMULATION", self.window.connection_status.text())
        self.assertEqual(self.window.connect_button.objectName(), "connect")
        self.assertTrue(self.window.address.isEnabled())
        self.window.close()
        self.assertTrue(self.supply.closed)

    def test_invalid_address_and_connection_failure_are_visible(self):
        with patch("main.QMessageBox.warning") as warning:
            self.window.address.setEditText(" ")
            self.window.on_connect_click()
            warning.assert_called_once()
            self.assertFalse(self.supply.connected)
        with patch.object(self.supply, "connect", return_value=(False, "Connection failed")):
            with patch("main.QMessageBox.warning") as warning:
                self.window.address.setEditText("GPIB0::9::INSTR")
                self.window.on_connect_click()
                warning.assert_called_once_with(self.window, "Connection", "Connection failed")
                self.assertIn("SIMULATION", self.window.connection_status.text())

    def test_graph_uses_monitor_readings_and_resets_on_source_change(self):
        self.window.update_readings()
        self.assertEqual(self.window.graph.samples[-1][1:], (12.345, 1.2345))
        self.supply.connected = True
        self.window.update_readings()
        self.assertEqual(len(self.window.graph.samples), 1)
        self.assertIn("HARDWARE", self.window.graph_source.text())
        self.supply.connected = False
        self.window.update_readings()
        self.assertEqual(len(self.window.graph.samples), 1)
        self.assertIn("SIMULATION", self.window.graph_source.text())

    def test_graph_retains_only_recent_minute_and_bounds_storage(self):
        graph = ReadingsGraph()
        for timestamp in (0, 30, 60, 61):
            graph.add_sample(timestamp, timestamp / 10, 1.0, "simulation")
        self.assertEqual([sample[0] for sample in graph.samples], [30, 60, 61])
        for _ in range(1500):
            graph.add_sample(61, 0.0, 0.0, "simulation")
        self.assertEqual(len(graph.samples), 1200)
        graph.close()

    def test_device_list_refresh_and_manual_address(self):
        with patch("main.list_gpib_resources", return_value=["GPIB0::2::INSTR", "GPIB0::9::INSTR"]):
            self.window.refresh_resources()
        self.assertEqual(self.window.address.count(), 2)
        self.assertEqual(self.window.address.currentText(), "GPIB0::9::INSTR")
        self.window.address.setCurrentIndex(0)
        self.window.on_connect_click()
        self.assertEqual(self.supply.address, "GPIB0::2::INSTR")
        self.window.on_connect_click()
        self.window.address.setEditText("GPIB1::7::INSTR")
        with patch("main.list_gpib_resources", return_value=[]):
            self.window.refresh_resources()
        self.assertEqual(self.window.address.currentText(), "GPIB1::7::INSTR")
        self.assertIn("No GPIB devices", self.window.discovery_status.text())

    def test_discovery_error_preserves_address_and_is_visible(self):
        self.window.address.setEditText("GPIB1::7::INSTR")
        with patch("main.list_gpib_resources", side_effect=RuntimeError("VISA unavailable")):
            self.window.refresh_resources()
        self.assertEqual(self.window.address.currentText(), "GPIB1::7::INSTR")
        self.assertIn("VISA unavailable", self.window.discovery_status.text())

    def test_initial_discovery_selects_first_if_default_absent(self):
        with patch("main.list_gpib_resources", return_value=["GPIB1::4::INSTR"]):
            window = PowerSupplyApp(FakeSupply())
        self.assertEqual(window.address.currentText(), "GPIB1::4::INSTR")
        window.close()

    def test_list_gpib_resources_filters_and_closes_manager(self):
        with patch("power_supply.pyvisa.ResourceManager") as manager:
            manager.return_value.list_resources.return_value = (
                "GPIB0::9::INSTR", "GPIB1::2::3::INSTR", "GPIB0::INTFC", "USB0::1::INSTR"
            )
            self.assertEqual(list_gpib_resources(), ["GPIB0::9::INSTR", "GPIB1::2::3::INSTR"])
            manager.return_value.list_resources.assert_called_once_with("?*")
            manager.return_value.close.assert_called_once()

    def test_list_gpib_resources_closes_manager_on_failure(self):
        with patch("power_supply.pyvisa.ResourceManager") as manager:
            manager.return_value.list_resources.side_effect = RuntimeError("scan failed")
            with self.assertRaisesRegex(RuntimeError, "scan failed"):
                list_gpib_resources()
            manager.return_value.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
