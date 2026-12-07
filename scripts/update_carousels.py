#!/usr/bin/env python3
"""Saves the photo lists of SicEm365 carousel tags into carousels/*.json for baylor-photo-carousel pages.

Why: the site's gallery data (sicem365.com/media/getgalleryitems/<tag id>) is public, but browsers
won't let a page on github.io read it. This script, run by .github/workflows/update-carousels.yml,
reads it on GitHub's side and saves a copy the carousel page can load.

How carousels are found:
  - Tag numbers on SicEm365 go up by one as tags are created. Each run checks the tag numbers after the
    newest one seen so far, reading each tag's name.
  - A tag counts as a carousel when its name is "Photo Gallery: ... Carousel", optionally with a number:
        Photo Gallery: 12-31-2026 Carousel              -> ?carousel=12-31-2026
        Photo Gallery: 12-31-2026 FB Carousel           -> ?carousel=12-31-2026-fb
        Photo Gallery: 12-31-2026 FB Carousel 2         -> ?carousel=12-31-2026-fb-2
        Photo Gallery: 12-31-2026 FB-2 Carousel         -> ?carousel=12-31-2026-fb-2
        Photo Gallery: 12-31-2026 DJ Lagway Carousel    -> ?carousel=12-31-2026-dj-lagway
    Plain galleries ("Photo Gallery: 12-31-2026") are left alone.
  - Recent "Photo Gallery" tags are re-read for a while, so a tag renamed to add "Carousel" is still found,
    and recent carousels are re-read so photos added or removed later show up.

Standard library only. A file is only rewritten when its content changes, so the workflow commits
nothing when nothing is new.
"""
import datetime, html, json, os, re, sys, time, urllib.error, urllib.request

SITE = 'https://sicem365.com'
PHOTO_BASE = 'https://f5s001media.blob.core.windows.net/photos/'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'carousels')
STATE = os.path.join(OUT, 'index.json')
UA = 'Mozilla/5.0 (compatible; SicEm365-carousels/1.0; +https://jackm365sports-tech.github.io/SicEm365/)'

START_TAG = 56000          # where scanning starts the very first time
MAX_MISSES = 25            # stop after this many tag numbers in a row that don't exist yet
MAX_SCAN = 400             # most tag numbers checked in one run
RECHECK_DAYS = 14          # keep re-reading "Photo Gallery" tag names this long after first seen
REFRESH_DAYS = 30          # keep re-reading carousel photos this long after first seen
SAVE_STATE_EVERY = 40      # save the scan position once it has moved this far (fewer commits)

CAROUSEL = re.compile(r'^\s*Photo\s*Gallery\s*:\s*(.*?)\s*[-–—]?\s*Carousel\s*(?:[-#]?\s*(\d+))?\s*$', re.I)


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Encoding': 'identity'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, ''


def slug(s):
    s = html.unescape(s).lower().replace('&', ' and ')
    s = re.sub(r"['’.]", '', s)
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def carousel_key(name):
    m = CAROUSEL.match(name or '')
    if not m:
        return None
    label = m.group(1)
    if m.group(2) and m.group(2) != '1':
        label += ' ' + m.group(2)
    return slug(label) or None


def tag_name(tag_id):
    """The tag's name, None if the number doesn't exist (yet)."""
    status, page = get(f'{SITE}/t/{tag_id}/x')
    if status == 404:
        return None
    if status != 200:
        raise RuntimeError(f'tag {tag_id}: HTTP {status}')
    m = re.search(r'<title>([^<]*)</title>', page)
    return html.unescape(m.group(1)).strip() if m else ''


def photos(tag_id):
    status, body = get(f'{SITE}/media/getgalleryitems/{tag_id}')
    if status != 200:
        raise RuntimeError(f'gallery {tag_id}: HTTP {status}')
    data = json.loads(body)
    out = []
    for it in data.get('Data') or []:
        thumb = it.get('ThumbnailFileName')
        medium = it.get('MediumFileName') or thumb
        if not medium:
            continue
        size = re.search(r'(\d+)[xX](\d+)\.\w+$', medium)       # e.g. 0083652-ggvc-540X720.jpg
        out.append({
            'id': it.get('MediaItemID'),
            'w': int(size.group(1)) if size else it.get('MediumWidth'),
            'h': int(size.group(2)) if size else 720,
            'thumb': PHOTO_BASE + (thumb or medium),
            'medium': PHOTO_BASE + medium,
            'large': PHOTO_BASE + (it.get('LargeFileName') or medium),
            'credit': (it.get('PhotoCredit') or '').strip(),
            'caption': (it.get('Description') or '').strip(),
            'pictured': [t for t in (it.get('Tags') or []) if t],
            'taken': it.get('ContentDate'),
        })
    return out


