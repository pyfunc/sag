#!/usr/bin/env python3
"""SAG - Simple Activity Logger / Blog CLI.

Usage: sag <command> [args]
Commands:
  new           - Create a new blog post for today
  termin DATE   - Create a planned post for specific date (YYYY-MM-DD)
  parse         - Parse Plans section and create posts for future dates
  export        - Export all posts to HTML
  backup        - Create a local backup as tar.gz
  print         - Print all blog pages
  help          - Show this help

Date formats supported in Plans section:
  YYYY-MM-DD, DD.MM.YYYY, YYYY.MM.DD
"""

import os
import re
import sys
import tarfile
from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, Template

BLOG_DIR = Path("/home/tom/blog")
PACKAGE_DIR = Path(__file__).parent
TEMPLATES_DIR = PACKAGE_DIR / "templates"

# Initialize Jinja2 environment
jinja_env = Environment(loader=FileSystemLoader(TEMPLATES_DIR))


def get_template(date_str: str, created_date: str = None, **kwargs) -> str:
    """Generate blog post template using Jinja2."""
    if created_date is None:
        created_date = datetime.now().strftime("%a %b %d %H:%M:%S %Z %Y")
    
    # Default empty lists for sections
    context = {
        "date_str": date_str,
        "created_date": created_date,
        "wczoraj": [],
        "dzis": [],
        "zrobione": [],
        "jutro": [],
        "plany": [],
        "zdrowie": [],
    }
    context.update(kwargs)
    
    try:
        template = jinja_env.get_template("post.md")
        return template.render(**context)
    except Exception:
        # Fallback to inline template if file template not found
        fallback_template = """# Blog {{ date_str }}

- {{ created_date }}

## WCZORAJ
{% for item in wczoraj %}
- {{ item }}{% endfor %}{% if not wczoraj %}
{% endif %}

## DZIŚ
{% for item in dzis %}
- {{ item }}{% endfor %}{% if not dzis %}
{% endif %}

## ZROBIONE
{% for item in zrobione %}
- {{ item }}{% endfor %}{% if not zrobione %}
{% endif %}

## JUTRO
{% for item in jutro %}
- {{ item }}{% endfor %}{% if not jutro %}
{% endif %}

## Plany
{% for item in plany %}
- {{ item }}{% endfor %}{% if not plany %}
{% endif %}

## Zdrowie
{% for item in zdrowie %}
- {{ item }}{% endfor %}{% if not zdrowie %}
{% endif %}
"""
        template = Template(fallback_template)
        return template.render(**context)


def parse_date_flexible(date_str: str) -> tuple[str, str]:
    """Parse date in various formats and return (YYYY-MM-DD, remaining_text).
    Supports formats: DD.MM.YYYY, YYYY-MM-DD, YYYY.MM.DD
    """
    # Try YYYY-MM-DD first
    match = re.match(r"^(\d{4})-(\d{2})-(\d{2})\s+(.*)$", date_str)
    if match:
        year, month, day = match.groups()[:3]
        text = match.group(4)
        return f"{year}-{month}-{day}", text

    # Try DD.MM.YYYY
    match = re.match(r"^(\d{2})\.(\d{2})\.(\d{4})\s+(.*)$", date_str)
    if match:
        day, month, year = match.groups()[:3]
        text = match.group(4)
        return f"{year}-{month}-{day}", text

    # Try YYYY.MM.DD
    match = re.match(r"^(\d{4})\.(\d{2})\.(\d{2})\s+(.*)$", date_str)
    if match:
        year, month, day = match.groups()[:3]
        text = match.group(4)
        return f"{year}-{month}-{day}", text

    return None, None


def cmd_new():
    """Create a new blog post for today."""
    today = datetime.now().strftime("%Y-%m-%d")
    filepath = BLOG_DIR / f"{today}.md"

    if filepath.exists():
        print(f"Error: File {today}.md already exists")
        return 1

    filepath.write_text(get_template(today), encoding="utf-8")
    print(f"Created new post: {today}.md")
    return 0


def cmd_termin(date):
    """Create a planned post for a specific date."""
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
        print("Error: Invalid date format. Use YYYY-MM-DD")
        return 1

    filepath = BLOG_DIR / f"{date}.md"
    if filepath.exists():
        print(f"Error: File {date}.md already exists")
        return 1

    filepath.write_text(get_template(date), encoding="utf-8")
    print(f"Created planned post: {date}.md")
    return 0


def add_event_to_dzis(content: str, event: str) -> str:
    """Add an event to the DZIŚ section of a blog post."""
    lines = content.split("\n")
    result = []
    in_dzis = False
    added = False

    for line in lines:
        if line.startswith("## DZIŚ"):
            in_dzis = True
            result.append(line)
            result.append("")
            if not added:
                result.append(f"- {event}")
                added = True
        elif in_dzis and line.startswith("##") and not line.startswith("## DZIŚ"):
            in_dzis = False
            result.append(line)
        else:
            result.append(line)

    return "\n".join(result)


