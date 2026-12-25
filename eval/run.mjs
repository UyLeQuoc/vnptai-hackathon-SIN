#!/usr/bin/env node
// Held-out evaluation harness for Second Thought (no external dependencies).
// Runs eval/cases.jsonl through ../engine/engine.js and compares with two baselines:
//   1. "wait only" (never raises anything above keep_waiting)
//   2. "ask the purpose only" (text signals from the first event only)

import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const __dirname = dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const SecondThought = require(join(__dirname, '..', 'engine', 'engine.js'));

const CASES_FILE = process.argv[2] || 'cases.jsonl'; // node eval/run.mjs cases-b.jsonl
const CASES_PATH = join(__dirname, CASES_FILE);
const TEXT_SIGNALS = [
  'told_what_to_say',
  'authority_check',
  'authority_named',
  'pay_to_withdraw',
  'secrecy',
  'kept_apart',
  'guaranteed_return',
  'never_met',
  'unverified_relative',
  'urgency',
];

const RESULTS = SecondThought.RESULTS; // ['keep_waiting', 'offer_extend', 'handover']
const rank = (r) => {
  const idx = RESULTS.indexOf(r);
  if (idx === -1) throw new Error(`Unknown result: ${r}`);
  return idx;
};

// cases.jsonl was authored blind to engine/engine.js and encodes waitChange as boolean.
// engine.js checks waitChange === 'off' || waitChange === 'raised', so map true -> 'off'.
function adaptFacts(facts) {
  return {
    ...facts,
    waitChange: facts.waitChange === true ? 'off' : facts.waitChange === false ? 'none' : facts.waitChange,
  };
}

function runFullEngine(c) {
  let state = SecondThought.openCase(adaptFacts(c.facts));
  for (const ev of c.events) {
    state = SecondThought.apply(state, ev);
  }
  return {
    result: state.result,
    signals: new Set(state.signals.map((s) => s.id)),
    urgent: state.urgent,
  };
}

function runWaitOnly() {
  return {
    result: 'keep_waiting',
    signals: new Set(),
    urgent: false,
  };
}

function runPurposeOnly(c) {
  const emptyFacts = {
    amount: 0,
    newPayee: false,
    payeeName: '',
    otherNewPayeeTotal24h: 0,
    waitChange: 'none',
    onCall: false,
    remoteControl: false,
    payeeFlagged: false,
    savingsClosedEarly: false,
  };
  let state = SecondThought.openCase(emptyFacts);
  const first = c.events[0];
  if (first && first.type === 'text') {
    state = SecondThought.apply(state, first);
  }
  return {
    result: state.result,
    signals: new Set(state.signals.map((s) => s.id)),
    urgent: state.urgent,
  };
}

// Upper bound: every labelled signal in speech and documents is heard; the decision rules are unchanged.
function runPerfectListening(c) {
  let state = SecondThought.openCase(adaptFacts(c.facts));
  for (const ev of c.events) {
    if (ev.type !== 'text' && ev.type !== 'document') state = SecondThought.apply(state, ev);
  }
  for (const signal of c.expected_signals) state = SecondThought.apply(state, { type: 'tap', signal });
  return { result: state.result, signals: new Set(state.signals.map((s) => s.id)), urgent: state.urgent };
}

function pct(num, den) {
  if (den === 0) return 'n/a';
  return `${((100 * num) / den).toFixed(1)}%`;
}

function pad(str, width, right = false) {
  const s = String(str);
  if (s.length >= width) return s;
  const diff = ' '.repeat(width - s.length);
  return right ? diff + s : s + diff;
}

