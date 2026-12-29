import { spawn } from 'child_process'
import { createSocket } from 'dgram'
import { existsSync } from 'fs'
import { join } from 'path'

// Pick the Python that has the backend's dependencies. A project virtualenv
// (inside this folder or one level up) wins; otherwise fall back to PATH.
// HAVAMANA_PYTHON overrides everything, for machines with an unusual setup.
const isWin = process.platform === 'win32'
const venvPython = ['.venv', '../.venv', 'venv', '../venv']
  .map((dir) => join(process.cwd(), dir, isWin ? 'Scripts/python.exe' : 'bin/python'))
  .find((p) => existsSync(p))

const pyCmd = process.env.HAVAMANA_PYTHON
  ? `"${process.env.HAVAMANA_PYTHON}"`
  : venvPython
    ? `"${venvPython}"`
    : (isWin ? 'python' : 'python3')

console.log('\x1b[36m%s\x1b[0m', '═══════════════════════════════════════════════════════════')
console.log('\x1b[36m%s\x1b[0m', '⚡ Starting HavaMana Fullstack (Vite UI + Climate Neural API)')
console.log('\x1b[36m%s\x1b[0m', '═══════════════════════════════════════════════════════════\n')

// 1. Launch Flask Backend API
console.log('\x1b[33m%s\x1b[0m', `[API] Spawning backend service (${pyCmd} -m backend.api.app)...`)
const backend = spawn(pyCmd, ['-m', 'backend.api.app'], {
  stdio: 'inherit',
  shell: true,
  cwd: process.cwd()
})

// 2. Launch Vite Frontend Dev Server
console.log('\x1b[32m%s\x1b[0m', '[VITE] Spawning Vite development server...\n')
const viteCmd = process.platform === 'win32' ? 'npx.cmd' : 'npx'
// Normally only this laptop can open the site. --share (npm run dev:share) opens it to the
// Wi-Fi. The API itself stays private: Vite forwards /api requests to it.
const share = process.argv.includes('--share')
const frontend = spawn(viteCmd, share ? ['vite', '--host', '--port', '5173', '--strictPort'] : ['vite'], {
  stdio: 'inherit',
  shell: true,
  cwd: process.cwd()
})

if (share) {
  // Which of this laptop's addresses the network uses. UDP "connect" only looks up
  // the route; nothing is sent.
  const socket = createSocket('udp4')
  const show = (address) => {
    socket.close()
    console.log('\x1b[32m%s\x1b[0m', address
      ? `\n[SHARE] On another device on this Wi-Fi, open: http://${address}:5173`
      : '\n[SHARE] No network found. Connect to the Wi-Fi, then start again.')
    console.log('[SHARE] Anyone on this Wi-Fi can use the site, including saved runs. Use a network you trust.\n')
  }
  socket.on('error', () => show(null))
  socket.connect(53, '8.8.8.8', () => show(socket.address().address))
}

// 3. Clean process termination on exit (Ctrl+C)
let exiting = false
const cleanExit = () => {
  if (exiting) return
  exiting = true
  console.log('\n\x1b[33m%s\x1b[0m', '🛑 Stopping HavaMana development servers...')

  if (process.platform === 'win32') {
    if (backend.pid) {
      try { spawn('taskkill', ['/pid', backend.pid.toString(), '/f', '/t'], { stdio: 'ignore' }) } catch (_) {}
    }
    if (frontend.pid) {
      try { spawn('taskkill', ['/pid', frontend.pid.toString(), '/f', '/t'], { stdio: 'ignore' }) } catch (_) {}
    }
  } else {
    try { backend.kill('SIGINT') } catch (_) {}
    try { frontend.kill('SIGINT') } catch (_) {}
  }

  setTimeout(() => process.exit(0), 500)
}

process.on('SIGINT', cleanExit)
process.on('SIGTERM', cleanExit)
backend.on('exit', (code) => {
  if (!exiting && code !== 0 && code !== null) {
    console.error(`\x1b[31m[API] Backend process exited unexpectedly with code ${code}\x1b[0m`)
  }
})
