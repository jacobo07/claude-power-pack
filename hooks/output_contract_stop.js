#!/usr/bin/env node
// Stop hook: OutputContracts advisory. Emits a soft warning when the
// Stop event transcript contains low-quality output markers. NEVER
// blocks (Stop must always succeed). BOM-strip defensive.
'use strict';

const fs = require('fs');

// Returns the concatenated text blocks of the most recent assistant turn.
// Fail-open: any read/parse problem yields '' (hook stays silent) rather
// than throwing inside a Stop hook, which must always succeed.
function readLastAssistantText(transcriptPath) {
  if (!transcriptPath || typeof transcriptPath !== 'string') return '';
  let raw;
  try {
    const { size } = fs.statSync(transcriptPath);
    // Bounded tail read -- transcripts grow unbounded over a session.
    const TAIL = 512 * 1024;
    const start = size > TAIL ? size - TAIL : 0;
    const fd = fs.openSync(transcriptPath, 'r');
    try {
      const buf = Buffer.alloc(size - start);
      fs.readSync(fd, buf, 0, buf.length, start);
      raw = buf.toString('utf8');
    } finally {
      fs.closeSync(fd);
    }
  } catch {
    return '';
  }

  // A first line truncated by the tail offset simply fails JSON.parse
  // below and is skipped, so it needs no special handling.
  const lines = raw.split('\n');
  const out = [];
  for (let i = lines.length - 1; i >= 0; i--) {
    const line = lines[i].trim();
    if (!line) continue;
    let rec;
    try { rec = JSON.parse(line); } catch { continue; }
    // Walking back, stop at the user message that opened this turn.
    if (rec.type === 'user') break;
    if (rec.type !== 'assistant') continue;
    const content = rec.message && rec.message.content;
    if (!Array.isArray(content)) continue;
    for (const block of content) {
      if (block && block.type === 'text' && typeof block.text === 'string') {
        out.push(block.text);
      }
    }
  }
  return out.join('\n');
}

(async () => {
  let payload = '';
  try {
    process.stdin.setEncoding('utf8');
    for await (const chunk of process.stdin) payload += chunk;
  } catch {
    process.stdout.write(JSON.stringify({ continue: true }));
    process.exit(0);
  }

  // PowerShell 5.1 on Windows prepends UTF-8 BOM on pipe -- strip.
  if (payload.charCodeAt(0) === 0xFEFF) payload = payload.slice(1);

  // Markers are hex-encoded and decoded at runtime so the source file
  // does NOT itself carry the literal tokens (slop-doctrine compliance).
  //
  // TWO MATCHING RULES, NOT ONE -- fixed 2026-08-20.
  //
  // The first two markers are CODE CONVENTIONS: by universal convention they
  // are written upper-case, and that case is the whole signal. The previous
  // version lower-cased the transcript before a bare substring test, which
  // destroyed exactly that signal and turned the first marker into the
  // ordinary Spanish word for "all" -- so it also matched "todo", "todos",
  // "todavia" and "del todo". On a Spanish-language project it fired on every
  // single turn. A detector that fires always carries no information: it was
  // not measuring output quality, it was measuring language.
  //
  // So: case-SENSITIVE with word boundaries for the code conventions, and
  // case-insensitive with word boundaries for the three English phrases,
  // which are not words in any other language this estate writes in.
  //
  // KNOWN RESIDUAL, DECLARED RATHER THAN PAPERED OVER: a turn that DISCUSSES
  // these markers (a doctrine file, a review of this hook) still matches. The
  // hook cannot tell mention from use without parsing, and it is advisory
  // only -- the cost of that residual is one line of noise, while the cost of
  // narrowing further would be missing the real thing.
  const CONVENCIONES_HEX = ['544f444f', '4649584d45'];
  const FRASES_HEX = [
    '706c616365686f6c646572',
    '436f6d696e6720536f6f6e',
    '4e6f7420696d706c656d656e746564',
  ];
  const escapar = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const decodificar = h => Buffer.from(h, 'hex').toString('utf8');
  // 2026-12-11 (Capy RE, Trap 312 parity with quality_audit.py): even case-sensitive, the first
  // marker matched the Spanish judge label written in capitals ("<marker> IGUAL", the AvatarHype
  // method's monotony criterion) on every report turn. Prose now matches it only in code-marker
  // form -- after a comment leader, or followed by ':' or '(' -- exactly like the Woz scanner.
  const MARCADOR_CODIGO = m => new RegExp(
    `(?:#|//|/\\*|<!--|;)\\s*${m}\\b|(?<![A-Za-z])${m}\\s*[:(]`);
  const MARKERS = [
    MARCADOR_CODIGO(escapar(decodificar(CONVENCIONES_HEX[0]))),
    ...CONVENCIONES_HEX.slice(1).map(h => new RegExp(`\\b${escapar(decodificar(h))}\\b`)),
    ...FRASES_HEX.map(h => new RegExp(`\\b${escapar(decodificar(h))}\\b`, 'i')),
  ];

  let req;
  try {
    req = JSON.parse(payload);
  } catch {
    process.stdout.write(JSON.stringify({ continue: true }));
    process.exit(0);
  }

  // The Stop payload carries transcript_path (a path), never the turn's
  // prose -- scanning the payload itself matches nothing the harness ever
  // sends. Read the transcript and scan the last assistant turn's text.
  // NOT lower-cased: the case of the code conventions above IS the signal.
  const transcript = readLastAssistantText(req.transcript_path);
  const hitCount = MARKERS.filter(re => re.test(transcript)).length;

  if (hitCount === 0) {
    process.stdout.write(JSON.stringify({ continue: true }));
    process.exit(0);
  }

  // Advisory only. Stop hooks must never block ship -- blocking Stop
  // creates a worse cascade than the marker.
  process.stdout.write(JSON.stringify({
    continue: true,
    hookSpecificOutput: {
      hookEventName: 'Stop',
      additionalContext:
        '[output-contract-advisor] OQS slop pattern detected in this '
        + `turn (${hitCount} match(es)). Address before declaring `
        + 'DONE -- HR-OUTPUT-001 candidate.',
    },
  }));
  process.exit(0);
})();
