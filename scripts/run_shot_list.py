#!/usr/bin/env python3
"""Run the Meta Ad Video Shot-List Scraper on product briefs and write a flat shot table.

Standard library only. Calls the Apify run-sync-get-dataset-items endpoint once per brief,
splits every returned row into script skeleton shots and reference breakdown shots, and writes
JSON and CSV rows. Supports --dry-run and a mock --endpoint for offline tests.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

ACTOR_URL = "https://apify.com/benthepythondev/ad-video-shot-list-api"
DEFAULT_ENDPOINT = "https://api.apify.com/v2/acts/benthepythondev~ad-video-shot-list-api/run-sync-get-dataset-items"
DEFAULT_MAX_VIDEOS = 1
DEFAULT_MAX_BRIEFS = 5
DEFAULT_COUNTRY = "US"
DEFAULT_KEYWORD = "Nike"
DEFAULT_SPEND_BUFFER_USD = 0.50
DEFAULT_BRIEF_COLUMN = "product_brief"
DEFAULT_REFERENCE_COLUMN = "reference_video_url"
DEFAULT_KEYWORD_COLUMN = "keyword"
CSV_COLUMNS = [
    "brief_id",
    "product_brief",
    "variant_id",
    "variant_type",
    "variant_label",
    "shot_number",
    "start_s",
    "end_s",
    "duration_s",
    "shot_job",
    "visual",
    "voiceover",
    "on_screen_text",
    "words",
    "hook_type",
    "hook_summary",
    "product_reveal_s",
    "pacing_cuts_per_10s",
    "video_duration_s",
    "ad_id",
    "ad_url",
    "page_name",
    "source_type",
    "status",
    "charged",
    "error_message",
    "analyzed_at",
]


def env_int(name: str, default: int) -> int:
    value = os.environ.get(name, "").strip()
    if not value:
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc


def clean(value: object) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split()).strip()


def num(value: object):
    if value is None or value == "" or isinstance(value, bool):
        return ""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return ""
    if number != number or number in (float("inf"), float("-inf")):
        return ""
    return int(number) if number.is_integer() and "." not in str(value) else number


def count_words(value: object) -> int:
    text = clean(value)
    return len(text.split()) if text else 0


def normalize_country(value: object) -> str:
    country = clean(value).upper()
    if country == "ALL":
        return country
    if len(country) != 2 or not country.isalpha():
        raise ValueError("country must be a two-letter ISO code or ALL")
    return country


def parse_ints(value: object, *, name: str, low: int, high: int, default: int) -> int:
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        raise ValueError(f"{name} must be an integer")
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if str(value).strip() not in (str(number), str(value)):
        raise ValueError(f"{name} must be an integer")
    if number < low or number > high:
        raise ValueError(f"{name} must be between {low} and {high}")
    return number


def split_urls(value: object) -> list[str]:
    text = "" if value is None else str(value)
    parts = [part.strip() for part in text.replace(";", ",").split()]
    urls: list[str] = []
    for chunk in parts:
        for candidate in chunk.split(","):
            candidate = candidate.strip()
            if candidate.lower().startswith(("http://", "https://")) and candidate not in urls:
                urls.append(candidate)
    return urls


def build_input(
    product_brief: object,
    *,
    video_urls: object = None,
    keyword: object = DEFAULT_KEYWORD,
    country: object = DEFAULT_COUNTRY,
    max_videos: object = DEFAULT_MAX_VIDEOS,
) -> dict:
    brief = clean(product_brief)
    if not brief:
        raise ValueError("product_brief is required")
    videos = split_urls(video_urls)
    max_v = parse_ints(max_videos, name="max_videos", low=1, high=50, default=DEFAULT_MAX_VIDEOS)
    payload: dict = {
        "productBrief": brief,
        "country": normalize_country(country),
        "maxVideos": max_v,
        "activeStatus": "active",
    }
    if videos:
        payload["videoUrls"] = videos
    else:
        kw = clean(keyword) or DEFAULT_KEYWORD
        if len(kw) > 200:
            raise ValueError("keyword must be at most 200 characters")
        payload["keyword"] = kw
    return payload


def estimate_cost_usd(max_videos: object = DEFAULT_MAX_VIDEOS, buffer_usd: object = DEFAULT_SPEND_BUFFER_USD) -> float:
    max_v = parse_ints(max_videos, name="max_videos", low=1, high=50, default=DEFAULT_MAX_VIDEOS)
    try:
        buffer = float(buffer_usd)
    except (TypeError, ValueError) as exc:
        raise ValueError("buffer_usd must be a number") from exc
    if buffer < 0:
        raise ValueError("buffer_usd must not be negative")
    # ad-shot-list $0.04 + script-rewrite $0.02 + up to 3 extra started minutes ($0.03) per video
    return round(max_v * (0.04 + 0.02 + 0.03) + 0.00005 + buffer, 5)


def read_briefs_csv(
    path: str,
    *,
    brief_column: str = DEFAULT_BRIEF_COLUMN,
    reference_column: str = DEFAULT_REFERENCE_COLUMN,
    keyword_column: str = DEFAULT_KEYWORD_COLUMN,
) -> list[dict]:
    location = pathlib.Path(path)
    if not location.is_file():
        raise ValueError(f"CSV file not found: {path}")
    with location.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("CSV has no header row")
        header_map = {name.strip().lower(): name for name in reader.fieldnames}
        if brief_column.strip().lower() not in header_map:
            raise ValueError(f"CSV has no {brief_column!r} column")
        brief_key = header_map[brief_column.strip().lower()]
        reference_key = header_map.get(reference_column.strip().lower())
        keyword_key = header_map.get(keyword_column.strip().lower())
        id_key = header_map.get("brief_id") or header_map.get("brief id")
        rows: list[dict] = []
        for raw in reader:
            brief = clean(raw.get(brief_key))
            if not brief:
                continue
            rows.append({
                "brief_id": clean(raw.get(id_key)) if id_key else "",
                "product_brief": brief,
                "reference_video_url": clean(raw.get(reference_key)) if reference_key else "",
                "keyword": clean(raw.get(keyword_key)) if keyword_key else "",
            })
    if not rows:
        raise ValueError("CSV has no product brief rows")
    return rows


def prepare_briefs(
    rows: list[dict],
    *,
    country: object = DEFAULT_COUNTRY,
    max_videos: object = DEFAULT_MAX_VIDEOS,
    max_briefs: object = DEFAULT_MAX_BRIEFS,
    default_keyword: str = DEFAULT_KEYWORD,
    spend_buffer_usd: object = DEFAULT_SPEND_BUFFER_USD,
) -> dict:
    limit = parse_ints(max_briefs, name="max_briefs", low=1, high=50, default=DEFAULT_MAX_BRIEFS)
    max_v = parse_ints(max_videos, name="max_videos", low=1, high=50, default=DEFAULT_MAX_VIDEOS)
    ceiling = estimate_cost_usd(max_v, spend_buffer_usd)
    counts: dict[str, int] = {}
    requests: list[dict] = []
    skipped = 0
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            skipped += 1
            continue
        brief = clean(row.get("product_brief"))
        if not brief:
            skipped += 1
            continue
        base_id = clean(row.get("brief_id")) or f"brief-{len(requests) + 1:02d}"
        counts[base_id] = counts.get(base_id, 0) + 1
        brief_id = base_id if counts[base_id] == 1 else f"{base_id}-{counts[base_id]}"
        actor_input = build_input(
            brief,
            video_urls=row.get("reference_video_url"),
            keyword=row.get("keyword") or default_keyword,
            country=country,
            max_videos=max_v,
        )
        requests.append({
            "brief_id": brief_id,
            "product_brief": brief,
            "input": actor_input,
            "max_charge_usd": ceiling,
        })
    truncated = max(0, len(requests) - limit)
    requests = requests[:limit]
    return {
        "requests": requests,
        "briefs": {
            "requested": len(rows),
            "valid": len(requests) + truncated,
            "skipped": skipped,
            "truncated": truncated,
            "max_briefs": limit,
            "max_videos": max_v,
        },
        "max_charge_usd": ceiling,
    }


def empty_row(brief_id: str, product_brief: str, **extra) -> dict:
    row = {name: "" for name in CSV_COLUMNS}
    row.update({"brief_id": brief_id, "product_brief": product_brief})
    row.update(extra)
    return row


def shot_rows_from(
    brief_id: str,
    product_brief: str,
    actor_row: dict,
    shots: list,
    kind: str,
    default_time: str | None = None,
) -> list[dict]:
    ad_id = clean(actor_row.get("ad_id"))
    page_name = clean(actor_row.get("page_name"))
    variant_id = f"{brief_id}-{ad_id or 'ad'}-{kind}"
    variant_type = "script_skeleton" if kind == "script" else "reference_breakdown"
    label = (
        f"Script skeleton for {brief_id}"
        if kind == "script"
        else f"Reference shots from {page_name}" if page_name else "Reference shots"
    )
    base = {
        "hook_type": clean(actor_row.get("hook_type")),
        "hook_summary": clean(actor_row.get("hook_summary")),
        "product_reveal_s": num(actor_row.get("product_reveal_s")),
        "pacing_cuts_per_10s": num(actor_row.get("pacing_cuts_per_10s")),
        "video_duration_s": num(actor_row.get("video_duration_s")),
        "ad_id": ad_id,
        "ad_url": clean(actor_row.get("ad_url")),
        "page_name": page_name,
        "source_type": clean(actor_row.get("source_type")),
        "status": "ok",
        "charged": "true" if actor_row.get("charged") is True else "false" if actor_row.get("charged") is False else "",
        "error_message": "",
        "analyzed_at": clean(actor_row.get("analyzed_at")) or (default_time or ""),
    }
    out: list[dict] = []
    for index, shot in enumerate(shots):
        shot = shot if isinstance(shot, dict) else {}
        start = num(shot.get("start_s"))
        end = num(shot.get("end_s"))
        duration = ""
        if start != "" and end != "" and float(end) >= float(start):
            duration = round(float(end) - float(start), 3)
        visual = clean(shot.get("visual_direction") if kind == "script" else shot.get("visual_beat"))
        voiceover = clean(shot.get("voiceover_line") if kind == "script" else shot.get("voiceover"))
        out.append(empty_row(
            brief_id,
            product_brief,
            variant_id=variant_id,
            variant_type=variant_type,
            variant_label=label,
            shot_number=num(shot.get("shot_number")) or index + 1,
            start_s=start,
            end_s=end,
            duration_s=duration,
            shot_job=clean(shot.get("shot_job")) or "b_roll",
            visual=visual,
            voiceover=voiceover,
            on_screen_text=clean(shot.get("on_screen_text")),
            words=count_words(voiceover),
            **base,
        ))
    return out


def build_shot_rows(
    brief_id: str,
    product_brief: str,
    response: object,
    *,
    default_time: str | None = None,
) -> tuple[list[dict], list[dict]]:
    rows: list[dict] = []
    render_variants: list[dict] = []
    error = ""
    actor_rows: list = []
    if isinstance(response, list):
        actor_rows = response
    elif isinstance(response, dict):
        if response.get("error"):
            err = response.get("error")
            error = clean(err.get("message") if isinstance(err, dict) else err) or "Actor request failed"
        elif isinstance(response.get("items"), list):
            actor_rows = response["items"]
        elif isinstance(response.get("data"), list):
            actor_rows = response["data"]
        elif isinstance(response.get("results"), list):
            actor_rows = response["results"]
        elif response:
            actor_rows = [response]
    elif response is None:
        error = "Empty Actor response"
    elif not isinstance(response, (list, dict)):
        error = clean(response) or "Actor request failed"
    if error:
        rows.append(empty_row(
            brief_id, product_brief,
            variant_id=f"{brief_id}-error", variant_type="error", variant_label="Request error",
            status="error", error_message=error, analyzed_at=default_time or "",
        ))
        return rows, render_variants
    if not actor_rows:
        rows.append(empty_row(
            brief_id, product_brief,
            variant_id=f"{brief_id}-empty", variant_type="error", variant_label="Empty Actor response",
            status="error", error_message="Actor returned no rows", analyzed_at=default_time or "",
        ))
        return rows, render_variants
    for actor_row in actor_rows:
        if not isinstance(actor_row, dict):
            continue
        status = clean(actor_row.get("status"))
        ad_id = clean(actor_row.get("ad_id"))
        page_name = clean(actor_row.get("page_name"))
        if status == "no_results":
            rows.append(empty_row(
                brief_id, product_brief,
                variant_id=f"{brief_id}-no-results", variant_type="no_results",
                variant_label="No video ads found", status="no_results",
                error_message="No matching video ads found; widen the keyword or pass a reference video URL",
                analyzed_at=clean(actor_row.get("analyzed_at")) or (default_time or ""),
            ))
            continue
        if status == "error" or (actor_row.get("error_code") and status != "ok"):
            rows.append(empty_row(
                brief_id, product_brief,
                variant_id=f"{brief_id}-{ad_id or 'row'}-error", variant_type="error",
                variant_label="Actor error row", ad_id=ad_id,
                ad_url=clean(actor_row.get("ad_url")), page_name=page_name,
                source_type=clean(actor_row.get("source_type")), status="error",
                charged="true" if actor_row.get("charged") is True else "false" if actor_row.get("charged") is False else "",
                error_message=clean(actor_row.get("error_message")) or clean(actor_row.get("error_code")) or "Actor returned an error row",
                analyzed_at=clean(actor_row.get("analyzed_at")) or (default_time or ""),
            ))
            continue
        scripts = actor_row.get("rewritten_script") if isinstance(actor_row.get("rewritten_script"), list) else []
        refs = actor_row.get("shots") if isinstance(actor_row.get("shots"), list) else []
        if scripts:
            rows.extend(shot_rows_from(brief_id, product_brief, actor_row, scripts, "script", default_time))
            render_variants.append({
                "brief_id": brief_id,
                "variant_id": f"{brief_id}-{ad_id or 'ad'}-script",
                "product_brief": product_brief,
                "ad_id": ad_id,
                "ad_url": clean(actor_row.get("ad_url")),
                "page_name": page_name,
                "hook_type": clean(actor_row.get("hook_type")),
                "hook_summary": clean(actor_row.get("hook_summary")),
                "video_duration_s": num(actor_row.get("video_duration_s")),
                "pacing_cuts_per_10s": num(actor_row.get("pacing_cuts_per_10s")),
                "product_reveal_s": num(actor_row.get("product_reveal_s")),
                "shots": [
                    {
                        "shot_number": num(shot.get("shot_number")) or i + 1,
                        "start_s": num(shot.get("start_s")),
                        "end_s": num(shot.get("end_s")),
                        "shot_job": clean(shot.get("shot_job")) or "b_roll",
                        "visual_direction": clean(shot.get("visual_direction")),
                        "voiceover_line": clean(shot.get("voiceover_line")),
                        "on_screen_text": clean(shot.get("on_screen_text")),
                    }
                    for i, shot in enumerate(s for s in scripts if isinstance(s, dict))
                ],
            })
        if refs:
            rows.extend(shot_rows_from(brief_id, product_brief, actor_row, refs, "reference", default_time))
        if not scripts and not refs:
            rows.append(empty_row(
                brief_id, product_brief,
                variant_id=f"{brief_id}-{ad_id or 'row'}-empty", variant_type="error",
                variant_label="No shots in Actor row", ad_id=ad_id,
                ad_url=clean(actor_row.get("ad_url")), page_name=page_name, status="error",
                error_message="Actor row had neither shots nor rewritten_script",
                analyzed_at=clean(actor_row.get("analyzed_at")) or (default_time or ""),
            ))
    return rows, render_variants


def request_shot_list(
    endpoint: str,
    token: str,
    actor_input: dict,
    *,
    max_charge_usd: float,
    probe: bool = False,
    timeout: int = 300,
) -> object:
    separator = "&" if "?" in endpoint else "?"
    query = urllib.parse.urlencode({
        "timeout": str(timeout),
        "memory": "512",
        "format": "json",
        "clean": "true",
        "maxTotalChargeUsd": f"{max_charge_usd:.5f}",
    })
    url = f"{endpoint}{separator}{query}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "User-Agent": "ad-video-shot-list-api-n8n-workflow/1.0",
    }
    if probe:
        headers["X-IE-Probe"] = "1"
    request = urllib.request.Request(
        url, data=json.dumps(actor_input).encode("utf-8"), headers=headers, method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout + 30) as response:
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        return {"error": {"message": f"HTTP {exc.code}: {detail}"}}
    except urllib.error.URLError as exc:
        return {"error": {"message": f"Request failed: {exc.reason}"}}
    try:
        return json.loads(body) if body.strip() else []
    except json.JSONDecodeError:
        return {"error": {"message": "Endpoint returned non-JSON text"}}


def write_json(rows: list[dict], path: object) -> None:
    if not path:
        return
    location = pathlib.Path(str(path))
    location.parent.mkdir(parents=True, exist_ok=True)
    location.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_csv(rows: list[dict], path: object) -> None:
    if not path:
        return
    location = pathlib.Path(str(path))
    location.parent.mkdir(parents=True, exist_ok=True)
    with location.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in CSV_COLUMNS})


def write_github_output(path: str, outputs: dict[str, str]) -> None:
    if not path:
        return
    with open(path, "a", encoding="utf-8") as handle:
        for key, value in outputs.items():
            text = str(value)
            if "\n" in text:
                handle.write(f"{key}<<SHOT_LIST_EOF\n{text}\nSHOT_LIST_EOF\n")
            else:
                handle.write(f"{key}={text}\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate ad-video shot lists and script skeletons from product briefs")
    parser.add_argument("--token", default=os.environ.get("APIFY_TOKEN") or os.environ.get("SHOT_LIST_APIFY_TOKEN"))
    parser.add_argument("--brief", default=os.environ.get("SHOT_LIST_BRIEF", ""))
    parser.add_argument("--input-csv", default=os.environ.get("SHOT_LIST_INPUT_CSV", ""))
    parser.add_argument("--brief-column", default=os.environ.get("SHOT_LIST_BRIEF_COLUMN", DEFAULT_BRIEF_COLUMN))
    parser.add_argument("--reference-video-column", default=os.environ.get("SHOT_LIST_REFERENCE_COLUMN", DEFAULT_REFERENCE_COLUMN))
    parser.add_argument("--keyword-column", default=os.environ.get("SHOT_LIST_KEYWORD_COLUMN", DEFAULT_KEYWORD_COLUMN))
    parser.add_argument("--video-url", default=os.environ.get("SHOT_LIST_VIDEO_URL", ""))
    parser.add_argument("--keyword", default=os.environ.get("SHOT_LIST_KEYWORD", DEFAULT_KEYWORD))
    parser.add_argument("--country", default=os.environ.get("SHOT_LIST_COUNTRY", DEFAULT_COUNTRY))
    parser.add_argument("--max-videos", type=int, default=env_int("SHOT_LIST_MAX_VIDEOS", DEFAULT_MAX_VIDEOS))
    parser.add_argument("--max-briefs", type=int, default=env_int("SHOT_LIST_MAX_BRIEFS", DEFAULT_MAX_BRIEFS))
    parser.add_argument("--spend-buffer-usd", type=float, default=float(os.environ.get("SHOT_LIST_SPEND_BUFFER_USD", DEFAULT_SPEND_BUFFER_USD)))
    parser.add_argument("--max-charge-usd", type=float, default=None)
    parser.add_argument("--output", default=os.environ.get("SHOT_LIST_OUTPUT_PATH", "shot-table.json"))
    parser.add_argument("--csv", default=os.environ.get("SHOT_LIST_CSV_PATH", ""))
    parser.add_argument("--github-output", default="")
    parser.add_argument("--endpoint", default=os.environ.get("SHOT_LIST_ENDPOINT", DEFAULT_ENDPOINT))
    parser.add_argument("--probe", action="store_true", help="Add the X-IE-Probe header for live QA checks")
    parser.add_argument("--dry-run", action="store_true", help="Print the Actor input and exit without a request")
    args = parser.parse_args(argv)
    try:
        if args.brief and args.input_csv:
            raise ValueError("use --brief or --input-csv, not both")
        if args.input_csv:
            rows = read_briefs_csv(
                args.input_csv,
                brief_column=args.brief_column,
                reference_column=args.reference_video_column,
                keyword_column=args.keyword_column,
            )
        elif args.brief:
            rows = [{
                "brief_id": "",
                "product_brief": args.brief,
                "reference_video_url": args.video_url,
                "keyword": args.keyword,
            }]
        else:
            raise ValueError("provide --brief, --input-csv or SHOT_LIST_BRIEF")
        prepared = prepare_briefs(
            rows,
            country=args.country,
            max_videos=args.max_videos,
            max_briefs=args.max_briefs,
            spend_buffer_usd=args.spend_buffer_usd,
        )
    except ValueError as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2
    if args.dry_run:
        print(json.dumps(prepared, indent=2, ensure_ascii=False))
        return 0
    token = clean(args.token)
    if not token:
        print("Invalid input: APIFY_TOKEN or --token is required", file=sys.stderr)
        return 2
    all_rows: list[dict] = []
    all_variants: list[dict] = []
    errors = 0
    for request in prepared["requests"]:
        ceiling = args.max_charge_usd if args.max_charge_usd is not None else request["max_charge_usd"]
        response = request_shot_list(
            args.endpoint, token, request["input"], max_charge_usd=ceiling, probe=args.probe
        )
        rows, variants = build_shot_rows(request["brief_id"], request["product_brief"], response)
        if any(row.get("variant_type") == "error" for row in rows):
            errors += 1
        all_rows.extend(rows)
        all_variants.extend(variants)
    write_json(all_rows, args.output)
    write_csv(all_rows, args.csv)
    script_rows = sum(1 for row in all_rows if row.get("variant_type") == "script_skeleton")
    write_github_output(args.github_output, {
        "count": str(len(all_rows)),
        "variants": str(len(all_variants)),
        "script_shots": str(script_rows),
        "errors": str(errors),
        "output_path": str(args.output),
        "csv_path": str(args.csv),
    })
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
