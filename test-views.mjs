import assert from 'node:assert/strict';
import {views,sixViews,projectBasis,projector} from './dist/views.mjs';
const unit=[[1,0,0],[0,1,0],[0,0,1]],expected={
 front:[[1,0,0],[0,0,1],[0,1,0]],
 back:[[-1,0,0],[0,0,-1],[0,1,0]],
 left:[[0,0,1],[-1,0,0],[0,1,0]],
 right:[[0,0,-1],[1,0,0],[0,1,0]],
 top:[[1,0,0],[0,1,0],[0,0,-1]],
 bottom:[[1,0,0],[0,-1,0],[0,0,1]]
};
const near=(a,b)=>assert(Math.abs(a-b)<1e-9);
for(const name of sixViews){
 const v=views[name],p=projector(600,400,1000,v);
 for(let i=0;i<3;i++){
  const got=projectBasis(unit[i],v.yaw,v.elev);
  for(let j=0;j<3;j++)near(got[j],expected[name][i][j]);
 }
 // Camera axis translates depth only and cannot enlarge or shrink projected geometry.
 const axis=unit[expected[name].findIndex(x=>Math.abs(x[2])===1)];
 const origin=p([0,0,.137]), along=p(axis.map((x,i)=>x*.05+(i===2?.137:0)));
 near(origin[0],along[0]);near(origin[1],along[1]);near(Math.abs(along[2]-origin[2]),.05);
 console.log(name,'PASS',v.eye,v.right,v.up);
}
assert.equal(new Set(sixViews).size,6);console.log("PASS all six projection bases and depth invariance.");
