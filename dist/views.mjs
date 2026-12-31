// All six views use orthographic projection and a fixed right-handed world frame.
// X: across opposing fingers, Y: front/back, Z: upward.
export const views=Object.freeze({
 front:{label:"前视",en:"FRONT",yaw:0,elev:0,eye:"−Y",right:"+X",up:"+Z"},
 back:{label:"后视",en:"BACK",yaw:Math.PI,elev:0,eye:"+Y",right:"−X",up:"+Z"},
 left:{label:"左视",en:"LEFT",yaw:Math.PI/2,elev:0,eye:"−X",right:"−Y",up:"+Z"},
 right:{label:"右视",en:"RIGHT",yaw:-Math.PI/2,elev:0,eye:"+X",right:"+Y",up:"+Z"},
 top:{label:"俯视",en:"TOP",yaw:0,elev:Math.PI/2,eye:"+Z",right:"+X",up:"+Y"},
 bottom:{label:"仰视",en:"BOTTOM",yaw:0,elev:-Math.PI/2,eye:"−Z",right:"+X",up:"−Y"},
 iso:{label:"立体",en:"3D",yaw:-.45,elev:.24}
});
export const sixViews=["front","back","left","right","top","bottom"];
// Return [screen-right, screen-up, depth away from viewer] in world units.
export function projectBasis([x,y,z],yaw,elev){
 const u=x*Math.cos(yaw)-y*Math.sin(yaw),b=x*Math.sin(yaw)+y*Math.cos(yaw);
 return [u,b*Math.sin(elev)+z*Math.cos(elev),b*Math.cos(elev)-z*Math.sin(elev)];
}
export function projector(W,H,scale,camera,centerZ=.137){
 const {yaw,elev}=camera;
 return pos=>{
  const [u,v,d]=projectBasis([pos[0],pos[1],pos[2]-centerZ],yaw,elev);
  return [W/2+u*scale,H*.5-v*scale,d];
 };
}
