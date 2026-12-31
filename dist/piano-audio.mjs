// A small synthesized weighted-piano monitor, not a sampled acoustic piano.
// Audio follows physical note transitions, not actions or commanded targets.
const clamp=(x,lo,hi)=>Math.max(lo,Math.min(hi,x));
export function midiFrequency(midi){return 440*2**((midi-69)/12)}
export function strikeVelocity(event){
 const v=event.velocity_0_127;
 if(Number.isFinite(v)&&v>0)return clamp(Math.round(v),1,127);
 // Same velocity reference as the native piano event conversion.
 return clamp(Math.round(Math.max(0,event.velocity_mm_s||0)*127/500),1,127);
}
export class PianoAudio {
 constructor(factory=()=>new (globalThis.AudioContext||globalThis.webkitAudioContext)()){
  this.factory=factory;this.context=null;this.master=null;this.enabled=false;this.voices=new Map();
 }
 async enable(){
  if(!this.context){this.context=this.factory();this.master=this.context.createGain();this.master.gain.value=.23;this.master.connect(this.context.destination);}
  await this.context.resume();this.enabled=this.context.state==='running';return this.enabled;
 }
 disable(){this.enabled=false;this.allOff()}
 allOff(){for(const midi of [...this.voices.keys()])this.release(midi,true)}
 release(midi,fast=false){
  const voice=this.voices.get(midi);if(!voice)return;this.voices.delete(midi);
  const now=this.context.currentTime,tail=fast?.035:.13;
  for(const {osc,gain} of voice){
   const g=gain.gain;
   if(g.cancelAndHoldAtTime)g.cancelAndHoldAtTime(now);
   else{g.cancelScheduledValues(now);g.setValueAtTime(Math.max(.00001,g.value),now)}
   g.setTargetAtTime(.00001,now,tail/5);osc.stop(now+tail+.025);
  }
 }
 strike(midi,v){
  if(!this.enabled||!Number.isInteger(midi)||midi<21||midi>108)return;
  this.release(midi,true);
  const ctx=this.context,now=ctx.currentTime,f=midiFrequency(midi),loud=(v/127)**.72;
  const decay=clamp(1.6-0.012*(midi-60),.45,2);
  const partials=[1,.43,.19,.10,.055,.028],voice=[];
  for(let i=0;i<partials.length;i++){
   const hz=f*(i+1)*Math.sqrt(1+.00024*i*i);
   if(hz>=ctx.sampleRate*.46)continue;
   const osc=ctx.createOscillator(),gain=ctx.createGain(),g=gain.gain;
   const peak=.36*loud*partials[i]*(i===0?1:.25+.75*v/127);
   osc.frequency.value=hz;osc.type='sine';
   g.setValueAtTime(.00001,now);g.linearRampToValueAtTime(peak,now+.004);
   g.setTargetAtTime(.00001,now+.004,decay/(1+i*.60));
   osc.connect(gain);gain.connect(this.master);osc.start(now);
   voice.push({osc,gain});
   osc.onended=()=>{osc.disconnect();gain.disconnect()};
  }
  this.voices.set(midi,voice);
 }
 consume(e){
  if(!this.enabled)return;
  if(e.type==='note_on'||e.type==='key_on')this.strike(e.midi,strikeVelocity(e));
  else if(e.type==='note_off'||e.type==='key_off')this.release(e.midi);
 }
}
