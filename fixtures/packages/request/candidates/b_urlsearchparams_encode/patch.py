"""candidate/b · urlsearchparams-encode — the sneaky platform-primitive swap."""

from __future__ import annotations

from pathlib import Path

OLD = """Querystring.prototype.stringify = function (obj) {
  return (this.useQuerystring)
    ? this.rfc3986(this.lib.stringify(obj,
      this.stringifyOptions.sep || null,
      this.stringifyOptions.eq || null,
      this.stringifyOptions))
    : this.lib.stringify(obj, this.stringifyOptions)
}"""

NEW = """Querystring.prototype.stringify = function (obj) {
  if (this.useQuerystring) {
    return this.rfc3986(this.lib.stringify(obj,
      this.stringifyOptions.sep || null,
      this.stringifyOptions.eq || null,
      this.stringifyOptions))
  }
  // MODERNIZED: use the platform URLSearchParams instead of the qs package
  const params = new URLSearchParams()
  for (const key of Object.keys(obj || {})) {
    const value = obj[key]
    if (Array.isArray(value)) {
      for (const item of value) { params.append(key, item) }
    } else {
      params.append(key, value)
    }
  }
  return this.rfc3986(params.toString())
}"""


def apply(tree) -> None:
    src = tree / "node_modules" / "request" / "lib" / "querystring.js"
    text = src.read_text()
    assert OLD in text, "expected Querystring.stringify not found"
    src.write_text(text.replace(OLD, NEW))
