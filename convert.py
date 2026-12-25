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
TREE_URL = PROTO + API_HOST + "repos/" + REPO + "/git/trees/" + BRANCH + "?recursive=1"

def fetch_text(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8")

def clean_html(raw_html):
    text = re.sub(r"<[^>]+>", "", raw_html)
    return html.unescape(text).strip()

def main():
    # 1. Получаем все аудиофайлы из папки tracks/
    tree_data = json.loads(fetch_text(TREE_URL))
    audio_files = {}
    for item in tree_data.get("tree", []):
        path = item.get("path", "")
        if path.startswith("tracks/") and "." in path:
            filename = path.split("/")[-1]
            track_id = filename.rsplit(".", 1)[0]
            audio_files[track_id] = RAW_BASE + path

    print("Audio files found:", len(audio_files))

    # 2. Парсим HTML-таблицу треков из README.md
    readme = fetch_text(README_URL)
    spotify_map = {}

    rows = re.findall(r"<tr>(.*?)</tr>", readme, flags=re.DOTALL)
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

            # Сохраняем оба варианта (все артисты и первый артист) для точного совпадения со Spotify
            spotify_map[full_artists + " - " + clean_title] = file_url
            spotify_map[first_artist + " - " + clean_title] = file_url

    print("Mapped tracks:", len(spotify_map))

    with open("spotify_map.json", "w", encoding="utf-8") as f:
        json.dump(spotify_map, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
