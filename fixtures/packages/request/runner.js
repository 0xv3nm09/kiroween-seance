// Batch behaviour runner for the request oracle (FR-08, JS target).
//
// Runs INSIDE the sandbox for the corpse and every candidate — the only
// difference is which package tree is mounted at <pkg_dir>. Spins up a
// deterministic local fixture HTTP server (ephemeral port, loopback only —
// the port never enters any observation), replays the JSONL input corpus
// sequentially through request(), and emits normalized JSONL observations:
//
//   success -> {"ok": true,  "out": JSON.stringify({code, status, raw, body})}
//   failure -> {"ok": false, "err": {"type": ..., "msg": ...}}   (transport-level)
//
// The observation keys are fixed; the port, timings and header ordering are
// normalized away so old-vs-candidate comparisons are byte-stable.

'use strict'

const http = require('http')
const zlib = require('zlib')
const fs = require('fs')
const path = require('path')

const ECHO_BODY = JSON.stringify({ server: 'seance-fixture', ok: true })

function fixtureServer () {
  return new Promise(resolve => {
    const server = http.createServer((req, res) => {
      const url = req.url
      const route = url.split('?')[0]
      const reply = (status, body, headers) => {
        res.writeHead(status, Object.assign({ 'content-type': 'application/json' }, headers))
        res.end(body)
      }
      if (route === '/echo') {
        reply(200, JSON.stringify({ method: req.method, raw: url, xheader: req.headers['x-a'] || null }))
      } else if (route === '/redirect/1') {
        reply(302, '', { location: '/echo' })
      } else if (route === '/redirect/2') {
        reply(302, '', { location: '/redirect/1' })
      } else if (route === '/missing') {
        reply(404, JSON.stringify({ error: 'not found' }))
      } else if (route === '/status/500') {
        reply(500, 'oops')
      } else if (route === '/gzip') {
        const gz = zlib.gzipSync(ECHO_BODY)
        reply(200, gz, { 'content-encoding': 'gzip' })
      } else {
        reply(400, 'bad route')
      }
    })
    server.listen(0, '127.0.0.1', () => resolve(server))
  })
}

function loadRequest (pkgDir) {
  // the corpse and each candidate carry their own node_modules/request
  return require(path.resolve(pkgDir, 'node_modules', 'request'))
}

function once (server, options) {
  return new Promise(resolve => {
    server.ready = true
    const request = options._request
    request(options, (err, resp, body) => {
      if (err) {
        resolve({ code: err.code || 'UNKNOWN', status: null, raw: null, body: null })
        return
      }
      resolve({
        code: null,
        status: resp.statusCode,
        raw: (resp.request && resp.request.uri && resp.request.uri.path) || null,
        body: typeof body === 'string' ? body : (Buffer.isBuffer(body) ? body.toString('utf8') : JSON.stringify(body))
      })
    })
  })
}

async function main () {
  const pkgDir = process.argv[2]
  const inputsSource = process.argv[3] || '-'
  const request = loadRequest(pkgDir)

  const lines = inputsSource === '-'
    ? fs.readFileSync(0, 'utf8').split('\n')
    : fs.readFileSync(inputsSource, 'utf8').split('\n')
  const inputs = lines.filter(l => l.trim()).map(l => JSON.parse(l))

  const server = await fixtureServer()
  const port = server.address().port
  const base = `http://127.0.0.1:${port}`

  for (const input of inputs) {
    const options = {
      url: base + input.route,
      method: input.method,
      qs: input.params,
      followRedirect: !!input.followRedirect,
      followAllRedirects: !!input.followRedirect,
      gzip: !!input.gzip,
      timeout: 5000,
      _request: request
    }
    if (input.header != null) options.headers = { 'x-a': input.header }
    if (input.method === 'POST') options.body = 'payload'

    const observation = await once(server, options)
    observation.i = input.i
    process.stdout.write(JSON.stringify({ ok: true, out: observation, i: input.i }) + '\n')
  }
  server.close()
  process.exit(0)
}

main().catch(err => {
  process.stderr.write('runner failed: ' + err.message + '\n')
  process.exit(1)
})
