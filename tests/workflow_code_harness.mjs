import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const workflow = JSON.parse(
  fs.readFileSync(path.join(root, 'workflows', 'ad-video-shot-list-from-product-brief.json'), 'utf8')
);
const prepareNode = workflow.nodes.find((item) => item.name === 'Prepare brief requests');
const buildNode = workflow.nodes.find((item) => item.name === 'Build shot rows');
assert.ok(prepareNode && prepareNode.type === 'n8n-nodes-base.code', 'workflow must contain the Prepare brief requests Code node');
assert.ok(buildNode && buildNode.type === 'n8n-nodes-base.code', 'workflow must contain the Build shot rows Code node');
const realRows = JSON.parse(fs.readFileSync(path.join(root, 'examples', 'real-run.json'), 'utf8'));
const sampleInput = JSON.parse(fs.readFileSync(path.join(root, 'examples', 'input-real-run.json'), 'utf8'));
const sampleTable = JSON.parse(fs.readFileSync(path.join(root, 'examples', 'sample-shot-table.json'), 'utf8'));
const sampleRender = JSON.parse(fs.readFileSync(path.join(root, 'examples', 'sample-render-payload.json'), 'utf8'));

const defaultSettings = {
  briefColumn: 'product_brief',
  referenceVideoColumn: 'reference_video_url',
  keywordColumn: 'keyword',
  defaultKeyword: 'Nike',
  country: 'US',
  maxVideos: 1,
  maxBriefs: 5,
  spendBufferUsd: 0.5,
  renderWebhookUrl: 'https://example.com/REPLACE-WITH-YOUR-RENDER-WEBHOOK',
};

function runPrepare(sheetRows, config = defaultSettings) {
  const $input = { all: () => sheetRows.map((json) => ({ json })) };
  const $ = (name) => {
    assert.equal(name, 'Set workflow settings');
    return { first: () => ({ json: config }) };
  };
  const fn = new Function('$input', '$', prepareNode.parameters.jsCode);
  return fn($input, $);
}

function runBuild(apiItems, prepared, config = defaultSettings) {
  const $input = { all: () => apiItems.map((json) => ({ json })) };
  const $ = (name) => {
    if (name === 'Set workflow settings') return { first: () => ({ json: config }) };
    if (name === 'Prepare brief requests') return { all: () => prepared };
    throw new Error('unexpected node ' + name);
  };
  const fn = new Function('$input', '$', buildNode.parameters.jsCode);
  return fn($input, $);
}

const brief = sampleInput.productBrief;
const sheetRows = [
  { brief_id: 'folding-desk', product_brief: `  ${brief}  `, reference_video_url: '', keyword: ' Nike ' },
  { brief_id: 'folding-desk', product_brief: 'Second variant brief', reference_video_url: 'https://www.facebook.com/ads/library/?id=965234616610113', keyword: 'ignored' },
  { brief_id: '', product_brief: '   ', keyword: 'empty brief is skipped' },
  { brief_id: '', product_brief: 'Third brief with two reference URLs', reference_video_url: 'https://example.com/a.mp4, https://example.com/b.mp4', keyword: '' },
];
const prepared = runPrepare(sheetRows);
assert.equal(prepared.length, 3, 'blank brief rows are skipped');
assert.equal(prepared[0].json.briefId, 'folding-desk');
assert.equal(prepared[0].json.productBrief, brief);
assert.deepEqual(prepared[0].json.actorInput, {
  productBrief: brief,
  country: 'US',
  maxVideos: 1,
  activeStatus: 'active',
  keyword: 'Nike',
});
assert.equal(prepared[0].json.maxTotalChargeUsd, '0.59005');
assert.equal(prepared[0].json.requested, 3);
assert.equal(prepared[0].json.truncated, 0);
assert.equal(prepared[1].json.briefId, 'folding-desk-2', 'duplicate brief ids get a suffix');
assert.deepEqual(prepared[1].json.actorInput, {
  productBrief: 'Second variant brief',
  country: 'US',
  maxVideos: 1,
  activeStatus: 'active',
  videoUrls: ['https://www.facebook.com/ads/library/?id=965234616610113'],
});
assert.deepEqual(prepared[2].json.actorInput.videoUrls, ['https://example.com/a.mp4', 'https://example.com/b.mp4']);
assert.equal('keyword' in prepared[2].json.actorInput, false, 'videoUrls replaces keyword');

const limited = runPrepare(sheetRows, { ...defaultSettings, maxBriefs: 2, maxVideos: 3 });
assert.equal(limited.length, 2);
assert.equal(limited[0].json.maxTotalChargeUsd, '0.77005');
assert.equal(limited[0].json.truncated, 1);
assert.equal(limited[0].json.actorInput.maxVideos, 3);

