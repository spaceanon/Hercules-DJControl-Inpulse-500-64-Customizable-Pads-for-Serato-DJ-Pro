// Temporary WinMM interception for this controller's MIDI handles.
const inputHandles = new Set();
const outputHandles = new Set();
const listeners = [];
const callbacks = new Map();
const callbackSignature = ['pointer', 'uint', 'pointer', 'pointer', 'pointer'];
let modes, timer, outputAddress, originalOut;
let closing = false, fault, deadline = Infinity;
const report = event => send(event);
const ready = () => inputHandles.size === 1 && outputHandles.size === 1;
const now = () => Date.now();

function restoreAfterFault(event, error) {
  if (fault || closing) return;
  fault = {event, detail: String(error)};
  report(fault);
  try {
    if (modes) modes.update(null, false);
  } catch (restoreError) {
    report({event: 'RESTORE_ERROR', detail: String(restoreError)});
  }
}

function checkFault() {
  if (fault) throw Error(`${fault.event}: ${fault.detail}`);
}

function withExport(module, name, install) {
  let address;
  try {
    address = module.getExportByName(name);
    return install(address);
  } catch (error) {
    const location = address ? ` (${address})` : '';
    throw Error(`${module.name}!${name}${location}: ${error}`);
  }
}

function write(status, note, velocity) {
  if (outputHandles.size !== 1) return false;
  const [handle] = outputHandles;
  const result = originalOut(ptr(handle), status | (note << 8) | (velocity << 16));
  if (result !== 0) report({event: 'LED_ERROR', code: result});
  return result === 0;
}

function watchCallback(address) {
  const key = address.toString();
  if (callbacks.has(key)) return;
  const original = new NativeFunction(address, 'void', callbackSignature,
    {scheduling: 'cooperative', exceptions: 'propagate'});
  const replacement = new NativeCallback(function (handle, message, instance, data, time) {
    if (!closing && !fault && modes && (message === 0x3c3 || message === 0x3cc) &&
        ready() && inputHandles.has(handle.toString())) {
      try {
        const packet = data.toUInt32();
        if (modes.input(packet & 255, (packet >>> 8) & 255, (packet >>> 16) & 255)) return;
      } catch (error) {
        restoreAfterFault('INPUT_ERROR', error);
      }
    }
    original(handle, message, instance, data, time);
  }, 'void', callbackSignature);
  Interceptor.replace(address, replacement);
  callbacks.set(key, replacement);
  Interceptor.flush();
}

function watchDevice(module, isOutput, installOutput) {
  const prefix = isOutput ? 'midiOut' : 'midiIn';
  const handles = isOutput ? outputHandles : inputHandles;
  const caps = withExport(module, prefix + 'GetDevCapsW',
    address => new NativeFunction(address, 'uint', ['pointer', 'pointer', 'uint']));
  const size = isOutput ? 84 : 76;
  const open = {
    onEnter(args) {
      this.out = args[0];
      this.target = false;
      if (closing || fault || this.out.isNull()) return;
      try {
        const buffer = Memory.alloc(size);
        if (caps(args[1], buffer, size) !== 0) return;
        const name = buffer.add(8).readUtf16String(32).split('\u0000')[0];
        if (!/inpulse\s*500/i.test(name)) return;
        if (!isOutput) {
          if ((args[4].toUInt32() & 0x70000) !== 0x30000 || args[2].isNull()) {
            report({event: 'UNSUPPORTED_CALLBACK'});
            return;
          }
          watchCallback(args[2]);
        } else if (installOutput) installOutput();
        this.target = true;
      } catch (error) {
        restoreAfterFault('OPEN_ERROR', `${module.name}!${prefix}Open: ${error}`);
      }
    },
    onLeave(result) {
      if (!this.target || result.toUInt32() !== 0 || closing || fault) return;
      try {
        const handle = this.out.readPointer();
        if (handle.isNull()) throw Error('WinMM returned an empty handle');
        if (ready() && modes) modes.reset(true);
        handles.add(handle.toString());
        report({event: isOutput ? 'OUTPUT_READY' : 'INPUT_READY'});
        if (ready()) report({event: 'READY'});
        else if (handles.size > 1) report({event: 'DISCONNECTED'});
      } catch (error) {
        restoreAfterFault('OPEN_ERROR', `${module.name}!${prefix}Open result: ${error}`);
      }
    }
  };
  listeners.push(withExport(module, prefix + 'Open', address => Interceptor.attach(address, open)));
  const close = {
    onEnter(args) {
      this.key = args[0].toString();
      if (isOutput && handles.has(this.key) && modes && !closing) modes.original();
    },
    onLeave(result) {
      if (result.toUInt32() !== 0 || !handles.delete(this.key) || closing) return;
      if (modes) modes.reset(!isOutput);
      report({event: ready() ? 'READY' : 'DISCONNECTED'});
    }
  };
  listeners.push(withExport(module, prefix + 'Close', address => Interceptor.attach(address, close)));
}

