#!/usr/bin/env python3
"""Deploy check: every address on the list still answers (issue #27, AEO/SEO item 7).

The list is website-hugo/scripts/site-addresses.txt: one URL path per line, every address
the site served when the list was last refreshed that people or machines may have
linked. This script fails the build if any listed address has no file in public/.
It is "nothing on the list disappears", not "nothing new appears": new pages are fine.

Run from the repo root after `hugo --minify`:

    python3 website-hugo/scripts/check_addresses.py             # check (what CI runs)
    python3 website-hugo/scripts/check_addresses.py --update    # ADD new addresses to the lists

--update only ever adds. To retire an address on purpose, delete its line by hand in the
same commit that removes the page, so the removal is visible in review.

How an address maps to a file in public/ (Hugo "pretty URLs"):
    /about/        -> public/about/index.html
    /about.html    -> public/about.html
    /llms.txt      -> public/llms.txt
    /              -> public/index.html

Two lists are kept side by side:
  site-addresses.txt      ENFORCED. Everything served at the main addresses.
  new-addresses.txt       NOT enforced; a record of the /new/ test copy (the rocket design)
                          as of its last --update, for building forwarding pages at the
                          swap (issue #33). The swap deletes /new/, so it cannot be a check.

Left out of both lists on purpose:
  /bh/...                 the plain copy (Berkshire Hathaway Mode); not an address to keep.
  fingerprinted files     assets whose name carries a content hash that changes every build
                          (today /rocket/rocket.<64 hex>.css and .js). Matched by the hash
                          in the name, so any new fingerprinted asset is skipped too.
(Everything else is listed: pages, redirect pages such as /about.html, feeds, sitemap.xml,
robots.txt, llms.txt, pre-read.md, members/index.json, CNAME, favicons, images, css, js.)

Python 3 standard library only.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.abspath(os.path.join(HERE, "..", "public"))
LISTS = {
    "site": os.path.join(HERE, "site-addresses.txt"),
    "new": os.path.join(HERE, "new-addresses.txt"),
}

HEADERS = {
    "site": """\
# Addresses the site served at its main addresses, which must keep answering.
# Checked on every deploy by website-hugo/scripts/check_addresses.py (a missing one fails
# the build). One URL path per line; "/x/" means public/x/index.html.
#
# Generated from a real `hugo --minify` build. Left out: /new/ (see new-addresses.txt),
# /bh/, and fingerprinted asset files whose names change every build (/rocket/*.<hash>.*).
#
# New pages (a new Monday each week) are not required to be here; run
#     python3 website-hugo/scripts/check_addresses.py --update
# after a build to ADD them. --update never removes a line. To drop an address on purpose,
# delete its line by hand in the same commit that removes the page.
""",
    "new": """\
# Addresses of the /new/ test copy (the cup-rocket design) as of the last --update.
# NOT enforced by any check. Purpose: when /new/ is swapped onto the main addresses
# (issue #33), every old /new/... link people were given needs a forwarding page; this is
# the list of them. Refresh with
#     python3 website-hugo/scripts/check_addresses.py --update
# (adds only). Includes /new/img/* images and /new/site.json, which are assets of the
# test copy, not pages.
""",
}

FINGERPRINT = re.compile(r"\.[0-9a-f]{64}\.")


def built_addresses():
    """Returns (site, new): sets of URL paths for every file in public/."""
    site, new = set(), set()
    for root, _dirs, files in os.walk(PUBLIC):
        for f in files:
            rel = "/" + os.path.relpath(os.path.join(root, f), PUBLIC).replace(os.sep, "/")
            if FINGERPRINT.search(rel):
                continue
            if rel == "/index.html" or rel.endswith("/index.html"):
                addr = rel[: -len("index.html")]
            else:
                addr = rel
            if addr.startswith("/bh/"):
                continue
            (new if addr.startswith("/new/") else site).add(addr)
    return site, new


def has_file(addr):
    rel = addr.lstrip("/")
    path = os.path.join(PUBLIC, rel, "index.html") if addr.endswith("/") else os.path.join(PUBLIC, rel)
    return os.path.isfile(path)


def read_list(path):
    header, entries = [], []
    if not os.path.exists(path):
        return None, set()
    for line in open(path, encoding="utf-8"):
        s = line.strip()
        if not s:
            continue
        if s.startswith("#"):
            header.append(line.rstrip("\n"))
        else:
            entries.append(s)
    return header, set(entries)


def main():
    if not os.path.isdir(PUBLIC):
        sys.exit("check_addresses: %s does not exist; run hugo --minify first" % PUBLIC)
    site, new = built_addresses()

    if "--update" in sys.argv:
        for key, found in (("site", site), ("new", new)):
            header, entries = read_list(LISTS[key])
            added = sorted(found - entries)
            text = (HEADERS[key] if header is None else "\n".join(header) + "\n")
            all_entries = sorted(entries | found)
            with open(LISTS[key], "w", encoding="utf-8") as fh:
                fh.write(text + "\n".join(all_entries) + "\n")
            print("%s: %d addresses (%d added)" % (os.path.basename(LISTS[key]), len(all_entries), len(added)))
            for a in added:
                print("  + " + a)
        return

    _header, listed = read_list(LISTS["site"])
    if not listed:
        sys.exit("check_addresses: %s is missing or empty" % LISTS["site"])
    missing = sorted(a for a in listed if not has_file(a))
    new_pages = len(site - listed)
    print("check_addresses: %d listed addresses, %d answered, %d missing; %d built address(es) not on the list yet"
          % (len(listed), len(listed) - len(missing), len(missing), new_pages))
    if new_pages:
        print("  (new pages are fine; run with --update to add them to the list)")
    if missing:
        print("\ncheck_addresses FAILED: %d listed address(es) no longer exist in public/:" % len(missing),
              file=sys.stderr)
        for a in missing:
            print("  - " + a, file=sys.stderr)
        print("If a removal is intended, delete the line from website-hugo/scripts/site-addresses.txt "
              "in the same commit.", file=sys.stderr)
        sys.exit(1)
    print("check_addresses: OK")


if __name__ == "__main__":
    main()
