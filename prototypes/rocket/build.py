"""Build index.html from template.html plus the real site content.

Every page other than the main column becomes a "branch": it sits to the right of
the section it belongs to and slides into the frame. Mondays come from the markdown
in ../../website-hugo/content; About, FAQ and Get involved come from a Hugo build of
the real site, so their words stay the site's own.   Run:  python3 build.py
"""
import datetime, html, json, pathlib, re, subprocess, tempfile

HERE = pathlib.Path(__file__).parent
HUGO = HERE / "../../website-hugo"
CONTENT = HUGO / "content"
LIVE = "https://mondaiycoffee.com"

INSIDE = {"/get-involved/": "#get-involved", "/speak/": "#speak", "/members/": "#members", "/faq/": "#faq", "/about/": "#about-page", "/notes/": "#mondays", "/": "#pad"}


def split(path):
    text = path.read_text()
    _, fm, body = text.split("---", 2)
    meta = dict(re.findall(r'^(\w+):\s*"?(.*?)"?\s*$', fm, re.M))
    return meta, body.strip()


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r'(?<!["=>])(https?://[^\s<]+[^\s<.,)])', r'<a href="\1">\1</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*(?!\*)(.+?)\*", r"<em>\1</em>", s)
    return s


def md(body):
    out, para, items = [], [], []

    def flush():
        if para:
            out.append("<p>" + "<br>".join(inline(p) for p in para) + "</p>")
            para.clear()
        if items:
            out.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>")
            items.clear()

    for raw in body.splitlines():
        line = raw.strip()
        if not line or line == "---":
            flush()
        elif line.startswith("#"):
            flush()
            level, text = re.match(r"(#+)\s*(.*)", line).groups()
            if len(level) > 1 and text != "Meeting Notes":   # the page already has its title
                out.append(f"<h3>{inline(text)}</h3>")
        elif line.startswith("- "):
            if para:
                flush()
            items.append(line[2:])
        else:
            if items:
                flush()
            para.append(line)
    flush()
    return "\n        ".join(out)


def from_site(site, page):
    """The <main> of a built page, with site chrome, photos and scripts taken out."""
    h = (site / page / "index.html").read_text()
    body = re.search(r"<main[^>]*>(.*)</main>", h, re.S).group(1)
    body = re.sub(r"<(figure|script|style)\b.*?</\1>", "", body, flags=re.S)
    body = re.sub(r'<section aria-label="Community members">.*?</section>', "", body, flags=re.S)
    body = re.sub(r"<hr[^>]*>|<div class=\"about-clearfix\"></div>", "", body)
    body = re.sub(r'\s(class|target|rel|aria-label|id)="[^"]*"', "", body)

    def link(m):
        href, text = m.group(1), m.group(2)
        if href.startswith("mailto:"):                       # mail links are unreliable in a preview: show the address
            addr = href[7:].split("?")[0]
            return text if addr in text else f"{text} ({addr})"
        if href.startswith("#"):
            return text
        if href in INSIDE:
            return f'<a href="{INSIDE[href]}">{text}</a>'
        if href.startswith("/"):
            href = LIVE + href
        return f'<a href="{href}">{text}</a>'

    body = re.sub(r'<a href="([^"]*)"[^>]*>(.*?)</a>', link, body, flags=re.S)
    return re.sub(r"\n\s*\n+", "\n", body).strip()


def branch(name, frm, short, sky, kicker, title, byline, body, live):
    by = f'\n      <p class="byline">{byline}</p>' if byline else ""
    return f"""
<article class="branch" data-name="{name}" data-from="{frm}" data-short="{short}" aria-labelledby="t-{name}" hidden inert>
  <header class="branch__sky dark">
    <div class="stars" data-n="70" data-sky="{sky}"></div>
    <div class="inner stack">
      <a class="back hand" href="#main">← back</a>
      <div class="skygap" aria-hidden="true"></div>
      <p class="hand date">{kicker}</p>
      <h2 id="t-{name}">{title}</h2>{by}
    </div>
  </header>
  <div class="branch__fade" aria-hidden="true"></div>
  <div class="branch__paper">
    <div class="inner prose stack">
      {body}
      <p class="fine"><a href="{live}">This page on the live site ↗</a></p>
      <a class="back hand" href="#main">← back</a>
    </div>
  </div>
</article>"""


