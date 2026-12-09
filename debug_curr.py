import pyvisa

RESOURCE = "GPIB0::9::INSTR"

def debug_curr_query():
    try:
        rm = pyvisa.ResourceManager()
        inst = rm.open_resource(RESOURCE, timeout=1000)
        
        print(f"Connected to: {inst.query('*IDN?').strip()}\n")
        
        # Test CURR? multiple times
        print("Testing CURR? command 5 times:")
        print("=" * 60)
        for i in range(5):
            try:
                response = inst.query("CURR?")
                print(f"Attempt {i+1}:")
                print(f"  Raw response: {repr(response)}")
                print(f"  Stripped: {repr(response.strip())}")
                print(f"  Length: {len(response.strip())}")
                
                # Try to convert to float
                try:
                    value = float(response.strip())
                    print(f"  Float value: {value}")
                except ValueError as e:
                    print(f"  ❌ Float conversion failed: {e}")
                print()
            except Exception as e:
                print(f"  ❌ Query failed: {e}\n")
        
        # Also test MEAS:CURR?
        print("\nTesting MEAS:CURR? command:")
        print("=" * 60)
        try:
            response = inst.query("MEAS:CURR?")
            print(f"Raw response: {repr(response)}")
            print(f"Stripped: {repr(response.strip())}")
            try:
                value = float(response.strip())
                print(f"Float value: {value}")
            except ValueError as e:
                print(f"❌ Float conversion failed: {e}")
        except Exception as e:
            print(f"❌ Query failed: {e}")
        
        inst.close()
        
    except Exception as e:
        print(f"Connection failed: {e}")

if __name__ == "__main__":
    debug_curr_query()
