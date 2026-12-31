// The same schema and numeric encoding used by the Python semantic learner.
import {views,sixViews,projectBasis} from './views.mjs';
export const SCHEMA="openhand.scene.v1",FEATURES_PER_VIEW=49,POSITION_SCALE_M=.15,SIZE_SCALE_M=.10;
const minus=(a,b)=>a.map((x,i)=>x-b[i]),clip=x=>Math.max(-1,Math.min(1,x)),sc=(xs,d)=>xs.map(x=>clip(x/d));
const project=(p,name)=>projectBasis(p,views[name].yaw,views[name].elev);
export function buildScene({time_s,palm,object,fingers,sensors={},motion={} },names=sixViews){
 const rel=object?minus(object.center,palm):null;
 const byView=names.map(name=>{
  if(!sixViews.includes(name))throw new Error("Expected a standard orthographic view");
  const axes=views[name],c=object?project(rel,name):null,a=object?project(object.axis,name):null;
  const ext=object?a.slice(0,2).map(x=>object.half_height_m*Math.abs(x)+object.radius_m*Math.sqrt(Math.max(0,1-x*x))):null;
  const box=object?[c[0]-ext[0],c[1]-ext[1],c[0]+ext[0],c[1]+ext[1]]:null;
  const fp=fingers.map(f=>({id:f.id,points:f.points.map(p=>project(minus(p,palm),name))}));
  // Geometry only, contact force and hidden mass/friction/reward labels not embedded in vector.
  const features=[object?1:0,...(object?[...sc(c,POSITION_SCALE_M),...a.map(clip),...sc(box,POSITION_SCALE_M),...sc([object.radius_m,object.half_height_m],SIZE_SCALE_M)]:Array(12).fill(0)),...fp.flatMap(f=>f.points.flatMap(p=>sc(p,POSITION_SCALE_M)))];
  if(features.length!==FEATURES_PER_VIEW||features.some(x=>!Number.isFinite(x)))throw new Error("Invalid semantic vector");
  return {name,label:axes.label,eye:axes.eye,right:axes.right,up:axes.up,depth_direction:"away_from_camera",
   object:object?{shape:"cylinder",center_uvd_m:c,axis_uvd:a,bbox_uv_m:box,radius_m:object.radius_m,height_m:2*object.half_height_m}:null,
   fingers:fp.map((f,i)=>({id:f.id,proximal_uvd_m:f.points[0],distal_uvd_m:f.points[1],tip_uvd_m:f.points[2],contact: Boolean(sensors.fingers?.[i]?.contact)})),
   features};
 });
 return {schema:SCHEMA,time_s,source:"mujoco_geometry_ground_truth",visibility:"all geometry including occluded parts; not camera detections",units:{position:"m",force:"N"},coordinate_origin:"palm",feature_order:"present,center_uvd,axis_uvd,bbox_u0_v0_u1_v1,radius,height/2,F1..F4(each proximal,distal,tip uvd)",position_scale_m:POSITION_SCALE_M,size_scale_m:SIZE_SCALE_M,features_per_view:FEATURES_PER_VIEW,
   world:{palm_center_m:palm,object:object?{shape:"cylinder",center_m:object.center,axis:object.axis,radius_m:object.radius_m,height_m:2*object.half_height_m,relative_to_palm_m:rel}:null},motion,sensors,views:byView};
}
export function fromFrame(r,p){
 const fingers=r.fingers.map((f,i)=>({id:"F"+(i+1),points:f.points}));
 const sensorFingers=fingers.map((f,i)=>{const cs=r.contact.cs.filter(c=>c.finger===i);return{id:f.id,contact:cs.some(c=>c.normal>.05),normal_N:cs.reduce((a,c)=>a+c.normal,0),shear_N:cs.reduce((a,c)=>a+c.tangent,0),contact_points_m:cs.map(c=>c.pos)}});
 return buildScene({time_s:r.t,palm:r.palm,object:r.object?{center:r.object,axis:[r.rotation[2],r.rotation[5],r.rotation[8]],radius_m:p.radius,half_height_m:.037}:null,fingers,
 sensors:{fingers:sensorFingers,tendon_tension_N:r.tension,floor_support_N:r.contact.floorForce},
 motion:{relative_shift_m:r.slip,bottom_clearance_m:r.clearance}});
}
