"""Runs all test scenarios from the design document and checks the final status."""
from pipeline import run
from sensor_sim import SCENARIOS

ok = True
for scn, expected in SCENARIOS.items():
    rows = run(scn)
    seen = [r["status"] for r in rows]
    final = seen[-1]
    # false-alarm scenario must NEVER leave SAFE
    passed = (final == expected) and (expected != "SAFE" or set(seen) == {"SAFE"})
    ok &= passed
    print(f"{'PASS' if passed else 'FAIL'}  {scn:36s} expected={expected:20s} got={final}")
print("\nALL PASSED" if ok else "\nSOME FAILED")
