// engine.js: the page's side of the preview: one AudioContext, the worklet node and a small message API. The context is created on the first Play (a click), because browsers insist on a gesture.
export class Engine {
  constructor(onPosition) {
    this.ctx = null; this.node = null; this.onPosition = onPosition || (() => {}); this.ready = null; this.stale = false;
    // USB audio device hot-plug (e.g. TB-03 rebooting during a flash) can leave an existing AudioContext bound to a dead CoreAudio sink
    if (typeof navigator !== 'undefined' && navigator.mediaDevices && navigator.mediaDevices.addEventListener) {
      navigator.mediaDevices.addEventListener('devicechange', () => { if (this.ctx) this.stale = true; });
    }
  }

  /** Starts (or resumes) the audio. Rejects with a readable message if the browser cannot give the preview a 48 or 96 kHz rate. */
  async start() {
    if (this.stale || (this.ctx && this.ctx.state === 'closed')) {
      this.stale = false; this.ready = null;
      const oldNode = this.node, oldCtx = this.ctx;
      this.node = null; this.ctx = null;
      if (oldNode) { try { oldNode.disconnect(); } catch {} }
      // Never await oldCtx.close() — Chromium/macOS can hang indefinitely closing a context after USB audio hot-plug!
      if (oldCtx) { try { oldCtx.close().catch(() => {}); } catch {} }
    }
    if (!this.ready) this.ready = this.build().catch(e => { this.ready = null; throw e; });
    await this.ready;
    if (this.ctx && this.ctx.state !== 'running') {
      await Promise.race([this.ctx.resume(), new Promise(r => setTimeout(r, 1000))]);
    }
  }

  async build() {
    let ctx = new AudioContext({ sampleRate: 48000, latencyHint: 'interactive' });
    if (ctx.sampleRate !== 48000 && ctx.sampleRate !== 96000) { await ctx.close(); ctx = new AudioContext({ sampleRate: 96000, latencyHint: 'interactive' }); }
    if (ctx.sampleRate !== 48000 && ctx.sampleRate !== 96000) { await ctx.close(); throw new Error('This browser does not offer a 48 or 96 kHz audio rate, which the preview needs.'); }
    if (!ctx.audioWorklet) { await ctx.close(); throw new Error('This browser has no AudioWorklet, which the preview needs.'); }
    await ctx.audioWorklet.addModule(new URL('./worklet.js', import.meta.url));
    const node = new AudioWorkletNode(ctx, 'tb03-preview', { numberOfInputs: 0, outputChannelCount: [2] });
    node.port.onmessage = e => this.onPosition(e.data); node.connect(ctx.destination); this.ctx = ctx; this.node = node;
  }

  send(message) { if (this.node) this.node.port.postMessage(message); }
}
