"""Render a standalone CV from the public export of its designated Google Sheets tab."""

import argparse
import base64
import csv
import hashlib
import io
import json
import math
import os
import re
from collections import defaultdict
from html import escape, unescape
from pathlib import Path
from textwrap import dedent, indent
from urllib.error import URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import urlopen

COLUMNS = (
    "Section", "Title", "Subtitle", "Period", "Role_Or_Level",
    "Metric_Or_URL", "Link_Label", "Description",
)
PROFILE_IDS = {
    "name": "cvName", "headline": "cvHeadline", "location": "cvLocation",
    "phone": "cvPhone", "email": "cvEmail", "summary": "cvSummary",
    "interests": "cvInterests",
}
SECTION_HEADINGS = {
    "Experience": "Kinh nghiệm làm việc",
    "Project": "Dự án kỹ thuật",
    "Education": "Học vấn",
}


def read_export(url, limit):
    with urlopen(url, timeout=25) as response:
        payload = response.read(limit + 1)
        if len(payload) > limit:
            raise ValueError("Export exceeds the allowed size.")
        return payload, response.headers.get_content_type()


def read_cv(sheet_id, gid):
    query = urlencode({"format": "csv", "gid": gid})
    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?{query}"
    payload, _ = read_export(url, 256 * 1024)
    reader = csv.reader(io.StringIO(payload.decode("utf-8-sig"), newline=""), strict=True)
    if tuple(next(reader, [])[:len(COLUMNS)]) != COLUMNS:
        raise ValueError("The CV tab does not have the expected header row.")

    profile = {}
    sections = defaultdict(list)
    section_types = {"PersonalInfo", "Language", "Achievement", "Skill", *SECTION_HEADINGS}
    for row in reader:
        section, title, *fields = [cell.strip() for cell in (row + [""] * 8)[:8]]
        if not title:
            continue
        if section == "Profile" and title in {*PROFILE_IDS, "avatarUrl"}:
            profile[title] = fields[0]
        elif section in section_types:
            sections[section].append((title, *fields))
    if not profile and not sections:
        raise ValueError("The CV tab has no recognized content.")
    if "name" in profile and not profile["name"]:
        raise ValueError("The CV name is empty.")
    return profile, sections


def https_link(value):
    try:
        url = urlsplit(value)
    except ValueError:
        return ""
    if (url.scheme == "https" and url.hostname and not url.username and not url.password
            and not re.search(r"[\s\\]", value)):
        return escape(value)
    return ""


def replace_once(pattern, replacement, html):
    updated, count = re.subn(pattern, replacement, html, flags=re.DOTALL)
    if count != 1:
        raise ValueError("The CV template has a missing or duplicate field.")
    return updated


def replace_field(html, tag, value):
    return replace_once(
        rf'(<[a-z][a-z0-9]*[^>]*\bid="{tag}"[^>]*>).*?(</[a-z][a-z0-9]*>)',
        lambda match: match[1] + escape(value) + match[2],
        html,
    )


def replace_block(html, name, content):
    content = "\n".join(line.rstrip() for line in dedent(content).strip().splitlines())
    return replace_once(
        rf"(?m)^([ \t]*)(<!-- cv:{name} -->).*?(<!-- /cv:{name} -->)",
        lambda match: "\n".join((
            match[1] + match[2], indent(content, match[1]), match[1] + match[3],
        )),
        html,
    )


def avatar_content(value, name):
    if value and https_link(value):
        url = urlsplit(value)
        file_id = ""
        if url.hostname == "drive.google.com":
            match = re.match(r"/file/d/([-\w]+)(?:/|$)", url.path)
            file_id = match[1] if match else parse_qs(url.query).get("id", [""])[0]
        elif url.hostname == "lh3.googleusercontent.com":
            match = re.fullmatch(r"/d/([-\w]+)", url.path)
            file_id = match[1] if match else ""

        if re.fullmatch(r"[A-Za-z0-9_-]+", file_id):
            photo, mime = read_export(f"https://lh3.googleusercontent.com/d/{file_id}", 2 * 1024 * 1024)
            if mime not in {"image/jpeg", "image/png", "image/webp", "image/gif"}:
                raise ValueError("The CV photo must be a supported raster image.")
            data_url = f"data:{mime};base64,{base64.b64encode(photo).decode('ascii')}"
            return (
                f'<img src="{data_url}" alt="{escape(name)}" '
                'style="width:100%;height:100%;object-fit:cover" />'
            )

    words = name.split()
    initials = (words[0][0] + words[-1][0]) if len(words) > 1 else name[:2]
    return ('<span class="font-display text-3xl font-bold tracking-widest text-white/90">'
            f'{escape(initials.upper())}</span>')


