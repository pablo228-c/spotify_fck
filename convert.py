import html
import json
import re
import urllib.request

REPO = "Hazzz895/FckCensorData"
BRANCH = "main"
PROTO = "https" + "://"
RAW_HOST = "raw." + "githubusercontent" + ".com/"
API_HOST = "api." + "github" + ".com/"

RAW_BASE = PROTO + RAW_HOST + REPO + "/" + BRANCH + "/"
README_URL = RAW_BASE + "README.md"
ROOT_TREE_URL = PROTO + API_HOST + "repos/" + REPO + "/git/trees/" + BRANCH

def fetch_text(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8")

def clean_html(raw_html):
    text = re.sub(r"<[^>]+>", "", raw_html)
    return html.unescape(text).strip()

def main():
    # 1. Находим SHA-хэш папки tracks в корне репозитория (обход лимита GitHub API)
    root_data = json.loads(fetch_text(ROOT_TREE_URL))
    tracks_sha = None
    for item in root_data.get("tree", []):
        if item.get("path") == "tracks":
            tracks_sha = item.get("sha")
            break

    audio_files = {}
    if tracks_sha:
        tracks_tree_url = PROTO + API_HOST + "repos/" + REPO + "/git/trees/" + tracks_sha
        tracks_data = json.loads(fetch_text(tracks_tree_url))
        for item in tracks_data.get("tree", []):
            filename = item.get("path", "")
            if not filename:
                continue
            # Берем ID трека из имени файла (работает и с расширением, и без него)
            track_id = filename.split(".")[0]
            audio_files[track_id] = RAW_BASE + "tracks/" + filename

    print("Files inside tracks/:", len(audio_files))
    if audio_files:
        sample_id = next(iter(audio_files))
        print("Sample file:", sample_id, "->", audio_files[sample_id])

    # 2. Парсим HTML-таблицу треков из README.md (из generate_readme.py)
    readme = fetch_text(README_URL)
    spotify_map = {}

    rows = re.findall(r"<tr>(.*?)</tr>", readme, flags=re.DOTALL)
    print("HTML rows in README:", len(rows))

    for row in rows:
        track_match = re.search(r'/track/(\d+)"[^>]*>(.*?)</a>', row, flags=re.DOTALL)
        if not track_match:
            continue

        track_id = track_match.group(1)
        if track_id not in audio_files:
            continue

        title = clean_html(track_match.group(2))
        artist_matches = re.findall(r'/artist/\d+"[^>]*>(.*?)</a>', row, flags=re.DOTALL)
        artists = [clean_html(a) for a in artist_matches if clean_html(a)]

        if title and artists:
            file_url = audio_files[track_id]
            full_artists = ", ".join(artists).lower()
            first_artist = artists[0].lower()
            clean_title = title.lower()

            spotify_map[full_artists + " - " + clean_title] = file_url
            spotify_map[first_artist + " - " + clean_title] = file_url

    print("Mapped tracks:", len(spotify_map))

    with open("spotify_map.json", "w", encoding="utf-8") as f:
        json.dump(spotify_map, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
