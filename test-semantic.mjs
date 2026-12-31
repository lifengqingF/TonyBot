import assert from 'node:assert/strict';
import {buildScene,FEATURES_PER_VIEW} from './dist/semantic.mjs';
const palm=[0,0,.12],object={center:[.012,-.006,.055],axis:[0,.6,.8],radius_m:.03,half_height_m:.037};
const fingers=Array.from({length:4},(_,i)=>({id:"F"+(i+1),points:[[i*.014-.021,.008,.12],[i*.010-.015,.007,.08],[i*.008-.012,.002,.054]]}));
const fixture={time_s:2.4,palm,object,fingers,sensors:{fingers:fingers.map((f,i)=>({id:f.id,contact:i===0,normal_N:i===0?1.1:0,shear_N:0}))},motion:{relative_shift_m:.006}};
const scene=buildScene(fixture);
if(process.argv.includes("--fixture")){console.log(JSON.stringify({fixture,scene}));process.exit(0)}
assert.equal(scene.views.length,6);
for(const v of scene.views){assert.equal(v.features.length,FEATURES_PER_VIEW);assert(v.features.every(x=>Number.isFinite(x)&&Math.abs(x)<=1));assert(v.object.bbox_uv_m[0]<=v.object.bbox_uv_m[2]);assert(v.object.bbox_uv_m[1]<=v.object.bbox_uv_m[3]);}
const changed=buildScene({...fixture,sensors:{fingers:[]},motion:{relative_shift_m:10}});
assert.deepEqual(scene.views.map(x=>x.features),changed.views.map(x=>x.features)); // No contact / reward label leakage.
const absent=buildScene({...fixture,object:null});
assert(absent.views.every(x=>x.features.slice(0,13).every(v=>v===0)&&x.object===null));
assert(Math.abs(scene.views[0].object.center_uvd_m[0]+scene.views[1].object.center_uvd_m[0])<1e-9);
console.log("PASS semantic six views, 49 features/view, absent-object mask, no force/label leakage");