def personal_item(row):
    title, subtitle, _, _, metric, _, _ = row
    url = https_link(metric)
    value = f'<p class="text-neutral-300">{escape(subtitle)}</p>'
    if url:
        value = (
            f'<a href="{url}" target="_blank" rel="noopener noreferrer" class="inline-flex '
            'items-center gap-1 text-neutral-200 hover:text-white underline decoration-white/35 '
            'underline-offset-2 transition-colors font-mono text-[11.5px]">'
            f'<span>{escape(subtitle)}</span><span class="no-print text-[10px] opacity-75">↗</span></a>'
        )
    return f'<div><p class="font-semibold text-white">{escape(title)}</p>{value}</div>'


def percent(value, default):
    try:
        number = float(value.rstrip("%"))
        return f"{max(0, min(100, number)):g}" if math.isfinite(number) else str(default)
    except ValueError:
        return str(default)


def language_item(row):
    title, subtitle, _, role, _, _, _ = row
    level = f'<span class="text-neutral-400">{escape(subtitle)}</span>' if subtitle else ""
    return (
        '<div><div class="flex justify-between mb-1">'
        f'<span>{escape(title)}</span>{level}</div><div class="h-1.5 w-full bg-white/20">'
        f'<div class="h-full bg-white" style="width: {percent(role, 0)}%"></div></div></div>'
    )


def achievement_section(rows):
    if not rows:
        return ""
    entries = "\n".join(
        f'<p><strong class="font-semibold text-white">{escape(title)}:</strong> {escape(detail)}</p>'
        for title, detail, *_ in rows
    )
    return f'''
        <div class="border-t border-white/20"></div>
        <section class="space-y-2.5">
          <h2 class="font-display text-sm tracking-widest uppercase font-semibold text-white">Thành tích</h2>
          <div class="space-y-2 text-[11.5px] text-neutral-300">{entries}</div>
        </section>
    '''


def timeline_item(row, education):
    title, subtitle, period, role, metric, label, description = row
    badge = f'<span class="text-[11.5px] font-bold">{escape(metric)}</span>' if education and metric else ""
    url = https_link(metric) if not education else ""
    link = (
        f'<a class="no-print underline" href="{url}" target="_blank" '
        f'rel="noopener noreferrer">{escape(label or "Liên kết ↗")}</a>'
        if url else ""
    )
    org = (
        f'<a class="text-[12px] font-bold uppercase text-[#2B2B2B] underline" href="{url}" '
        f'target="_blank" rel="noopener noreferrer">{escape(title)}</a>'
        if url else f'<p class="text-[12px] font-bold uppercase text-[#2B2B2B]">{escape(title)}</p>'
    )
    metadata = f'<div class="flex items-center justify-end gap-2">{badge}{link}</div>' if badge or link else ""
    role_text = f'<p class="text-[12px] font-semibold">{escape(role)}</p>' if role else ""
    return f'''
      <div class="grid grid-cols-1 sm:grid-cols-12 gap-2 sm:gap-0">
        <div class="sm:col-span-4 pr-4">
          {org}
          <p class="text-[11.5px] text-neutral-500">{escape(subtitle)}</p>
          <p class="text-[11px] text-neutral-500 mt-0.5">{escape(period)}</p>
        </div>
        <div class="sm:col-span-8 relative sm:pl-6 sm:border-l border-neutral-400">
          <span class="hidden sm:block absolute -left-[5px] top-1.5 w-2.5 h-2.5 rounded-full bg-[#3B3B3B]"></span>
          {role_text}{metadata}
          <p class="text-[12px] text-neutral-600 mt-1 leading-relaxed">{escape(description)}</p>
        </div>
      </div>
    '''


def page_section(heading, items, layout):
    return f'''
          <section>
            <h2 class="font-display text-base font-semibold uppercase tracking-wider text-[#2B2B2B] pb-1.5 border-b border-neutral-400">{heading}</h2>
            <div class="mt-3.5 {layout}">{items}</div>
          </section>
    '''


