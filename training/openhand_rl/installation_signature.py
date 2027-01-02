"""Export optical estimates without plant labels. Never feed the audit map to policy."""
import hashlib
import json
from pathlib import Path
import sys
from .response_audit import signature


def estimate(trace):
    if trace["trip"] is not None:
        return None
    rows = trace["rows"]
    if any(r[0]!=6300+4*i or r[1]!=r[0]+8 for i,r in enumerate(rows)):
        return None
    return signature(rows,trace["current"])


def export(source,out):
    out.mkdir(parents=True)
    records = []
    for path in sorted(source.glob("*head*.json")):
        content = path.read_bytes()
        trace = json.loads(content)["rows"][0]["config"]["patch"]
        config = estimate(trace)
        tag = None
        if config:
            data = json.dumps(config,sort_keys=True,allow_nan=False).encode()
            tag = hashlib.sha256(data).hexdigest()
            dest = out/(tag+".json")
            if not dest.exists():
                with dest.open("xb") as stream:
                    stream.write(data)
            if dest.read_bytes()!=data:
                raise ValueError("configuration provenance mismatch")
        records.append([path.as_posix(),hashlib.sha256(content).hexdigest(),tag])
    with (out/"provenance.audit").open("x") as f:
        json.dump(records,f,indent=2)


if __name__=="__main__":
    export(Path(sys.argv[1]),Path(sys.argv[2]))
