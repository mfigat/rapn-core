/* Dependency-free controller tests with a DOM test double, not browser rendering tests.
   Run: node tests/js/test_interactive_tutorials.cjs */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assets = path.resolve(__dirname, '../../docs/assets/interactive');
const html = fs.readFileSync(path.join(assets, 'index.html'), 'utf8');
const script = fs.readFileSync(path.join(assets, 'tutorial.js'), 'utf8');
const data = JSON.parse(fs.readFileSync(path.join(assets, 'data.json'), 'utf8'));
async function mount(search = '', failFetch = false) {
  const elements = [];
  class Element {
    constructor() {
      this.children = []; this.dataset = {}; this.style = {}; this.attributes = {};
      this.textContent = ''; this.value = ''; this.hidden = false;
      const classes = new Set();
      this.classList = {add:c=>classes.add(c), remove:c=>classes.delete(c),
        toggle:(c,on)=>on?classes.add(c):classes.delete(c), contains:c=>classes.has(c)};
      elements.push(this);
    }
    closest() {return null;}
    after(element) {this.followingElement = element;}
    scrollIntoView() {}
    append(...children) {this.children.push(...children);}
    replaceChildren(...children) {this.children = children;}
    setAttribute(k,v) {this.attributes[k] = v;}
    addEventListener(event, fn) {this['on'+event] = fn;}
    querySelector(selector) {return this.children.find(c=>'.'+c.className===selector);}
  }
  const ids = {};
  for (const match of html.matchAll(/<[^>]+\bid="([^"]+)"[^>]*>/g)) {
    const e = ids[match[1]] = new Element(); e.hidden = /\bhidden\b/.test(match[0]);
  }
  for (const [id,value] of Object.entries({battery:'50',drain:'standard',speed:'1',delta:'0.5',capacity:'100','sample-goal':'1',metric:'success',prediction:'Battery','records-design':'battery'})) ids[id].value=value;
  const intervals = new Map(); let timerId = 0;
  const context = {URLSearchParams, location:{search}, console, document:{
    getElementById:id=>ids[id], createElement:()=>new Element(),
    querySelectorAll:()=>elements.filter(e=>e.className?.startsWith('node ')),
    addEventListener(){}
  },window:{addEventListener(){}},
  fetch:async()=>({ok:!failFetch,json:async()=>data}),
  setInterval:fn=>{intervals.set(++timerId,fn);return timerId;},
  clearInterval:id=>intervals.delete(id)};
  vm.runInNewContext(script,context);
  await new Promise(resolve=>setImmediate(resolve));
  return {ids,intervals};
}
(async()=>{
  const {ids,intervals}=await mount();
  assert.equal(ids.error.hidden,true);
  assert.equal(ids.mission.hidden,false);
  assert.equal(ids.architectures.hidden,true);
  assert.equal(ids.energy.textContent,'50.0');
  assert.equal(ids.execution.hidden,true); assert.equal(ids.coach.hidden,true);
  assert.equal(ids.explanation.hidden,false);
  ids['intro-next'].onclick(); ids['intro-next'].onclick(); ids['intro-next'].onclick();
  assert.equal(ids.execution.hidden,false);assert.equal(ids.explanation.hidden,true);
  assert.equal(ids.coach.hidden,false);
  ids.play.onclick(); assert.equal(intervals.size,1);
  for(let i=0;i<60 && intervals.size;i++) [...intervals.values()][0]();
  assert.equal(intervals.size,0);
  assert.equal(ids.time.textContent,'25.0 s');
  assert.equal(ids.energy.textContent,'5.0');
  assert.equal(ids.samples.textContent,'1 / 1');
  assert.equal(ids.tick.disabled,true);
  ids.battery.value='30';ids.battery.onchange();
  assert.equal(ids.energy.textContent,'30.0');
  ids.frame.value=String(data.replays['mission-30-standard-dt0p5'].frames.length-1);ids.frame.oninput();
  assert.match(ids.outcome.textContent,/Return is blocked/);
  assert.equal(ids.samples.textContent,'0 / 1');
  assert.equal(ids['model-link'].href,'models/mission-30-standard-dt0p5.yaml');
  ids.reset.onclick();ids.tick.onclick();assert.equal(ids.time.textContent,'0.5 s');
  for(let i=0;i<6;i++)ids.next.onclick();
  assert.match(ids['step-count'].textContent,/1 OF 6/);
  assert.match(ids.network.innerHTML,/Energy/);
  assert.match(ids['action-chart'].innerHTML,/Drive/);
  assert.match(ids['mission-scene'].innerHTML,/Battery|units/);
  ids['coach-next'].onclick(); assert.match(ids['step-count'].textContent,/2 OF 6/);
  assert.equal(ids.tick.classList.contains('focus'),true);
  ids['coach-back'].onclick(); assert.match(ids['step-count'].textContent,/1 OF 6/);
  ids.hints.onclick(); assert.equal(ids.coach.hidden,true);
  ids.hints.onclick(); assert.equal(ids.coach.hidden,false);
  ids.battery.value='50'; ids.battery.onchange();
  ids.drain.value='quadratic'; ids.drain.onchange();
  ids.delta.value='0.1'; ids.delta.onchange();
  assert.equal(ids.frame.max,250);
  ids.tick.onclick(); assert.equal(ids.time.textContent,'0.1 s');
  assert.equal(ids.remaining.textContent,'9.9 s left');
  ids.frame.value='250'; ids.frame.oninput();
  assert.equal(ids.samples.textContent,'1 / 1');
  assert.equal(ids.energy.textContent,'5.0');
  ids.play.onclick(); assert.equal(intervals.size,1);
  ids.delta.value='0.05';ids.delta.onchange();
  assert.equal(intervals.size,0); assert.equal(ids.time.textContent,'0.00 s');
  assert.equal(ids.frame.max,500);
  ids.tick.onclick(); assert.equal(ids.time.textContent,'0.05 s');
  assert.equal(ids.remaining.textContent,'9.95 s left');
  ids.speed.value='2'; ids.speed.onchange();
  assert.equal(ids.frame.max,200);
  ids.frame.value='200';ids.frame.oninput();
  assert.equal(ids.time.textContent,'10.00 s');assert.equal(ids.energy.textContent,'20.0');
  assert.equal(ids.samples.textContent,'0 / 1');
  assert.match(ids['action-chart'].innerHTML,/15.0 s/);
  assert.equal(ids['model-link'].href,'models/mission-50-quadratic-v2-dt0p05.yaml');
  ids.speed.value='0.5';ids.speed.onchange();
  assert.equal(ids['model-link'].href,'models/mission-50-quadratic-v0p5-dt0p05.yaml');
  assert.match(ids['action-chart'].innerHTML,/45.0 s/);
  ids.play.onclick();assert.equal(intervals.size,1);
  ids['explain-tab'].onclick();assert.equal(intervals.size,0);
  assert.equal(ids.execution.hidden,true);assert.equal(ids.coach.hidden,true);
  ids['execute-tab'].onclick();assert.equal(ids.execution.hidden,false);
  for(const [name,x,y] of [['Drive',249,103.775],['Collect',450,118],['Return',651,103.775]]) {
    assert.ok(ids.network.innerHTML.includes(`data-resource-edge="${name}" d="M450 216L${x} ${y}"`));
  }
  ids.battery.value='100';ids.battery.onchange();ids.drain.value='standard';ids.drain.onchange();
  ids.delta.value='0.5';ids.delta.onchange();ids['sample-goal'].value='5';ids['sample-goal'].onchange();
  const multi=data.replays['mission-100-standard-n5-dt0p5'];
  ids.frame.value=String(multi.frames.length-1);ids.frame.oninput();
  assert.equal(ids.samples.textContent,`${multi.frames.at(-1).marking.Delivered} / 5`);
  assert.ok(multi.frames.at(-1).marking.Delivered>=2);
  assert.match(ids['energy-chart'].innerHTML,/>100</);
  assert.equal(ids['return-link'].href,'../../tutorials/09-interactive-mission/');
  const c=(await mount('?lesson=architectures')).ids;
  assert.equal(c.architectures.hidden,false);assert.equal(c.coach.hidden,false);
  assert.equal(c.records.children.length,20);
  c.all.onclick();assert.equal(c.cards.children.length,3);assert.equal(c.records.children.length,100);
  for (const [i,name] of ['battery','solar','rtg'].entries()) {
    const rows=data.experiments[`${name}-100`];
    const success=rows.filter(r=>r.status==='completed').length;
    assert.equal(c.cards.children[i].children[1].textContent,success+'%');
  }
  c.metric.value='delivered';c.metric.onchange();
  const expected=data.experiments['battery-100'].reduce((sum,r)=>sum+r.delivered,0)/100;
  assert.equal(c.cards.children[0].children[1].textContent,expected.toFixed(2)+' / 10');
  c.capacity.value='200';c.capacity.onchange();
  c.restart.onclick();assert.equal(c.records.children.length,20);
  c.reveal.onclick();assert.equal(c.records.children.length,30);
  c['coach-next'].onclick();assert.match(c['step-count'].textContent,/2 OF 7/);
  c['coach-back'].onclick();
  for(let i=0;i<7;i++)c.next.onclick();assert.match(c['step-count'].textContent,/1 OF 7/);
  const failed=(await mount('',true)).ids;
  assert.equal(failed.error.hidden,false);assert.match(failed.error.textContent,/could not be loaded/);
  console.log('PASS: replay, playback stop, battery switch, scrub/reset, guide navigation, MC metrics, trial reveal and fetch failure. DOM test double only; rendering not tested.');
})().catch(error=>{console.error(error);process.exitCode=1;});