def names(meta, key):
    return re.findall(r'"([^"]+)"', meta.get(key, ""))


esc = lambda s: html.escape(s, quote=False)
SKIES = ["cassiopeia", "cygnus", "dipper", "orion"]

# people
people = {}
for f in sorted((CONTENT / "members").glob("*.md")):
    meta, body = split(f)
    if f.name.startswith("_") or meta.get("draft") == "true" or not meta.get("title"):
        continue
    people[f.stem] = dict(id=f"m-{f.stem}", slug=f.stem, name=meta["title"], body=body, meta=meta, mondays=[],
                          what=" · ".join(x for x in (meta.get("role"), meta.get("company")) if x))

# talks, by date
talks = {}
for f in sorted((CONTENT / "projects").glob("*.md")):
    meta, body = split(f)
    if meta.get("draft") == "true" or not meta.get("presentation_date"):
        continue
    talks.setdefault(meta["presentation_date"][:10], []).append((meta, body))

# Mondays
mondays = []
for f in sorted((CONTENT / "notes").glob("*.md"), reverse=True):
    if f.name.startswith("_"):
        continue
    meta, recap = split(f)
    if meta.get("draft") == "true":
        continue
    day = meta["date"][:10]
    when = datetime.date.fromisoformat(day)
    mine = talks.get(day, [])
    title = " & ".join(m["title"] for m, _ in mine) or meta.get("title") or "Meeting notes"
    who = [s for m, _ in mine for s in names(m, "members")] + names(meta, "members")
    who = [w for i, w in enumerate(who) if w in people and w not in who[:i]]
    spoken = [s for m, _ in mine for s in names(m, "speakers")] + names(meta, "speakers")
    kind = mine[0][0].get("project_type", "") if mine else ""
    if who:
        byline = ", ".join(f'<a href="#{people[w]["id"]}">{esc(people[w]["name"])} →</a>' for w in who)
        plain = ", ".join(people[w]["name"] for w in who)
    else:
        plain = ", ".join(dict.fromkeys(spoken)) or ("Open session" if kind == "pass_the_aux" else "No meeting" if kind == "holiday" else "")
        byline = esc(plain)
    parts = []
    if md(recap):
        parts.append(f'<section class="stack"><p class="hand kicker">from the day</p>\n        {md(recap)}</section>')
    for m, body in mine:
        label = {"pass_the_aux": "the invitation", "holiday": "no meeting"}.get(m.get("project_type", ""), "the pre-read")
        if md(body):
            parts.append(f'<section class="stack"><p class="hand kicker">{label}</p>\n        {md(body)}</section>')
    if not parts:
        parts.append('<section class="stack"><p>Nothing was written up for this Monday.</p></section>')
    item = dict(id=f"mon-{day}", day=day, title=title, who=who, plain=plain, short=f"{when:%b} {when.day}",
                long=f"{when:%A, %B} {when.day}", parts="\n".join(parts), live=f"{LIVE}/notes/{f.stem.lower()}/")
    mondays.append(item)
    for w in who:
        people[w]["mondays"].append(item)

branches = []
for i, m in enumerate(mondays):
    branches.append(branch(m["id"], "mondays", m["short"], SKIES[i % 4], m["long"], esc(m["title"]), m["byline"] if "byline" in m else (
        ", ".join(f'<a href="#{people[w]["id"]}">{esc(people[w]["name"])} →</a>' for w in m["who"]) or esc(m["plain"])), m["parts"], m["live"]))
rows = [f'        <li><time datetime="{m["day"]}">{m["short"]}</time><span><a href="#{m["id"]}">{esc(m["title"])} <b aria-hidden="true">→</b></a><small>{esc(m["plain"])}</small></span></li>'
        for m in mondays[:4]]

