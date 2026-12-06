const assert=require('node:assert/strict');
const {Modes,COLORS}=require('../src/modes.js');
const cfg=JSON.parse(JSON.stringify(require('../mappings/farben.json')));cfg.demo=true;
for(const deck of Object.values(cfg.bindings))for(const bank of Object.values(deck))bank.fill(null);
let sent=[],logs=[];const m=new Modes(cfg,(...a)=>{sent.push(a);return true;},x=>logs.push(x),()=>0);
for(let d=0;d<2;d++)for(let n=0;n<128;n++)assert.equal(m.output(0x96+d,n,0x24),false);
let t=1000;
for(let d=0;d<2;d++)for(let b=0;b<4;b++){
  const status=0x91+d,padstatus=0x96+d,n=15+b,base=b*16;
  assert.equal(m.input(status,n,127,t),false);
  m.tick(t+999);assert.equal(m.decks[d].active,null);
  m.tick(t+1000);assert.equal(m.decks[d].active,9+b);
  const [low,high]=COLORS[cfg.colors[9+b]];
  assert.deepEqual(sent.slice(-8),Array.from({length:8},(_,p)=>[padstatus,base+p,p===0?high:low]));
  assert.equal(m.input(status,n,0,t+1100),false);
  assert.equal(m.input(padstatus,base,127,t+1200),true);
  assert.equal(m.input(padstatus,base,0,t+1300),true);
  assert.equal(m.input(0x96+(1-d),0,127,t+1310),false);
  assert.equal(m.input(0x96+(1-d),0,0,t+1320),false);
  assert.equal(m.output(padstatus,base,0x60),true);
  assert.equal(m.output(padstatus,base+8,0x7f),true);
  assert.equal(m.input(status,n,127,t+1400),false);
  assert.equal(m.decks[d].active,null);
  assert.deepEqual(sent.slice(-9).find(x=>x[1]===base),[padstatus,base,0x60]);
  assert.deepEqual(sent.at(-1),[padstatus,base+8,0x7f]);
  assert.equal(m.input(status,n,0,t+1500),false);
  assert.equal(m.input(padstatus,base,127,t+1600),false);
  assert.equal(m.input(padstatus,base,0,t+1700),false);
  t+=3000;
}
// Held pad releases keep the same routing decision even during mode changes.
m.input(0x96,0,127,t);m.input(0x91,15,127,t+1);m.tick(t+1001);
assert.equal(m.input(0x96,0,0,t+1100),false);
assert.equal(m.input(0x96,1,127,t+1200),true);
m.input(0x91,15,0,t+1250);m.input(0x91,4,127,t+1300);
assert.equal(m.decks[0].active,null);assert.equal(m.input(0x96,1,0,t+1400),true);
m.input(0x91,19,127,t+1500);m.tick(t+3000);assert.equal(m.decks[0].active,null);
const empty=new Modes(cfg,()=>{throw Error('uncached LED must not be changed');},()=>{},()=>0);
empty.input(0x91,15,127,0);empty.tick(1000);assert.equal(empty.decks[0].active,null);
console.log('PASS: 8 Zusatzmodi, 1000 ms, Farben, Pad-Filter, Deck-Trennung, LED-Wiederherstellung, SHIFT, Press/Release, Cache-Schutz');
// Separate LED path must emit the correct packet batch without native writes.
const extcfg=JSON.parse(JSON.stringify(cfg)); extcfg.external_led=true;
const extWrites=[], extLogs=[];
const ext=new Modes(extcfg,(...a)=>{extWrites.push(a);return true;},x=>extLogs.push(x),()=>0);
for(let n=0;n<128;n++)ext.output(0x96,n,0x24);
ext.input(0x91,15,127,0);ext.tick(1000);
assert.equal(extWrites.length,0);
assert.deepEqual(extLogs.find(x=>x.event==='LED_PAINT').messages,Array.from({length:8},(_,p)=>[0x96,p,p===0?0x1c:0x10]));
ext.input(0x91,15,0,1100);
assert.equal(extLogs.filter(x=>x.event==='LED_PAINT').length,2);
assert.equal(ext.input(0x96,0,127,1200),true);
assert.equal(ext.input(0x96,0,0,1210),true);
ext.input(0x91,15,127,1300);
assert.equal(extWrites.length,8);
assert.equal(ext.input(0x96,0,127,1400),false);
console.log('PASS: separater LED-Ausgang, erneute Ausgabe beim Loslassen und Original-Rueckgabe');

