import pyvisa
import time

RESOURCE = "GPIB0::9::INSTR"

def test_n_series_commands():
    try:
        rm = pyvisa.ResourceManager()
        inst = rm.open_resource(RESOURCE, timeout=1000)
        
        print(f"Connected to: {inst.query('*IDN?').strip()}\n")
        
        # Set values first
        print("Setting voltage to 12V and current to 2A...")
        inst.write("USET 12")
        inst.write("ISET 2")
        time.sleep(0.2)
        
        # Turn output ON
        print("Turning output ON...\n")
        inst.write("OUTP ON")
        time.sleep(0.5)
        
        print("=" * 70)
        print("Testing N-series specific commands (with OUTPUT ON):")
        print("=" * 70)
        
        # Test N-series commands
        commands = [
            "USET?",      # Query set voltage
            "ISET?",      # Query set current
            "UOUT?",      # Query output voltage
            "IOUT?",      # Query output current
            "POUT?",      # Query output power
            "U?",         # Short form voltage
            "I?",         # Short form current
            "MEAS?",      # Measure
        ]
        
        for cmd in commands:
            try:
                response = inst.query(cmd)
                response_clean = response.strip()
                print(f"{cmd:15} -> '{response_clean}'")
            except pyvisa.errors.VisaIOError as e:
                if "VI_ERROR_TMO" in str(e):
                    print(f"{cmd:15} -> TIMEOUT")
                else:
                    print(f"{cmd:15} -> ERROR: {str(e)[:40]}")
        
        # Turn output OFF and test again
        print("\n" + "=" * 70)
        print("Turning output OFF...")
        inst.write("OUTP OFF")
        time.sleep(0.5)
        
        print("\nTesting with OUTPUT OFF:")
        print("=" * 70)
        
        for cmd in ["USET?", "ISET?", "UOUT?", "IOUT?"]:
            try:
                response = inst.query(cmd)
                response_clean = response.strip()
                print(f"{cmd:15} -> '{response_clean}'")
            except pyvisa.errors.VisaIOError as e:
                if "VI_ERROR_TMO" in str(e):
                    print(f"{cmd:15} -> TIMEOUT")
                else:
                    print(f"{cmd:15} -> ERROR: {str(e)[:40]}")
        
        inst.close()
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_n_series_commands()
