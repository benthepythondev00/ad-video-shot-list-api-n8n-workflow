# Generate ad-video shot lists and script skeletons from a product brief

An importable **n8n workflow** and matching **GitHub Action** that read product briefs from Google Sheets, call the [Meta Ad Video Shot-List Scraper - Hook, Script & Brief API](https://apify.com/benthepythondev/ad-video-shot-list-api) on Apify, and write one flat shot row per shot to a Google Sheet. Every successful video row returns both the original reference breakdown (`shots`) and an original script skeleton (`rewritten_script`) adapted to the product brief.

It is built for ad creative teams, UGC agencies and performance marketers who keep product briefs and shot lists in Google Sheets and want script drafts inside n8n before a render step.

The workflow needs one Apify API token, a Google Sheets OAuth connection and one spreadsheet. It needs no Facebook login, no Instagram cookie, no Gemini key, no database and no community node. The optional render node is disabled until you point it at your own renderer webhook.

## Live sample run

A real run on 21 December 2026 (`8bSZV9AZiEzgcnVVK`, build 1.0.7) sent this input:

```json
{
  "productBrief": "Folding wall-mounted desk for small apartments: folds flat against the wall, holds a laptop and monitor, $249 with free shipping, for remote workers in studio apartments.",
  "keyword": "Nike",
  "country": "US",
  "maxVideos": 1,
  "activeStatus": "active"
}
```

The Actor returned one `ok` row from the Meta Ad Library: ad `965234616610113` from `Fit2Run, The Runner's Superstore`, 22.5 seconds, `hook_type: "pattern_interrupt"`, `pacing_cuts_per_10s: 6.22`, 14 reference shots and 14 `rewritten_script` entries. The workflow and runner split that row into 28 flat rows: 14 `script_skeleton` rows for the folding desk brief and 14 `reference_breakdown` rows for the source ad. The full row is in [examples/real-run.json](examples/real-run.json), the input in [examples/input-real-run.json](examples/input-real-run.json), and the flat table in [examples/sample-shot-table.json](examples/sample-shot-table.json) and [examples/sample-shot-table.csv](examples/sample-shot-table.csv).

The free **Video ad shot list maker** on Listingrail at [listingrail.com/tools/ad-video-shot-list/](https://listingrail.com/tools/ad-video-shot-list/) can open the same Actor JSON in a browser, time the shots and export CSV or print.

## What is in this repository

- `workflows/ad-video-shot-list-from-product-brief.json`: importable n8n workflow with five sticky notes, a daily 08:00 schedule, a Set node for every setting, a Google Sheets read of the `Briefs` tab, a Code node that validates briefs and builds the Actor input plus spending ceiling, an HTTP Request to `run-sync-get-dataset-items`, a Code node that splits variants into shot rows and render payloads, a Split Out node plus Google Sheets append to the `Shot Table` tab, and a disabled optional render webhook. It ships pinned sample data for the two Code nodes.
- `action.yml` and `scripts/run_shot_list.py`: composite GitHub Action and standard-library Python runner that run the same Actor on a brief or CSV, split the same rows, and write JSON and CSV shot tables.
- `examples/real-run.json`: raw Actor rows from the live 21 December 2026 run.
- `examples/input-real-run.json`: the input used for that live run.
- `examples/input-briefs.csv`: copy-paste `Briefs` tab rows for the same brief.
- `examples/sample-shot-table.json` and `examples/sample-shot-table.csv`: the 28 flat shot rows built from that run.
- `examples/sample-render-payload.json`: one render webhook payload for the script skeleton variant.
- `data/actor.json`: snapshot of the public Actor metadata and pay-per-event pricing, checked by `scripts/generate_snapshot.py --check`.
- `tests/`: offline Python tests and a Node harness that executes both workflow Code nodes and asserts the workflow rows equal the committed sample table.
- `docs/listing-research.md` and `docs/launch-plan.md`: dated search checks, rival comparison, feature baseline and launch plan.

## Quick start in n8n

1. Create a Google Sheet with two tabs. Name the first tab `Briefs` and put this header row in row 1:
   `brief_id,product_brief,reference_video_url,keyword`
   Add one product brief per row, or paste [examples/input-briefs.csv](examples/input-briefs.csv). `brief_id` is optional (blank rows get `brief-01`, `brief-02` and so on). Put a public video URL or Meta Ad Library URL in `reference_video_url`, or a Meta Ad Library search keyword in `keyword`; if both are empty the Actor searches `defaultKeyword` (default `Nike`). Name the second tab `Shot Table` and paste this header row in row 1:
   `brief_id,product_brief,variant_id,variant_type,variant_label,shot_number,start_s,end_s,duration_s,shot_job,visual,voiceover,on_screen_text,words,hook_type,hook_summary,product_reveal_s,pacing_cuts_per_10s,video_duration_s,ad_id,ad_url,page_name,source_type,status,charged,error_message,analyzed_at`
2. In Apify Console create an API token at https://console.apify.com/settings/integrations. In n8n create an **HTTP Request** credential of type **Header Auth**. Set the header name to `Authorization` and the value to `Bearer YOUR_APIFY_TOKEN` (the full header is `Authorization: Bearer YOUR_APIFY_TOKEN`). Select that credential on **Run Shot-List Actor**. Never paste a token into the workflow JSON.
3. In n8n create a **Google Sheets OAuth2 API** credential. Select it on **Read product briefs** and **Append shot table to Google Sheets**. Copy the spreadsheet ID from the Google Sheet URL (`https://docs.google.com/spreadsheets/d/<SPREADSHEET_ID>/edit`) and replace `REPLACE_GOOGLE_SHEET_ID` on both Google Sheets nodes with it.
4. In n8n create a new workflow, choose **Import from File** and select `workflows/ad-video-shot-list-from-product-brief.json`.
5. Edit **Set workflow settings** if your columns or limits differ from the defaults in the table below.
6. Click **Execute workflow** once to confirm the `Shot Table` rows. Then activate **Daily brief run**.
7. To render script skeletons, set `renderWebhookUrl` in **Set workflow settings** and enable **Optional render webhook**. Leave the node disabled if you only need the sheet and JSON payloads.

The workflow ships pinned sample data on **Read product briefs** and **Run Shot-List Actor** from the live run above. In the n8n editor, pinned data lets you preview the two Code nodes before connecting Apify or Google Sheets; production runs ignore pinned data and read the live sheet and Actor.

## Workflow settings

| Setting | Default | What it does |
|---|---|---|
| `briefColumn` | `product_brief` | Header in the `Briefs` tab that holds the product brief. Matched case-insensitively. |
| `referenceVideoColumn` | `reference_video_url` | Optional header with public video or Meta Ad Library URLs, separated by commas, spaces or newlines. |
| `keywordColumn` | `keyword` | Optional header with a Meta Ad Library search keyword per brief. |
| `defaultKeyword` | `Nike` | Keyword sent when a row has neither a video URL nor a keyword. |
| `country` | `US` | Two-letter ISO country code or `ALL` sent as `country`. |
| `maxVideos` | `1` | Videos analyzed per brief, 1 to 50. Non-paying Apify accounts are capped at 3 videos per run unless a BYOK key is passed directly to the Actor. |
| `maxBriefs` | `5` | Maximum briefs sent in one run, 1 to 50. Extra briefs are counted and not sent. |
| `spendBufferUsd` | `0.5` | Added to the per-brief `maxTotalChargeUsd` ceiling. |
| `renderWebhookUrl` | placeholder | Only used by **Optional render webhook** when you enable it. |

**Prepare brief requests** builds one Actor input per brief: `productBrief`, `country`, `maxVideos`, `activeStatus: "active"`, and either `videoUrls` or `keyword`. It computes `maxTotalChargeUsd = maxVideos x (0.04 + 0.02 + 0.03) + 0.00005 + spendBufferUsd` (for example `0.59005` at the default 1 video and `0.50` buffer). The `0.03` per video covers up to three extra started minutes over 120 seconds. Increase `spendBufferUsd` for longer videos, because the ceiling is a cap, not a charge.

## How variants and the shot table work

Every successful Actor row with a `productBrief` returns two arrays:

- `rewritten_script`: original shots for the product brief, with `visual_direction`, `voiceover_line`, `on_screen_text` and `shot_job`. These become `script_skeleton` rows and the render payloads.
- `shots`: the source video breakdown, with `visual_beat`, `voiceover`, `on_screen_text` and `shot_job`. These become `reference_breakdown` rows so the team can compare the reference pacing with the new draft.

| Shot Table field | Source |
|---|---|
| `brief_id` | `brief_id` column in `Briefs`, or `brief-01`, `brief-02` when blank. Duplicate ids get `-2`, `-3` suffixes. |
| `product_brief` | Brief text from the sheet. |
| `variant_id` | `<brief_id>-<ad_id>-script` or `<brief_id>-<ad_id>-reference`. |
| `variant_type` | `script_skeleton`, `reference_breakdown`, `error` or `no_results`. |
| `variant_label` | Human label for the variant. |
| `shot_number`, `start_s`, `end_s`, `duration_s` | Shot timing from the Actor row; `duration_s` is `end_s - start_s`. |
| `shot_job` | One of `hook`, `problem`, `agitation`, `product_reveal`, `demo`, `social_proof`, `objection_handle`, `offer`, `cta` or `b_roll`. |
| `visual` | `visual_direction` for script rows, `visual_beat` for reference rows. |
| `voiceover` | `voiceover_line` for script rows, `voiceover` for reference rows. |
| `on_screen_text` | On-screen text for the shot. |
| `words` | Word count of the `voiceover` value. |
| `hook_type`, `hook_summary`, `product_reveal_s`, `pacing_cuts_per_10s`, `video_duration_s` | Row-level pacing and hook fields copied from the Actor row. |
| `ad_id`, `ad_url`, `page_name`, `source_type` | Source video identity from the Actor row. |
| `status` | `ok`, `error` or `no_results`. |
| `charged` | `true` or `false` from the Actor row when present. Failed rows are not charged. |
| `error_message` | Empty for `ok` rows; reason for `error` or `no_results` rows. |
| `analyzed_at` | Actor analysis timestamp, or the workflow time for request errors. |

A product brief is a structural draft. The Actor uses the reference pacing and `shot_job` sequence as a blueprint and writes original lines for your product; review the draft before filming or rendering.

## Optional render step

**Optional render webhook** is disabled by default. When enabled, each script skeleton variant becomes one POST to `renderWebhookUrl` with this JSON:

```json
{
  "brief_id": "folding-desk",
  "variant_id": "folding-desk-965234616610113-script",
  "product_brief": "Folding wall-mounted desk for small apartments...",
  "ad_id": "965234616610113",
  "ad_url": "https://www.facebook.com/ads/library/?id=965234616610113",
  "page_name": "Fit2Run, The Runner's Superstore",
  "hook_type": "pattern_interrupt",
  "video_duration_s": 22.5,
  "pacing_cuts_per_10s": 6.22,
  "shots": [
    {
      "shot_number": 1,
      "start_s": 0,
      "end_s": 1,
      "shot_job": "hook",
      "visual_direction": "Close up of hands closing a cluttered laptop on a cramped tiny table.",
      "voiceover_line": "Stuck working in a tiny studio apartment?",
      "on_screen_text": "Tiny studio apartment?"
    }
  ]
}
```

The repository ships no renderer vendor node or account. Point the webhook at any render endpoint you already use that accepts this payload. Add a community node only if the workflow gets real usage.

## Error handling

| Situation | What the workflow does |
|---|---|
| HTTP error or timeout from Apify | **Run Shot-List Actor** continues on error; **Build shot rows** writes one `error` row for that brief with the HTTP message. Other briefs still run. |
| Actor row with `status: "error"` | Written as an `error` row with `status`, `charged` and `error_message`; failed rows are not billed by the Actor. |
| Actor row with `status: "no_results"` | Written as a `no_results` row telling you to widen the keyword or pass a reference video URL. |
| Empty Actor response | Written as an `error` row with `Actor returned no rows`. |
| Brief row with empty `product_brief` | Skipped before any Actor call. |
| Row with neither video URL nor keyword | The Actor searches `defaultKeyword` (default `Nike`). Set `defaultKeyword` or add a `keyword` or `reference_video_url` column value. |
| Render webhook fails | **Optional render webhook** continues on error so the sheet writes are not blocked. |

**Run Shot-List Actor** does not retry POST requests automatically, because a timeout after Apify started a run could start a second run and bill twice. Re-run the workflow for failed briefs after checking the error row.

## Cost

Apify bills the Actor pay-per-event. On 21 December 2026 the published pricing entry takes effect on 22 December 2026 at 11:50:57 UTC. Before that effective time the legacy entry from the prior Actor in the slot is active and successful runs report `charged: false`; after it, these event prices apply:

| Event | Free / Bronze | Silver | Gold / Platinum / Diamond | When charged |
|---|---|---|---|---|
| `ad-shot-list` (primary) | `$0.040` | `$0.035` | `$0.030` | Per successfully analyzed video with a validated shot list. |
| `script-rewrite` | `+$0.020` | `+$0.018` | `+$0.015` | Only when `productBrief` is supplied and `rewritten_script` is returned. |
| `extra-video-minute` | `+$0.010` | `+$0.010` | `+$0.010` | Per started minute over 120 seconds. |
| `apify-actor-start` | `$0.00005` | `$0.000048` | `$0.000043` | Once per run start on the published entry. |

- One brief with one video and a rewrite costs about `$0.06` plus platform usage.
- Three briefs with one video each cost about `$0.18`.
- A failed or expired video row is never charged for `ad-shot-list` or `script-rewrite`.
- Non-paying Apify accounts are capped at 3 videos per run without a `geminiApiKey` supplied directly to the Actor. The workflow sends no Gemini key.
- The workflow passes `memory=512`, `timeout=300` and the computed `maxTotalChargeUsd` ceiling on each call. Lower `maxVideos`, `maxBriefs` or `spendBufferUsd` to reduce the ceiling. Check the live Actor pricing tab before budgeting because prices can change.

## GitHub Action

The same repository ships a composite GitHub Action for scheduled or CI runs without n8n:

```yaml
name: Ad video shot lists from product briefs

on:
  workflow_dispatch:

jobs:
  shot-list:
    runs-on: ubuntu-latest
    steps:
      - uses: benthepythondev00/ad-video-shot-list-api-n8n-workflow@v1.0.0
        with:
          apify_token: ${{ secrets.APIFY_TOKEN }}
          input_csv: examples/input-briefs.csv
          max_videos: "1"
          max_briefs: "5"
          output_path: shot-table.json
          csv_path: shot-table.csv
```

The Action writes JSON to `output_path` and CSV to `csv_path` and exposes six outputs: `count`, `variants`, `script_shots`, `errors`, `output_path` and `csv_path`.

Run the standard-library runner locally with Python 3.9 or newer:

```bash
APIFY_TOKEN=your_token python3 scripts/run_shot_list.py \
  --brief "Folding wall-mounted desk for small apartments, $249 with free shipping" \
  --keyword Nike \
  --output shot-table.json \
  --csv shot-table.csv
```

Or read a CSV:

```bash
APIFY_TOKEN=your_token python3 scripts/run_shot_list.py \
  --input-csv examples/input-briefs.csv \
  --brief-column product_brief \
  --output shot-table.json \
  --csv shot-table.csv
```

Print the Actor inputs and spending ceiling without calling Apify:

```bash
python3 scripts/run_shot_list.py --dry-run --input-csv examples/input-briefs.csv
```

## How it compares

The n8n public template search on 21 December 2026 returned 11 templates for `ad video shot list` and `video ad script n8n`. None runs this Actor or turns a product brief into a shot table with an original script skeleton:

| Option | What it does | What is different here |
|---|---|---|
| [n8n template 9200](https://n8n.io/workflows/9200/) | Automates and publishes video ad campaigns with NanoBanana, Seedream, GPT-4o and Veo 3. | Generation and publishing pipeline with several paid AI accounts. This repository deconstructs a reference video ad and writes a shot table from one HTTP node. |
| [n8n template 13015](https://n8n.io/workflows/13015/) | Creates video ad clones with NanoBanana, Kling, Airtable and Blotato. | Clone generation, not a structured shot table or script skeleton for a new product brief. |
| [n8n template 22251](https://n8n.io/workflows/22251/) | Creates UGC video ad variants from Google Sheets with GenMagic and Gmail. | Video generation with another paid service. Here the output is a shot-by-shot sheet and an optional render webhook you control. |
| [n8n template 24676](https://n8n.io/workflows/24676/) | Creates bulk Shopify video ad variants with OpenAI and Creatomate. | Shopify-specific variant generation; no reference shot breakdown, no free-tier Apify Actor. |
| [n8n template 19756](https://n8n.io/workflows/19756/) | Prepares Whisk AI product image briefs with Google Sheets and Google Drive. | Image brief prep, no video shots or script skeleton. |
| [Video ad shot list maker](https://listingrail.com/tools/ad-video-shot-list/) | Free browser editor that imports one Actor JSON row, times shots and exports CSV or print. | Manual editing surface. Use it together with this workflow to review or tweak the rows the workflow writes. |

## FAQ

### How do I generate an ad-video shot list and script skeleton from a product brief in n8n?

Put product briefs in the `Briefs` tab of a Google Sheet, import `workflows/ad-video-shot-list-from-product-brief.json`, connect a Google Sheets credential and an Apify Header Auth token, and run the workflow. It calls the Meta Ad Video Shot-List Scraper on Apify once per brief, splits every analyzed video into script skeleton and reference breakdown rows, and appends them to the `Shot Table` tab. For a one-off run without n8n, use the GitHub Action or `scripts/run_shot_list.py`.

### How much does one product brief cost?

On the published Apify pricing effective 22 December 2026, one analyzed video costs `$0.04` on Free and Bronze, plus `$0.02` when a `productBrief` returns `rewritten_script`, plus a `$0.00005` start event and Apify platform usage. One brief with one video costs about `$0.06`. Failed or expired video rows are not charged. Check the live Actor pricing tab before budgeting because prices can change.

### Does the workflow need a Facebook login or a Gemini API key?

No. The Actor reads public Meta Ad Library results and public video URLs without a Facebook login or cookie, and it runs without a Gemini key. Non-paying Apify accounts are capped at 3 analyzed videos per run without a BYOK key passed directly to the Actor.

### What is the difference between `script_skeleton` and `reference_breakdown` rows?

`script_skeleton` rows come from `rewritten_script` and hold the original visual direction, voiceover line and on-screen text written for your product brief. `reference_breakdown` rows come from `shots` and hold the source video's visual beats, voiceover and on-screen text. Both live in the same `Shot Table` tab, separated by `variant_id` and `variant_type`.

### Can the workflow render the video automatically?

It can call any render webhook you configure. The render branch is disabled by default. Set `renderWebhookUrl` in **Set workflow settings**, enable **Optional render webhook**, and it POSTs one JSON payload per script skeleton variant with shot timings and lines. No renderer account or vendor node is bundled.

### Does `productBrief` copy competitor ad copy or trademarks?

No. The Actor uses only the structural pacing and `shot_job` sequence as a blueprint to write an original draft for your product. The result is a draft for human review, not a finished script. This is an independent tool and is not affiliated with or endorsed by Meta, Facebook or Instagram.

### Where are the API docs?

The Actor page is https://apify.com/benthepythondev/ad-video-shot-list-api with a Markdown mirror at https://apify.com/benthepythondev/ad-video-shot-list-api.md. There is also a machine-readable documentation repository at https://github.com/benthepythondev00/ad-video-shot-list-api-llms and a free MIT starter kit with CLI, OpenAPI and Postman files at https://github.com/benthepythondev00/oss-ad-video-shot-list-api.

## Files and links

- [README.md](https://github.com/benthepythondev00/ad-video-shot-list-api-n8n-workflow/blob/main/README.md)
- [ad-video-shot-list-from-product-brief.json](https://github.com/benthepythondev00/ad-video-shot-list-api-n8n-workflow/blob/main/workflows/ad-video-shot-list-from-product-brief.json)
- [action.yml](https://github.com/benthepythondev00/ad-video-shot-list-api-n8n-workflow/blob/main/action.yml)
- [run_shot_list.py](https://github.com/benthepythondev00/ad-video-shot-list-api-n8n-workflow/blob/main/scripts/run_shot_list.py)
- [sample-shot-table.json](https://github.com/benthepythondev00/ad-video-shot-list-api-n8n-workflow/blob/main/examples/sample-shot-table.json)
- [sample-shot-table.csv](https://github.com/benthepythondev00/ad-video-shot-list-api-n8n-workflow/blob/main/examples/sample-shot-table.csv)
- [real-run.json](https://github.com/benthepythondev00/ad-video-shot-list-api-n8n-workflow/blob/main/examples/real-run.json)
- [listing-research.md](https://github.com/benthepythondev00/ad-video-shot-list-api-n8n-workflow/blob/main/docs/listing-research.md)
- [launch-plan.md](https://github.com/benthepythondev00/ad-video-shot-list-api-n8n-workflow/blob/main/docs/launch-plan.md)
- Actor API docs: https://apify.com/benthepythondev/ad-video-shot-list-api
- Actor Markdown mirror: https://apify.com/benthepythondev/ad-video-shot-list-api.md
- Free shot list editor: https://listingrail.com/tools/ad-video-shot-list/
- Apify Actor runs API: https://docs.apify.com/api/v2/act-runs-post
- n8n HTTP Request node: https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/
- n8n Google Sheets node: https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.googlesheets/
- GitHub Action metadata syntax: https://docs.github.com/en/actions/sharing-automations/creating-actions/metadata-syntax-for-github-actions

## Attribution and license

Operator: [Listingrail](https://listingrail.com/). Product and checkout: [Meta Ad Video Shot-List Scraper on Apify](https://apify.com/benthepythondev/ad-video-shot-list-api). Data sources: public Meta Ad Library results and public video URLs only. Independent tool, not affiliated with or endorsed by Meta, Facebook or Instagram.

MIT for this documentation and template repository. The Actor and its output data remain subject to the Apify Store terms and applicable privacy law.
