const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const root = path.resolve(__dirname, '..');
const categories = ['rainfall', 'flood_events', 'dem', 'rivers', 'boundaries'];

test('required storage directories and documentation exist', () => {
  for (const dir of ['interim', 'processed', 'sample', ...categories.map(c => 'raw/' + c)]) {
    assert.ok(fs.statSync(path.join(root, 'data', dir)).isDirectory(), dir);
  }
  assert.ok(fs.statSync(path.join(root, 'docs/data-sources.md')).isFile());
});

test('each category has a linked candidate and complete inventory fields', () => {
  const rows = fs.readFileSync(path.join(root, 'data/README.md'), 'utf8')
    .split(/\r?\n/).filter(line => line.startsWith('| ')).slice(1);
  const covered = new Set();
  for (const row of rows) {
    const fields = row.split('|').slice(1, -1).map(value => value.trim());
    assert.equal(fields.length, 6, row);
    assert.ok(fields.every(Boolean), row);
    assert.match(fields[1], /\(https:\/\/[^)]+\)/);
    covered.add(fields[0]);
  }
  assert.deepEqual(covered, new Set(categories));
});
