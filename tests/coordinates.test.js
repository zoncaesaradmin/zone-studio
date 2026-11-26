import { test } from 'node:test';
import { strict as assert } from 'node:assert';
import { parseCoordinates } from '../src/coordinates.js';

test('accepts map copy-paste coordinate formats in latitude, longitude order', () => {
  assert.deepEqual(parseCoordinates(' 18.5204, 73.8567 '), {lat: 18.5204, lon: 73.8567});
  assert.deepEqual(parseCoordinates('-33.8 151.2'), {lat: -33.8, lon: 151.2});
  assert.deepEqual(parseCoordinates('41°24\'12.2"N 2°10\'26.5"E'), {lat: 41 + 24 / 60 + 12.2 / 3600, lon: 2 + 10 / 60 + 26.5 / 3600});
  assert.deepEqual(parseCoordinates('41°24.5′S, 2°10.5′W'), {lat: -(41 + 24.5 / 60), lon: -(2 + 10.5 / 60)});
  assert.deepEqual(parseCoordinates('90, -180'), {lat: 90, lon: -180});
});

test('rejects incomplete, ambiguous and out-of-range coordinates', () => {
  for (const text of ['', '12', '12,', '12, 13, 14', '91, 0', '0 181', 'Infinity, 0', '12°60\'N 30°0\'E', '-12°N, 30°E', '12°E 30°N']) {
    assert.throws(() => parseCoordinates(text), undefined, text);
  }
});
