import pyvisa
import time

RESOURCE = "GPIB0::9::INSTR"

def test_all_current_commands():
    try:
        rm = pyvisa.ResourceManager()
        inst = rm.open_resource(RESOURCE, timeout=1000)
        
        print(f"Connected to: {inst.query('*IDN?').strip()}\n")
        
        # First, set some values
        print("Setting voltage to 12V and current to 2A...")
        inst.write("VOLT 12")
        inst.write("CURR 2")
        time.sleep(0.1)
        
        # Turn output ON
        print("Turning output ON...")
        inst.write("OUTP ON")
        time.sleep(0.5)
        
        print("\nTesting current measurement commands with OUTPUT ON:")
        print("=" * 70)
        
        commands = [
            "CURR?",
            "MEAS:CURR?",
            "CURR:SET?",
            "MEAS:CURR:DC?",
            "READ?",
            "FETC?",
            "MEAS?",
        ]
        
        for cmd in commands:
            try:
                response = inst.query(cmd)
                response_clean = response.strip()
                print(f"{cmd:20} -> '{response_clean}' (len={len(response_clean)})")
            except pyvisa.errors.VisaIOError as e:
                if "VI_ERROR_TMO" in str(e):
                    print(f"{cmd:20} -> TIMEOUT")
                else:
                    print(f"{cmd:20} -> ERROR: {str(e)[:30]}")
        
        # Turn output OFF
        print("\n" + "=" * 70)
        print("Turning output OFF...")
        inst.write("OUTP OFF")
        time.sleep(0.5)
        
        print("\nTesting current measurement commands with OUTPUT OFF:")
        print("=" * 70)
        
        for cmd in commands:
            try:
                response = inst.query(cmd)
                response_clean = response.strip()
                print(f"{cmd:20} -> '{response_clean}' (len={len(response_clean)})")
            except pyvisa.errors.VisaIOError as e:
                if "VI_ERROR_TMO" in str(e):
                    print(f"{cmd:20} -> TIMEOUT")
                else:
                    print(f"{cmd:20} -> ERROR: {str(e)[:30]}")
        
        inst.close()
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_all_current_commands()
