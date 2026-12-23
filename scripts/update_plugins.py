import sys

import requests
from bs4 import BeautifulSoup
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

URL = "https://plugins.svn.wordpress.org/"
# Identify as a tool, not a browser: browser User-Agents get a JavaScript
# "confirm you are human" challenge (HTTP 403) that a script cannot pass.
USER_AGENT = "plugin-wordlist-updater/1.0"
# Refuse to overwrite the wordlist if the new list is smaller than this
# fraction of the existing one (a block or challenge page parses to ~nothing).
MIN_KEEP_RATIO = 0.95
ROOT = Path(__file__).resolve().parents[1]

PLUGINS_FILE = ROOT / "plugins.txt"
README_FILE = ROOT / "README.md"

def main():
    headers = {"User-Agent": USER_AGENT}
    resp = requests.get(URL, headers=headers, timeout=30)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")

    plugins = set()

    for a in soup.find_all("a"):
        href = a.get("href", "")
        if href.endswith("/") and href != "../":
            plugin_name = href.rstrip("/")
            # Decode URL-encoded plugin names (e.g., %d0%af... -> actual characters)
            try:
                decoded = unquote(plugin_name, encoding='utf-8')
                plugins.add(decoded)
            except Exception:
                # If decoding fails, use original
                plugins.add(plugin_name)

    plugins = sorted(plugins)
    plugin_count = len(plugins)

    previous_count = 0
    if PLUGINS_FILE.exists():
        previous_count = sum(1 for line in PLUGINS_FILE.read_bytes().splitlines() if line)
    if plugin_count == 0 or plugin_count < previous_count * MIN_KEEP_RATIO:
        sys.exit(
            f"Refusing to update: parsed {plugin_count:,} plugins but the existing "
            f"list has {previous_count:,}. The source may be blocked or have changed."
        )

    PLUGINS_FILE.write_text("\n".join(plugins) + "\n")

    updated = datetime.utcnow().strftime("%Y-%m-%d")

    README_FILE.write_text(
        f"""# WordPress Plugin Wordlist

A continuously updated wordlist of WordPress plugin slugs derived from the official WordPress SVN repository.

- Source: https://plugins.svn.wordpress.org/
- One plugin per line
- Intended for security testing and research

**Total entries:** {plugin_count:,}

Last updated: {updated}
"""
    )

if __name__ == "__main__":
    main()
