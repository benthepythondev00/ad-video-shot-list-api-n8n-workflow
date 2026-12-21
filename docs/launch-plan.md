# Launch plan: Generate ad-video shot lists and script skeletons from a product brief

Date: 2026-12-21
Store: GitHub release plus Apify Actor workflow wrapper
Actor: `benthepythondev/ad-video-shot-list-api`

## Launch week

- Day 1: publish the public repository `benthepythondev00/ad-video-shot-list-api-n8n-workflow` with tag `v1.0.0`, and confirm the release, workflow JSON, runner and examples answer anonymously. Repo homepage points to `https://listingrail.com/tools/ad-video-shot-list/`; README links the Actor API docs, Markdown mirror, llms.txt docs repo and OSS starter kit.
- Day 1: verify the live Actor remains public and the published pricing entry is active after 2026-12-22T11:50:57Z; refresh `examples/` only if the Actor output contract changes.
- Day 2: read the repository page, raw workflow JSON and release page from a logged-out request; confirm the workflow JSON parses and the pinned sample rows match the committed sample table.
- Day 3: check whether n8n's public template search indexes a workflow for `ad video shot list` or `product brief shot list` from another creator; if a relevant community thread asks about product brief to video shot lists, answer once with the public repository and Actor docs. No posting by the engine without Ben's word.
- Day 4-7: check GitHub clones, traffic and release downloads, plus Apify Actor runs and users. Do not submit to the n8n Creator Hub while another template is in review or while n8n submissions stay skipped per Ben 2026-10-06; revisit only if Ben changes that instruction.
- Day 7: decide whether a community node is justified. The action plan says add one only if the template gets usage; target is at least 25 imports or 10 Actor runs attributed to the workflow before proposing a node.

## Measure

- Day 7 and day 30: Apify Actor `totalUsers30Days`, `totalUsers90Days`, `totalRuns`, public run success rate and earnings from the Apify API and Console.
- GitHub repository page views, clones and release downloads from the GitHub API once traffic is enabled.
- First external workflow use: a clone or download that is not from the owner, and the first paid `ad-shot-list` or `script-rewrite` event outside the owner's test runs.
- If 30 days pass with no new Actor users or workflow downloads, the next lever is the Actor README n8n section, the Actor llms.txt docs repo and the Listingrail tool page, not more copies of the same template.
