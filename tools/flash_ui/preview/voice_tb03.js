// voice_tb03.js: the TB-(3)03 voice, the same reduced ThreeB3 voice that is flashed into the unit (dspvoice/tb303dsp_core.h built as tb303dsp_tb03hw.c: LEAN, TB03_LEVEL, TB03_OUTS,
// one filter step per 96 kHz sample). tests/voice.test.js compares it with the native build of that kernel (dspvoice/tb303dsp_hwref.c).
// Knobs are panel positions 0..1; the unit's own knob curves come out within 0.002 of ThreeB3's pot law (checked against the firmware's tables), so no Roland data is needed here.
const fr = Math.fround;
export const RATE = 96000;

const DT_S = fr(1 / 96000), LN2F = fr(0.69314718);
// control network, VCA, pitch
const VPK = fr(10.1703), V0 = fr(-0.0304), S_SP = fr(0.0127), IS_UA = fr(5e-4), NVT_D = fr(0.043421), B10 = fr(3.27), GAIN_C13 = fr(1.15), TAIL_TRIM = fr(0.052), KAPPA = fr(0.992);
const MEG_C = fr(1.1669), MEG_R0 = fr(76.8e3), MEG_CK = fr(0.876), TA_VCA = fr(0.002483), TR_VCA = fr(0.008222), TG_LP = fr(0.0006), X0_VCA = fr(0.1664), S_VCA = fr(0.015), VCA_SP6 = fr(4.832e-5), VCA_ZERO_X = fr(X0_VCA - 6 * S_VCA);
const HK = fr(16.08898), HW0 = fr(1.21579), HS = fr(0.23866), HL = fr(26.31148), Q0 = fr(49.2), DROOP_A = fr(0.866), DROOP_B = fr(0.0870), ACC_LAG = fr(0.0148), GATE_DELAY = 233;
const SLIDE_A = fr(4.7288e-4), FAST_A = fr(0.37738), LOG2_F0_FS = fr(-9.769387);
// filter and output
const F_A = fr(0.5012975607880545), F_ALPHA = fr(320.36), WCAP = fr(0.45), F_WQ = fr(0.4), F_PEXP = fr(1.2111493585303283), F_HPFB = fr(1.8783830576302492), F_KAP = fr(1.1912034332614099);
const F_HPOUT = fr(66.87347319979209), F_GAIN = fr(3.6195), F_LGB = fr(0.106), F_LGA = fr(2.687), PERV_SQ = fr(0.20), J_FC_LO = fr(57), J_FC_MID = fr(90), J_FC_HI = fr(140);
const OUT_SCALE = fr(0.0344), CLIP_F = fr(4.1739), CLIP_K = fr(0.3574), CLIP_C = fr(0.0093), ACC_G = fr(0.78609), ACC_VD = fr(0.886), TM3_OCT_STOCK = fr(-0.2742);
const TWO_PI = fr(6.2831853), MEGRATE_ACC = 1 / ((MEG_R0 + 200) * 1e-6 * MEG_C * MEG_CK);
// 1 - exp(-x) for a tiny x loses a few percent in float32, and the kernel (and the unit's DSP) computes it in float32: round the same way so the attack and release times come out the same
const A_ATT = fr(1 - fr(Math.exp(fr(-DT_S / TA_VCA)))), A_REL = fr(1 - fr(Math.exp(fr(-DT_S / TR_VCA)))), A_GLP = fr(1 - fr(Math.exp(fr(-DT_S / TG_LP))));
const DTS = fr(DT_S * 0.5);                                                                  // 192 kHz (OSUB = 2) filter substep
const A_HP = fr(Math.exp(fr(fr(-TWO_PI * F_HPFB) * DTS))), A_HO = fr(Math.exp(fr(fr(-TWO_PI * F_HPOUT) * DTS)));
// cutoff law (tail current), polynomials of the tapered cutoff c and env mod e
const CA = [-18.39886503101648, -1.3652542908548997, 0.16484139882979124, -0.2526353854769551, 7.5683195931564535, -0.08028975743329608, -0.0021030737025935857, -8.16972704606407, 0.052690171124583095, 3.696767834778198].map(fr);
const CB = [0.08525130774043194, 0.419984463185794, -0.048594567900218356, 0.07345455642263977, 0.01675243962404947, 0.024755889545515407, -0.0004340793713370452, -0.035142953081725097, -0.01707667454051666, 0.021316607668030105].map(fr);
const CC = [3.2232447475120973, -0.027165152318522966, 0.0018668583906926983, -0.006522603854593101, 0.008209790230341048, -0.004676689015204036, 0.0018407693361572458, 0.004288816499092874, 0.0012216480734873168, -3.7859097776188755e-05].map(fr);
const SQ_D = [0.49432362416238945, 0.04665985732757751, -0.004539418399831444, 0.0030380200987232694].map(fr);
const SQ_VS = [8.772509138398565, -0.08679177438823937, -0.056251132579089404, 0.045261329244215276].map(fr);
const SQ_VE = [7.98566370004936, 0.36641323469616893, 0.012340558666933168, -0.017772805929704736].map(fr);
const SQ_LO = fr(5.333);
// the instruction-lean forms of the hardware build: softplus and the resonance network as polynomials, highest power first
const SP_B = 6, SP_C = [8.417804523664073e-06, -0.00020823905010535632, 0.0020043123183474854, -0.00841862368390618, 0.0023952739683005724, 0.12433329792821546, -0.4999738427502946, 0.690671778352866].map(fr);
const RM_W1 = [0.05332222453655433, 0.05332222453655522, 0.2266194542803584, 0.666527806706936].map(fr);
const RM_KFB = [7.948817800247135, -29.059571932307335, 43.06156158369629, -34.125781352243756, 18.19362971971078, 6.17376550205268, -0.019660905428978914].map(fr);
const RM_GRES = [0.021489557696951066, -0.021740341793953254, 0.009276557740407542, 0.026343769415347894, 0.02092672122540887].map(fr);

