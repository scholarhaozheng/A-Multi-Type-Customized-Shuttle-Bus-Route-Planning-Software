"""Check MATLAB entry names, local Markdown targets/anchors and the data checksum."""
import argparse
import csv
import hashlib
import html
import json
import math
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote, urlsplit
from build_homepage import build as build_homepage

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def exact_local_target(document, target):
    """Resolve a repository link while checking each component's literal case."""
    current = ROOT if target.startswith("/") else document.parent
    for part in target.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            current = current.parent
            require(current == ROOT or ROOT in current.parents,
                    f"Link leaves the repository in {document}: {target}")
            continue
        require(current.is_dir(), f"Broken link in {document}: {target}")
        names = {entry.name for entry in current.iterdir()}
        if part not in names:
            alternatives = sorted(name for name in names if name.casefold() == part.casefold())
            detail = f" (case differs from {alternatives[0]!r})" if alternatives else ""
            raise ValueError(f"Broken link in {document}: {target}{detail}")
        current = current / part
    require(current.exists(), f"Broken link in {document}: {target}")
    return current


def without_fenced_code(source):
    """Exclude code examples and HTML comments from documentation checks."""
    source = re.sub(r"<!--.*?-->", "", source, flags=re.S)
    lines = []
    fence = None
    for line in source.splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence is not None:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= fence[1] and not marker[2].strip():
                fence = None
            continue
        if marker:
            fence = (marker[1][0], len(marker[1]))
            continue
        lines.append(line)
    return "\n".join(lines)


def heading_slug(heading):
    """GitHub-style slugs for text, inline code and ordinary Markdown headings."""
    heading = re.sub(r"!?\[([^]]*)\]\([^)]*\)", r"\1", heading)
    heading = re.sub(r"<[^>]+>", "", heading)
    heading = html.unescape(heading).strip().lower().replace("`", "")
    heading = re.sub(r"[^\w\- ]", "", heading)
    return heading.replace(" ", "-")


@lru_cache(maxsize=None)
def markdown_anchors(path):
    source = without_fenced_code(path.read_text(encoding="utf-8-sig"))
    anchors = set(re.findall(r"\b(?:id|name)\s*=\s*['\"]([^'\"]+)['\"]", source))
    generated = set()
    lines = source.splitlines()
    for index, line in enumerate(lines):
        match = re.match(r"^ {0,3}#{1,6}\s+(.+?)(?:\s+#+\s*)?$", line)
        heading = match[1] if match else None
        if heading is None and index + 1 < len(lines) and line.strip() and not line.startswith("    "):
            if re.fullmatch(r" {0,3}(?:=+|-+)\s*", lines[index + 1]):
                heading = line.strip()
        if heading is None:
            continue
        base = heading_slug(heading)
        slug = base
        suffix = 0
        while slug in generated:
            suffix += 1
            slug = f"{base}-{suffix}"
        generated.add(slug)
        anchors.add(slug)
    return anchors


def check_document_link(document, target):
    parsed = urlsplit(target)
    if parsed.scheme or parsed.netloc:
        return False, False
    filename, fragment = unquote(parsed.path), unquote(parsed.fragment)
    destination = exact_local_target(document, filename) if filename else document
    if fragment:
        if destination.is_dir():
            destination = exact_local_target(destination / "index.md", "README.md")
        require(destination.suffix.lower() == ".md",
                f"Cannot verify a Markdown fragment in {document}: {target}")
        require(fragment in markdown_anchors(destination),
                f"Broken heading link in {document}: {target}")
    return True, bool(fragment)