const reverseCfg=require('../mappings/farben.json');reverseCfg.external_led=true;
const actions=[];const r=new Modes(reverseCfg,()=>true,x=>actions.push(x),()=>0);
for(let d=0;d<2;d++)for(let n=0;n<128;n++)r.output(0x96+d,n,0x24);
for(let d=0;d<2;d++){const b=10000*d;
 r.input(0x91+d,15,127,b);r.tick(b+1000);r.input(0x91+d,15,0,b+1100);
 assert.equal(r.input(0x96+d,0,127,b+1200),true);
 assert.equal(r.input(0x96+d,0,127,b+1201),true);
 assert.equal(r.input(0x96+d,0,0,b+1300),true);
 assert.equal(r.input(0x96+d,1,127,b+1400),true);r.input(0x96+d,1,0,b+1500);
 r.input(0x91+d,15,127,b+1600);r.input(0x91+d,15,0,b+1700);
 assert.equal(r.input(0x96+d,0,127,b+1800),false);r.input(0x96+d,0,0,b+1900);
}
assert.deepEqual(actions.filter(x=>x.event==='ACTION').map(x=>[x.deck,x.action,x.pad]),[[1,'reverse',1],[2,'reverse',1]]);
console.log('PASS: Reverse je Deck, genau einmal pro Tastendruck, keine Aktion im Originalmodus oder bei unbelegtem Pad');

const reportCfg=JSON.parse(JSON.stringify(cfg));
reportCfg.report_pads=true;
reportCfg.enabled=false;
reportCfg.banks={1:{9:true},2:{9:false}};
const reports=[];
const routing=new Modes(reportCfg,()=>true,x=>reports.push(x),()=>0);
for(let d=0;d<2;d++)for(let n=0;n<128;n++)routing.output(0x96+d,n,0x24);
routing.input(0x91,15,127,0);routing.tick(1000);
assert.equal(routing.input(0x96,0,60,1010),false);
routing.input(0x96,0,0,1020);
routing.input(0x91,15,0,1030);
routing.update(null,true);
routing.input(0x91,15,127,2000);routing.tick(3000);
routing.input(0x91,15,0,3010);
assert.equal(routing.input(0x96,0,61,3020),true);
routing.input(0x96,0,61,3030);
routing.update(null,false);
assert.equal(routing.input(0x86,0,23,3040),true);
assert.equal(routing.input(0x96,0,61,3050),false);
assert.deepEqual(reports.filter(e=>e.event==='PAD').map(e=>[e.deck,e.mode,e.pad,e.down,e.velocity]),
  [[1,9,1,true,61],[1,9,1,false,23]]);
console.log('PASS: MIDI-Pad-Ereignisse und Original-Rückfall bei deaktivierter Erweiterung');

const palette = {
  blue:[0x02,0x03], green:[0x10,0x1c], cyan:[0x12,0x1f], lime:[0x30,0x5c],
  red:[0x40,0x60], fuchsia:[0x42,0x63], orange:[0x4c,0x74], yellow:[0x50,0x7c], white:[0x52,0x7f]
};
assert.deepEqual(COLORS, palette);
const customCfg = structuredClone(reportCfg);
customCfg.demo = false;
const customWrites = [];
const custom = new Modes(customCfg, (...args) => { customWrites.push(args); return true; }, () => {}, () => 0);
for(let n=0;n<8;n++)custom.output(0x96,n,0x24);
const padColors = {1:{9:['cyan','fuchsia','lime','red','yellow','white','green','orange']}};
customCfg.bindings[1][9][0] = true;
custom.update(null,true,null,0,3,padColors);
custom.input(0x91,15,127,0);
custom.tick(2999);
assert.equal(custom.status()[0].active,null);
custom.tick(3000);
custom.input(0x91,15,0,3010);
assert.deepEqual(customWrites.slice(-8), padColors[1][9].map((color,index) => [0x96,index,palette[color][index===0?1:0]]));
padColors[1][9][0] = 'blue';
custom.update(null,true,null,0,0.5,padColors);
assert.deepEqual(customWrites.slice(-8)[0],[0x96,0,0x03]);
assert.equal(custom.status()[0].active,9);
custom.input(0x91,15,127,3100);
assert.deepEqual(customWrites.slice(-8),Array.from({length:8},(_,index)=>[0x96,index,0x24]));
custom.tick(3599);
assert.equal(custom.status()[0].active,null);
custom.tick(3600);
assert.equal(custom.status()[0].active,9);
console.log('PASS: Hercules-Farbwerte, Live-Farbwechsel, belegungsabhängige Helligkeit und Haltedauern 500/3000 ms');

// The MIDI hooks target the system implementation before WinMM's first call.
const fs=require('node:fs'),vm=require('node:vm');
const filterSource=fs.readFileSync(require.resolve('../src/modes.js'),'utf8')+'\n'+
  fs.readFileSync(require.resolve('../src/hooks.js'),'utf8');