const horner = (c, x) => { let y = c[0]; for (let i = 1; i < c.length; i++) y = y * x + c[i]; return y; };
const taper = u => 0.3 * Math.min(u, 0.5) + 1.7 * Math.max(u - 0.5, 0);                    // the pot law of ThreeB3 (a 0..1 panel position to the wiper)
const softplus = (x, s) => { const a = x / s, b = Math.min(Math.max(a, -a), SP_B); return s * (Math.max(a, 0) + horner(SP_C, b)); };
const clamp1 = x => (x > 1 ? 1 : x < -1 ? -1 : x);
const tanhK = x => {                                                                          // Pade [3/2], clamped (matches TANH_MODE 1 for i0)
  const x2 = x * x, y = x * (27 + x2) / (27 + 9 * x2);
  return clamp1(y);
};
const tanhStage = x => {                                                                      // division-free strictly monotonic odd polynomial on |x| <= 1 (matches tanh_stage)
  const xc = clamp1(x), x2 = fr(xc * xc);
  return fr(xc * fr(1 + fr(x2 * fr(fr(-0.3312) + fr(fr(0.1030) * x2)))));
};
const blep = (t, dt) => {
  if (t < dt) { t /= dt; return t + t - t * t - 1; }
  if (t > 1 - dt) { t = (t - 1) / dt; return t * t + t + t + 1; }
  return 0;
};

/** The knobs as the voice's parameter set (the firmware's map_fill, from panel positions instead of the ARM's words). */
export function mapKnobs({ cutoff = 0.5, resonance = 0.5, envmod = 0.5, decay = 0.5, accent = 0.5 } = {}) {
  const res = Math.min(Math.max(resonance, 0), 1), p = { c: taper(cutoff), e: taper(envmod), res };
  p.w1 = horner(RM_W1, res); p.w2 = B10 * (1 - p.w1); p.rth = 0.1 * (1 - p.w1); p.rtot = p.rth + 0.047 + 0.05 * res; p.ki = DT_S * p.w1; p.kb = 10 * DT_S * p.w1;
  p.kfb = horner(RM_KFB, res); p.gres = horner(RM_GRES, res);
  const v = Math.min(taper(decay), 0.8) + 1e-6; p.megrate = 1 / ((MEG_R0 * 1e-6 + v) * MEG_C * MEG_CK);
  const g = ACC_G * accent * (1 - accent); p.acck = KAPPA * accent / (1 + g); p.accb = g * ACC_VD / (1 + g);
  return p;
}

