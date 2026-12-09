import pyvisa
import time

RESOURCE = "GPIB0::9::INSTR"

def test_config(rm, termination_name, read_term, write_term):
    print(f"\n--- Testing Termination: {termination_name} ---")
    try:
        inst = rm.open_resource(RESOURCE, timeout=2000)
        if read_term: inst.read_termination = read_term
        if write_term: inst.write_termination = write_term
        
        # Clear buffer
        inst.write("*CLS")
        
        print(f"Sending *IDN?...")
        idn = inst.query("*IDN?")
        print(f"SUCCESS! Response: {idn.strip()}")
        inst.close()
        return True
    except Exception as e:
        print(f"FAILED: {e}")
        try: inst.close() 
        except: pass
        return False

try:
    rm = pyvisa.ResourceManager()
    print(f"Attempting to connect to {RESOURCE}...")
    
    configs = [
        ("None (EOI only)", None, None),
        ("Line Feed (\\n)", '\n', '\n'),
        ("Carriage Return (\\r)", '\r', '\r'),
        ("CR+LF (\\r\\n)", '\r\n', '\r\n'),
    ]
    
    success = False
    for name, r, w in configs:
        if test_config(rm, name, r, w):
            success = True
            break
            
    if not success:
        print("\nAll attempts failed. Please check:")
        print("1. Is the device powered on?")
        print("2. Is the GPIB address definitely 9?")
        print("3. Try increasing timeout?")

except Exception as e:
    print(f"Critical Error: {e}")
