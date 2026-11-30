import '../research/evidence-preparation/test-prepare.mjs';
import '../research/evidence-preparation/test-receipt.mjs';
import '../research/evidence-preparation/test-source-custody.mjs';
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {cases} from '../research/evidence-preparation/fixtures.mjs';
import {compareCodeUnits} from '../research/evidence-preparation/ordering.mjs';

test('research ordering and frozen fixture identity are locale-independent',()=>{
  assert.deepEqual(['a','Z','10','2','é','e'].sort(compareCodeUnits),['10','2','Z','a','e','é']);
  assert.equal(createHash('sha256').update(JSON.stringify(cases)).digest('hex'),
    '612a444d9bd3996fa2d3c13e9d63dd870d9df2f2c9a780581f23165aa4318621');
});

import '../research/evidence-preparation/test-admission.mjs';

import '../research/evidence-preparation/test-usage.mjs';

import '../research/evidence-preparation/test-live-custody.mjs';

import '../research/evidence-preparation/test-heldout.mjs';

import '../research/evidence-preparation/test-heldout-archive.mjs';

import '../research/evidence-preparation/test-semantic-refresh.mjs';