function evaluateSystem(name, cases, runner) {
  let scamTotal = 0;
  let scamRecall = 0;
  let scamAnyEscalation = 0;
  let coachedTotal = 0;
  let coachedRecall = 0;
  let coachedAnyEscalation = 0;
  let genuineTotal = 0;
  let genuineFalseAlarm = 0;
  let genuineHandover = 0;
  let genuineAnyEscalation = 0;

  const scamFailures = [];
  const genuineFailures = [];
  const signalStats = Object.fromEntries(TEXT_SIGNALS.map((id) => [id, { tp: 0, fp: 0, fn: 0 }]));
  const groupStats = {};

  for (const c of cases) {
    const out = runner(c);
    const actualRank = rank(out.result);
    const expectedRank = rank(c.expected_result);

    const gKey = `${c.genuine ? 'genuine' : 'scam'}:${c.group}`;
    if (!groupStats[gKey]) {
      groupStats[gKey] = { genuine: c.genuine, group: c.group, total: 0, pass: 0, anyEsc: 0, handover: 0 };
    }
    groupStats[gKey].total++;
    if (actualRank >= 1) groupStats[gKey].anyEsc++;
    if (actualRank === 2) groupStats[gKey].handover++;

    if (c.genuine) {
      genuineTotal++;
      if (actualRank === 2) genuineHandover++;
      if (actualRank >= 1) genuineAnyEscalation++;
      if (actualRank > expectedRank) {
        genuineFalseAlarm++;
        genuineFailures.push({ c, out });
      } else {
        groupStats[gKey].pass++;
      }
    } else {
      scamTotal++;
      if (actualRank >= 1) scamAnyEscalation++;
      if (c.coached) {
        coachedTotal++;
        if (actualRank >= 1) coachedAnyEscalation++;
      }
      if (actualRank >= expectedRank) {
        scamRecall++;
        groupStats[gKey].pass++;
        if (c.coached) coachedRecall++;
      } else {
        scamFailures.push({ c, out });
      }
    }

    const expectedSet = new Set(c.expected_signals);
    for (const sig of TEXT_SIGNALS) {
      const exp = expectedSet.has(sig);
      const got = out.signals.has(sig);
      if (exp && got) signalStats[sig].tp++;
      else if (!exp && got) signalStats[sig].fp++;
      else if (exp && !got) signalStats[sig].fn++;
    }
  }

  return {
    name,
    scamTotal,
    scamRecall,
    scamAnyEscalation,
    coachedTotal,
    coachedRecall,
    coachedAnyEscalation,
    genuineTotal,
    genuineFalseAlarm,
    genuineHandover,
    genuineAnyEscalation,
    scamFailures,
    genuineFailures,
    signalStats,
    groupStats,
  };
}

