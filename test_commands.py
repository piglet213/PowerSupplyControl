import pyvisa
import time

RESOURCE = "GPIB0::9::INSTR"

def test_commands():
    try:
        rm = pyvisa.ResourceManager()
        inst = rm.open_resource(RESOURCE, timeout=2000)  # 2 second timeout
        
        print(f"Connected to: {inst.query('*IDN?').strip()}")
        print("\nTesting measurement commands with timing...\n")
        
        # Test different measurement commands
        commands = [
            "MEAS:VOLT?",
            "MEAS:CURR?",
            "VOLT?",
            "CURR?",
            "MEAS?",
        ]
        
        for cmd in commands:
            try:
                start = time.time()
                response = inst.query(cmd)
                elapsed = time.time() - start
                print(f"✓ {cmd:15} -> {response.strip():20} ({elapsed*1000:.1f}ms)")
            except Exception as e:
                print(f"✗ {cmd:15} -> FAILED: {str(e)[:50]}")
        
        inst.close()
        
    except Exception as e:
        print(f"Connection failed: {e}")

if __name__ == "__main__":
    test_commands()
