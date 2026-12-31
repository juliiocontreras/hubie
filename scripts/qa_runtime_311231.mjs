import { spawn } from 'node:child_process';

const PORT = 8765;
const BASE = `http://localhost:${PORT}`;
const server = spawn('node', ['server.mjs'], {
  cwd: process.cwd(),
  env: { ...process.env, PORT: String(PORT) },
  stdio: ['ignore', 'pipe', 'pipe'],
});
let log = '';
server.stdout.on('data', d => { log += d; });
server.stderr.on('data', d => { log += d; });

const kill = () => { try { server.kill('SIGTERM'); } catch {} };

async function waitFor(url, timeoutMs = 15000) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeoutMs) {
    try {
      const r = await fetch(url, { signal: AbortSignal.timeout(2000) });
      if (r.status < 500) return r.status;
    } catch {}
    await new Promise(r => setTimeout(r, 400));
  }
  return null;
}

try {
  const code = await waitFor(`${BASE}/madre/app.html`);
  console.log('server en puerto', PORT, '→ madre/app.html HTTP', code);
  if (code !== 200) {
    console.log('--- log servidor ---\n' + log.slice(-2000));
    process.exit(1);
  }
  const { execFileSync } = await import('node:child_process');
  const script = process.argv[2] || 'scripts/qa_madre_runtime_301230.mjs';
  const out = execFileSync('node', [script], {
    cwd: process.cwd(),
    env: { ...process.env, BASE },
    encoding: 'utf8',
    timeout: 120000,
  });
  console.log(out);
} catch (e) {
  console.log('FALLO:', e.message);
  console.log(log.slice(-2000));
  process.exitCode = 1;
} finally {
  kill();
}