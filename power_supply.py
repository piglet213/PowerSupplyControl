import time
import threading
import random
import re

try:
    import pyvisa
    PYVISA_AVAILABLE = True
except ImportError:
    PYVISA_AVAILABLE = False


def list_gpib_resources():
    if not PYVISA_AVAILABLE:
        raise RuntimeError("PyVISA is not installed")
    rm = pyvisa.ResourceManager()
    try:
        return [
            resource for resource in rm.list_resources("?*")
            if re.fullmatch(r"GPIB\d*::\d+(?:::\d+)?::INSTR", resource, re.IGNORECASE)
        ]
    finally:
        rm.close()


class PowerSupply:
    def __init__(self, resource_name=None):
        self._target_voltage = 0.0
        self._target_current = 0.0
        self._actual_voltage = 0.0
        self._actual_current = 0.0
        self._output_on = False
        self._running = True
        self._lock = threading.Lock()
        self._instrument = None
        self._connected = False
        self._resource_name = resource_name
        self._idn = ""

        if PYVISA_AVAILABLE and resource_name:
            self.connect()
        
        # Start a background thread to update readings (or simulate)
        self._thread = threading.Thread(target=self._update_loop, daemon=True)
        self._thread.start()

    def connect(self, resource_name=None):
        if not PYVISA_AVAILABLE:
            print("PyVISA not installed")
            return False, "PyVISA Missing"
            
        if resource_name:
            self._resource_name = resource_name

        if not self._resource_name:
            return False, "No Address"
            
        try:
            rm = pyvisa.ResourceManager()
            # Increased timeout to 5000ms. 
            # Removed read_termination to rely on EOI (standard for GPIB).
            self._instrument = rm.open_resource(self._resource_name, timeout=1000)
            # Basic SCPI init
            # self._instrument.write("*RST") 
            self._instrument.write("*CLS")
            
            try:
                self._idn = self._instrument.query("*IDN?").strip()
            except:
                self._idn = "Unknown Device"

            self._connected = True
            print(f"Connected to {self._resource_name}: {self._idn}")
            return True, f"Connected: {self._idn}"
        except Exception as e:
            print(f"Failed to connect to {self._resource_name}: {e}")
            self._connected = False
            return False, f"Error: {str(e)[:20]}..."

    def get_idn(self):
        return self._idn

    def set_voltage(self, voltage):
        with self._lock:
            self._target_voltage = voltage
            if self._connected:
                try:
                    # N-series command: USET instead of VOLT
                    self._instrument.write(f"USET {voltage}")
                except Exception as e:
                    print(f"Error setting voltage: {e}")

    def set_current(self, current):
        with self._lock:
            self._target_current = current
            if self._connected:
                try:
                    # N-series command: ISET instead of CURR
                    self._instrument.write(f"ISET {current}")
                except Exception as e:
                    print(f"Error setting current: {e}")

    def set_output(self, on):
        with self._lock:
            self._output_on = on
            if self._connected:
                try:
                    state = "ON" if on else "OFF"
                    self._instrument.write(f"OUTP {state}")
                except Exception as e:
                    print(f"Error setting output: {e}")

    def is_connected(self):
        return self._connected

    def get_voltage(self):
        with self._lock:
            return self._actual_voltage

    def get_current(self):
        with self._lock:
            return self._actual_current

    def _update_loop(self):
        """Updates readings from hardware or simulates them."""
        while self._running:
            if self._connected:
                # Real Hardware Polling using N-series specific commands
                try:
                    # N-series uses UOUT? and IOUT? for measurements
                    # Response format: "UOUT +012.016" or "IOUT +00.0144"
                    v_str = self._instrument.query("UOUT?")
                    i_str = self._instrument.query("IOUT?")
                    
                    with self._lock:
                        # Parse responses - format is "UOUT +012.016"
                        try:
                            # Split and get the numeric part
                            v_value = float(v_str.split()[1])  # Get "+012.016" and convert
                            i_value = float(i_str.split()[1])  # Get "+00.0144" and convert
                            
                            self._actual_voltage = v_value
                            self._actual_current = i_value
                        except (IndexError, ValueError) as e:
                            # If parsing fails, keep previous values
                            pass
                except Exception as e:
                    # Don't print errors every loop - only if debug needed
                    pass
            else:
                # Simulation Mode
                with self._lock:
                    # Determine effective targets based on output state
                    target_v = self._target_voltage if self._output_on else 0.0
                    target_c = self._target_current if self._output_on else 0.0

                    # Simulate Voltage Ramp
                    if abs(self._actual_voltage - target_v) > 0.01:
                        change = (target_v - self._actual_voltage) * 0.1
                        self._actual_voltage += change
                    else:
                        self._actual_voltage = target_v
                    
                    # Add some random noise to simulate real readings
                    if self._actual_voltage > 0:
                         self._actual_voltage += random.uniform(-0.005, 0.005)

                    # Simulate Current Ramp
                    if abs(self._actual_current - target_c) > 0.01:
                        change = (target_c - self._actual_current) * 0.1
                        self._actual_current += change
                    else:
                        self._actual_current = target_c
                    
                    if self._actual_current > 0:
                        self._actual_current += random.uniform(-0.001, 0.001)

            time.sleep(0.1)


    def disconnect(self):
        """Disconnect from the device."""
        if self._connected and self._instrument:
            try:
                # Turn output off before disconnecting
                self._instrument.write("OUTP OFF")
                self._instrument.close()
            except:
                pass
        
        self._connected = False
        self._instrument = None
        self._idn = ""
        print(f"Disconnected from {self._resource_name}")
        return True, "Disconnected"

    def close(self):
        self._running = False
        if self._connected and self._instrument:
            try:
                self._instrument.write("OUTP OFF")
                self._instrument.close()
            except:
                pass

