"""candidate/a · promise-rewrite — the modernization that changes the contract."""

from __future__ import annotations

from pathlib import Path

NEW_INDEX = '''\'use strict\'

// candidate/a: "modern" entry point. Keeps the callback signature for
// compatibility but reshapes the body into a {status, body} object —
// "the API everyone actually wants".
const request = require(\'./request\')

const modern = function (options, callback) {
  request(options, function (err, resp, body) {
    if (callback) {
      callback(err, resp, err ? null : { status: resp && resp.statusCode, body: body })
    }
  })
}

Object.assign(modern, request)
module.exports = modern
'''


def apply(tree) -> None:
    (tree / "node_modules" / "request" / "index.js").write_text(NEW_INDEX)
