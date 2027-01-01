"""Final clearance is a diagnostic. Keep the stricter whole-stop metric."""
import json
from pathlib import Path
import sys
from .reduced18_group_trip import score
from .axis_report import write


def collect(base):
    records = []
    for file in sorted(base.glob("unload-*/*.json")):
        row = json.loads(file.read_text())["rows"][0]
        g = row["config"]
        audit = score(row)
        trip = g["inner"]["trip_us"]
        samples = g["unload_rows"]
        t = g["thumb_return"]
        fields = dict(batch=file.parent.name,case=file.stem,seed=g["seed"],
                      wave=g["wave"],posture=g["posture"],trip_us=trip,
                      strict=audit["strict"],contained=audit.get("contained"),
                      after_trip=audit.get("after_trip"),new_spans=audit.get("new_spans"),
                      repeat_prior=audit.get("repeat_prior"),late=len(row["late_contacts"]),
                      faults=" ".join(row["faults"]),end_F4_N=t["end_F4_N"],
                      end_F4_mm=t["end_F4_mm"],end_total_N=g["end_total_N"],
                      slack_steps=row["drive"]["slack_steps"],peak_N=row["peak_N"],
                      max_line_N=row["drive"]["tension_N"],joint_excursion=row["limit"],
                      max_A=max(x["request_A"] for x in row["motors"].values()),
                      copper_J=g["interlock"]["copper_J"] if trip else None)
        last = max((c[1] for c in row["contacts"]),default=-1)
        fields.update(last_contact_bin_ms=last*.5 if trip else None,
                      clear_500=int(last<14100 and "unreleased" not in row["faults"]
                                    and g["end_total_N"]<=.01) if trip else None,
                      end_y_mm=1000*samples[-1][2] if samples else None,
                      end_z_mm=1000*samples[-1][3] if samples else None)
        # All times relative to the actual watchdog trip. Contact spans
        # are inclusive, and physics bins are 0.5 ms wide.
        later = [c for c in row["contacts"] if trip and c[0]*500>trip]
        front = [x for x in samples if x[2]<=0]
        fields.update(first_new_ms=later[0][0]*.5-trip/1000 if later else None,
                      last_end_ms=max(0,(last+1)*.5-trip/1000) if trip else None,
                      post_span_ms=sum((c[1]+1-c[0])*.5 for c in later),
                      min_front_bottom_mm=min((x[3]*1000-5 for x in front),default=None),
                      min_y_mm=min((x[2]*1000 for x in samples),default=None),
                      M9_peak_A=row["motors"]["thumb_opposition"]["request_A"],
                      M10_peak_A=row["motors"]["thumb_flex"]["request_A"],
                      M11_end_A=samples[-1][13] if samples else None,
                      M11_end_tracked_A=t["trace"][-1][-1],
                      min_line_N=row["drive"]["min_N"])
        records.append(fields)
    write(base/"unload-summary.csv",records)


if __name__=="__main__":
    collect(Path(sys.argv[1]))
