import pyvisa
import time

RESOURCE = "GPIB0::9::INSTR"

def test_comprehensive():
    try:
        rm = pyvisa.ResourceManager()
        inst = rm.open_resource(RESOURCE, timeout=1000)
        
        print(f"Connected to: {inst.query('*IDN?').strip()}\n")
        
        # Test basic query commands
        print("=" * 60)
        print("Testing SETTING commands (these set values):")
        print("=" * 60)
        setting_commands = [
            ("VOLT 12", "Set voltage to 12V"),
            ("CURR 2", "Set current to 2A"),
        ]
        
        for cmd, desc in setting_commands:
            try:
                start = time.time()
                inst.write(cmd)
                elapsed = time.time() - start
                print(f"✓ {cmd:20} -> {desc:30} ({elapsed*1000:.1f}ms)")
            except Exception as e:
                print(f"✗ {cmd:20} -> FAILED: {str(e)[:40]}")
        
        print("\n" + "=" * 60)
        print("Testing QUERY commands (these read values):")
        print("=" * 60)
        
        # Try different query patterns
        query_commands = [
            "VOLT?",
            "CURR?",
            "MEAS:VOLT?",
            "MEAS:CURR?",
            "MEAS:VOLT:DC?",
            "MEAS:CURR:DC?",
            "VOLT:SET?",
            "CURR:SET?",
            "APPLY?",
            "OUTP?",
            "STAT?",
        ]
        
        for cmd in query_commands:
            try:
                start = time.time()
                response = inst.query(cmd)
                elapsed = time.time() - start
                print(f"✓ {cmd:20} -> {response.strip():25} ({elapsed*1000:.1f}ms)")
            except pyvisa.errors.VisaIOError as e:
                if "VI_ERROR_TMO" in str(e):
                    print(f"✗ {cmd:20} -> TIMEOUT (1000ms)")
                else:
                    print(f"✗ {cmd:20} -> ERROR: {str(e)[:30]}")
            except Exception as e:
                print(f"✗ {cmd:20} -> FAILED: {str(e)[:40]}")
        
        inst.close()
        
    except Exception as e:
        print(f"Connection failed: {e}")

if __name__ == "__main__":
    test_comprehensive()
