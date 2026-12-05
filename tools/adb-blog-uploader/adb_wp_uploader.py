#!/usr/bin/env python3
"""ADB Blog Uploader: puts approved-for-review blog posts into WordPress as DRAFTS.

Runs on the Mac mini every 15 minutes (launchd). It reads post packages (.json)
that the Sunday drafting task drops in the Google Drive folder
"ADB Blog Queue/1 To Upload", creates or updates a WordPress DRAFT for each,
and moves the package to "2 In WordPress". Manny reviews each draft in WordPress
and clicks Schedule. This script never publishes or schedules anything: it only
ever sends status "draft", and the WordPress user it signs in as is a Contributor.

Standard library only. Config: config.json next to this file.
Password: macOS Keychain item "adb-wp-uploader" (never stored in a file).
Usage: python3 adb_wp_uploader.py [--dry-run] [--once-file PATH]
"""
import base64, datetime, glob, json, os, re, shutil, subprocess, sys, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
STATE_PATH = os.path.join(HERE, "state.json")
KEYCHAIN_SERVICE = "adb-wp-uploader"
PLACEHOLDER = re.compile(r"\[(?:ADD|CONFIRM|FILL)[^\]]*\]", re.I)
SLUG_OK = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def load_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def save_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


def find_queue(cfg):
    if cfg.get("queue_dir"):
        return os.path.expanduser(cfg["queue_dir"])
    # Google Drive for desktop: ~/Library/CloudStorage/GoogleDrive-<account>/My Drive/ADB Blog Queue
    acct = cfg.get("drive_account", "*")
    hits = glob.glob(os.path.expanduser(
        f"~/Library/CloudStorage/GoogleDrive-{acct}/My Drive/ADB Blog Queue"))
    if not hits:
        sys.exit("Queue folder not found. Is Google Drive for desktop signed in, with "
                 "'ADB Blog Queue' in My Drive? Or set queue_dir in config.json.")
    return hits[0]


def get_password(cfg):
    if os.environ.get("ADB_WP_APP_PASSWORD"):  # testing only
        return os.environ["ADB_WP_APP_PASSWORD"]
    r = subprocess.run(["security", "find-generic-password", "-s", KEYCHAIN_SERVICE,
                        "-a", cfg["wp_user"], "-w"], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("No WordPress application password in Keychain. Run install.sh again.")
    return r.stdout.strip()


class WP:
    def __init__(self, site, user, password):
        self.base = site.rstrip("/") + "/wp-json"
        tok = base64.b64encode(f"{user}:{password}".encode()).decode()
        self.headers = {"Authorization": "Basic " + tok, "Content-Type": "application/json",
                        "User-Agent": "ADB-Blog-Uploader/1.0"}

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=self.headers)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode() or "null")
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:300]
            raise RuntimeError(f"{method} {path} -> HTTP {e.code}: {detail}")


def validate(pkg):
    """Return a list of problems. Any problem = not uploaded."""
    errs = []
    for k in ("title", "slug", "content_html", "publish_at"):
        if not pkg.get(k):
            errs.append(f"missing {k}")
    if pkg.get("slug") and not SLUG_OK.match(pkg["slug"]):
        errs.append("slug must be lowercase letters, numbers and hyphens")
    if pkg.get("checker_passed") is not True:
        errs.append("seo_check.py did not pass")
    blob = " ".join(str(pkg.get(k, "")) for k in ("title", "content_html", "excerpt", "seo_title", "meta_description"))
    found = PLACEHOLDER.findall(blob)
    if found:
        errs.append("placeholders left: " + ", ".join(sorted(set(found))))
    if re.search(r"<script|<iframe|javascript:|<[^>]+\son\w+\s*=", pkg.get("content_html", ""), re.I):
        errs.append("content has script, iframe or inline event code")
    try:
        when = datetime.datetime.fromisoformat(pkg.get("publish_at", ""))
        if when.tzinfo is None:
            errs.append("publish_at needs a time zone offset, e.g. 2026-12-07T09:00:00-05:00")
    except ValueError:
        errs.append("publish_at is not a valid date")
    return errs


def site_local(publish_at, tz_offset_hours):
    """WordPress 'date' is site-local time without an offset."""
    when = datetime.datetime.fromisoformat(publish_at)
    local = when.astimezone(datetime.timezone(datetime.timedelta(hours=tz_offset_hours)))
    return local.strftime("%Y-%m-%dT%H:%M:%S")


