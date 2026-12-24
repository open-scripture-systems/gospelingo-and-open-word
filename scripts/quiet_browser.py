"""A browser for tests that never makes a sound. Use it for every automated browser in this repo.

    from quiet_browser import launch, quiet
    browser = launch(playwright)          # Chromium with --mute-audio
    page = quiet(browser.new_page())      # or quiet(context): speech and media play only record their calls

--mute-audio alone is not enough: on macOS Chrome hands speechSynthesis text to the system speech service, which the flag
does not mute (2026-12-07: a walk of the lessons read Japanese aloud on the Mac it ran on). quiet() adds
scripts/quiet_browser.js before any page script: speechSynthesis.speak and HTMLMediaElement.play then only record what
was asked (window.__spoken, window.__played), so a test can still check that Listen asked for the right text and language.
The pages that speak also guard themselves (navigator.webdriver) for tools that cannot take an init script.
"""
import glob, os, re

ARGS = ['--mute-audio']
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'quiet_browser.js'), encoding='utf8') as f:
    INIT = f.read()


def launch(pw, args=()):
    """Headless Chromium, muted. Falls back to a Chromium already in the Playwright cache when this Playwright's own is not installed."""
    args = ARGS + list(args)
    try:
        return pw.chromium.launch(args=args)
    except Exception:
        cache = os.path.expanduser('~/Library/Caches/ms-playwright')
        found = sorted(glob.glob(os.path.join(cache, 'chromium-*', 'chrome-mac*', '*.app', 'Contents', 'MacOS', '*'))) + \
            sorted(glob.glob(os.path.join(cache, 'chromium_headless_shell-*', '*', 'chrome-headless-shell')))
        if not found:
            raise
        return pw.chromium.launch(executable_path=found[-1], args=args)


def quiet(target):
    """Add the silence script to a page or a context, and return it."""
    target.add_init_script(INIT)
    target.route(re.compile(r'https://([^/]+\.)?cloudflareinsights\.com/'), lambda r: r.fulfill(status=200, headers={'access-control-allow-origin': '*'}, content_type='text/javascript', body=''))  # a walk is not a visit
    return target


def card_seen(page):
    """The learning app takes no press in the first 0.45 s of a card (a double tap would pass over it): wait as a reader would.
    A question needs no wait, its button is off until it is answered."""
    if not page.query_selector('#lr-body .ows-choice, #lr-pool, #lr-body input, #lr-show'):
        page.wait_for_timeout(500)


def verse_alone(page):
    """The last step of a verse lesson in the learning app: show the meaning, say "I knew it", go on. True when the page was on that step."""
    if not page.query_selector('#lr-show'):
        return False
    assert not page.query_selector('#lr-body .lr-en'), 'the meaning stands beside the verse before it is asked for'
    page.click('#lr-show')
    page.click('#lr-shown .ows-choice[data-k="yes"]')
    page.click('#lr-go')
    page.wait_for_timeout(100)
    return True