const midiModule={name:'winmmbase.dll',getExportByName:name=>name};
function loadFilter(alreadyLoaded, replaceError) {
  const listeners=new Map(),replacements=new Map(),winEvents=[];
  const trampoline=()=>0;
  const context={
    Process:{
      findModuleByName(name){
        assert.equal(name,'winmmbase.dll');
        return alreadyLoaded ? midiModule : null;
      },
      getModuleByName(name){
        assert.equal(name,'kernel32.dll');
        return {path:'C:\\Windows\\System32\\kernel32.dll'};
      },
    },
    Module:{load(path){
      assert(!alreadyLoaded);
      assert.equal(path,'C:\\Windows\\System32\\winmmbase.dll');
      return midiModule;
    }},
    Interceptor:{
      attach(address,callbacks){
        listeners.set(address,callbacks);
        return {detach(){listeners.delete(address);}};
      },
      replace(address,callback){replacements.set(address.toString(),callback);},
      replaceFast(address,callback){
        assert.equal(address,'midiOutShortMsg');
        if(replaceError) throw Error(replaceError);
        replacements.set(address,callback);
        return trampoline;
      },
      revert(address){replacements.delete(address);},
      flush(){},
    },
    NativeFunction:function(address){return address===trampoline ? trampoline : ()=>0;},
    NativeCallback:function(callback){return callback;},
    Memory:{alloc(){return {add(){return this;},readUtf16String(){return 'DJControl Inpulse 500';}};}},
    rpc:{},send(event){winEvents.push(event);},ptr:String,setInterval(){return 1;},clearInterval(){},
  };
  vm.runInNewContext(filterSource,context);
  return {api:context.rpc.exports,listeners,replacements,winEvents};
}

for(const alreadyLoaded of [true,false]){
  const filter=loadFilter(alreadyLoaded,'native hook failed');
  const message=/INSTALL_ERROR.*winmmbase\.dll!midiOutShortMsg.*native hook failed/;
  assert.throws(()=>filter.api.configure(reportCfg),message);
  assert.throws(()=>filter.api.heartbeat(),message);
  assert.match(filter.winEvents.at(-1).detail,/winmmbase\.dll!midiOutShortMsg.*native hook failed/);
  filter.api.cleanup();
  assert.equal(filter.listeners.size,0);
}
const immediate=loadFilter(true);
assert.equal(immediate.api.configure(reportCfg),true);
assert.equal(immediate.listeners.size,4);
immediate.api.cleanup();

const {api,listeners,replacements,winEvents}=loadFilter(false);
assert.equal(listeners.size,0);
api.configure(reportCfg);
assert.equal(listeners.size,4);
const word=value=>({toUInt32:()=>value});
const address={isNull:()=>false,toString:()=>'input-callback'};
function midiOpen(filterListeners,kind,id){
  const listener=filterListeners.get('midi'+kind+'Open');
  const attempt={};
  const handle={isNull:()=>id===0,toString:()=>String(id)};
  listener.onEnter.call(attempt,[{isNull:()=>false,readPointer:()=>handle},word(0),address,word(0),word(0x30000)]);
  listener.onLeave.call(attempt,word(0));
}
midiOpen(listeners,'In',111);
midiOpen(listeners,'Out',222);
assert.equal(api.status().inputs,1);
assert.equal(api.status().outputs,1);
assert.equal(winEvents.filter(e=>e.event==='READY').length,1);
const closeListener=listeners.get('midiInClose');
const closeAttempt={};
closeListener.onEnter.call(closeAttempt,[111]);
closeListener.onLeave.call(closeAttempt,word(0));
assert.equal(winEvents.at(-1).event,'DISCONNECTED');
api.cleanup();
assert.equal(listeners.size,0);
assert.equal(replacements.size,0);
console.log('PASS: WinMM-Initialisierung, Fehlerdiagnose, Controller-Handles und Aufräumen in Frida-Simulation');

const running=loadFilter(true);
running.api.configure(reportCfg,true);
assert.equal(running.replacements.size,0);
midiOpen(running.listeners,'In',111);
assert(!running.replacements.has('midiOutShortMsg'));
assert.equal(running.api.status().outputs,0);
midiOpen(running.listeners,'Out',222);
assert(running.replacements.has('midiOutShortMsg'));
assert.equal(running.winEvents.at(-1).event,'READY');
running.api.cleanup();
assert.equal(running.replacements.size,0);

const invalidHandle=loadFilter(true);
invalidHandle.api.configure(reportCfg,true);
midiOpen(invalidHandle.listeners,'Out',0);
assert.equal(invalidHandle.api.status().outputs,0);
assert.throws(()=>invalidHandle.api.heartbeat(),/OPEN_ERROR.*empty handle/);
invalidHandle.api.cleanup();
console.log('PASS: Laufendes Serato, passive Port-Erfassung und Rückfall bei ungültigem Handle');