def upload(wp, pkg, state, cfg, log):
    slug = pkg["slug"]
    body = {
        "title": pkg["title"],
        "content": pkg["content_html"],
        "excerpt": pkg.get("excerpt") or pkg.get("meta_description", ""),
        "slug": slug,
        "status": "draft",  # the ONLY status this script ever sends
        "date": site_local(pkg["publish_at"], cfg.get("site_utc_offset_hours", -5)),
    }
    known = state.get(slug)
    if known:
        cur = wp.call("GET", f"/wp/v2/posts/{known['id']}?context=edit")
        if cur.get("status") != "draft":
            log(f"SKIP {slug}: already {cur.get('status')} in WordPress, change it there")
            return "skip", cur
        if cur.get("modified_gmt") != known.get("modified_gmt"):
            log(f"SKIP {slug}: you edited it in WordPress after upload, not overwriting")
            return "skip", cur
        post = wp.call("POST", f"/wp/v2/posts/{known['id']}", body)
        action = "updated"
    else:
        post = wp.call("POST", "/wp/v2/posts", body)
        action = "created"
    # SEOPress title, description, focus keyword (best effort; post is already saved)
    pid = post["id"]
    try:
        if pkg.get("seo_title") or pkg.get("meta_description"):
            wp.call("PUT", f"/seopress/v1/posts/{pid}/title-description-metas",
                    {"title": pkg.get("seo_title", ""), "description": pkg.get("meta_description", "")})
        if pkg.get("focus_keyword"):
            wp.call("PUT", f"/seopress/v1/posts/{pid}/target-keywords",
                    {"_seopress_analysis_target_kw": pkg["focus_keyword"]})
    except RuntimeError as e:
        log(f"NOTE {slug}: post saved, but SEO title/description not set ({e}). Set it in the SEOPress box.")
    post = wp.call("GET", f"/wp/v2/posts/{pid}?context=edit")  # fresh modified_gmt after meta writes
    state[slug] = {"id": pid, "modified_gmt": post.get("modified_gmt"), "uploaded": datetime.datetime.now().isoformat(timespec="seconds")}
    log(f"OK {slug}: draft {action}, post {pid}, set for {body['date']}")
    return action, post


def notify(text):
    try:
        subprocess.run(["osascript", "-e", f'display notification "{text}" with title "ADB Blog"'],
                       capture_output=True)
    except FileNotFoundError:
        pass


def main():
    dry = "--dry-run" in sys.argv
    cfg = load_json(os.path.join(HERE, "config.json"))
    if not cfg:
        sys.exit("config.json missing")
    queue = find_queue(cfg)
    inbox, done, bad = (os.path.join(queue, d) for d in ("1 To Upload", "2 In WordPress", "3 Needs Fix"))
    for d in (inbox, done, bad):
        os.makedirs(d, exist_ok=True)
    files = sorted(f for f in glob.glob(os.path.join(inbox, "*.json")))
    if not files:
        return
    logf = open(os.path.join(queue, "Uploader log.txt"), "a", encoding="utf-8")
    def log(msg):
        line = f"{datetime.datetime.now():%Y-%m-%d %H:%M} {msg}"
        print(line); logf.write(line + "\n"); logf.flush()

    state = load_json(STATE_PATH, {})
    wp = None if dry else WP(cfg["site"], cfg["wp_user"], get_password(cfg))
    ready = 0
    for path in files:
        name = os.path.basename(path)
        try:
            pkg = load_json(path)
        except json.JSONDecodeError:
            log(f"FIX {name}: not valid JSON (maybe still syncing, will retry)")
            continue
        errs = validate(pkg)
        if errs:
            log(f"FIX {name}: " + "; ".join(errs))
            if not dry:
                shutil.move(path, os.path.join(bad, name))
            continue
        if dry:
            log(f"DRY {name}: valid, would upload {pkg['slug']}")
            continue
        try:
            action, post = upload(wp, pkg, state, cfg, log)
            save_json(STATE_PATH, state)
            if action != "skip":
                pkg["wp_post_id"] = post["id"]
                pkg["wp_edit_link"] = cfg["site"].rstrip("/") + f"/wp-admin/post.php?post={post['id']}&action=edit"
                ready += 1
            with open(os.path.join(done, name), "w", encoding="utf-8") as f:
                json.dump(pkg, f, indent=2)
            os.remove(path)
        except Exception as e:  # network or WordPress error: leave it in the inbox, retry next run
            log(f"RETRY {name}: {e}")
    if ready:
        notify(f"{ready} blog draft(s) ready to review in WordPress")
    logf.close()


if __name__ == "__main__":
    main()
