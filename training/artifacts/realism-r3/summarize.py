import json,pathlib,statistics,collections,gzip,shutil
source=pathlib.Path('runs/scale');target=pathlib.Path('training/artifacts/realism-r3');target.mkdir(parents=True,exist_ok=True)
summary={}
for f in sorted(source.glob('r3_*.json')):
 x=json.load(open(f))
 if 'rows' not in x:
  shutil.copy2(f,target/f.name)
  continue
 # Lossless compression with reproducible header. Avoid huge plain JSON
 # additions to working tree while retaining every full trace and failure.
 with open(f,'rb') as src,open(target/(f.name+'.gz'),'wb') as raw:
  with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0,compresslevel=5) as dst:shutil.copyfileobj(src,dst)
 rs=x['rows'];ons=[[e['time_s'] for e in r['events'] if e['type']=='key_on'] for r in rs];offs=[[e['time_s'] for e in r['events'] if e['type']=='key_off'] for r in rs]
 holds=[1000*(b-a) for os,fs in zip(ons,offs) for a,b in zip(os,fs)]
 ds=[r['drive'] for r in rs if r.get('drive')];stress=[d['realism'] for d in ds if 'realism' in d]
 item=dict(seed=x['seed'],source=x['source']['git_commit'],gap_s=x['gap'],count=len(rs),passed=sum(r['success'] for r in rs),all_notes=sum(r['observed']==[60,62,64,65,67,69,71,72] for r in rs),
    presses=sum(map(len,ons)),releases=sum(map(len,offs)),rearmed=sum(r['rearmed'] for r in rs),wrong=sum(r['wrong'] for r in rs),inter=sum(r['inter'] for r in rs),nonpad=sum(r['nonpad'] for r in rs),breaches=sum(r['breach'] for r in rs),
    max_event_ms=max(r['max_abs_ms'] or 0 for r in rs),max_adjacent_onset_error_ms=max((1000*abs(b-a-x['gap']) for os in ons for a,b in zip(os,os[1:])),default=None),
    min_hold_ms=min(holds) if holds else None,max_hold_ms=max(holds) if holds else None,hold_140_180_trials=sum(len(os)==8 and len(fs)==8 and all(139.9999999<1000*(b-a)<180.0000001 for a,b in zip(os,fs)) for os,fs in zip(ons,offs)),
    peak_force_N=max(r['peak_N'] for r in rs),min_cross_clearance_mm=min((r['min_cross_separation_mm'] for r in rs if r.get('min_cross_separation_mm') is not None),default=None),
    failure_counts=dict(collections.Counter(str(r['failure']) for r in rs if not r['success'])))
 if ds:item.update(max_proxy_force=max(d['max_proxy_force'] for d in ds),max_tension_N=max(d['max_tension_N'] for d in ds),max_torque_error_Nm=max(d['tendon_torque_max_error_Nm'] for d in ds),spool_limit_samples=sum(d['spool_limit_samples'] for d in ds))
 if stress:item.update(bus_command_peak_W=max(d['bus_command_peak_W'] for d in stress),bus_measured_est_peak_W=max(d['bus_estimated_actual_peak_W'] for d in stress),bus_limited_ticks=sum(d['bus_limited_ticks'] for d in stress),estimated_temp_C=max(d['max_estimated_motor_temperature_C'] for d in stress),estimated_electrical_energy_min_J=min(d['electrical_estimated_energy_J'] for d in stress),estimated_electrical_energy_max_J=max(d['electrical_estimated_energy_J'] for d in stress),ik_projection_count=sum(d.get('ik_projection_count',0) for d in stress))
 for phase in ('cross','recovery'):
  ms=[sum(m['actual']*1000 for m in r['moves'] if m['phase']==phase) for r in rs if any(m['phase']==phase for m in r['moves'])]
  item['median_'+phase+'_ms']=statistics.median(ms) if ms else None
 summary[f.stem]=item
 if 'test' in f.stem:print(f.stem,item)
(target/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
