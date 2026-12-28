'use strict';
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const compressed = Buffer.from(fs.readFileSync(path.join(__dirname, 'runtime-source.gz.b64'), 'utf8').trim(), 'base64');
const target = path.join(__dirname, '.runtime.generated.cjs');
fs.writeFileSync(target, zlib.gunzipSync(compressed), { mode: 0o600 });
require(target);