/** One voice. tick() returns one 96 kHz sample (A100, the level the unit's own effects chip is fed). */
export function createVoice() {
  let meg = 0, c13 = 0, iD = 0, xVca = 0, gLp = 0, ph = 0, v0 = 0, v1 = 0, v2 = 0, v3 = 0, zh = 0, zprev = 0, hps = 0, yprev = 0, jh = 0, jprev = 0, gateLast = 0, gateD = 0;
  let acc1 = 0, acc2 = 0, acc3 = 0, cvg = 0, cvtPrev = 0, slideOn = 0, tg = 0, gateCnt = 0, incS = 0;
  let p = mapKnobs(), sq = 0, tm3 = TM3_OCT_STOCK;

  function tick(gate, accent, cvT) {
    const rise = Math.max(gate - gateLast, 0), dcv = cvT - cvtPrev, moved = gateLast * Math.min(1, Math.abs(dcv) * 1000);
    slideOn = (1 - rise) * Math.max(slideOn, moved); cvtPrev = cvT;                          // a rising gate is a new note; a pitch move while the gate stays up is a slide
    cvg = fr(cvg + fr(fr(cvT - cvg) * fr(FAST_A + fr(fr(SLIDE_A - FAST_A) * slideOn))));                    // the states are kept in float32 like the kernel's: an increment below half an ulp is lost, as on the unit
    const incNow = fr(2 ** (cvg + LOG2_F0_FS)), cvIn = cvg, inc = incS; incS = incNow;           // the oscillator uses last sample's step (the hardware's one-sample pitch lag)
    meg = fr(meg + rise * fr(VPK - meg));
    const vw = accent > 0.5 ? p.acck * meg + p.accb : 0, vth = c13 * p.w1 + p.w2;
    let di = 0;
    if (vw > 0.2) {
      const x = vw - vth, f = x - iD * p.rtot - NVT_D * LN2F * Math.log2(1 + iD * (1 / IS_UA)), dd = IS_UA + iD, df = -p.rtot - NVT_D / (dd > 0.05 ? dd : 0.05);
      di = fr(iD - f / df); di = di > 0 ? di : 0;
    }
    iD = di;
    const aux = vth + di * p.rth, c = p.c, e = p.e;
    const pa = ((CA[3] * e + CA[2]) * e + CA[1]) * e + CA[0] + c * (((CA[6] * e + CA[5]) * e + CA[4]) + c * ((CA[8] * e + CA[7]) + c * CA[9])) + tm3;
    const pb = ((CB[3] * e + CB[2]) * e + CB[1]) * e + CB[0] + c * (((CB[6] * e + CB[5]) * e + CB[4]) + c * ((CB[8] * e + CB[7]) + c * CB[9]));
    const pc = ((CC[3] * e + CC[2]) * e + CC[1]) * e + CC[0] + c * (((CC[6] * e + CC[5]) * e + CC[4]) + c * ((CC[8] * e + CC[7]) + c * CC[9]));
    const lt = fr(pa + pb * meg + GAIN_C13 * (aux - pc) - TAIL_TRIM), tail = fr(1e6 * 2 ** lt);      // log2 of the cutoff tail current, then the current in uA
    c13 = fr(c13 + fr(fr(di * p.ki) + fr(fr(B10 - c13) * p.kb)));
    meg = fr(meg - fr(fr(softplus(meg - V0, S_SP) * (accent > 0.5 ? MEGRATE_ACC : p.megrate)) * DT_S));
    if (gate !== gateLast) { gateLast = gate; gateCnt = 0; }                                // the VCA sees the gate 2.1 ms late
    if (gateCnt < GATE_DELAY) gateCnt++; else gateD = gateLast;
    gLp = fr(gLp + fr(fr(gateD - gLp) * A_GLP));
    xVca = fr(xVca + fr(fr(gLp - xVca) * (gLp > xVca ? A_ATT : A_REL)));
    const vcaOpen = xVca > VCA_ZERO_X ? 1 : 0;
    tg = fr(Math.min(vcaOpen * fr(tg + fr(gateD * DT_S)), 10));
    const vcaG = Math.max(softplus(xVca - X0_VCA, S_VCA) - S_VCA * VCA_SP6, 0) * (1 / (1 - X0_VCA));
    const u = softplus(vw - HW0, HS), accIn = HK * u / (1 + u * (1 / HL));
    acc1 = fr(acc1 + fr(fr(accIn - acc1) * ACC_LAG)); acc2 = fr(acc2 + fr(fr(acc1 - acc2) * ACC_LAG)); acc3 = fr(acc3 + fr(fr(acc2 - acc3) * ACC_LAG));
    const q2 = Q0 * 2 ** (-(DROOP_A + DROOP_B * tg) * tg) * vcaG + acc3;
    ph = fr(ph + inc); ph = fr(ph - Math.floor(ph));                                         // the phase is kept in float32 like the kernel's: its rounding sets the pitch to about 1e-5 and is not noise
    const bl = blep(ph, inc);
    let drive;
    if (sq < 0.5) drive = F_A * (1 - 2 * ph + bl);
    else {                                                                                   // the transistor-shaped square, polynomials of the pitch
      const cv = Math.min(Math.max(cvIn, -2), 2.5);
      const d = ((SQ_D[3] * cv + SQ_D[2]) * cv + SQ_D[1]) * cv + SQ_D[0], vs = ((SQ_VS[3] * cv + SQ_VS[2]) * cv + SQ_VS[1]) * cv + SQ_VS[0], ve = ((SQ_VE[3] * cv + SQ_VE[2]) * cv + SQ_VE[1]) * cv + SQ_VE[0];
      const mean = SQ_LO * d + 0.5 * (1 - d) * (vs + ve);
      let uu = (ph - d + 0.015) * (1 / 0.03); uu = uu < 0 ? 0 : uu > 1 ? 1 : uu;
      const top = vs + (ve - vs) * (ph - d) / (1 - d), q = SQ_LO + (top - SQ_LO) * (uu * uu * (3 - 2 * uu));
      drive = PERV_SQ * (q - mean - 0.5 * (ve - SQ_LO) * bl);
    }
    const wd0 = fr(Math.min(fr(fr(F_ALPHA * tail) * DTS), WCAP)), wd = fr(wd0 * fr(1 + fr(F_WQ * fr(wd0 * wd0)))), kfb = p.kfb, w0 = fr(wd * fr(33 / 18)), w1 = wd;
    let ysum = 0;
    for (let n = 0; n < 2; n++) {                                                             // 192 kHz (OSUB = 2) midpoint RK2 four-stage diode ladder
      zh = fr(A_HO * fr(fr(zh + v3) - zprev)); zprev = v3;
      const yz = clamp1(fr(F_KAP * zh)), y = fr(yz * fr(1 - fr(fr(0.3333333) * fr(yz * yz))));
      hps = fr(A_HP * fr(fr(hps + y) - yprev)); yprev = y;
      const i0 = fr(tanhK(fr(drive - fr(kfb * hps))));
      const t01 = tanhStage(fr(v0 - v1)), t12 = tanhStage(fr(v1 - v2)), t23 = tanhStage(fr(v2 - v3)), t3 = tanhStage(v3);
      const m0 = fr(v0 + fr(fr(0.5 * w0) * fr(i0 - t01))), m1 = fr(v1 + fr(fr(0.5 * w1) * fr(t01 - t12))), m2 = fr(v2 + fr(fr(0.5 * w1) * fr(t12 - t23))), m3 = fr(v3 + fr(fr(0.5 * w1) * fr(t23 - t3)));
      const s01 = tanhStage(fr(m0 - m1)), s12 = tanhStage(fr(m1 - m2)), s23 = tanhStage(fr(m2 - m3)), s3 = tanhStage(m3);
      v0 = fr(v0 + fr(w0 * fr(i0 - s01))); v1 = fr(v1 + fr(w1 * fr(s01 - s12))); v2 = fr(v2 + fr(w1 * fr(s12 - s23))); v3 = fr(v3 + fr(w1 * fr(s23 - s3)));
      ysum = fr(ysum + y);
    }
    const c14 = fr(fr(fr(F_GAIN * ysum) * 0.5) * Math.max(0.4, Math.min(1, F_LGA + F_LGB * lt)));
    const jfc = J_FC_LO + (J_FC_MID - J_FC_LO) * Math.min(p.res * (1 / 0.3), 1) + (J_FC_HI - J_FC_MID) * Math.min(Math.max((p.res - 0.7) * (1 / 0.3), 0), 1);
    jh = fr(fr(1 - fr(fr(TWO_PI * jfc) * DT_S)) * fr(fr(jh + c14) - jprev)); jprev = c14;                      // the VCA input's high-pass, then the OTA tail current and the resonance loading
    const yl = -CLIP_F + softplus(-p.gres * q2 * jh + CLIP_F, CLIP_K);
    return (yl > 0 ? yl / (1 + CLIP_C * yl) : yl) * OUT_SCALE;
  }

  return {
    tick,
    /** knobs: {cutoff, resonance, envmod, decay, accent} as panel positions 0..1 */
    setKnobs(k) { p = mapKnobs(k); },
    setWave(w) { sq = w === 'square' || w === 1 ? 1 : 0; },
    reset() { meg = c13 = iD = xVca = gLp = ph = v0 = v1 = v2 = v3 = zh = zprev = hps = yprev = jh = jprev = gateLast = gateD = acc1 = acc2 = acc3 = cvg = cvtPrev = slideOn = tg = gateCnt = incS = 0; },
  };
}

/** The pitch the voice is told: octaves from 110 Hz (MIDI 45), plus the TUNE knob in octaves. */
export const cvOf = (midi, tuneOct = 0) => (midi - 45) / 12 + tuneOct;
