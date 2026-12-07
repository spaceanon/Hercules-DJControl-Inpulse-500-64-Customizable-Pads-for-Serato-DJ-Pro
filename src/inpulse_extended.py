"""Inpulse Extended console diagnostics for Serato."""
import argparse
import json
from pathlib import Path
import sys
from serato_connection import SeratoConnection, find_serato

ROOT=Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--demo',action='store_true',help='Light pad 1 in unassigned banks for testing')
    p.add_argument('--native-led',action='store_true',help='Send LEDs through the WinMM trampoline')
    p.add_argument('--start-serato',action='store_true',help='Start Serato and load the MIDI filter before resuming it')
    p.add_argument('--serato-exe',help='Path to a custom Serato installation')
    args=p.parse_args()
    cfg=json.loads((ROOT/'farben.json').read_text(encoding='utf-8'))
    cfg['demo']=args.demo
    cfg['external_led']=not args.native_led
    if not 0.1 <= cfg['hold_seconds'] <= 10: raise ValueError('Invalid hold duration')
    for mode in ('9','10','11','12'):
        if cfg['colors'][mode] not in ('green','white','orange','blue'): raise ValueError('Invalid color')
        for deck in ('1','2'):
            if len(cfg['bindings'][deck][mode])!=8: raise ValueError('Invalid pad configuration')
    for deck in ('1','2'):
        for mode in ('9','10','11','12'):
            if any(x not in (None,'reverse') for x in cfg['bindings'][deck][mode]): raise ValueError('Unknown pad action')
    import frida
    from reverse_keys import reverse
    dev=frida.get_local_device()
    executable=find_serato(args.serato_exe) if args.start_serato else None
    if args.start_serato and executable is None:
        raise RuntimeError('Serato was not found. Provide its path with --serato-exe.')
    hardware=None
    def on_message(message,data):
        if message.get('type')!='send': print(message,flush=True);return
        x=message['payload'];e=x.get('event')
        if e=='READY':
            print('READY: MIDI input and output detected. Tap through the original modes once.',flush=True)
        elif e=='LED_PAINT':
            messages=x['messages'];failed=x['failed']
            if x['external']:
                # Separate Python output is not intercepted by the Serato process hook.
                try:
                    import mido
                    nonlocal hardware
                    if hardware is None or hardware.closed:
                        names=[n for n in mido.get_output_names() if 'inpulse 500' in n.lower()]
                        if len(names)!=1: raise RuntimeError('Could not identify a single Inpulse 500 MIDI output.')
                        hardware=mido.open_output(names[0])
                    for st,n,v in messages:
                        hardware.send(mido.Message('note_on',channel=st&15,note=n,velocity=v))
                except Exception as exc:
                    failed+=1
                    print('LED MIDI error:',exc,flush=True)
                    if hardware is not None:
                        try: hardware.close()
                        except Exception: pass
                    hardware=None
            print(f'Deck {x["deck"]}: LED {"MIDO" if x["external"] else "WINMM"} | '+ ' '.join(f'{st:02X}:{n:02X}:{v:02X}' for st,n,v in messages)+f' | Errors: {failed}',flush=True)
        elif e=='INPUT_READY':
            print(x,flush=True)
        elif e=='CUSTOM': print(f'Deck {x["deck"]}: CUSTOM {x["mode"]}',flush=True)
        elif e=='ORIGINAL': print(f'Deck {x["deck"]}: ORIGINAL | Missing LED values: {x["missing"]} | Send errors: {x["failed"]}',flush=True)
        elif e=='PAD_BLOCK': print(f'Deck {x["deck"]}: BLOCK Pad {x["pad"]}',flush=True)
        elif e=='ACTION':
            try:
                if x['action']!='reverse': raise ValueError('Unknown pad action')
                result=reverse(connection.pid,x['deck'])
                print(f'Deck {x["deck"]}: REVERSE | {result}',flush=True)
            except Exception as exc: print('Pad action failed:',exc,flush=True)
        elif e=='CACHE_NOT_READY': print(f'Deck {x["deck"]}: LED values missing for bank {x["bank"]}. Tap another mode, then return to this mode.',flush=True)
        else: print(x,flush=True)
    connection=SeratoConnection(dev,on_message,lambda reason,crash: print(reason,flush=True))
    try:
        if not connection.connect(cfg,executable):
            raise RuntimeError('Start Serato or use --start-serato.')
        print('Filter loaded. Press s to check the MIDI connection.',flush=True)
        if args.demo: print('Demo: Pad 1 is bright in unassigned banks. Reverse stays enabled.',flush=True)
        print('LED output: '+('WinMM trampoline' if args.native_led else 'separate Python MIDI output'),flush=True)
        print('s = status | 0 = original mode on both decks | q = quit',flush=True)
        while True:
            command=input('> ').strip().lower()
            if command=='q':break
            if command=='s':print(connection.api.status(),flush=True)
            if command=='0':print('Original mode:',connection.api.original(),flush=True)
    except (KeyboardInterrupt,EOFError): pass
    finally:
        for error in connection.close():print('Cleanup:',error)
        if hardware is not None:
            try:hardware.close()
            except Exception:pass
    return 0
if __name__=='__main__':
    try:sys.exit(main())
    except Exception as exc:print(type(exc).__name__+': '+str(exc));sys.exit(1)
