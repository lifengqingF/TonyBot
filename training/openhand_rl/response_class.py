"""Observation-only offline installation cards. No motor authority."""
import json
from pathlib import Path
import sys
from .staged_signature import estimate, export


def classify(trace):
    sig = estimate(trace)
    if sig is None or sig["response"]=="abstain":
        return dict(response="abstain",confidence="none")
    label = sig["response"]
    if label=="unresolved_motion":
        # A missed engagement is indistinguishable from resistance.
        return dict(response="unresolved",confidence="low")
    separation = sig["high_mm"]-.25
    if label=="delayed":
        separation = min(-separation,sig["peak_mm"]-.25)
    return dict(response=label,confidence="high" if separation>=2*sig["band_mm"] else "limited")


def compile_cards(source,destination):
    paths = sorted(source.glob("*.json"))
    if not paths:
        raise ValueError("empty probe set")
    destination.mkdir()
    manifest = []
    for i,p in enumerate(paths):
        evidence = export(p)
        trace = json.loads(p.read_text())["rows"][0]["config"]["patch"]
        card = classify(trace)
        name = f"card-{i:03}.json"
        with (destination/name).open("x") as out:
            json.dump(card,out)
        # Physical veto is for the independent trial audit only.
        manifest.append(dict(card=name,source=p.name,sha256=evidence["sha256"],veto=evidence["veto"]))
    with (destination/"audit.json").open("x") as out:
        json.dump(manifest,out,indent=2)


if __name__=="__main__":
    compile_cards(Path(sys.argv[1]),Path(sys.argv[2]))


def select_profile(card):
    if set(card)!={"response","confidence"}:
        raise ValueError("installation fields")
    pair = card["response"],card["confidence"]
    if pair in (("early","high"),("early","limited")):
        return "gentle48"
    if pair==("delayed","high"):
        return "sustain48"
    if pair in (("delayed","limited"),("unresolved","low")):
        return "soft48"
    raise ValueError("invalid calibration or abstention")
