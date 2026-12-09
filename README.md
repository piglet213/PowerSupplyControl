# Power Supply Control

## Run

Create a Python 3.9-3.12 environment, install the requirements and start the
application:

```powershell
py -3.12 -m venv .venv-qt
.\.venv-qt\Scripts\python.exe -m pip install -r requirements.txt
.\.venv-qt\Scripts\python.exe main.py
```

Connecting to an instrument requires a compatible VISA implementation and a
valid VISA resource address. The address dropdown lists GPIB instrument
resources detected by VISA at startup; use Refresh to rescan, or type an address
manually. Discovery does not query instrument identity or open an instrument
session, so the list shows addresses rather than device model names. VISA
enumeration may use the GPIB bus to discover devices. Without a connection, the monitor shows simulated
readings. The output indicator shows the requested state, not an instrument
readback. Setpoints are not automatically applied when connecting: change a
slider to send its value to the instrument. Existing voltage and current limits
are 24 V and 10 A respectively.
Verify the instrument settings and output state before connecting a load.

The output history plots the monitor readings for the last 60 seconds, updating
every 100 ms. Voltage (blue) and current (green) use separate axes, with nominal
ranges of 0-24 V and 0-10 A that expand for readings outside these ranges.
History is cleared when switching between hardware and simulation so the two
sources are not mixed. These are the backend's latest readings, not a guarantee
of a new hardware measurement on every refresh.

To rebuild the Windows executable, install PyInstaller separately and run
`pyinstaller PowerSupplyControl.spec` from this directory.
