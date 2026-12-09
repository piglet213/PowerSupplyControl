from power_supply import PowerSupply
import time

def verify():
    print("Verifying PowerSupply connection...")
    ps = PowerSupply()
    success, msg = ps.connect("GPIB0::9::INSTR")
    
    if success:
        print(f"SUCCESS: {msg}")
        # Try a query to be sure
        try:
            idn = ps.get_idn()
            print(f"IDN verified: {idn}")
        except Exception as e:
            print(f"Connected but failed to query IDN: {e}")
    else:
        print(f"FAILURE: {msg}")

    ps.close()

if __name__ == "__main__":
    verify()
