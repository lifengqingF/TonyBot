"""Absolute eighth-note clock for the 1851 Paris edition, including tied continuations."""
from .semantic_candeur import SCORE
import json

ORDER = (*range(1,9),*range(1,9),*range(9,17),*range(9,16),*range(17,24))


def timeline(score):
    if tuple(score["play_order"])!=ORDER or len(score["bars"])!=23 or score["meter"]!="4/4":
        raise ValueError("unexpected edition or endings")
    pending,actions = {},[]
    for slot,m in enumerate(ORDER):
        bar = score["bars"][m-1]
        if bar["measure"]!=m:
            raise ValueError("measure order")
        coverage = {}
        for e in bar["events"]:
            voice = e["voice"]
            t = 2*(e["beat"]-1)
            n = e["duration8"]
            if t!=int(t) or n!=int(n) or t<0 or n<=0 or t+n>8:
                raise ValueError("bar duration")
            cells = coverage.setdefault(voice,{})
            for k in range(int(t),int(t+n)):
                rhythm = (t,n,e["pitch"]=="rest")
                if k in cells and (cells[k]!=rhythm or rhythm[2]):
                    raise ValueError("voice overlap")
                cells[k] = rhythm
            if e["pitch"]=="rest":
                continue
            start = 8*slot+int(t)
            key = (voice,e["pitch"])
            if e.get("tie")=="stop":
                prev = pending.pop(key,None)
                if prev is None or prev["end8"]!=start:
                    raise ValueError("nonadjacent tie")
                prev["end8"] += int(n)
                continue
            action = dict(measure=m,slot=slot+1,start8=start,end8=start+int(n),
                          voice=voice,pitch=e["pitch"],digit=e["printed"] or e["inferred"])
            actions.append(action)
            if e.get("tie")=="start":
                if key in pending:
                    raise ValueError("nested tie")
                pending[key] = action
        if not coverage or any(len(c)!=8 for c in coverage.values()):
            raise ValueError("incomplete measure")
    if pending:
        raise ValueError("open tie")
    return sorted(actions,key=lambda a:a["start8"])


def shared():
    hands = {}
    for path in (SCORE,SCORE.with_name("la_candeur_lh_v1.json")):
        score = json.loads(path.read_text(encoding="utf-8-sig"))
        hands[score["hand"]] = timeline(score)
    if set(hands)!={"LH","RH"}:
        raise ValueError("staff labels")
    return dict(order=ORDER,length8=8*len(ORDER),hands=hands)


if __name__=="__main__":
    print(json.dumps(shared(),indent=2))