def load_json(path, default):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save_json(path, data):
    """Write only when the content changed. Returns True if written."""
    text = json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + '\n'
    try:
        with open(path, encoding='utf-8') as f:
            if f.read() == text:
                return False
    except OSError:
        pass
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    return True


def main():
    os.makedirs(OUT, exist_ok=True)
    now = datetime.datetime.now(datetime.timezone.utc)
    today = now.date().isoformat()
    state = load_json(STATE, {'lastTag': START_TAG - 1, 'galleryTags': {}, 'carousels': {}})
    saved_last = state.get('lastTag', START_TAG - 1)
    gtags = state.setdefault('galleryTags', {})   # tag id -> {name, seen}: recent "Photo Gallery" tags
    cars = state.setdefault('carousels', {})       # key -> {tag, name, seen}
    changed = False

    def note(tag_id, name):
        nonlocal changed
        if not name.lower().startswith('photo gallery'):
            return
        tid = str(tag_id)
        if tid not in gtags:
            gtags[tid] = {'name': name, 'seen': today}
            changed = True
        elif gtags[tid]['name'] != name:
            gtags[tid]['name'] = name
            changed = True
        key = carousel_key(name)
        if key:
            old = cars.get(key)
            if not old or int(old['tag']) <= int(tag_id):
                if not old or old['tag'] != int(tag_id) or old['name'] != name:
                    cars[key] = {'tag': int(tag_id), 'name': name, 'seen': (old or {}).get('seen', today)}
                    changed = True
                    print(f'Carousel {key!r} <- tag {tag_id} "{name}"')

    # 1. Tags asked for by hand (workflow input), e.g. "56131" or "56131,56140".
    for tid in re.findall(r'\d+', os.environ.get('EXTRA_TAGS', '')):
        try:
            name = tag_name(tid)
        except Exception as e:
            print(f'Tag {tid}: could not read ({e})', file=sys.stderr)
            continue
        print(f'Tag {tid}: {name!r}')
        if name:
            note(tid, name)

    # 2. New tag numbers since the last run.
    last, misses, checked, tid = state['lastTag'], 0, 0, state['lastTag'] + 1
    while misses < MAX_MISSES and checked < MAX_SCAN:
        try:
            name = tag_name(tid)
        except Exception as e:                       # site hiccup: stop here, carry on next run
            print(f'Stopped scanning at tag {tid} ({e})', file=sys.stderr)
            break
        checked += 1
        if name is None:
            misses += 1
        else:
            misses, last = 0, tid
            note(tid, name)
        tid += 1
        time.sleep(0.15)
    print(f'Checked {checked} tag numbers; newest tag is {last}.')
    state['lastTag'] = last

    # 3. Re-read recent "Photo Gallery" tag names (a tag renamed to add "Carousel" is found this way).
    cutoff = (now - datetime.timedelta(days=RECHECK_DAYS)).date().isoformat()
    for t, info in list(gtags.items()):
        if info['seen'] < cutoff:
            del gtags[t]
            changed = True
            continue
        if carousel_key(info['name']):
            continue
        try:
            name = tag_name(t)
        except Exception:
            continue
        if name and name != info['name']:
            note(t, name)

    # 4. Save the photos of recent carousels.
    cutoff = (now - datetime.timedelta(days=REFRESH_DAYS)).date().isoformat()
    for key, info in sorted(cars.items()):
        if info['seen'] < cutoff and os.path.exists(os.path.join(OUT, key + '.json')):
            continue
        try:
            pics = photos(info['tag'])
        except Exception as e:                       # keep the last saved copy
            print(f'  {key}: could not read photos ({e})', file=sys.stderr)
            continue
        if save_json(os.path.join(OUT, key + '.json'),
                     {'key': key, 'tag': info['tag'], 'name': info['name'], 'photos': pics}):
            changed = True
            print(f'  {key}: saved {len(pics)} photos')

    # 5. Save the scan position (only when something else changed or it moved a fair way).
    if changed or last - saved_last >= SAVE_STATE_EVERY:
        save_json(STATE, state)


if __name__ == '__main__':
    main()
