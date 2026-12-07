"""takes a full-page screenshot of a github profile + saves their public info

usage:
  python snap.py https://github.com/RynLarps
  python snap.py torvalds --dark
  python snap.py RynLarps octocat          (more than one works too)

saves into snaps/:
  <user>.png   full profile page, top to bottom
  <user>.json  public profile info + their repos (from the github api)
"""
import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).parent / "snaps"


def username(link):
    """'https://github.com/RynLarps?tab=repositories' -> 'RynLarps'"""
    m = re.match(r"^(?:https?://)?(?:www\.)?(?:github\.com/)?@?([A-Za-z0-9-]{1,39})/?(?:[?#].*)?$", link.strip())
    if not m:
        sys.exit(f"cant read a username from: {link}")
    return m.group(1)


def api(path):
    req = urllib.request.Request("https://api.github.com" + path,
                                 headers={"User-Agent": "gh-snap", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def save_info(user):
    """public profile + repos. no token, so github allows ~60 of these an hour"""
    info = api(f"/users/{user}")
    repos = api(f"/users/{user}/repos?per_page=100&sort=updated")
    info["repos"] = [
        {k: r[k] for k in ("name", "description", "language", "stargazers_count",
                           "forks_count", "html_url", "homepage", "updated_at")}
        for r in repos if not r["fork"]
    ]
    path = OUT / f"{info['login']}.json"
    path.write_text(json.dumps(info, indent=2, ensure_ascii=False))
    return info, path


def screenshot(page, user, dark):
    page.goto(f"https://github.com/{user}", wait_until="domcontentloaded")
    if page.locator("text=This is not the web page you are looking for").count():
        raise ValueError("profile not found")
    # scroll down slowly so lazy stuff (contribution graph, images) loads
    height = page.evaluate("document.body.scrollHeight")
    for y in range(0, height, 600):
        page.mouse.wheel(0, 600)
        page.wait_for_timeout(150)
    try:
        page.wait_for_load_state("networkidle", timeout=10000)
    except Exception:
        pass  # some pages never go fully quiet, thats fine
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(500)
    path = OUT / f"{user}{'-dark' if dark else ''}.png"
    page.screenshot(path=str(path), full_page=True)
    return path


def main():
    ap = argparse.ArgumentParser(description="screenshot a github profile")
    ap.add_argument("links", nargs="+", help="profile link(s) or username(s)")
    ap.add_argument("--dark", action="store_true", help="dark mode screenshot")
    ap.add_argument("--width", type=int, default=1280, help="page width in px (default 1280)")
    ap.add_argument("--no-info", action="store_true", help="skip the json, only screenshot")
    args = ap.parse_args()
    OUT.mkdir(exist_ok=True)

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="chrome")  # uses the chrome already on the mac
        except Exception:
            browser = p.chromium.launch()  # fallback: playwright's own chromium
        page = browser.new_page(viewport={"width": args.width, "height": 900},
                                device_scale_factor=2,  # sharp on retina
                                color_scheme="dark" if args.dark else "light")
        for link in args.links:
            user = username(link)
            try:
                if not args.no_info:
                    info, jpath = save_info(user)
                    user = info["login"]  # fixes capitalization
                    print(f"{user}: {info.get('name') or ''} · {info['public_repos']} repos · "
                          f"{info['followers']} followers -> {jpath}")
                print(f"{user}: screenshot -> {screenshot(page, user, args.dark)}")
            except Exception as e:
                why = "profile not found" if "404" in str(e) else e
                print(f"{user}: failed ({why})")
        browser.close()


if __name__ == "__main__":
    main()
