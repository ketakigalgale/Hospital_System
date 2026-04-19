"""
hospital_bridge.py
──────────────────
Thin Python wrapper that calls the compiled C binary
and parses its output into Python objects.
"""

import subprocess
import os
import sys

# ── Path to the compiled C binary ──────────────────────
if sys.platform.startswith("win"):
    BINARY = os.path.join(os.path.dirname(__file__), "hospital_core.exe")
else:
    BINARY = os.path.join(os.path.dirname(__file__), "hospital_core")

def _run(*args):
    """Run the C binary with given arguments, return stdout as string."""
    if not os.path.exists(BINARY):
        return f"ERROR|Binary not found at {BINARY}. Please compile hospital_core.c first."
    try:
        result = subprocess.run(
            [BINARY] + [str(a) for a in args],
            capture_output=True, text=True, timeout=10
        )
        return result.stdout.strip()
    except subprocess.TimeoutExpired:
        return "ERROR|C binary timed out"
    except Exception as e:
        return f"ERROR|{e}"

# ── Public API ──────────────────────────────────────────

def add_patient(pid: int, name: str, priority: int, ward: str) -> dict:
    """Add a patient to the waiting queue."""
    safe_name = name.strip().replace(" ", "_")
    out = _run("add_patient", pid, safe_name, priority, ward)
    return _parse_result(out)

def add_bed(bed_id: int, ward: str) -> dict:
    """Add a new bed."""
    out = _run("add_bed", bed_id, ward)
    return _parse_result(out)

def allocate_bed(bed_id: int, patient_id: int) -> dict:
    """Manually allocate a specific bed to a specific patient."""
    out = _run("allocate_bed", bed_id, patient_id)
    return _parse_result(out)

def auto_allocate() -> dict:
    """Auto-assign highest-priority waiting patient to best available bed."""
    out = _run("auto_allocate")
    return _parse_result(out)

def discharge(bed_id: int) -> dict:
    """Discharge patient from a bed."""
    out = _run("discharge", bed_id)
    return _parse_result(out)

def get_bed_status() -> list[dict]:
    """Return list of all beds with their status."""
    out = _run("status")
    beds = []
    for line in out.splitlines():
        if line.startswith("BED|"):
            parts = line.split("|")
            if len(parts) >= 7:
                beds.append({
                    "bed_id":       int(parts[1]),
                    "ward":         parts[2],
                    "status":       parts[3],
                    "patient_id":   int(parts[4]) if parts[4] != "-1" else None,
                    "patient_name": parts[5],
                    "hours":        int(parts[6]),
                })
    return beds

def get_queue_status() -> list[dict]:
    """Return sorted waiting queue."""
    out = _run("queue_status")
    patients = []
    for line in out.splitlines():
        if line.startswith("PATIENT|"):
            parts = line.split("|")
            if len(parts) >= 7:
                patients.append({
                    "patient_id":    int(parts[1]),
                    "name":          parts[2],
                    "priority":      int(parts[3]),
                    "priority_name": parts[4],
                    "ward":          parts[5],
                    "wait_minutes":  int(parts[6]),
                })
    return patients

def get_stats() -> dict:
    """Return summary statistics."""
    out = _run("stats")
    for line in out.splitlines():
        if line.startswith("STATS|"):
            parts = line.split("|")
            if len(parts) >= 8:
                return {
                    "total_beds":    int(parts[1]),
                    "occupied":      int(parts[2]),
                    "free":          int(parts[3]),
                    "emergency_occ": int(parts[4]),
                    "icu_occ":       int(parts[5]),
                    "general_occ":   int(parts[6]),
                    "waiting":       int(parts[7]),
                }
    return {}

def reset_all() -> dict:
    """Clear all data."""
    out = _run("reset")
    return _parse_result(out)

def _parse_result(out: str) -> dict:
    """Parse OK|message or ERROR|message into dict."""
    if out.startswith("OK|"):
        return {"status": "ok", "message": out[3:]}
    elif out.startswith("ERROR|"):
        return {"status": "error", "message": out[6:]}
    return {"status": "error", "message": out or "No response from binary"}