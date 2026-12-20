#!/usr/bin/env python3
"""Sync Instagram posts from Meta's official Instagram API into static files.

Reads INSTAGRAM_ACCESS_TOKEN from the environment, fetches the latest media
from https://graph.instagram.com/me/media, downloads thumbnails ONLY for new
posts into assets/images/insta/<shortcode>.jpg (stripping EXIF and resizing to
max 900px when Pillow is available), updates content/insta_posts.json, and
regenerates insta.html + en/insta.html via build.py.

Usage:
  INSTAGRAM_ACCESS_TOKEN="IG..." python3 sync_instagram.py
  INSTAGRAM_ACCESS_TOKEN="IG..." python3 sync_instagram.py --refresh-token-out /tmp/new_token
"""

import argparse
import io
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MANIFEST_PATH = os.path.join(BASE_DIR, "content", "insta_posts.json")
IMAGES_DIR = os.path.join(BASE_DIR, "assets", "images", "insta")
GRAPH_BASE = "https://graph.instagram.com"
MAX_DIM = 900
MAX_PAGES = 4  # Up to ~200 posts (50 per page)

SHORTCODE_RE = re.compile(r"instagram\.com/(?:p|reel|tv)/([A-Za-z0-9_-]+)")
TYPE_MAP = {
    "IMAGE": "image",
    "VIDEO": "video",
    "CAROUSEL_ALBUM": "carousel",
}


def scrub(text: str, token: str) -> str:
  if not token:
    return text
  return text.replace(token, "***").replace(urllib.parse.quote(token), "***")


def api_get_json(url: str, token: str) -> dict:
  req = urllib.request.Request(
      url,
      headers={"User-Agent": "FisioHub-Static-Sync/1.0"},
  )
  try:
    with urllib.request.urlopen(req, timeout=25) as resp:
      return json.loads(resp.read().decode("utf-8"))
  except urllib.error.HTTPError as e:
    body = ""
    try:
      body = e.read().decode("utf-8", errors="ignore")[:300]
    except Exception:
      pass
    raise RuntimeError(
        scrub(f"Instagram API HTTP {e.code}: {body}", token)
    ) from None
  except Exception as e:
    raise RuntimeError(scrub(f"Instagram API request failed: {e}", token)) from None


def optimize_jpeg(raw_bytes: bytes) -> bytes:
  """Resize to max 900px and strip EXIF metadata if Pillow is installed."""
  try:
    from PIL import Image, ImageOps  # type: ignore

    with Image.open(io.BytesIO(raw_bytes)) as im:
      im = ImageOps.exif_transpose(im)
      if im.mode != "RGB":
        im = im.convert("RGB")
      if max(im.size) > MAX_DIM:
        im.thumbnail((MAX_DIM, MAX_DIM), Image.Resampling.LANCZOS)
      out = io.BytesIO()
      im.save(out, format="JPEG", quality=82, optimize=True)
      return out.getvalue()
  except ImportError:
    return raw_bytes


def download_image(url: str, dest_path: str, token: str) -> None:
  req = urllib.request.Request(
      url,
      headers={"User-Agent": "FisioHub-Static-Sync/1.0"},
  )
  try:
    with urllib.request.urlopen(req, timeout=30) as resp:
      raw = resp.read()
  except Exception as e:
    raise RuntimeError(scrub(f"Thumbnail download failed: {e}", token)) from None

  if len(raw) < 512:
    raise RuntimeError("Downloaded thumbnail is unexpectedly small.")
  cleaned = optimize_jpeg(raw)
  os.makedirs(os.path.dirname(dest_path), exist_ok=True)
  with open(dest_path, "wb") as f:
    f.write(cleaned)


def clean_alt(caption: str) -> str:
  if not caption:
    return ""
  first_line = " ".join(caption.strip().split())
  if len(first_line) > 110:
    return first_line[:107].rstrip() + "..."
  return first_line


def refresh_long_lived_token(token: str) -> str:
  qs = urllib.parse.urlencode({
      "grant_type": "ig_refresh_token",
      "access_token": token,
  })
  data = api_get_json(f"{GRAPH_BASE}/refresh_access_token?{qs}", token)
  new_token = data.get("access_token", "")
  if not new_token:
    raise RuntimeError("Token refresh response did not contain access_token.")
  return new_token


