import pyvisa
import time

RESOURCE = "GPIB0::9::INSTR"

def recover():
    print(f"Attempting to clear interface for {RESOURCE}...")
    try:
        rm = pyvisa.ResourceManager()
        inst = rm.open_resource(RESOURCE)
        
        # Send Device Clear
        print("Sending Device Clear...")
        inst.clear()
        time.sleep(1)
        
        # Try to read IDN
        print("Querying *IDN?...")
        idn = inst.query("*IDN?")
        print(f"SUCCESS! Device recovered. IDN: {idn.strip()}")
        inst.close()
    except Exception as e:
        print(f"FAILED to recover: {e}")

if __name__ == "__main__":
    recover()