for i, p in enumerate(people.values()):
    links = [f'<a href="{p["meta"][k]}">{label} ↗</a>' for k, label in (("linkedin", "LinkedIn"), ("github", "GitHub"), ("website", "Website")) if p["meta"].get(k, "").startswith("http")]
    parts = []
    if md(p["body"]):
        parts.append(f'<section class="stack">{md(p["body"])}</section>')
    if p["mondays"]:
        parts.append('<section class="stack"><p class="hand kicker">Mondays</p><ul>' + "".join(
            f'<li><a href="#{m["id"]}">{m["short"]}: {esc(m["title"])} →</a></li>' for m in p["mondays"]) + "</ul></section>")
    if links:
        parts.append(f'<section class="stack"><p class="nav">{" ".join(links)}</p></section>')
    branches.append(branch(p["id"], "about", esc(p["name"]), SKIES[(i + 2) % 4], "people", esc(p["name"]), esc(p["what"]), "\n".join(parts), f'{LIVE}/members/{p["slug"]}/'))

with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(["hugo", "--quiet", "-d", tmp], cwd=HUGO, check=True)
    site = pathlib.Path(tmp)
    about, faq, involve = (from_site(site, p) for p in ("about", "faq", "get-involved"))

roster = '<ul class="people">\n        ' + "\n        ".join(
    f'<li><a href="#{p["id"]}">{esc(p["name"])} →</a><small>{esc(p["what"])}</small></li>' for p in people.values()) + "\n      </ul>"
branches += [
    branch("about-page", "about", "About", "cassiopeia", "about", "The best thinking happens over a good cup of coffee.", "", f'<section class="stack">{about}</section>', f"{LIVE}/about/"),
    branch("members", "about", "People", "dipper", "people", f"{len(people)} people who have shown their work.", "", f'<section class="stack">{roster}</section>', f"{LIVE}/members/"),
    branch("faq", "pad", "FAQ", "cygnus", "questions", "Before your first Monday.", "", f'<section class="stack">{faq}</section>', f"{LIVE}/faq/"),
    branch("get-involved", "pad", "Get involved", "orion", "get involved", "Come on Monday.", "", f'<section class="stack">{involve}</section>', f"{LIVE}/get-involved/"),
]

site_data = dict(
    mondays=[dict(id=m["id"], s=m["short"], t=m["title"], w=m["plain"], m=[people[w]["id"] for w in m["who"]]) for m in mondays],
    people=[dict(id=p["id"], n=p["name"], w=p["what"]) for p in people.values()],
)
page = (HERE / "template.html").read_text()
for mark in ("<!--MONDAY-ROWS-->", "<!--BRANCHES-->", "/*SITE*/null", "<!--N-MONDAYS-->"):
    assert mark in page, mark
page = (page.replace("<!--MONDAY-ROWS-->", "\n".join(rows)).replace("<!--BRANCHES-->", "\n".join(branches))
        .replace("/*SITE*/null", json.dumps(site_data, ensure_ascii=False).replace("</", "<\\/")).replace("<!--N-MONDAYS-->", str(len(mondays))))
(HERE / "index.html").write_text(page)

# The same page as a real document for the live site, served unlinked at /new/.
# static/new/ is copied verbatim by Hugo; noindex keeps it out of search while it is a test.
head_end = page.index("<style>")
head = (page[:head_end].replace("<title>Cup Rocket Prototype</title>", "<title>Mond(AI)y Coffee (test)</title>")
        .replace('<meta name="claude:viewport-fit-sides" content="cover">\n', "")
        + '<meta name="robots" content="noindex, nofollow">\n<link rel="icon" type="image/svg+xml" href="/favicon.svg">\n')
style_end = page.index("</style>") + len("</style>")
doc = f'<!doctype html>\n<html lang="en" data-side="right">\n<head>\n{head}{page[head_end:style_end]}\n</head>\n<body>\n{page[style_end:]}\n</body>\n</html>\n'
NEW = HUGO / "static" / "new"
(NEW / "img").mkdir(parents=True, exist_ok=True)
(NEW / "index.html").write_text(doc)
for f in (HERE / "img").glob("*.webp"):
    (NEW / "img" / f.name).write_bytes(f.read_bytes())
print("built index.html:", len(page), "bytes;", len(mondays), "Mondays,", len(people), "people,", len(branches), "generated pages")
