import assert from 'node:assert/strict';
import { test } from 'node:test';
import { hasReportedZeroPricing } from '../research/model-pool/quality/reported-pricing.mjs';

test('reported zero pricing requires at least one entry', () => {
  assert.equal(hasReportedZeroPricing({}), false);
  assert.equal(hasReportedZeroPricing({ prompt: '0' }), true);
  assert.equal(hasReportedZeroPricing({ prompt: 0, completion: '0' }), true);
});

test('reported pricing rejects values other than explicit zero', () => {
  for (const value of [null, false, '', ' ', [], [0], {}, 1, '1']) {
    assert.equal(hasReportedZeroPricing({ prompt: '0', completion: value }), false);
  }
});

test('reported pricing is a map rather than a scalar or list', () => {
  for (const pricing of [null, undefined, false, 0, '0', [], [0]]) {
    assert.equal(hasReportedZeroPricing(pricing), false);
  }
});
