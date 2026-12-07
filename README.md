# gh-snap

put in a github profile link, get a full screenshot of the whole profile page (top to bottom) + their public info as json

## use it

```bash
.venv/bin/python snap.py https://github.com/RynLarps
.venv/bin/python snap.py torvalds octocat      # usernames work too, and more than one
.venv/bin/python snap.py RynLarps --dark       # dark mode
.venv/bin/python snap.py RynLarps --no-info    # only the screenshot
```

everything goes in `snaps/`:
- `<user>.png` full page screenshot, 2x so its sharp
- `<user>.json` name, bio, followers, location etc + their repos (no forks)

## how it works

- opens chrome in the background (playwright, uses the chrome already on the mac)
- goes to their profile, scrolls down slowly so the lazy stuff loads (contribution graph, images)
- takes one long screenshot of the whole page
- the json comes from the github api (`api.github.com/users/<user>`), no login needed

## limits

- its the logged out view, so it shows "sign in / sign up" at the top
- github api lets you do ~60 info lookups an hour without a token
- only public stuff (private repos dont show)

## setup

```bash
python3 -m venv .venv
.venv/bin/pip install playwright
```
if theres no chrome on the computer: `.venv/bin/playwright install chromium`
