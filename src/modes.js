'use strict';
// Pure mode logic; no Windows/Frida dependency.
const COLORS = {
  blue:[0x02,0x03], green:[0x10,0x1c], cyan:[0x12,0x1f], lime:[0x30,0x5c],
  red:[0x40,0x60], fuchsia:[0x42,0x63], orange:[0x4c,0x74], yellow:[0x50,0x7c],
  white:[0x52,0x7f]
};
class Modes {
  constructor(cfg, write, log, clock) {
    this.cfg=cfg; this.write=write; this.log=log; this.clock=clock;
    this.enabled=cfg.enabled!==false;
    this.decks=Array.from({length:2},()=>({shift:false,held:null,active:null,cache:new Map(),dirty:new Set(),presses:new Map(),padEvents:new Map()}));
  }
  output(status,n,v) {
    if ((status!==0x96 && status!==0x97 && status!==0x86 && status!==0x87)||n>127) return false;
    const s=this.decks[(status&15)-6];
    s.cache.set(n,(status&0xf0)===0x80?0:v);
    if (s.active!==null) {s.dirty.add(n);return true;}
    return false;
  }
  paint(d) {
    const s=this.decks[d]; if(s.active===null)return;
    const mode=s.active, bank=(mode-9)*16;
    const padColors=this.cfg.pad_colors?.[d+1]?.[mode];
    const messages=[]; let failed=0;
    for(let i=0;i<8;i++) {
      const n=bank+i; s.dirty.add(n);
      const colors=COLORS[padColors?.[i] ?? this.cfg.colors[mode]];
      const v=colors[(this.cfg.demo&&i===0)||this.cfg.bindings[d+1][mode][i]?1:0];
      messages.push([0x96+d,n,v]);
      if(!this.cfg.external_led && !this.write(0x96+d,n,v)) failed++;
    }
    this.log({event:"LED_PAINT",deck:d+1,mode,messages,failed,external:!!this.cfg.external_led});
  }
  leave(d) {
    const s=this.decks[d];if(s.active===null)return;
    s.active=null;
    let missing=0, failed=0;
    for(const n of s.dirty) {
      if(s.cache.has(n)) {if(!this.write(0x96+d,n,s.cache.get(n)))failed++;}
      else missing++;
    }
    s.dirty.clear();this.log({event:'ORIGINAL',deck:d+1,missing,failed});
  }
  original() {
    for(let d=0;d<2;d++){
      this.decks[d].held=null;
      this.leave(d);
    }
  }
  update(bindings,enabled,banks,version,holdSeconds,padColors) {
    if(!enabled)this.original();
    this.enabled=enabled;
    if(version!==undefined)this.cfg.version=version;
    if(holdSeconds!=null)this.cfg.hold_seconds=holdSeconds;
    if(padColors)this.cfg.pad_colors=padColors;
    if(banks){
      this.cfg.banks=banks;
      for(let d=0;d<2;d++){
        const mode=this.decks[d].active;
        if(mode!==null&&!banks[d+1][mode])this.leave(d);
      }
    }
    if(bindings)this.cfg.bindings=bindings;
    if(bindings||padColors)for(let d=0;d<2;d++)this.paint(d);
  }
  tick(now=this.clock()) {
    for(let d=0;d<2;d++) {
      const s=this.decks[d],h=s.held;
      if(this.enabled&&h&&!h.fired&&!h.shift&&now-h.time>=this.cfg.hold_seconds*1000){
        h.fired=true;
        const mode=h.note-6;
        if(this.cfg.banks&&!this.cfg.banks[d+1][mode])continue;
        const bank=(h.note-15)*16;
        if(!Array.from({length:8},(_,i)=>s.cache.has(bank+i)).every(Boolean)) {
          this.log({event:'CACHE_NOT_READY',deck:d+1,bank:bank/16+1});continue;
        }
        s.active=mode;this.paint(d);this.log({event:'CUSTOM',deck:d+1,mode:s.active});
      }
    }
  }
  input(status,n,v,now=this.clock()) {
    if((status&0xf0)!==0x90&&(status&0xf0)!==0x80)return false;
    const on=(status&0xf0)===0x90&&v>0, ch=status&15;
    if(ch===1||ch===2){
      const d=ch-1,s=this.decks[d];
      if(n===4){s.shift=on;if(on){if(s.held)s.held.shift=true;this.leave(d);}}
      else if(n>=15&&n<=22){
        if(on){if(s.held&&s.held.note===n)return false;this.leave(d);if(this.enabled)s.held={note:n,time:now,shift:s.shift||n>=19,fired:false};}
        else if(s.held&&s.held.note===n){this.tick(now);const h=s.held;s.held=null;if(h.fired&&s.active!==null)this.paint(d);}
      }
      return false;
    }
    this.tick(now);
    if((ch===6||ch===7)&&n<=127){
      const d=ch-6,s=this.decks[d];
      if(on){
        const first=!s.presses.has(n);
        if(first)s.presses.set(n,s.active!==null);
        const block=s.presses.get(n);
        if(block&&first){
          if(!this.cfg.report_pads)this.log({event:'PAD_BLOCK',deck:d+1,mode:s.active,pad:n%8+1,hex:n});
          if(s.active!==null){
            const index=n-(s.active-9)*16;
            if(index>=0&&index<8){
              if(this.cfg.report_pads){
                const pad={deck:d+1,mode:s.active,pad:index+1,version:this.cfg.version};
                s.padEvents.set(n,pad);
                this.log({event:'PAD',...pad,down:true,velocity:v});
              }else{
                const action=this.cfg.bindings[d+1][s.active][index];
                if(action)this.log({event:'ACTION',deck:d+1,mode:s.active,pad:index+1,action});
              }
            }
          }
        }
        return block;
      }
      const block=s.presses.has(n)?s.presses.get(n):s.active!==null;
      const pad=s.padEvents.get(n);
      if(pad){
        s.padEvents.delete(n);
        this.log({event:'PAD',...pad,down:false,velocity:v});
      }
      s.presses.delete(n);return block;
    }
    return false;
  }
  reset(restore=true){for(let d=0;d<2;d++){const s=this.decks[d];if(restore)this.leave(d);s.active=null;s.held=null;s.shift=false;s.cache.clear();s.dirty.clear();s.presses.clear();s.padEvents.clear();}}
  status(){return this.decks.map(s=>({active:s.active,cached:s.cache.size}));}
}
if(typeof module!=='undefined') module.exports={Modes,COLORS};
