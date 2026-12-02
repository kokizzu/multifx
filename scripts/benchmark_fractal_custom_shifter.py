from pathlib import Path
import platform
import subprocess

ROOT = Path(__file__).resolve().parents[1]
EXECUTABLE = ROOT / "build" / "native" / "tabletfx_fractal_custom_shifter_tests"

cpu_model = platform.processor() or platform.machine() or "unknown"
cpuinfo = Path("/proc/cpuinfo")
if cpuinfo.is_file():
    for line in cpuinfo.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.lower().startswith(("model name", "hardware")) and ":" in line:
            cpu_model = line.split(":", 1)[1].strip()
            break

if not EXECUTABLE.is_file():
    raise SystemExit(f"Missing benchmark executable: {EXECUTABLE}; run the focused test target first.")

print(f"local_host_cpu={cpu_model}")
print(f"local_host_arch={platform.machine()} platform={platform.system()} {platform.release()}")
print("measurement_scope=local DSP callback benchmark; not Fractal vendor DSP or latency")
result = subprocess.run([str(EXECUTABLE)], cwd=ROOT, check=True, text=True)
