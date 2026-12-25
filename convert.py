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
LIST_URL = RAW_BASE + "list_v2.json"
TREE_URL = PROTO + API_HOST + "repos/" + REPO + "/git/trees/" + BRANCH + "?recursive=1"

AUDIO_EXTS = (".mp3", ".flac", ".ogg", ".m4a", ".wav", ".opus", ".aac")

def fetch_text(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8")

def clean_html(raw_html):
    text = re.sub(r"<[^>]+>", "", raw_html)
    return html.unescape(text).strip()

def main():
    # 1. Ищем ВСЕ аудиофайлы во всем репозитории независимо от папки
    tree_data = json.loads(fetch_text(TREE_URL))
    audio_files = {}
    all_audio_paths = []
    for item in tree_data.get("tree", []):
        path = item.get("path", "")
        if path.lower().endswith(AUDIO_EXTS):
            all_audio_paths.append(path)
            filename = path.split("/")[-1]
            track_id = filename.rsplit(".", 1)[0]
            audio_files[track_id] = RAW_BASE + path

    print("Total audio files in repo:", len(all_audio_paths))
    if all_audio_paths:
        print("Sample path:", all_audio_paths[0])

    # 2. Также ищем привязки ID -> путь к файлу внутри list_v2.json
    list_text = fetch_text(LIST_URL)
    list_data = json.loads(list_text)
    for source in list_data.get("sources", []):
        for tid, info in (source.get("tracks") or {}).items():
            if isinstance(info, dict):
                raw_info = json.dumps(info)
                file_match = re.search(r'"([^"]+\.(?:mp3|flac|ogg|m4a|wav|opus|aac))"', raw_info, re.I)
                if file_match:
                    rel_path = file_match.group(1).lstrip("/")
                    audio_files[str(tid)] = rel_path if rel_path.startswith("http") else (RAW_BASE + rel_path)

    print("Total IDs with audio:", len(audio_files))

    # 3. Парсим HTML-таблицу из README.md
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

            spotify_map[full_artists + " - " + clean_title] = file_url
            spotify_map[first_artist + " - " + clean_title] = file_url

    print("Mapped tracks:", len(spotify_map))

    with open("spotify_map.json", "w", encoding="utf-8") as f:
        json.dump(spotify_map, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