function replaceOutput(address) {
  const replacement = new NativeCallback(function (handle, data) {
    if (!closing && !fault && modes && ready() && outputHandles.has(handle.toString())) {
      try {
        if (modes.output(data & 255, (data >>> 8) & 255, (data >>> 16) & 255)) return 0;
      } catch (error) {
        restoreAfterFault('OUTPUT_ERROR', error);
      }
    }
    return originalOut(handle, data);
  }, 'uint', ['pointer', 'uint']);
  const trampoline = Interceptor.replaceFast(address, replacement);
  outputAddress = address;
  originalOut = new NativeFunction(trampoline, 'uint', ['pointer', 'uint'],
    {scheduling: 'exclusive', exceptions: 'propagate'});
}

function installWinmm(running) {
  try {
    // WinMM's exports initially jump through delay-load thunks. Install the
    // hooks on the actual MIDI entry points before Serato opens any ports.
    const kernel = Process.getModuleByName('kernel32.dll');
    const systemDirectory = kernel.path.slice(0, kernel.path.lastIndexOf('\\') + 1);
    const module = Process.findModuleByName('winmmbase.dll') ||
      Module.load(systemDirectory + 'winmmbase.dll');
    const installOutput = () => {
      if (!outputAddress) withExport(module, 'midiOutShortMsg', replaceOutput);
    };
    watchDevice(module, false);
    // For a running process, leave the short-message path untouched until an
    // actual controller output open is observed.
    watchDevice(module, true, running ? installOutput : undefined);
    if (!running) installOutput();
    Interceptor.flush();
  } catch (error) {
    restoreAfterFault('INSTALL_ERROR', error);
  }
}

rpc.exports = {
  configure(cfg, running) {
    if (modes || closing) throw Error('MIDI filter already configured or closed');
    modes = new Modes(cfg, write, report, now);
    installWinmm(running);
    checkFault();
    if (cfg.lease) deadline = now() + 3000;
    timer = setInterval(() => {
      if (closing || fault) return;
      try {
        if (now() >= deadline) {
          if (modes.enabled) modes.update(null, false);
        } else if (ready()) modes.tick();
      } catch (error) {
        restoreAfterFault('TIMER_ERROR', error);
      }
    }, 15);
    return true;
  },
  settings(bindings, enabled, banks, version, holdSeconds, padColors) {
    checkFault();
    deadline = now() + 3000;
    if (!closing) modes.update(bindings, enabled, banks, version, holdSeconds, padColors);
    return !closing;
  },
  heartbeat() {
    checkFault();
    deadline = now() + 3000;
    return modes.enabled;
  },
  status() {
    return {inputs: inputHandles.size, outputs: outputHandles.size,
      decks: modes ? modes.status() : []};
  },
  original() {
    if (modes) modes.original();
    return true;
  },
  cleanup() {
    closing = true;
    if (timer !== undefined) clearInterval(timer);
    try {
      if (modes) modes.reset(true);
    } finally {
      for (const listener of listeners) listener.detach();
      if (outputAddress) Interceptor.revert(outputAddress);
      for (const key of callbacks.keys()) Interceptor.revert(ptr(key));
      Interceptor.flush();
    }
    return true;
  }
};
