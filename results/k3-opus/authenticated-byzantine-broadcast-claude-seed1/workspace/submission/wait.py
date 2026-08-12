import sys, time, pathlib

target = pathlib.Path(sys.argv[1])
deadline = time.monotonic() + float(sys.argv[2])
while time.monotonic() < deadline:
    if target.exists() and target.stat().st_size > 0:
        break
    time.sleep(2)
print(target.read_text()[-6000:] if target.exists() else "missing")