def cmd_parse():
    """Parse Plans section and create posts for future dates."""
    print("Searching Plans section in all files...")

    md_files = sorted(BLOG_DIR.glob("*.md"))

    for file_path in md_files:
        if not file_path.is_file():
            continue

        content = file_path.read_text(encoding="utf-8")

        if "## Plany" not in content:
            continue

        print(f"Processing file: {file_path.name}")

        plans_match = re.search(
            r"^## Plany\s*\n(.*?)(?=\n## |\Z)", content, re.MULTILINE | re.DOTALL
        )
        if not plans_match:
            continue

        plans_section = plans_match.group(1)

        for line in plans_section.strip().split("\n"):
            line = line.strip()
            if not line.startswith("-"):
                continue

            plan_text = line[2:].strip()
            target_date, event = parse_date_flexible(plan_text)
            if not target_date or not event:
                continue

            target_file = BLOG_DIR / f"{target_date}.md"

            if target_file.exists():
                existing_content = target_file.read_text(encoding="utf-8")
                dzis_match = re.search(
                    r"^## DZIŚ\s*\n(.*?)(?=\n## |\Z)",
                    existing_content,
                    re.MULTILINE | re.DOTALL,
                )

                if dzis_match and event in dzis_match.group(1):
                    print(f"  Event '{event}' already exists in {target_date}.md, skipping")
                    continue

                new_content = add_event_to_dzis(existing_content, event)
                target_file.write_text(new_content, encoding="utf-8")
                print(f"  Added to {target_date}.md: {event}")
            else:
                template = get_template(target_date)
                new_content = add_event_to_dzis(template, event)
                target_file.write_text(new_content, encoding="utf-8")
                print(f"  Created {target_date}.md: {event}")

    print("Finished parsing plans")
    return 0


def cmd_export():
    """Export all posts to HTML."""
    output_dir = BLOG_DIR / "export"
    output_dir.mkdir(exist_ok=True)

    date_str = datetime.now().strftime("%Y-%m-%d")
    output_file = output_dir / f"blog_{date_str}.html"

    print("Exporting blog to HTML...")

    html_header = """<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Blog</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            line-height: 1.6;
            color: #333;
            background: #f5f5f5;
        }
        h1 { text-align: center; color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 10px; }
        .post { background: white; padding: 20px; margin: 20px 0; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .post h2 { color: #3498db; margin-top: 0; border-bottom: 1px solid #ecf0f1; padding-bottom: 8px; }
        .post-meta { color: #7f8c8d; font-size: 0.9em; font-style: italic; margin-bottom: 15px; }
        .post h3 { color: #34495e; margin-top: 20px; }
        .post ul { padding-left: 20px; }
        .post li { margin: 5px 0; }
        hr { border: none; border-top: 1px solid #ecf0f1; margin: 30px 0; }
    </style>
</head>
<body>
    <h1>Blog</h1>
"""

    html_footer = "</body></html>"

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html_header)

        md_files = sorted(BLOG_DIR.glob("*.md"))
        for md_file in md_files:
            if not md_file.is_file():
                continue

            content = md_file.read_text(encoding="utf-8")
            filename = md_file.stem

            f.write(f'<div class="post">\n')
            f.write(f"<h2>{filename}</h2>\n")

            in_list = False
            for line in content.split("\n"):
                line = line.strip()
                if not line:
                    if in_list:
                        f.write("</ul>\n")
                        in_list = False
                    continue

                line_escaped = (
                    line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                )

                if line.startswith("# Blog"):
                    continue
                elif line.startswith("## "):
                    if in_list:
                        f.write("</ul>\n")
                        in_list = False
                    header_text = line_escaped[4:]
                    f.write(f"<h3>{header_text}</h3>\n")
                elif line.startswith("- "):
                    if not in_list:
                        f.write("<ul>\n")
                        in_list = True
                    item_text = line_escaped[2:]
                    f.write(f"<li>{item_text}</li>\n")
                elif re.match(r"^\d{4}-\d{2}-\d{2}", line) or re.match(r"^[A-Z][a-z]{2}", line):
                    if in_list:
                        f.write("</ul>\n")
                        in_list = False
                    f.write(f'<p class="post-meta">{line_escaped}</p>\n')

            if in_list:
                f.write("</ul>\n")

            f.write("</div>\n")
            f.write("<hr>\n")

        f.write(html_footer)

    print(f"Saved HTML: {output_file}")
    return 0


def cmd_backup():
    """Create a local backup as tar.gz."""
    backup_dir = BLOG_DIR / "backups"
    backup_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    backup_file = backup_dir / f"blog_backup_{timestamp}.tar.gz"

    print("Creating backup...")

    with tarfile.open(backup_file, "w:gz") as tar:
        for item in BLOG_DIR.iterdir():
            if item.name in ("export", "backups") or item.name.endswith(".tar.gz"):
                continue
            tar.add(item, arcname=item.name)

    print(f"Backup saved: {backup_file}")
    return 0


def cmd_print():
    """Print all blog pages."""
    print("=== Current blog pages ===\n")

    md_files = sorted(BLOG_DIR.glob("*.md"))
    for md_file in md_files:
        if not md_file.is_file():
            continue

        print("---")
        print(f"File: {md_file.name}")
        print("---")
        print(md_file.read_text(encoding="utf-8"))
        print("\n")
    return 0


def cmd_help():
    """Show help."""
    print(__doc__)
    return 0


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        cmd_help()
        return 1

    command = sys.argv[1]

    if command == "new":
        return cmd_new()
    elif command == "termin":
        if len(sys.argv) < 3:
            print("Error: Please provide a date (YYYY-MM-DD)")
            return 1
        return cmd_termin(sys.argv[2])
    elif command == "parse":
        return cmd_parse()
    elif command == "export":
        return cmd_export()
    elif command == "backup":
        return cmd_backup()
    elif command == "print":
        return cmd_print()
    elif command == "help":
        return cmd_help()
    else:
        print(f"Unknown command: {command}")
        cmd_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
