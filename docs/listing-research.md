# Listing research: ad-video shot lists and script skeletons from product briefs in n8n (github and apify)

Date: 2026-12-21
Store: GitHub release plus Apify Actor workflow wrapper
Actor: `benthepythondev/ad-video-shot-list-api` (`r6TUxUU4amYjg62aC`), product `prd_dfbc182b9bbd45a0`

## Search terms and live premise checks

- n8n template search `ad video shot list` on 2026-12-21: 11 workflows. Top results are video generation and publishing pipelines: 9200 (NanoBanana, Seedream, GPT-4o, Veo 3), 13015 (video ad clones with NanoBanana, Kling, Airtable, Blotato), 17058 (product video Shorts from Telegram photos with OpenAI and AtlasCloud), 9152 (Google Veo 3, Gemini and Airtable), 24676 (bulk Shopify video ad variants with OpenAI and Creatomate), 22251 (UGC video ad variants from Google Sheets with GenMagic and Gmail), 19545 (video ad scenes from URLs with Tavily, Gemini, OpenAI and JSON2Video), 10393 (UGC product ad video via Telegram, Gemini and Kie.ai Veo3.1). None turns a product brief into a shot table with an original script skeleton using this Actor.
- n8n template search `video ad script n8n` on 2026-12-21: same 11 workflows.
- n8n template search `product brief shot list` on 2026-12-21: 1 workflow, ID 19756 "Prepare Whisk AI product image briefs with Google Sheets and Google Drive", unrelated image brief prep.
- n8n template search `shot list script` on 2026-12-21: 1 workflow, ID 22797 "Generate and edit AI music videos from shot lists with Treza", unrelated music video tool.
- GitHub repository search `ad-video-shot-list+n8n` on 2026-12-21: `total_count: 0`; `product+brief+shot+list+n8n`: `total_count: 0`.
- Target repository `benthepythondev00/ad-video-shot-list-api-n8n-workflow` answered HTTP 404 before publish.
- Actor is live and public: `benthepythondev/ad-video-shot-list-api` (`r6TUxUU4amYjg62aC`), title "Meta Ad Video Shot-List Scraper - Hook, Script & Brief API", categories `MARKETING`, `AI`, `SOCIAL_MEDIA`, build 1.0.7 (`hmIP2lDpRz3xO7i7r`), 173 total runs after this job's sample run, 1 total user, 29 of 29 public runs SUCCEEDED in the last 30 days, 0 reviews and 0 bookmarks. The Actor Store page and `.md` mirror answer HTTP 200. The `.md` mirror already has a "Use via Apify API, n8n, or MCP" section with one curl example; no importable workflow exists.
- Listingrail free tool page `https://listingrail.com/tools/ad-video-shot-list/` answered HTTP 200 on 2026-12-21. It is a browser editor that imports one Actor JSON row and exports CSV or print.
- Pricing on 2026-12-21: the active pricing entry started 2026-12-07 and carries legacy `listing` and `listing-with-details` events from the prior Actor in the slot, so the Store header reads "from $2.00 / 1,000 listings" and successful runs report `charged: false` for the shot-list events. The published pay-per-event entry takes effect 2026-12-22T11:50:57Z: `ad-shot-list` `$0.04` Free and Bronze, `$0.035` Silver, `$0.03` Gold and above; `script-rewrite` `+$0.02` Free and Bronze, `+$0.018` Silver, `+$0.015` Gold and above; `extra-video-minute` `+$0.01` per started minute over 120 seconds.
- Fresh live run on 2026-12-21: the input in `examples/input-real-run.json` (`productBrief` for a folding wall desk, `keyword: "Nike"`, `country: "US"`, `maxVideos: 1`) SUCCEEDED as run `8bSZV9AZiEzgcnVVK`, dataset `BEFm5hQctAG635Zlq`, in 17.6 seconds wall clock. It returned one `ok` row: ad `965234616610113`, page `Fit2Run, The Runner's Superstore`, `video_duration_s: 22.5`, `hook_type: "pattern_interrupt"`, `pacing_cuts_per_10s: 6.22`, `product_reveal_s: null`, 14 `shots` and 14 `rewritten_script` entries. Platform usage was `$0.00231`; the run reported `charged: false` under the legacy pricing entry and `events_charged` zero for all three published events.

## Rivals

