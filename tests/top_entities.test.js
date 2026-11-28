'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { getTopEntities } = require('../public/app.js');

test('sorts employers descending by count', () => {
    const records = [
        { employment: { employer: 'Alpha Corp' } },
        { employment: { employer: 'Beta LLC' } },
        { employment: { employer: 'Beta LLC' } },
        { employment: { employer: 'Gamma Co' } },
        { employment: { employer: 'Gamma Co' } },
        { employment: { employer: 'Gamma Co' } }
    ];

    const result = getTopEntities(records, 'employer');
    assert.deepEqual(result, [
        { name: 'Gamma Co', count: 3 },
        { name: 'Beta LLC', count: 2 },
        { name: 'Alpha Corp', count: 1 }
    ]);
});

test('handles ties deterministically', () => {
    const records = [
        { employment: { employer: 'Zeta Builders' } },
        { employment: { employer: 'Alpha Builders' } },
        { employment: { employer: 'Zeta Builders' } },
        { employment: { employer: 'Alpha Builders' } },
        { employment: { employer: 'Mega Builders' } }
    ];

    const result = getTopEntities(records, 'employer');
    assert.deepEqual(result, [
        { name: 'Alpha Builders', count: 2 },
        { name: 'Zeta Builders', count: 2 },
        { name: 'Mega Builders', count: 1 }
    ]);
});

test('slices to Top 10 by default and Top 20 when specified', () => {
    const records = [];
    for (let i = 1; i <= 25; i++) {
        const count = 26 - i;
        for (let j = 0; j < count; j++) {
            records.push({
                recruiting_agency: { name: `Agency ${String(i).padStart(2, '0')}` }
            });
        }
    }

    const top10 = getTopEntities(records, 'recruiting_agency');
    assert.equal(top10.length, 10);
    assert.deepEqual(top10[0], { name: 'Agency 01', count: 25 });
    assert.deepEqual(top10[9], { name: 'Agency 10', count: 16 });

    const top20 = getTopEntities(records, 'recruiting_agency', 20);
    assert.equal(top20.length, 20);
    assert.deepEqual(top20[0], { name: 'Agency 01', count: 25 });
    assert.deepEqual(top20[19], { name: 'Agency 20', count: 6 });
});

test('normalizes whitespace and case while aggregating counts', () => {
    const records = [
        { employment: { employer: '  Fides   Team  DOO ' } },
        { employment: { employer: 'FIDES TEAM DOO' } },
        { employment: { employer: 'fides team doo' } },
        { employer: 'FIDES TEAM DOO' },
        { recruiting_agency: { name: '  Ruposhi\tBangla  Overseas ' } },
        { recruiting_agency: { name: 'RUPOSHI BANGLA OVERSEAS' } },
        { recruiting_agency: { name: 'Ruposhi Bangla Overseas' } }
    ];

    const topEmployers = getTopEntities(records, 'employer');
    assert.equal(topEmployers.length, 1);
    assert.equal(topEmployers[0].count, 4);
    assert.equal(topEmployers[0].name.toLowerCase(), 'fides team doo');

    const topAgencies = getTopEntities(records, 'recruiting_agency');
    assert.equal(topAgencies.length, 1);
    assert.equal(topAgencies[0].count, 3);
    assert.equal(topAgencies[0].name.toLowerCase(), 'ruposhi bangla overseas');
});

test('ignores empty, null, undefined, and malformed records', () => {
    const records = [
        null,
        undefined,
        {},
        { employment: null },
        { employment: { employer: null } },
        { employment: { employer: '' } },
        { employment: { employer: '    \t\n ' } },
        { recruiting_agency: null },
        { recruiting_agency: { name: '   ' } },
        { employer: 'Top Direct Employer' },
        { recruiting_agency: { name: 'Valid Agency' } }
    ];

    assert.deepEqual(getTopEntities(null, 'employer'), []);
    assert.deepEqual(getTopEntities(undefined, 'employer'), []);
    assert.deepEqual(getTopEntities([], 'employer'), []);
    assert.deepEqual(getTopEntities(records, 'employer', 0), []);
    assert.deepEqual(getTopEntities(records, 'employer'), [
        { name: 'Top Direct Employer', count: 1 }
    ]);
    assert.deepEqual(getTopEntities(records, 'recruiting_agency'), [
        { name: 'Valid Agency', count: 1 }
    ]);
});
