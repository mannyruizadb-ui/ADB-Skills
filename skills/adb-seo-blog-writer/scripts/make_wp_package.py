#!/usr/bin/env python3
"""Turn a finished post (markdown, H1 through FAQ and CTA) into a WordPress queue
package (.json) for the Mac mini uploader. Standard library only.

python3 scripts/make_wp_package.py POST.md --slug floor-mat-rental-miami \
  --seo-title "..." --meta "..." --keyword "floor mat rental miami" \
  --publish-at 2026-12-07T09:00:00-05:00 --checker-passed --out DIR [--doc URL]

The H1 becomes the WordPress title and is removed from the body.
"""
import argparse, html, json, os, re, sys


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+|/[^)\s]*)\)",
               lambda m: f'<a href="{html.escape(m.group(2))}">{m.group(1)}</a>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    return t


def md_to_html(md):
    lines = md.replace("\r\n", "\n").split("\n")
    out, title, i, para = [], None, 0, []

    def flush():
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()

    while i < len(lines):
        ln = lines[i].rstrip()
        m = re.match(r"^(#{1,6})\s+(.*)$", ln)
        if not ln.strip():
            flush(); i += 1; continue
        if m:
            flush()
            lvl, text = len(m.group(1)), m.group(2).strip()
            if lvl == 1 and title is None:
                title = text
            else:
                out.append(f"<h{max(lvl, 2)}>{inline(text)}</h{max(lvl, 2)}>")
            i += 1; continue
        if re.match(r"^\s*[-*]\s+", ln) or re.match(r"^\s*\d+[.)]\s+", ln):
            flush()
            ordered = bool(re.match(r"^\s*\d+[.)]\s+", ln))
            tag, pat = ("ol", r"^\s*\d+[.)]\s+") if ordered else ("ul", r"^\s*[-*]\s+")
            items = []
            while i < len(lines) and re.match(pat, lines[i]):
                items.append("<li>" + inline(re.sub(pat, "", lines[i]).strip()) + "</li>")
                i += 1
            out.append(f"<{tag}>" + "".join(items) + f"</{tag}>"); continue
        if ln.lstrip().startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            rows = [r for r in rows if not all(re.match(r"^:?-{2,}:?$", c) for c in r)]
            if rows:
                head = "".join(f"<th>{inline(c)}</th>" for c in rows[0])
                body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
                out.append(f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>")
            continue
        if ln.startswith(">"):
            flush(); out.append("<blockquote><p>" + inline(ln.lstrip("> ")) + "</p></blockquote>"); i += 1; continue
        para.append(ln.strip()); i += 1
    flush()
    return title, "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("post"); ap.add_argument("--slug", required=True)
    ap.add_argument("--seo-title", default=""); ap.add_argument("--meta", default="")
    ap.add_argument("--keyword", default=""); ap.add_argument("--publish-at", required=True)
    ap.add_argument("--checker-passed", action="store_true"); ap.add_argument("--doc", default="")
    ap.add_argument("--out", default=".")
    a = ap.parse_args()
    title, body = md_to_html(open(a.post, encoding="utf-8").read())
    if not title:
        sys.exit("post has no H1")
    placeholders = len(re.findall(r"\[(?:ADD|CONFIRM|FILL)[^\]]*\]", body + title, re.I))
    pkg = {"title": title, "slug": a.slug, "content_html": body, "excerpt": a.meta,
           "seo_title": a.seo_title, "meta_description": a.meta, "focus_keyword": a.keyword,
           "publish_at": a.publish_at, "checker_passed": bool(a.checker_passed),
           "placeholders": placeholders, "source_doc": a.doc}
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, f"{a.publish_at[:10]}-{a.slug}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(pkg, f, indent=2, ensure_ascii=False)
    print(path)
    if placeholders:
        print(f"WARNING: {placeholders} placeholder(s) left; the uploader will refuse this package", file=sys.stderr)


if __name__ == "__main__":
    main()
