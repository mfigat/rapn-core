"use strict";
(() => {
const $ = id => document.getElementById(id);
const compare = new URLSearchParams(location.search).get("lesson") === "architectures";
let data, index = 0, stage = 0, shown = 20, timer = null, highlighted = null, hints = true, introIndex = 0, executing = false;
const names = {battery:"Battery", solar:"Solar-assisted", rtg:"RTG-assisted"};
const missionSteps = [
 ["Watch all three views", "Press Play. The rover, RAPN net and both charts use the same recorded clock. Pause to inspect any state.", "play"],
 ["Inspect one step", "Reset, then choose Next time step. Try Δt = 0.5, 0.1 and 0.05 s. A finer step adds observations. It does not slow the model.", "tick"],
 ["Read the net", "Select a circle or rectangle. Task tokens show mission state. The separate Energy place feeds all three actions through the dashed links.", "net-section"],
 ["Connect time and energy", "Read the action bars alongside the battery curve. Steeper segments mean faster energy use. Dashed bar segments show time remaining in an admitted action.", "plots"],
 ["Change the energy model", "Try a 30-unit battery. Then choose the speed-dependent model and vary v: P = 1 + v², T = 10/v. Faster travel can cost more energy. Each change resets the recorded run.", "settings"],
 ["Take the model with you", "Expand the assumptions to see the selected budget and download its YAML. Return to the tutorial for commands that generate a model from your own speed.", "model-details"]
];
const introSlides = [
 ["A rover, a sample, a limited battery", "A lander has brought a rover to Mars. Its task is to bring one known sample back to base. How much energy must it carry? Landing and finding the sample are outside this first model.",
 '<path d="M50 180H710" class="route"/><g class="lander"><path d="M70 155L100 100H140L170 155ZM85 155L65 185M155 155L175 185"/></g><g class="rover"><path d="M215 170L225 140H275L285 170Z"/><circle cx="230" cy="183" r="11"/><circle cx="270" cy="183" r="11"/></g><path d="M610 180L615 150L640 140L660 173Z" class="carried-sample"/><text x="80" y="220">Lander / base</text><text x="225" y="220">Rover</text><text x="600" y="220">Known sample</text><text x="300" y="65">Drive out. Collect. Bring it home.</text>'],
 ["Three actions turn a plan into a mission", "Drive takes 10 s, Collect 5 s and Return 10 s in the standard model. Task places mark completed stages. An active transition tells us what the rover is doing now.",
 '<path d="M185 115H310M445 115H570" class="task-edge"/><g class="net-node"><rect x="55" y="75" width="130" height="80" rx="8"/><rect x="310" y="75" width="135" height="80" rx="8"/><rect x="570" y="75" width="140" height="80" rx="8"/><text x="120" y="108">Drive</text><text x="120" y="135">10 s</text><text x="377" y="108">Collect</text><text x="377" y="135">5 s</text><text x="640" y="108">Return</text><text x="640" y="135">10 s</text></g><text x="55" y="210">Ready</text><text x="285" y="210">AtSample</text><text x="465" y="210">Collected</text><text x="635" y="210">Delivered</text>'],
 ["Energy decides whether the plan can finish", "Driving spends 2 units/s. Collection spends 1 unit/s. The full standard mission needs 45 units. A 50-unit battery is enough. 30 units allows collection but blocks return. Next, explore the synchronized execution views. Hints will guide the controls.",
 '<text x="55" y="60">Drive: 20</text><text x="315" y="60">Collect: 5</text><text x="490" y="60">Return: 20</text><rect x="55" y="80" width="260" height="28" class="elapsed-bar"/><rect x="315" y="80" width="65" height="28" class="planned-bar"/><rect x="380" y="80" width="260" height="28" class="elapsed-bar"/><text x="55" y="155">50 units: complete the mission</text><text x="55" y="200">30 units: collect, then wait with 5 units left</text>']
];
function renderIntro(){
 const [title,text,figure]=introSlides[introIndex];
 $('intro-title').textContent=title;$('intro-text').textContent=text;
 $('intro-count').textContent=`MISSION EXPLANATION / ${introIndex+1} OF ${introSlides.length}`;
 $('intro-figure').innerHTML=`<svg viewBox="0 0 760 250" role="img" aria-label="${title}">${figure}</svg>`;
 $('intro-back').disabled=introIndex===0;$('intro-next').textContent=introIndex===introSlides.length-1?'Explore mission execution':'Next';
}
function showExecution(){
 executing=true;$('explanation').hidden=true;$('execution').hidden=false;$('execute-tab').disabled=false;
 $('explain-tab').setAttribute('aria-pressed','false');$('execute-tab').setAttribute('aria-pressed','true');showStage();
}
function showExplanation(){
 stop();executing=false;$('explanation').hidden=false;$('execution').hidden=true;
 $('explain-tab').setAttribute('aria-pressed','true');$('execute-tab').setAttribute('aria-pressed','false');showStage();renderIntro();
}
const architectureSteps = [
 ['Choose your initial favourite','Pick an architecture before inspecting all results. These simplified teaching designs compare a ten-sample mission under stated assumptions. They do not reproduce the RA-L case study.','prediction'],
 ['Define “better”','Select success, delivered samples or time of successful missions. A short failed mission must not be interpreted as fast delivery. Success requires ten samples. Mean delivered samples measures partial delivery too.','metric'],
 ['One trial is not a reliability estimate','Inspect the first 20 recorded trials for each architecture. A single success or failure cannot determine its underlying probability. The table below exposes the individual outcomes.','cards'],
 ['Reveal repeated trials','Show the next 10 trials, then all 100. The success estimates and pointwise 95% Wilson intervals update using only the visible records. No new simulation is launched.','reveal'],
 ['Compare complete designs','Inspect success and successful completion time. All designs use the same timing distribution. Net travel power differs under explicitly simplified assumptions.','metric'],
 ['Change the battery assumption','Switch from 100 to 200 units. Inspect the number of completed round trips as well as ten-sample success. Overlapping intervals do not establish equivalence, and these intervals are not tests of differences.','capacity'],
 ['Reproduce the experiment','Download the bundle. Six MC configurations each contain 100 seeded runs. Run them locally or modify a model. Review the source hash and assumptions before drawing engineering conclusions.','provenance']
];

function currentKey(){const speed=$('drain').value==='quadratic'?`-v${Number($('speed').value)}`:'';const count=Number($('sample-goal').value);return `mission-${$('battery').value}-${$('drain').value}${speed}${count===1?'':`-n${count}`}-dt${Number($('delta').value)}`.replace(/\./g, 'p');}
function timeText(value){return value.toFixed(config().delta_t<0.1?2:1);}

function recording(){return data.replays[currentKey()];}
function config(){return data.mission_cases[currentKey()];}
function stop(){if(timer!==null)clearInterval(timer);timer=null;$('play').textContent='Play';}
function showStage(scroll=false){
 if(highlighted)highlighted.classList.remove('focus');
 const steps=compare?architectureSteps:missionSteps, [title,text,target]=steps[stage];
 $('step-count').textContent=`${compare?'ARCHITECTURE LAB':'FIRST MISSION'} / ${stage+1} OF ${steps.length}`;
 $('step-title').textContent=title;$('step-text').textContent=text;
 $('back').disabled=stage===0;$('next').textContent=stage===steps.length-1?'Start guide again':'Next explanation';
 $('coach-back').disabled=stage===0;$('coach-next').textContent=stage===steps.length-1?'Start guide again':'Next hint';
 highlighted=$(target);$('coach').hidden=!hints||(!compare&&!executing);
 $('hints').textContent=hints?'Hide hints':'Show hints';$('hints').setAttribute('aria-pressed',String(hints));
 if(hints&&(compare||executing)){
  highlighted.classList.add('focus');
  const anchor=highlighted.closest('.toolbar')||highlighted;
  anchor.after($('coach'));
  $('coach-title').textContent=`Step ${stage+1}: ${title}`;$('coach-text').textContent=text;
  if(scroll)highlighted.scrollIntoView({behavior:'smooth',block:'center'});
 }
}
const positions={Ready:90,Drive:210,AtSample:330,Collect:450,Collected:570,Return:690,Delivered:810};
const help={Ready:'Ready: at the lander, before the mission starts.', AtSample:'AtSample: the drive has finished. The sample is still on the ground.', Collected:'Collected: the sample is on board. It has not yet been delivered.', Delivered:'Delivered: the rover returned to the lander with the sample.', energy:'Energy: real-valued battery energy. Rate links connect it to all actions. Reserving energy admits an action. Actual energy is spent during execution.'};
function explainNode(name){
 const c=config();
 $('node-help').textContent=help[name]||`${name}: duration ${c.durations[name]} s, consumption ${name==='Collect'?c.collect_rate:c.drive_rate} units/s. The full action must fit the remaining energy before it starts.`;
}
function network(f){
 const c=config();
 let svg='<defs><marker id="task-arrow" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="currentColor"/></marker></defs>';
 const keys=Object.keys(positions);
 keys.slice(0,-1).forEach((name,i)=>{svg+=`<path d="M${positions[name]+42} 82H${positions[keys[i+1]]-43}" class="task-edge" marker-end="url(#task-arrow)"/>`;});
 ['Drive','Collect','Return'].forEach(name=>{
  const x=positions[name],rate=name==='Collect'?c.collect_rate:c.drive_rate;
  const dx=450-x,dy=216-82,scale=Math.min(dx?39/Math.abs(dx):Infinity,36/dy);
  const edgeX=x+dx*scale,edgeY=82+dy*scale;
  svg+=`<path data-resource-edge="${name}" d="M450 216L${edgeX} ${edgeY}" class="resource-edge" marker-end="url(#task-arrow)"/><text x="${(450+x)/2+(name==='Collect'?60:0)}" y="157" class="rate-label">-${rate} units/s</text>`;
 });
 keys.forEach(name=>{
  const x=positions[name],action=name in c.durations,active=action&&f.active.includes(name),token=!action&&f.marking[name];
  svg+=`<g class="net-node ${active?'running':''}" data-node="${name}" tabindex="0" role="button" aria-label="${name}: ${action?(active?'running':'inactive'):`${f.marking[name]} tokens`}">`;
  svg+=action?`<rect x="${x-39}" y="46" width="78" height="72" rx="6"/>`:`<circle cx="${x}" cy="82" r="40"/>`;
  svg+=`<text x="${x}" y="${action?75:78}">${name}</text>`;
  if(token)svg+=`<text class="small-label" x="${x}" y="101">${token}</text>`;
  if(action)svg+=`<text x="${x}" y="98" class="small-label">${c.samples>1&&name!=='Collect'?'~':''}${c.durations[name]} s${active?' - active':''}</text>`;
  svg+='</g>';
 });
 svg+=`<g class="net-node resource-node" data-node="energy" tabindex="0" role="button" aria-label="Energy: ${f.marking.energy.toFixed(1)} units"><ellipse cx="450" cy="216" rx="73" ry="29"/><text x="450" y="209">Energy</text><text x="450" y="229" class="small-label">${f.marking.energy.toFixed(1)} / ${c.capacity} units</text></g>`;
 if(c.samples>1)svg+='<path d="M690 118V285H90V122" class="task-edge" marker-end="url(#task-arrow)"/><text x="220" y="278" class="small-label">Ready for next sample</text>';
 $('network').setAttribute('viewBox',c.samples>1?'0 0 900 315':'0 0 900 260');
 $('network').innerHTML=svg;
}
function scene(f,events){
 const c=config(),t=f.time;
 const cycle=[...events].reverse().find(e=>e.name==='Drive'&&e.start<=t);
 const progress=name=>{const e=cycle&&events.find(e=>e.name===name&&e.start>=cycle.start);return e?Math.max(0,Math.min(1,(t-e.start)/(e.end-e.start))):0;};
 const outbound=progress('Drive'),inbound=progress('Return'),x=130+480*outbound-480*inbound;
 const carrying=Boolean(f.marking.Collected||f.active.includes('Return'));
 const active=f.executing[0];
 const activity=active?({Drive:'Driving to sample',Collect:'Collecting sample',Return:'Driving to lander'})[active.name]:(f.marking.Delivered?'Waiting at lander':f.marking.Collected?'Waiting with sample':f.marking.AtSample?'At sample':'Ready to drive');
 const missionState=f.active.length?'Action in progress':Object.keys(positions).find(name=>!(name in c.durations)&&f.marking[name])||'Action in progress';
 $('mission-state').textContent=missionState;$('robot-state').textContent=activity;
 $('remaining').textContent=active?`${timeText(Math.max(0,active.duration-(t-active.start)))} s left`:'No active action';
 const rate=active?(active.name==='Collect'?c.collect_rate:c.drive_rate):0;
 $('mission-scene').innerHTML=`<title>Rover at ${activity.toLowerCase()}; battery ${f.marking.energy.toFixed(1)} units</title>
 <path d="M0 194Q120 177 250 194T510 190T760 194V250H0Z" class="terrain"/>
 <path d="M130 179H610" class="route"/>
 <g class="lander"><path d="M60 133L85 98H111L137 133ZM68 133L52 179M129 133L146 179M99 98V72M99 74L128 86"/><text x="96" y="220">Lander / base</text></g>
 <g class="sample" ${carrying?'opacity=".25"':''}><path d="M602 174L606 158L623 152L636 168L626 180Z"/><text x="620" y="220">Known sample</text></g>
 <g transform="translate(${x.toFixed(1)},0)" class="rover"><path d="M-34 160L-27 137H23L35 160Z"/><circle cx="-23" cy="172" r="11"/><circle cx="23" cy="172" r="11"/><path d="M5 137V111H18M5 117H-7"/>
 ${carrying?'<path class="carried-sample" d="M-13 137L-11 125L0 121L8 135Z"/>':''}
 <rect class="battery-outline" x="-42" y="48" width="84" height="23" rx="3"/><rect class="battery-fill" x="-39" y="51" width="${78*f.marking.energy/c.capacity}" height="17" rx="1"/>
 <text x="0" y="35">${f.marking.energy.toFixed(1)} / ${c.capacity} units</text><text x="0" y="91">${rate?`-${rate} units/s`:'Battery idle'}</text></g>
 <text x="380" y="235" class="scene-clock">Recorded time: ${timeText(t)} s</text>`;
}
function charts(f,frames,events){
 const horizon=Math.max(frames.at(-1).time,2*config().durations.Drive+5);
 const x=t=>100+t/horizon*620,y=e=>140-e/config().capacity*105;
 const labels=Array.from({length:6},(_,i)=>i*horizon/5).map(t=>`<text x="${x(t)}" y="165" class="axis-label">${t.toFixed(1)} s</text>`).join('');
 let points='';frames.slice(0,index+1).forEach((r,i)=>{if(i)points+=`${x(r.time)},${y(frames[i-1].marking.energy)} `;points+=`${x(r.time)},${y(r.marking.energy)} `;});
 $('energy-chart').innerHTML=`<path d="M100 25V140H720" class="chart-axis"/>${labels}<text x="10" y="20">Energy (units)</text><text x="60" y="38">${config().capacity}</text><text x="78" y="145">0</text><polyline points="${points}" class="energy-line"/>`;
 let bars='';['Drive','Collect','Return'].forEach((name,i)=>{
  const top=25+i*38;bars+=`<text x="8" y="${top+18}">${name}</text>`;
  events.filter(e=>e.name===name&&(e.start<f.time-1e-8||f.active.includes(name)&&e.start<=f.time)).forEach(e=>{
   const end=Math.min(f.time,e.end);bars+=`<rect x="${x(e.start)}" y="${top}" width="${x(e.end)-x(e.start)}" height="24" class="planned-bar"/><rect x="${x(e.start)}" y="${top}" width="${Math.max(0,x(end)-x(e.start))}" height="24" class="elapsed-bar"><title>${name}: ${e.start.toFixed(2)}–${e.end.toFixed(2)} s</title></rect>`;
  });
 });
 $('action-chart').innerHTML=`${bars}${labels}<path d="M${x(f.time)} 18V142" class="time-cursor"/>`;
}
function renderMission(){
 const {frames,events}=recording(),c=config(),f=frames[index],end=index===frames.length-1;
 $('frame').max=frames.length-1;$('frame').value=index;$('frame').setAttribute('aria-valuetext',`${timeText(f.time)} simulated seconds`);
 $('energy').textContent=f.marking.energy.toFixed(1);$('time').textContent=`${timeText(f.time)} s`;$('samples').textContent=`${f.marking.Delivered} / ${c.samples}`;
 $('battery-meter').max=c.capacity;$('battery-meter').value=f.marking.energy;$('battery-meter').textContent=f.marking.energy.toFixed(1);
 $('model-link').href=c.model;$('speed-control').hidden=c.profile!=='quadratic';$('speed').disabled=c.profile!=='quadratic';
 $('step-explanation').textContent=`Δt = ${c.delta_t} s: ${1/c.delta_t} recorded step${c.delta_t===1?'':'s'} per simulated second. Changing a setting resets playback and selects a separately computed RAPN recording. The single-sample examples are step-aligned. Random-duration repeated trips need a convergence check and may have different endpoints across steps.`;
 $('budget-explanation').textContent=`Nominal per-sample budget: Drive ${c.durations.Drive} s × ${c.drive_rate} + Collect 5 s × 1 + Return ${c.durations.Return} s × ${c.drive_rate} = ${2*c.durations.Drive*c.drive_rate+5} energy units. ${c.profile==='quadratic'?`Speed v = ${c.speed} m/s. Power P(v) = 1 + v². Each driving time = 10/v.`:'Constant drain: 2 units/s during each 10 s drive.'}`;
 const needed=f.marking.Collected?'Return':f.marking.AtSample?'Collect':'Drive';
 $('outcome').textContent=end?(f.marking.Delivered>=c.samples?`Mission completed at ${f.time.toFixed(1)} s: ${f.marking.Delivered} samples delivered, ${f.marking.energy.toFixed(1)} energy units left.`:`${needed} is blocked at ${f.time.toFixed(1)} s: ${f.marking.Delivered}/${c.samples} delivered, ${f.marking.energy.toFixed(1)} energy units remain. No feasible next action.`):'Press Play to watch the mission, or Next time step to inspect one recorded state.';
 $('tick').disabled=end;if(end)stop();network(f);scene(f,events);charts(f,frames,events);
}
function wilson(k,n){const z=1.959963984540054,p=k/n,d=1+z*z/n,c=(p+z*z/(2*n))/d,h=z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d;return [k===0?0:c-h,k===n?1:c+h];}
function renderComparison(){
 const capacity=$('capacity').value,metric=$('metric').value;$('cards').replaceChildren();
 Object.entries(names).forEach(([key,name])=>{
 const rows=data.experiments[`${key}-${capacity}`].slice(0,shown),success=rows.filter(r=>r.status==='completed'), rate=success.length/rows.length,ci=wilson(success.length,rows.length), meanTime=success.length?success.reduce((a,r)=>a+r.time,0)/success.length:null,delivered=rows.reduce((a,r)=>a+r.delivered,0)/rows.length;
 const card=document.createElement('article');card.className='card';const h=document.createElement('h2');h.textContent=name;card.append(h);
 const value=document.createElement('div');value.className='big';value.textContent=metric==='time'?(meanTime===null?'N/A':meanTime.toFixed(1)+' s'):metric==='delivered'?delivered.toFixed(2)+' / 10':(rate*100).toFixed(0)+'%';card.append(value);
 const bar=document.createElement('div');bar.className='bar';bar.setAttribute('aria-hidden','true');const fill=document.createElement('span');fill.style.width=`${metric==='time'?Math.min(100,(meanTime||0)/300*100):metric==='delivered'?delivered/10*100:rate*100}%`;bar.append(fill);card.append(bar);
 const detail=document.createElement('p');detail.textContent=`${success.length}/${rows.length} succeeded - 95% Wilson: ${(ci[0]*100).toFixed(1)}-${(ci[1]*100).toFixed(1)}%`;card.append(detail);
 const sub=document.createElement('small');sub.textContent=metric==='time'?`Mean among ${success.length} successful missions only. Common bar scale: 0-300 s.`:'Common bar scale: 0-100% (0-10 samples).';card.append(sub);$('cards').append(card);
 });
 $('count').textContent=`${shown} of 100 recorded trials per architecture`;$('reveal').disabled=shown===100;$('all').disabled=shown===100;
 $('comparison').textContent=shown<10?'Too few trials for a firm conclusion. Reveal more evidence before choosing.':`Your initial choice: ${$('prediction').value}. These estimates are conditional on this ${capacity}-unit battery and the stated illustrative assumptions, not a universal architecture ranking.`;
 $('records').replaceChildren();data.experiments[`${$('records-design').value}-${capacity}`].slice(0,shown).forEach(r=>{const tr=document.createElement('tr');[r.run_id+1,r.status==='terminated'?'Blocked (no enabled action)':r.status,r.time.toFixed(1),r.delivered,r.energy.toFixed(1)].forEach(v=>{const td=document.createElement('td');td.textContent=v;tr.append(td);});$('records').append(tr);});
}

async function init(){try{
 const response=await fetch('data.json');if(!response.ok)throw Error('data request failed');data=await response.json();
 $('title').textContent=compare?'Which architecture should you choose?':'Will your robot finish the mission?';document.title=$('title').textContent+' - RAPN';
 $('subtitle').textContent=compare?'Seven steps from partial delivery to a qualified design comparison.':'From a rover on Mars to an executable energy budget.';
 $(compare?'architectures':'mission').hidden=false;
 $('return-link').href=`../../tutorials/${compare?'10-interactive-architectures':'09-interactive-mission'}/`;
 $('provenance').textContent=`Generated by RAPN Core ${data.core_version}.`;
 $('architecture-guide').hidden=!compare;
 renderMission();renderComparison();renderIntro();showStage();
 $('intro-back').onclick=()=>{introIndex=Math.max(0,introIndex-1);renderIntro();};
 $('intro-next').onclick=()=>{if(introIndex<introSlides.length-1){introIndex++;renderIntro();}else showExecution();};
 $('explain-tab').onclick=showExplanation;$('execute-tab').onclick=showExecution;
 $('back').onclick=()=>{stage=Math.max(0,stage-1);showStage(true);};$('next').onclick=()=>{stage=(stage+1)%(compare?architectureSteps:missionSteps).length;showStage(true);};
 $('coach-back').onclick=$('back').onclick;$('coach-next').onclick=$('next').onclick;
 $('hints').onclick=()=>{hints=!hints;showStage();};
 ['battery','drain','delta','speed','sample-goal'].forEach(id=>{$(id).onchange=()=>{stop();index=0;renderMission();};});
 $('frame').oninput=()=>{stop();index=Number($('frame').value);renderMission();};
 $('tick').onclick=()=>{stop();index=Math.min(index+1,recording().frames.length-1);renderMission();};
 $('reset').onclick=()=>{stop();index=0;renderMission();};
 $('play').onclick=()=>{if(timer!==null){stop();return;}if(index===recording().frames.length-1)index=0;$('play').textContent='Pause';timer=setInterval(()=>{index++;renderMission();},config().delta_t*1000);renderMission();};
 $('network').onclick=e=>{const node=e.target.closest('[data-node]');if(node){stop();explainNode(node.dataset.node);}};
 $('network').onkeydown=e=>{if(e.key==='Enter'||e.key===' '){const node=e.target.closest('[data-node]');if(node){e.preventDefault();stop();explainNode(node.dataset.node);}}};
 ['capacity','metric','prediction','records-design'].forEach(id=>{$(id).onchange=renderComparison;});$('reveal').onclick=()=>{shown=Math.min(100,shown+10);renderComparison();};$('all').onclick=()=>{shown=100;renderComparison();};$('restart').onclick=()=>{shown=20;renderComparison();};
 document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});window.addEventListener('pagehide',stop);
}catch(error){$('error').hidden=false;$('error').textContent='The recorded data could not be loaded. Open this tutorial through the local documentation server or GitHub Pages, then reload. The downloadable YAML models remain available.';console.error(error);}}
init();
})();