def check_example():
    """Keep the published routes, score history and timetable in agreement."""
    folder = ROOT / 'examples'
    result = json.loads((folder / 'result.json').read_text(encoding='utf-8'))
    with (folder / 'history.csv').open(newline='', encoding='utf-8') as handle:
        history = list(csv.DictReader(handle))
    with (folder / 'routes.csv').open(newline='', encoding='utf-8') as handle:
        visits = list(csv.DictReader(handle))
    with (folder / 'schedule.csv').open(newline='', encoding='utf-8') as handle:
        schedule = list(csv.DictReader(handle))
    close = lambda a, b: math.isclose(float(a), float(b), rel_tol=0, abs_tol=1e-10)
    require(len(history) == result['configuration']['MaxIterations'] + 1,
            'Example history length differs from its configuration')
    require(close(history[0]['current_score'], result['initial_score']) and
            close(history[-1]['best_score'], result['best_score']),
            'Example history and result scores differ')
    previous = float('inf')
    for iteration, row in enumerate(history):
        current, best = float(row['current_score']), float(row['best_score'])
        require(int(row['iteration']) == iteration and math.isfinite(current) and
                math.isfinite(best) and best <= current + 1e-10 and best <= previous + 1e-10,
                'Invalid example objective history')
        previous = best
    for key, score in [('initial_objective', 'initial_score'), ('objective', 'best_score')]:
        parts = result[key]
        require(close(parts['score'], result[score]) and
                close(parts['weighted_total'], 1000 * result[score]) and
                close(parts['weighted_cost'] + parts['weighted_service_quality'],
                      parts['weighted_total']), 'Example objective components do not add up')
    require(len(visits) == sum(map(len, result['best_routes'])), 'Example visit count differs')
    require(len(schedule) == sum(len(route) + 2 for route in result['best_routes'] if route),
            'Example timetable row count differs')
    for vehicle, route in enumerate(result['best_routes'], 1):
        route_rows = [row for row in visits if int(row['vehicle']) == vehicle]
        require([int(row['node']) for row in route_rows] == route and
                [int(row['position']) for row in route_rows] == list(range(1, len(route)+1)),
                f'Example route visits differ for vehicle {vehicle}')
        rows = [row for row in schedule if int(row['vehicle']) == vehicle]
        if not route:
            require(not rows, f'Unused vehicle {vehicle} has a timetable')
            continue
        require([int(row['node']) for row in rows[1:-1]] == route and
                [int(row['position']) for row in rows] == list(range(len(route)+2)),
                f'Example timetable visits differ for vehicle {vehicle}')
        require(rows[0]['node'] == rows[-1]['node'] and
                int(rows[0]['node']) > 2 * result['requests'], 'Example return depot differs')
        load, departure = 0, -float('inf')
        for position, row in enumerate(rows):
            node = int(row['node'])
            start, end = float(row['service_start']), float(row['departure'])
            require(math.isfinite(start) and math.isfinite(end) and departure <= start <= end,
                    f'Invalid example timetable order for vehicle {vehicle}')
            if 0 < position < len(rows)-1:
                load += 1 if node <= result['requests'] else -1
            require(int(row['load_after_service']) == load and
                    0 <= load <= result['capacities'][vehicle-1],
                    f'Invalid example load for vehicle {vehicle}')
            departure = end
        require(load == 0, f'Vehicle {vehicle} returns with passengers')
    return len(schedule)


def inspect():
    markdown_anchors.cache_clear()
    homepage = (ROOT / 'docs' / 'index.html').read_text(encoding='utf-8')
    require(build_homepage(homepage, ROOT / 'docs') == homepage,
            'Homepage embeds are stale; run python scripts/build_homepage.py')
    manifest = json.loads((ROOT / "data" / "data_inventory.json").read_text(encoding="utf-8"))
    source = manifest["source"]
    snapshot = ROOT / source["file"]
    require(hashlib.sha256(snapshot.read_bytes()).hexdigest() == source["sha256"], "MAT checksum mismatch")
    checked = []
    for path in sorted(ROOT.glob("*.m")):
        source = path.read_text(encoding="utf-8-sig")
        match = re.search(r"^\s*function\s+(?:\[[^]]*\]\s*=\s*|\w+\s*=\s*)?(\w+)\s*\(", source, re.M)
        require(match and match.group(1) == path.stem, f"Entry name mismatch: {path.name}")
        require(not re.search(r"^\s*pause\s*\(", source, re.M), f"Blocking pause: {path.name}")
        checked.append(path.name)
    links = 0
    anchors = 0
    for path in ROOT.rglob("*.md"):
        if ".git" in path.parts:
            continue
        source = without_fenced_code(path.read_text(encoding="utf-8-sig"))
        for match in re.finditer(r"\]\(\s*(?:<([^>]+)>|([^\s)]+))(?:\s+['\"][^)]*['\"])?\s*\)", source):
            target = match[1] or match[2]
            local, anchored = check_document_link(path, target)
            links += local
            anchors += anchored
    schedule_rows = check_example()
    return {"homepage_embeds_current": True,
            "mat_checksum_valid": True, "root_function_names_checked": len(checked),
            "example_files_consistent": True, "example_schedule_rows_checked": schedule_rows,
            "local_links_checked": links, "local_anchors_checked": anchors}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = inspect()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
