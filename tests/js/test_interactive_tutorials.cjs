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
  for (const [id,value] of Object.entries({battery:'18',capacity:'10',metric:'success',prediction:'Battery','records-design':'battery'})) ids[id].value=value;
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
  assert.equal(ids.energy.textContent,'18.0');
  ids.play.onclick(); assert.equal(intervals.size,1);
  for(let i=0;i<30 && intervals.size;i++) [...intervals.values()][0]();
  assert.equal(intervals.size,0);
  assert.equal(ids.time.textContent,'8.0 s');
  assert.equal(ids.energy.textContent,'4.0');
  assert.equal(ids.samples.textContent,'1 / 1');
  assert.equal(ids.tick.disabled,true);
  ids.battery.value='10';ids.battery.onchange();
  assert.equal(ids.energy.textContent,'10.0');
  ids.frame.value=String(data.replays['10'].length-1);ids.frame.oninput();
  assert.match(ids.outcome.textContent,/Return is blocked/);
  assert.equal(ids.samples.textContent,'0 / 1');
  assert.equal(ids['model-link'].href,'models/mission-10.yaml');
  ids.reset.onclick();ids.tick.onclick();assert.equal(ids.time.textContent,'0.5 s');
  for(let i=0;i<5;i++)ids.next.onclick();
  assert.match(ids['step-count'].textContent,/1 OF 5/);
  const c=(await mount('?lesson=architectures')).ids;
  assert.equal(c.architectures.hidden,false);
  c.all.onclick();assert.equal(c.cards.children.length,3);assert.equal(c.records.children.length,50);
  assert.equal(c.cards.children[0].children[1].textContent,'0%');
  assert.equal(c.cards.children[1].children[1].textContent,'78%');
  c.metric.value='time';c.metric.onchange();assert.equal(c.cards.children[0].children[1].textContent,'N/A');
  c.capacity.value='18';c.capacity.onchange();assert.equal(c.cards.children[0].children[1].textContent,'8.0 s');
  assert.equal(c.cards.children[1].children[1].textContent,'10.0 s');
  c.restart.onclick();assert.equal(c.records.children.length,1);
  c.reveal.onclick();assert.equal(c.records.children.length,11);
  for(let i=0;i<7;i++)c.next.onclick();assert.match(c['step-count'].textContent,/1 OF 7/);
  const failed=(await mount('',true)).ids;
  assert.equal(failed.error.hidden,false);assert.match(failed.error.textContent,/could not be loaded/);
  console.log('PASS: replay, playback stop, battery switch, scrub/reset, guide navigation, MC metrics, trial reveal and fetch failure. DOM test double only; rendering not tested.');
})().catch(error=>{console.error(error);process.exitCode=1;});