| Rival | What it does | What this bundle adds |
|---|---|---|
| [n8n template 9200](https://n8n.io/workflows/9200/) | Automate and publish video ad campaigns with NanoBanana, Seedream, GPT-4o and Veo 3. | Multi-account generation and publishing pipeline. This bundle needs one Apify token, deconstructs a source video ad into timed shots, and writes a sheet-ready shot table with an original script skeleton. |
| [n8n template 13015](https://n8n.io/workflows/13015/) | Create automated video ad clones with NanoBanana, Kling, Airtable and Blotato. | Clone generation with several paid providers. This bundle returns a structured shot breakdown and script skeleton you can review before rendering. |
| [n8n template 22251](https://n8n.io/workflows/22251/) | Create UGC video ad variants from Google Sheets with GenMagic and Gmail. | Generation and email delivery with another paid service. Here the Google Sheet is both the brief input and the shot table output, and the render step is an optional webhook you own. |
| [n8n template 24676](https://n8n.io/workflows/24676/) | Create bulk Shopify video ad variants with OpenAI and Creatomate. | Shopify-specific bulk generation. No reference shot breakdown or product-brief script skeleton. |
| [n8n template 19756](https://n8n.io/workflows/19756/) | Prepare Whisk AI product image briefs with Google Sheets and Google Drive. | Product image brief prep, not video shots or script skeletons. |
| [Listingrail shot list maker](https://listingrail.com/tools/ad-video-shot-list/) | Free browser editor that imports one Actor JSON row, times voiceover words against an ad slot and exports CSV or print. | Manual editing surface. This workflow automates batch briefs to the same shot structure and links back to the editor for review. |

## Voice of the customer

No written reviews exist on the Actor page on 2026-12-21 (0 ratings, 0 reviews). The n8n template results show that existing ad-video templates lead with render pipelines that require several paid AI accounts and API keys, while the Actor README's own "Use via Apify API, n8n, or MCP" section shows buyers already expect an n8n HTTP Request call. The gap this bundle fills is the work between the product brief and the render step: structured shot timings, a reference breakdown and an original script skeleton in a sheet, with no Facebook login or community node.

## Applied

- Workflow title: `Generate ad-video shot lists and script skeletons from a product brief`
- Repository: `benthepythondev00/ad-video-shot-list-api-n8n-workflow` with release `v1.0.0`
- Headline: Importable n8n workflow and GitHub Action that read product briefs from Google Sheets, call the Meta Ad Video Shot-List Scraper via HTTP Request, split variants into script skeleton and reference breakdown shot rows, append them to Google Sheets and offer a disabled render webhook.
- Description: Leads with the concrete fields (`script_skeleton`, `reference_breakdown`, `shot_job`, `visual`, `voiceover`, `on_screen_text`, `words`), both delivery paths (n8n and GitHub Action), the pinned live sample data, dated pricing, error handling, comparison and FAQ.
- Why: The Actor is live and returns real rows, its README already names n8n as a client, and the free Listingrail editor needs an upstream workflow to feed it. No n8n template or GitHub repository runs this Actor. n8n template library submissions are skipped per Ben 2026-10-06, and the Creator Hub account has one template from another product in review while new creators can submit one at a time, so the public GitHub workflow and release are the primary surface this week.

## Feature baseline

- Importable n8n workflow JSON with sticky notes: baseline (the checked n8n ad-video templates all publish importable JSON); ours: yes, `workflows/ad-video-shot-list-from-product-brief.json`, tested by `test_workflow_shape` and `test_notes_and_no_embedded_credentials`
- Google Sheets briefs as the input source: baseline (template 22251 reads Google Sheets); ours: yes, `Read product briefs` plus column settings, tested by `test_google_sheets_nodes` and `test_code_node_harness`
- One HTTP Request node to a live API: differentiator for this category (0 of the checked templates runs this Actor); ours: yes, `Run Shot-List Actor` calls the Actor `run-sync-get-dataset-items` endpoint, tested by `test_http_node_maps_inputs_to_actor`
- Splits variants into a Google Sheets shot table: differentiator (0 of the checked templates writes one row per shot); ours: yes, `script_skeleton` and `reference_breakdown` rows, tested by `test_code_node_harness` and `test_committed_examples_and_snapshot`
- Pinned sample data in the workflow: differentiator (0 of the checked templates ships pinned sample data); ours: yes, `pinData` on `Read product briefs` and `Run Shot-List Actor`, tested by `test_notes_and_no_embedded_credentials` and `test_code_node_harness`
- Error handling per brief without stopping the batch: baseline (templates usually fail the execution); ours: yes, `error` and `no_results` rows, tested by `test_code_node_harness`
- Optional render node: baseline (templates 9200, 13015, 22251 and 24676 bundle render providers); ours: disabled webhook node plus payload example, no vendor account required, tested by `test_optional_render_node`
- GitHub Action and stdlib runner with JSON and CSV output: differentiator (0 of the checked templates publishes a repo runner); ours: yes, tested by `test_cli_against_mock_apify_endpoint` and `test_action_and_docs`
- Built-in renderer with vendor account: baseline (templates 9200, 13015, 22251, 24676); ours: missing by design (optional webhook only).

## AI search (GEO/AEO)

- "How do I generate an ad-video shot list and script skeleton from a product brief in n8n?": answered by the README H1, intro, Quick start, FAQ "How do I generate an ad-video shot list and script skeleton from a product brief in n8n?" and `workflows/ad-video-shot-list-from-product-brief.json`.
- "Is there an n8n workflow for Meta Ad Library video shot lists?": answered by the README comparison table and FAQ, plus the n8n template search check on 2026-12-21.
- "How much does one product brief cost on Apify?": answered by the README Cost section and FAQ with dated event prices and the Actor pricing link.
- "What is the difference between script skeleton and reference breakdown rows?": answered by the README "How variants and the shot table work" section and FAQ.
- "Does the workflow need a Facebook login or Gemini key?": answered by the README FAQ "Does the workflow need a Facebook login or a Gemini API key?".
- "Can I render the video after the shot table?": answered by the README "Optional render step" section, `examples/sample-render-payload.json` and FAQ.

## Rank after live

(day 7 and day 30 reads are appended here by the engine)
