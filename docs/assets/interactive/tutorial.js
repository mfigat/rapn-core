'use strict';
(() => {
const $ = id => document.getElementById(id);
const compare = new URLSearchParams(location.search).get('lesson') === 'architectures';
let data, index = 0, stage = 0, shown = 1, timer = null, highlighted = null;
const names = {battery:'Battery', solar:'Solar-assisted', rtg:'RTG-assisted'};
const missionSteps = [
 ['Meet the mission','A robot drives to a sample, collects it, and returns to base. Click the round places and rectangular actions. A dot is a token; a highlighted action is currently executing.','network'],
 ['Follow one execution','Press Play or Next time step. Inputs are consumed when an action starts; the output token appears when it completes. Replay runs at a presentation speed, not real time.','play'],
 ['Watch the battery','Energy falls while an action runs. The chart and meter show actual recorded markings, not a separate JavaScript simulation. A full mission consumes 14 energy units.','energy-chart'],
 ['Will the robot return?','Choose the 10-unit battery, then play to the end. Return requires a reservation of 6 units, but only 2 remain after collection. It cannot start; this is a resource-blocked mission, not an integration error.','battery'],
 ['Take the model with you','Switch back to 18 units and compare. Download this model or the complete bundle below. The commands under this lab run the same YAML with RAPN Core.','model-link']
];
const architectureSteps = [
 ['Choose your initial favourite','Pick an architecture before inspecting all results. These simplified teaching designs compare a one-sample mission under stated assumptions; they do not reproduce the RA-L case study.','prediction'],
 ['Define “better”','Select success, delivered samples or time of successful missions. A short failed mission must not be interpreted as fast delivery. With one sample, delivery and success contain the same information.','metric'],
 ['One trial is not a reliability estimate','Inspect the first recorded trial for each architecture. A single success or failure cannot determine its underlying probability. The table below exposes the individual outcomes.','cards'],
 ['Reveal repeated trials','Show the next 10 trials, then all 50. The success estimates and pointwise 95% Wilson intervals update using only the visible records. No new simulation is launched.','reveal'],
 ['Compare complete designs','Inspect success and successful completion time. Solar is slower by construction in this example. We have changed both net drain and duration, so this is not an isolated power-source effect.','metric'],
 ['Change the battery assumption','Switch from 10 to 18 units. Battery becomes feasible; energy alone no longer prevents return. Overlapping intervals do not establish equivalence, and these intervals are not tests of differences.','capacity'],
 ['Reproduce the experiment','Download the bundle. Six MC configurations each contain 50 seeded runs. Run them locally or modify a model. Review the source hash and assumptions before drawing engineering conclusions.','provenance']
];
function stop(){if(timer!==null)clearInterval(timer);timer=null;$('play').textContent='Play';}
function showStage(){
 if(highlighted)highlighted.classList.remove('focus');
 const steps=compare?architectureSteps:missionSteps, [title,text,target]=steps[stage];
 $('step-count').textContent=`${compare?'ARCHITECTURE LAB':'FIRST MISSION'} / ${stage+1} OF ${steps.length}`;
 $('step-title').textContent=title;$('step-text').textContent=text;
 $('back').disabled=stage===0;$('next').textContent=stage===steps.length-1?'Start guide again':'Next';
 highlighted=$(target);highlighted.classList.add('focus');
}
function node(name,action,help){const button=document.createElement('button');button.type='button';button.className=`node ${action?'action':'place'}`;button.dataset.name=name;button.dataset.kind=action?'action':'place';const label=document.createElement('span');label.textContent=name;button.append(label);const token=document.createElement('span');token.className='token';button.append(token);button.addEventListener('click',()=>{$('node-help').textContent=help;});return button;}
function setupNetwork(){const spec=[['Ready',false,'Ready: the robot is at base and can start the mission.'],['Drive',true,'Drive: reserves 6 energy units and consumes them over 3 seconds.'],['AtSample',false,'AtSample: the outbound drive has completed.'],['Collect',true,'Collect: takes 2 seconds and consumes 2 energy units.'],['Collected',false,'Collected: a sample is on board, but has not been delivered.'],['Return',true,'Return: requires 6 available energy units before starting.'],['Delivered',false,'Delivered: the robot returned with its sample. The mission succeeded.']];spec.forEach((s,i)=>{if(i){const a=document.createElement('span');a.className='arrow';a.textContent='→';a.setAttribute('aria-hidden','true');$('network').append(a);}$('network').append(node(...s));});}
function chart(frames){
 const maxTime=8,maxEnergy=18,x=t=>45+t/maxTime*565,y=e=>125-e/maxEnergy*95;
 const points=frames.slice(0,index+1).map(f=>`${x(f.time)},${y(f.marking.energy)}`).join(' ');
 $('energy-chart').innerHTML=`<g fill="none" stroke="currentColor" opacity=".25"><path d="M45 25V125H610"/><path d="M45 72H610"/></g><g fill="currentColor" font-size="12"><text x="8" y="33">18</text><text x="18" y="129">0</text><text x="45" y="147">0 s</text><text x="588" y="147">8 s</text><text x="50" y="18">Energy units / simulated time</text></g><polyline points="${points}" fill="none" stroke="var(--accent)" stroke-width="3"/><circle cx="${x(frames[index].time)}" cy="${y(frames[index].marking.energy)}" r="5" fill="var(--accent)"/>`;
}
function renderMission(){const frames=data.replays[$('battery').value], f=frames[index], end=index===frames.length-1;
 $('frame').max=frames.length-1;$('frame').value=index;$('frame').setAttribute('aria-valuetext',`${f.time.toFixed(1)} simulated seconds`);
 $('energy').textContent=f.marking.energy.toFixed(1);$('time').textContent=`${f.time.toFixed(1)} s`;$('samples').textContent=`${f.marking.Delivered} / 1`;
 $('battery-meter').max=Number($('battery').value);$('battery-meter').value=f.marking.energy;
 document.querySelectorAll('.node').forEach(n=>{const active=n.dataset.kind==='action'&&f.active.includes(n.dataset.name);n.classList.toggle('active',active);n.querySelector('.token').textContent=n.dataset.kind==='place'?(f.marking[n.dataset.name]?'●':'○'):(active?'▶':'');n.setAttribute('aria-label',`${n.dataset.name}: ${n.dataset.kind==='place'?f.marking[n.dataset.name]+' tokens':active?'active':'inactive'}`);});
 $('model-link').href=`models/mission-${$('battery').value}.yaml`;
 $('outcome').textContent=end?(f.marking.Delivered?'Mission completed: one sample delivered. Energy remained within its limits.':'Return is blocked: 2 energy units remain, but its full action requires 6. The sample is collected, not delivered.'):'Follow the tokens and watch the active action.';
 $('tick').disabled=end;if(end)stop();chart(frames);
}
function wilson(k,n){const z=1.959963984540054,p=k/n,d=1+z*z/n,c=(p+z*z/(2*n))/d,h=z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d;return [k===0?0:c-h,k===n?1:c+h];}
function renderComparison(){
 const capacity=$('capacity').value,metric=$('metric').value;$('cards').replaceChildren();
 Object.entries(names).forEach(([key,name])=>{
 const rows=data.experiments[`${key}-${capacity}`].slice(0,shown),success=rows.filter(r=>r.status==='completed'), rate=success.length/rows.length,ci=wilson(success.length,rows.length), meanTime=success.length?success.reduce((a,r)=>a+r.time,0)/success.length:null,delivered=rows.reduce((a,r)=>a+r.delivered,0)/rows.length;
 const card=document.createElement('article');card.className='card';const h=document.createElement('h2');h.textContent=name;card.append(h);
 const value=document.createElement('div');value.className='big';value.textContent=metric==='time'?(meanTime===null?'N/A':meanTime.toFixed(1)+' s'):metric==='delivered'?delivered.toFixed(2)+' / 1':(rate*100).toFixed(0)+'%';card.append(value);
 const bar=document.createElement('div');bar.className='bar';bar.setAttribute('aria-hidden','true');const fill=document.createElement('span');fill.style.width=`${metric==='time'?(meanTime||0)/12*100:metric==='delivered'?delivered*100:rate*100}%`;bar.append(fill);card.append(bar);
 const detail=document.createElement('p');detail.textContent=`${success.length}/${rows.length} succeeded · 95% Wilson: ${(ci[0]*100).toFixed(1)}–${(ci[1]*100).toFixed(1)}%`;card.append(detail);
 const sub=document.createElement('small');sub.textContent=metric==='time'?`Mean among ${success.length} successful missions only. Common bar scale: 0–12 s.`:'Common bar scale: 0–100% (0–1 sample).';card.append(sub);$('cards').append(card);
 });
 $('count').textContent=`${shown} of 50 recorded trials per architecture`;$('reveal').disabled=shown===50;$('all').disabled=shown===50;
 $('comparison').textContent=shown<10?'Too few trials for a firm conclusion. Reveal more evidence before choosing.':`Your initial choice: ${$('prediction').value}. These estimates are conditional on this ${capacity}-unit battery and the stated illustrative assumptions, not a universal architecture ranking.`;
 $('records').replaceChildren();data.experiments[`${$('records-design').value}-${capacity}`].slice(0,shown).forEach(r=>{const tr=document.createElement('tr');[r.run_id+1,r.status==='terminated'?'Blocked (no enabled action)':r.status,r.time.toFixed(1),r.delivered,r.energy.toFixed(1)].forEach(v=>{const td=document.createElement('td');td.textContent=v;tr.append(td);});$('records').append(tr);});
}
async function init(){try{const response=await fetch('data.json');if(!response.ok)throw Error('data request failed');data=await response.json();
 $('title').textContent=compare?'Which architecture should you choose?':'Will your robot finish the mission?';document.title=$('title').textContent+' · RAPN';$('subtitle').textContent=compare?'Seven steps from a single outcome to a qualified design comparison.':'Five minutes. One sample. A battery that changes what is possible.';
 $(compare?'architectures':'mission').hidden=false;
 $('provenance').textContent=`Generated by RAPN Core ${data.core_version}; base seed ${data.seed}. Python source SHA-256: ${data.core_python_sha256}. Input hashes and run seeds are included in the download.`;
 setupNetwork();renderMission();renderComparison();showStage();
 $('back').onclick=()=>{stage=Math.max(0,stage-1);showStage();};$('next').onclick=()=>{stage=(stage+1)%(compare?architectureSteps:missionSteps).length;showStage();};
 $('battery').onchange=()=>{stop();index=0;renderMission();};$('frame').oninput=()=>{stop();index=Number($('frame').value);renderMission();};$('tick').onclick=()=>{stop();index=Math.min(index+1,data.replays[$('battery').value].length-1);renderMission();};$('reset').onclick=()=>{stop();index=0;renderMission();};
 $('play').onclick=()=>{if(timer!==null){stop();return;}if(index===data.replays[$('battery').value].length-1)index=0;$('play').textContent='Pause';timer=setInterval(()=>{index++;renderMission();},450);renderMission();};
 ['capacity','metric','prediction','records-design'].forEach(id=>{$(id).onchange=renderComparison;});$('reveal').onclick=()=>{shown=Math.min(50,shown+10);renderComparison();};$('all').onclick=()=>{shown=50;renderComparison();};$('restart').onclick=()=>{shown=1;renderComparison();};
 document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});window.addEventListener('pagehide',stop);
 }catch(error){$('error').hidden=false;$('error').textContent='The recorded data could not be loaded. Open this tutorial through the local documentation server or GitHub Pages, then reload. The downloadable YAML models remain available.';console.error(error);}}
init();
})();
