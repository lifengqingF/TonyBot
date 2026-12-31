"""Fit per-note command leads from measured key event error, keeping musical cues fixed."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from collections import defaultdict
from statistics import median
from .common import json_write,sha256

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--training-report',type=Path,required=True);a.add_argument('--out',type=Path,required=True)
    cfg=a.parse_args();data=json.loads(cfg.training_report.read_text());groups=defaultdict(list)
    for row in data['rows']:
        if not row['success']:continue
        ts={(e['midi'],e['type']):e['time_s'] for e in row['events']}
        for b in row['beats']:
            n=b['midi'];groups[n].append((b['on']-b['command_on'],b['off']-b['command_off'],ts[(n,'key_on')]-b['on'],ts[(n,'key_off')]-b['off']))
    leads={};fit={}
    for n,rows in groups.items():
        lon,loff,eon,eoff=(median(r[j] for r in rows) for j in range(4))
        leads[n]=[round(lon+max(-.03,min(.03,eon)),3),round(loff+max(-.03,min(.03,eoff)),3)]
        fit[n]=dict(count=len(rows),old_leads_s=[lon,loff],median_error_ms=[1000*eon,1000*eoff])
    assert len(leads)==8
    json_write(cfg.out,dict(training_seed=data['seed'],training_report_sha256=sha256(cfg.training_report),note_leads_s=leads,fit=fit))
    print(leads,flush=True)
if __name__=='__main__':main()