const clamped = runPrepare(sheetRows, { ...defaultSettings, maxVideos: 99, maxBriefs: 0 });
assert.equal(clamped.length, 1, 'maxBriefs lower bound keeps one brief');
assert.equal(clamped[0].json.actorInput.maxVideos, 50, 'maxVideos clamps to 50');

assert.deepEqual(runPrepare([]), []);
assert.deepEqual(runPrepare([{ product_brief: '' }]), []);

const preparedSample = runPrepare([{ brief_id: 'folding-desk', product_brief: brief, keyword: 'Nike' }]);
const built = runBuild([realRows], preparedSample);
assert.equal(built.length, 1, 'build returns one item per brief');
assert.equal(built[0].json.shotCount, 28);
assert.equal(built[0].json.variantCount, 1);
assert.equal(built[0].json.rows.length, 28);
assert.equal(built[0].json.renderVariants.length, 1);
assert.deepEqual(built[0].json.rows, sampleTable, 'workflow rows match committed sample-shot-table.json');
assert.equal(built[0].json.renderVariants[0].variant_id, 'folding-desk-965234616610113-script');
assert.equal(built[0].json.renderVariants[0].renderWebhookUrl, defaultSettings.renderWebhookUrl);
assert.equal(built[0].json.renderVariants[0].shots.length, 14);
assert.equal(built[0].json.renderVariants[0].shots[0].visual_direction, sampleRender[0].shots[0].visual_direction);
assert.equal(built[0].json.rows[0].variant_type, 'script_skeleton');
assert.equal(built[0].json.rows[14].variant_type, 'reference_breakdown');
assert.equal(built[0].json.rows[0].words, 7);
assert.equal(built[0].json.rows[0].status, 'ok');
assert.equal(built[0].json.rows[0].charged, 'false');

// HTTP failure, empty response, no_results, Actor error row and malformed row all stay visible.
const failed = runBuild([{ error: { message: 'HTTP 500: boom' } }], preparedSample)[0].json;
assert.equal(failed.rows.length, 1);
assert.equal(failed.rows[0].variant_type, 'error');
assert.equal(failed.rows[0].status, 'error');
assert.equal(failed.rows[0].error_message, 'HTTP 500: boom');
assert.equal(failed.renderVariants.length, 0);

const empty = runBuild([[]], preparedSample)[0].json;
assert.equal(empty.rows.length, 1);
assert.equal(empty.rows[0].error_message, 'Actor returned no rows');

const noResults = runBuild([{ items: [{ status: 'no_results' }] }], preparedSample)[0].json;
assert.equal(noResults.rows.length, 1);
assert.equal(noResults.rows[0].variant_type, 'no_results');
assert.equal(noResults.rows[0].status, 'no_results');

const actorError = runBuild([{ data: [{ status: 'error', ad_id: '123', error_code: 'video_download_failed', error_message: 'expired CDN link', charged: false }] }], preparedSample)[0].json;
assert.equal(actorError.rows.length, 1);
assert.equal(actorError.rows[0].variant_type, 'error');
assert.equal(actorError.rows[0].ad_id, '123');
assert.equal(actorError.rows[0].error_message, 'expired CDN link');
assert.equal(actorError.rows[0].charged, 'false');

const malformed = runBuild([{ results: [{ status: 'ok', ad_id: '999', page_name: 'Shop' }] }], preparedSample)[0].json;
assert.equal(malformed.rows.length, 1);
assert.equal(malformed.rows[0].error_message, 'Actor row had neither shots nor rewritten_script');

// Multiple briefs pair with responses by index and one failure does not stop the next brief.
const twoPrep = runPrepare([
  { brief_id: 'one', product_brief: 'First product brief', keyword: 'desk' },
  { brief_id: 'two', product_brief: 'Second product brief', keyword: 'chair' },
]);
const twoBuilt = runBuild(
  [{ error: { message: 'HTTP 502' } }, { items: [{ ...realRows[0], rewritten_script: realRows[0].rewritten_script.slice(0, 2) }] }],
  twoPrep
);
assert.equal(twoBuilt.length, 2);
assert.equal(twoBuilt[0].json.rows[0].variant_type, 'error');
assert.equal(twoBuilt[1].json.rows.filter((row) => row.variant_type === 'script_skeleton').length, 2);
assert.equal(twoBuilt[1].json.renderVariants[0].shots.length, 2);

// Pinned workflow data runs end to end through both Code nodes.
const pinned = workflow.pinData;
assert.ok(Array.isArray(pinned['Read product briefs']) && pinned['Read product briefs'].length === 1);
assert.ok(Array.isArray(pinned['Run Shot-List Actor']) && pinned['Run Shot-List Actor'].length === 1);
const preparedPinned = runPrepare(pinned['Read product briefs'].map((item) => item.json));
const builtPinned = runBuild(pinned['Run Shot-List Actor'].map((item) => item.json), preparedPinned);
assert.equal(builtPinned[0].json.rows.length, 28);

console.log('workflow code harness: all checks passed');
