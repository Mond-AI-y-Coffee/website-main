#!/usr/bin/env python3
"""Deploy check: every address on the list still answers (issue #27, AEO/SEO item 7).

The list is website-hugo/scripts/site-addresses.txt: one URL path per line, every address
the site served when the list was last refreshed that people or machines may have
linked. This script fails the build if any listed address has no file in public/.
It is "nothing on the list disappears", not "nothing new appears": new pages are fine.

Run from the repo root after `hugo --minify`:

    python3 website-hugo/scripts/check_addresses.py             # check (what CI runs)
    python3 website-hugo/scripts/check_addresses.py --update    # ADD new addresses to site-addresses.txt

--update only ever adds. To retire an address on purpose, delete its line by hand in the
same commit that removes the page, so the removal is visible in review.

How an address maps to a file in public/ (Hugo "pretty URLs"):
    /about/        -> public/about/index.html
    /about.html    -> public/about.html
    /llms.txt      -> public/llms.txt
    /              -> public/index.html

Two lists are kept side by side:
  site-addresses.txt      ENFORCED: each address must still answer. Everything served at the
                          main addresses.
  new-addresses.txt       FIXED since the swap (issue #33): every address of the /new/ test
                          copy (the rocket design, now the site) on the day it moved to the main
                          addresses. --update no longer touches it. ENFORCED: each PAGE on it
                          (an address ending in / or .html) must have a forwarding page in
                          public/ (a <meta http-equiv=refresh> page; it is written by
                          layouts/partials/forward/publish.html from this same file, and
                          check_content.py checks its shape). Its other lines, the old /new/img/*
                          images and /new/site.json, were assets of the test copy and are not
                          forwarded: they no longer answer, on purpose.

Left out of both lists on purpose:
  /bh/...                 the plain copy (Berkshire Hathaway Mode); not an address to keep.
  /new/...                the forwarding pages; checked against new-addresses.txt as above.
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
# Generated from a real `hugo --minify` build. Left out: /new/ (forwarding pages, checked
# against new-addresses.txt), /bh/, and fingerprinted asset files whose names change every
# build (/rocket/*.<hash>.*).
#
# New pages (a new Monday each week) are not required to be here; run
#     python3 website-hugo/scripts/check_addresses.py --update
# after a build to ADD them. --update never removes a line. To drop an address on purpose,
# delete its line by hand in the same commit that removes the page.
""",
    "new": """\
# Addresses of the /new/ test copy (the cup-rocket design) on the day of the swap
# (issue #33, 2026-12-03), when that design moved to the main addresses. A FIXED list: do
# not add to it (--update no longer does). Every page on it (an address ending in / or
# .html) gets a forwarding page to its main address, written at build time by
# layouts/partials/forward/publish.html from this file, and check_addresses.py fails the
# build if one is missing. The /new/img/* images and /new/site.json are listed for the
# record only: assets of the test copy, not forwarded, no longer served.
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


def is_forwarder(addr):
    """True if the address has a file in public/ that is a meta-refresh page."""
    rel = addr.lstrip("/")
    path = os.path.join(PUBLIC, rel, "index.html") if addr.endswith("/") else os.path.join(PUBLIC, rel)
    if not os.path.isfile(path):
        return False
    return re.search(r"<meta[^>]+http-equiv=[\"']?refresh", open(path, encoding="utf-8", errors="replace").read(),
                     re.I) is not None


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
        for key, found in (("site", site),):   # new-addresses.txt is fixed since issue #33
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

    # issue #33: every page of the old /new/ copy has a forwarding page
    _h, old_new = read_list(LISTS["new"])
    if not old_new:
        sys.exit("check_addresses: %s is missing or empty" % LISTS["new"])
    old_pages = sorted(a for a in old_new if a.endswith(("/", ".html")))
    unforwarded = [a for a in old_pages if not is_forwarder(a)]
    print("check_addresses: %d old /new/ pages, %d forwarded, %d not; %d old /new/ asset address(es) retired on purpose"
          % (len(old_pages), len(old_pages) - len(unforwarded), len(unforwarded), len(old_new) - len(old_pages)))
    if unforwarded:
        print("\ncheck_addresses FAILED: %d old /new/ page(s) have no forwarding page in public/:" % len(unforwarded),
              file=sys.stderr)
        for a in unforwarded:
            print("  - " + a, file=sys.stderr)
        print("They are written by layouts/partials/forward/publish.html from "
              "website-hugo/scripts/new-addresses.txt.", file=sys.stderr)
    if missing:
        print("\ncheck_addresses FAILED: %d listed address(es) no longer exist in public/:" % len(missing),
              file=sys.stderr)
        for a in missing:
            print("  - " + a, file=sys.stderr)
        print("If a removal is intended, delete the line from website-hugo/scripts/site-addresses.txt "
              "in the same commit.", file=sys.stderr)
    if missing or unforwarded:
        sys.exit(1)
    print("check_addresses: OK")


if __name__ == "__main__":
    main()
