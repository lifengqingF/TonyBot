"""Extract one CSV row per brake fork for matched comparisons."""
import csv
import json
from pathlib import Path
import sys


def report(directory):
    for path in sorted(directory.glob("*.json")):
        data = json.loads(path.read_text())
        n = data["midi"]
        onset = next((e for e in data["nominal_events"] if e["midi"]==n and e["type"]=="key_on"),None)
        for row in data["rows"]:
            values = {k:data[k] for k in ("seed","fixture","design","profile","midi","beat_ms",
                                           "press_mm","nominal_contact_ms")}
            values["nominal_on_ms"] = round(1000*onset["time_s"],3) if onset else None
            for k in ("detect_ms","trusted_ms","changed_ms","depth_mm","speed_mm_s",
                      "force_N","cable_mJ","pad_mJ","peak_mm","travel_mm","reverse_ms",
                      "rebound_mm_s","separated_ms","quiet","clean"):
                values[k] = row[k]
            values["faults"] = " ".join(row["faults"])
            values["new_contacts"] = len(row["contact_starts_ms"])
            values["actual_on_ms"] = next((round(1000*e["time_s"],3) for e in row["events"]
                                          if e["type"]=="key_on"),None)
            for stage,meter in [("load",data["load"]),("stop",row["unload"])]:
                values[stage+"_shaft_viscous_mJ"] = sum(meter["viscous_mJ"][:-1])
                values[stage+"_pad_viscous_mJ"] = meter["viscous_mJ"][-1]
                values[stage+"_shaft_friction_mJ"] = meter["rotor_friction_mJ"]
                values[stage+"_max_single_rotor_mJ"] = max(meter["rotor_peak_mJ"])
                values[stage+"_relative_pad_peak_mJ"] = meter["relative_pad_peak_mJ"]
            yield values


if __name__=="__main__":
    writer = None
    for folder in sys.argv[1:]:
        for values in report(Path(folder)):
            if writer is None:
                writer = csv.DictWriter(sys.stdout,fieldnames=list(values),lineterminator="\n")
                writer.writeheader()
            writer.writerow(values)