def render_sections(sections):
    content = []
    for section, heading in SECTION_HEADINGS.items():
        if sections[section]:
            entries = "\n".join(timeline_item(row, section == "Education") for row in sections[section])
            content.append(page_section(heading, entries, "space-y-4"))
    if sections["Skill"]:
        bars = "\n".join(
            f'<div><p class="mb-1">{escape(title)}</p><div class="h-1.5 w-full bg-neutral-200">'
            f'<div class="h-full bg-[#3B3B3B]" style="width: {percent(role, 75)}%"></div></div></div>'
            for title, _, _, role, *_ in sections["Skill"]
        )
        content.append(page_section(
            "Kỹ năng", bars,
            "grid grid-cols-1 sm:grid-cols-2 gap-x-8 gap-y-3.5 text-[11px] "
            "uppercase tracking-wider font-medium text-[#2B2B2B]",
        ))
    return "\n".join(content)


def render(html, profile, sections):
    for field, element_id in PROFILE_IDS.items():
        if field in profile:
            html = replace_field(html, element_id, profile[field])
    if "name" in profile:
        name = profile["name"]
        html = replace_once(r"<title>.*?</title>", lambda _: f"<title>CV — {escape(name)}</title>", html)
    else:
        match = re.search(r'<h1 id="cvName"[^>]*>([^<]*)</h1>', html)
        if not match:
            raise ValueError("The CV template is missing its name field.")
        name = unescape(match[1])

    html = replace_once(
        r'(<div id="avatarBox"[^>]*>).*?(</div>)',
        lambda match: match[1] + avatar_content(profile.get("avatarUrl"), name) + match[2],
        html,
    )
    for name, content in {
        "personal": "\n".join(map(personal_item, sections["PersonalInfo"])),
        "languages": "\n".join(map(language_item, sections["Language"])),
        "achievements": achievement_section(sections["Achievement"]),
        "sections": render_sections(sections),
    }.items():
        html = replace_block(html, name, content)
    return html


def enable_live_refresh(html, endpoint):
    if not re.fullmatch(r"https://script\.google\.com/macros/s/[A-Za-z0-9_-]+/exec", endpoint):
        raise ValueError("CV_LIVE_ENDPOINT must be a deployed Google Apps Script /exec URL.")
    script_path = Path(__file__).with_name("live_cv.js")
    script = script_path.read_text(encoding="utf-8").replace(
        "__CV_LIVE_ENDPOINT__", json.dumps(endpoint), 1,
    )
    digest = base64.b64encode(hashlib.sha256(script.encode("utf-8")).digest()).decode("ascii")
    html = replace_once(
        r"script-src 'sha256-[A-Za-z0-9+/=]+'",
        lambda match: match[0] + f" 'sha256-{digest}'",
        html,
    )
    html = replace_once(
        r"connect-src 'none'",
        "connect-src https://script.google.com https://script.googleusercontent.com",
        html,
    )
    return replace_once(r"</body>", lambda _: f"<script>{script}</script>\n</body>", html)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    sheet_id = os.environ.get("CV_SHEET_ID", "").strip()
    gid = os.environ.get("CV_SHEET_GID", "").strip() or "0"
    endpoint = os.environ.get("CV_LIVE_ENDPOINT", "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", sheet_id):
        parser.exit(1, "Set CV_SHEET_ID to the Google Sheets document ID.\n")
    if not re.fullmatch(r"[0-9]+", gid):
        parser.exit(1, "CV_SHEET_GID must be a numeric tab ID.\n")
    try:
        profile, sections = read_cv(sheet_id, gid)
        html = render(args.template.read_text(encoding="utf-8"), profile, sections)
        if endpoint:
            html = enable_live_refresh(html, endpoint)
        if sheet_id in html:
            raise ValueError("The source spreadsheet ID must not be published.")
    except (URLError, OSError, UnicodeError, csv.Error, ValueError) as error:
        # Network exceptions can contain the private export URL.
        detail = str(error) if type(error) is ValueError else type(error).__name__
        parser.exit(1, f"CV sync failed: {detail}\n")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(html, encoding="utf-8")
    print("Rendered the CV from the configured Google Sheets tab.")


if __name__ == "__main__":
    main()