def main() -> int:
  parser = argparse.ArgumentParser(description="Sync Instagram posts into static assets.")
  parser.add_argument(
      "--refresh-token-out",
      default="",
      help="Optional file path where a refreshed 60-day token will be written.",
  )
  args = parser.parse_args()

  token = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "").strip()
  if not token:
    print("INSTAGRAM_ACCESS_TOKEN is not set; skipping sync.")
    return 0

  with open(MANIFEST_PATH, encoding="utf-8") as f:
    manifest = json.load(f)

  existing_by_code = {p["shortcode"]: p for p in manifest.get("posts", [])}

  # 1. Fetch account username
  me_qs = urllib.parse.urlencode({"fields": "id,username", "access_token": token})
  me = api_get_json(f"{GRAPH_BASE}/me?{me_qs}", token)
  username = me.get("username") or manifest.get("username", "fisiohub_lugano")

  # 2. Fetch media pages
  media_qs = urllib.parse.urlencode({
      "fields": "id,caption,media_type,media_url,thumbnail_url,permalink,timestamp",
      "limit": "50",
      "access_token": token,
  })
  next_url = f"{GRAPH_BASE}/me/media?{media_qs}"
  api_items = []
  complete_pagination = False

  for _ in range(MAX_PAGES):
    page = api_get_json(next_url, token)
    api_items.extend(page.get("data", []))
    next_url = page.get("paging", {}).get("next", "")
    if not next_url:
      complete_pagination = True
      break

  if not api_items:
    print("Instagram API returned 0 media items; keeping existing manifest.")
    return 0

  new_posts = []
  seen_codes = set()
  downloaded = 0

  for item in api_items:
    permalink = item.get("permalink", "")
    m = SHORTCODE_RE.search(permalink)
    if not m:
      continue
    code = m.group(1)
    if code in seen_codes:
      continue
    seen_codes.add(code)

    media_type_raw = item.get("media_type", "IMAGE")
    ptype = TYPE_MAP.get(media_type_raw, "image")
    img_rel = f"assets/images/insta/{code}.jpg"
    img_abs = os.path.join(BASE_DIR, img_rel)

    # Only download if we do not already have this post's thumbnail locally
    if not (os.path.exists(img_abs) and os.path.getsize(img_abs) > 512):
      img_url = (
          item.get("thumbnail_url") or item.get("media_url")
          if media_type_raw == "VIDEO"
          else item.get("media_url") or item.get("thumbnail_url")
      )
      if not img_url:
        continue
      download_image(img_url, img_abs, token)
      downloaded += 1

    alt = clean_alt(item.get("caption", "")) or existing_by_code.get(code, {}).get("alt", "")
    new_posts.append({
        "shortcode": code,
        "url": f"https://www.instagram.com/p/{code}/",
        "type": ptype,
        "image": img_rel,
        "alt": alt,
    })

  # Preserve any older local posts beyond the pagination window if pagination hit MAX_PAGES
  if not complete_pagination:
    for old_post in manifest.get("posts", []):
      if old_post["shortcode"] not in seen_codes:
        new_posts.append(old_post)
        seen_codes.add(old_post["shortcode"])
  else:
    # Remove thumbnails for posts that were deleted on Instagram
    for old_code in existing_by_code:
      if old_code not in seen_codes:
        old_file = os.path.join(IMAGES_DIR, f"{old_code}.jpg")
        if os.path.exists(old_file):
          os.remove(old_file)

  updated_manifest = {
      "username": username,
      "profile_url": f"https://www.instagram.com/{username}/",
      "initial_count": manifest.get("initial_count", 32),
      "page_size": manifest.get("page_size", 12),
      "posts": new_posts,
  }

  if updated_manifest != manifest or downloaded > 0:
    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
      json.dump(updated_manifest, f, ensure_ascii=False, indent=2)
      f.write("\n")
    import build
    build.build_all()
    print(f"Synced {len(new_posts)} posts ({downloaded} new thumbnails downloaded) and rebuilt site.")
  else:
    print(f"No Instagram changes ({len(new_posts)} posts up to date).")

  if args.refresh_token_out:
    try:
      refreshed = refresh_long_lived_token(token)
      with open(args.refresh_token_out, "w", encoding="utf-8") as f:
        f.write(refreshed)
      print("Refreshed 60-day Instagram access token.")
    except Exception as e:
      print(f"Notice: token refresh skipped ({scrub(str(e), token)})")

  return 0


if __name__ == "__main__":
  sys.exit(main())
