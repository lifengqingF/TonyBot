import json
from pathlib import Path
import pytest

@pytest.mark.parametrize('gap', [55,50,45,40])
def test_independent_scale_report(gap):
    p=Path(__file__).resolve().parents[1]/'artifacts'/'scale-s3'/f's3_test{gap}.json'
    data=json.loads(p.read_text())
    assert len(data['rows'])==40
    for r in data['rows']:
        assert r['success'] and r['actual_crossing'] and r['rearmed']
        assert r['observed']==[60,62,64,65,67,69,71,72]
        assert len(r['events'])==16 and r['max_abs_ms']<=35 and r['p95_abs_ms']<=20
        assert not any(r[k] for k in ('wrong','nonpad','inter','breach'))
        for i in range(0,16,2):
            on,off=r['events'][i:i+2]
            assert on['type']=='key_on' and off['type']=='key_off' and on['midi']==off['midi']
            assert off['time_s']>on['time_s']

def test_independent_s4_scale_report():
    p=Path(__file__).resolve().parents[1]/'artifacts'/'scale-s4'/'s4_test375.json'
    data=json.loads(p.read_text())
    assert data['gap']==0.375 and len(data['rows'])==40
    for r in data['rows']:
        assert r['success'] and r['actual_crossing'] and r['rearmed']
        assert r['observed']==[60,62,64,65,67,69,71,72]
        assert len(r['events'])==16 and r['max_abs_ms']<=35 and r['p95_abs_ms']<=20
        assert not any(r[k] for k in ('wrong','nonpad','inter','breach'))

def test_independent_s5_scale_report():
    p=Path(__file__).resolve().parents[1]/'artifacts'/'scale-s5'/'s5_test350.json'
    data=json.loads(p.read_text())
    assert data['gap']==0.35 and data['seed']==20271100 and len(data['rows'])==40
    assert data['index_lift']==-.545
    for r in data['rows']:
        assert r['success'] and r['actual_crossing'] and r['rearmed']
        assert r['observed']==[60,62,64,65,67,69,71,72]
        assert len(r['events'])==16 and r['max_abs_ms']<=35 and r['p95_abs_ms']<=20
        assert not any(r[k] for k in ('wrong','nonpad','inter','breach'))
        for i in range(0,16,2):
            on,off=r['events'][i:i+2]
            assert on['type']=='key_on' and off['type']=='key_off' and on['midi']==off['midi']
            assert .14 <= off['time_s']-on['time_s'] <= .18

def test_independent_s6_scale_report():
    p=Path(__file__).resolve().parents[1]/'artifacts'/'scale-s6'/'s6_test333.json'
    data=json.loads(p.read_text())
    assert data['gap']==0.333 and data['seed']==20271200 and len(data['rows'])==40
    assert data['release_boost']==3 and data['index_lift']==-.545
    for r in data['rows']:
        assert r['success'] and r['actual_crossing'] and r['rearmed']
        assert r['observed']==[60,62,64,65,67,69,71,72]
        assert len(r['events'])==16 and r['max_abs_ms']<=35 and r['p95_abs_ms']<=20
        assert not any(r[k] for k in ('wrong','nonpad','inter','breach'))
        for i in range(0,16,2):
            on,off=r['events'][i:i+2]
            assert on['type']=='key_on' and off['type']=='key_off' and on['midi']==off['midi']
            assert .14 <= off['time_s']-on['time_s'] <= .18