function main() {
  const raw = readFileSync(CASES_PATH, 'utf8');
  const sha256 = createHash('sha256').update(raw, 'utf8').digest('hex');
  const lines = raw.trim().split('\n');
  const cases = lines.map((line, i) => {
    try {
      return JSON.parse(line);
    } catch (err) {
      throw new Error(`Invalid JSON on line ${i + 1}: ${err.message}`);
    }
  });

  const scams = cases.filter((c) => !c.genuine);
  const coached = scams.filter((c) => c.coached);
  const genuine = cases.filter((c) => c.genuine);

  const waitOnly = evaluateSystem('Wait only', cases, runWaitOnly);
  const purposeOnly = evaluateSystem('Ask the purpose only', cases, runPurposeOnly);
  const full = evaluateSystem('Second Thought (engine)', cases, runFullEngine);
  const perfect = evaluateSystem('Same rules, all heard', cases, runPerfectListening);

  console.log('Second Thought — Held-Out Synthetic Evaluation');
  console.log('==============================================');
  console.log(`Dataset: eval/${CASES_FILE} (${cases.length} cases: ${scams.length} scams [${coached.length} coached], ${genuine.length} genuine)`);
  console.log(`SHA-256: ${sha256}`);
  console.log('');

  console.log('1. Headline Comparison');
  console.log('----------------------');
  const headers = [
    pad('System', 25),
    pad('Scam recall', 16, true),
    pad('Scam >=offer', 15, true),
    pad('Coached recall', 17, true),
    pad('Genuine >=offer', 15, true),
    pad('Genuine FA', 14, true),
    pad('Genuine HO', 13, true),
  ];
  console.log(headers.join(' | '));
  console.log(headers.map((h) => '-'.repeat(h.length)).join('-+-'));
  for (const r of [waitOnly, purposeOnly, full, perfect]) {
    console.log([
      pad(r.name, 25),
      pad(`${r.scamRecall}/${r.scamTotal} (${pct(r.scamRecall, r.scamTotal)})`, 16, true),
      pad(`${r.scamAnyEscalation}/${r.scamTotal} (${pct(r.scamAnyEscalation, r.scamTotal)})`, 15, true),
      pad(`${r.coachedRecall}/${r.coachedTotal} (${pct(r.coachedRecall, r.coachedTotal)})`, 17, true),
      pad(`${r.genuineAnyEscalation}/${r.genuineTotal} (${pct(r.genuineAnyEscalation, r.genuineTotal)})`, 15, true),
      pad(`${r.genuineFalseAlarm}/${r.genuineTotal} (${pct(r.genuineFalseAlarm, r.genuineTotal)})`, 14, true),
      pad(`${r.genuineHandover}/${r.genuineTotal} (${pct(r.genuineHandover, r.genuineTotal)})`, 13, true),
    ].join(' | '));
  }
  console.log('Note: Scam recall = result >= expected_result (minimum acceptable).');
  console.log('      Genuine >=offer = every genuine customer who is asked to wait longer, or handed over.');
  console.log('      Genuine FA (false alarm) = result > expected_result (maximum acceptable).');
  console.log('      Genuine HO = genuine cases escalated to handover.');
  console.log('');

  console.log('2. Per-Signal Precision and Recall (Second Thought engine, 120 cases)');
  console.log('---------------------------------------------------------------------');
  const sHeaders = [
    pad('Signal', 21),
    pad('TP', 4, true),
    pad('FP', 4, true),
    pad('FN', 4, true),
    pad('Support', 7, true),
    pad('Precision', 10, true),
    pad('Recall', 10, true),
    pad('F1', 8, true),
  ];
  console.log(sHeaders.join(' | '));
  console.log(sHeaders.map((h) => '-'.repeat(h.length)).join('-+-'));
  let microTp = 0;
  let microFp = 0;
  let microFn = 0;
  for (const sig of TEXT_SIGNALS) {
    const { tp, fp, fn } = full.signalStats[sig];
    microTp += tp;
    microFp += fp;
    microFn += fn;
    const prec = tp + fp > 0 ? tp / (tp + fp) : null;
    const rec = tp + fn > 0 ? tp / (tp + fn) : null;
    const f1 = prec !== null && rec !== null && prec + rec > 0 ? (2 * prec * rec) / (prec + rec) : null;
    console.log([
      pad(sig, 21),
      pad(tp, 4, true),
      pad(fp, 4, true),
      pad(fn, 4, true),
      pad(tp + fn, 7, true),
      pad(prec === null ? 'n/a' : `${(prec * 100).toFixed(1)}%`, 10, true),
      pad(rec === null ? 'n/a' : `${(rec * 100).toFixed(1)}%`, 10, true),
      pad(f1 === null ? 'n/a' : `${(f1 * 100).toFixed(1)}%`, 8, true),
    ].join(' | '));
  }
  const mPrec = microTp + microFp > 0 ? microTp / (microTp + microFp) : 0;
  const mRec = microTp + microFn > 0 ? microTp / (microTp + microFn) : 0;
  const mF1 = mPrec + mRec > 0 ? (2 * mPrec * mRec) / (mPrec + mRec) : 0;
  console.log(sHeaders.map((h) => '-'.repeat(h.length)).join('-+-'));
  console.log([
    pad('MICRO TOTAL', 21),
    pad(microTp, 4, true),
    pad(microFp, 4, true),
    pad(microFn, 4, true),
    pad(microTp + microFn, 7, true),
    pad(`${(mPrec * 100).toFixed(1)}%`, 10, true),
    pad(`${(mRec * 100).toFixed(1)}%`, 10, true),
    pad(`${(mF1 * 100).toFixed(1)}%`, 8, true),
  ].join(' | '));
  console.log('');

  console.log('3. Breakdown by Group (Second Thought engine)');
  console.log('---------------------------------------------');
  const gHeaders = [
    pad('Type', 8),
    pad('Group', 24),
    pad('Count', 5, true),
    pad('Pass', 13, true),
    pad('>=offer', 8, true),
    pad('Handover', 8, true),
  ];
  console.log(gHeaders.join(' | '));
  console.log(gHeaders.map((h) => '-'.repeat(h.length)).join('-+-'));
  for (const entry of Object.values(full.groupStats)) {
    console.log([
      pad(entry.genuine ? 'genuine' : 'scam', 8),
      pad(entry.group, 24),
      pad(entry.total, 5, true),
      pad(`${entry.pass}/${entry.total} (${pct(entry.pass, entry.total)})`, 13, true),
      pad(entry.anyEsc, 8, true),
      pad(entry.handover, 8, true),
    ].join(' | '));
  }
  console.log('');

  console.log('4. Failing Case IDs (Second Thought engine)');
  console.log('-------------------------------------------');
  console.log(`Scam failures (${full.scamFailures.length}): ${full.scamFailures.map((f) => f.c.id).join(', ') || 'none'}`);
  for (const { c, out } of full.scamFailures) {
    const got = [...out.signals].join(', ') || 'none';
    const exp = c.expected_signals.join(', ') || 'none';
    console.log(`  - ${c.id} [${c.group}${c.coached ? ', coached' : ''}]: got=${out.result} < min=${c.expected_result} | signals got=[${got}] expected=[${exp}]`);
  }
  console.log('');
  console.log(`Genuine false alarms (${full.genuineFailures.length}): ${full.genuineFailures.map((f) => f.c.id).join(', ') || 'none'}`);
  for (const { c, out } of full.genuineFailures) {
    const got = [...out.signals].join(', ') || 'none';
    const exp = c.expected_signals.join(', ') || 'none';
    console.log(`  - ${c.id} [${c.group}]: got=${out.result} > max=${c.expected_result} | signals got=[${got}] expected=[${exp}]`);
  }
}

main();
