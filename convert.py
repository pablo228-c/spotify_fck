import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor

REPO = "Hazzz895/FckCensorData"
BRANCH = "main"
PROTO = "https" + "://"
RAW_HOST = "raw." + "githubusercontent" + ".com/"
API_HOST = "api." + "github" + ".com/"
YM_HOST = "api." + "music." + "yandex" + ".net/"

RAW_BASE = PROTO + RAW_HOST + REPO + "/" + BRANCH + "/"
TREE_URL = PROTO + API_HOST + "repos/" + REPO + "/git/trees/" + BRANCH + "?recursive=1"

def fetch_json(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))

def get_yandex_meta(track_id):
    url = PROTO + YM_HOST + "tracks/" + track_id
    try:
        data = fetch_json(url, timeout=6)
        track = data["result"][0]
        artists = ", ".join(a["name"] for a in track.get("artists", []))
        title = track.get("title", "")
        if artists and title:
            return track_id, (artists + " - " + title).lower().strip()
    except Exception:
        pass
    return track_id, None

def main():
    tree_data = fetch_json(TREE_URL, timeout=20)
    audio_files = {}
    for item in tree_data.get("tree", []):
        path = item.get("path", "")
        if path.startswith("tracks/") and "." in path:
            filename = path.split("/")[-1]
            track_id = filename.rsplit(".", 1)[0]
            audio_files[track_id] = RAW_BASE + path

    print("Files found:", len(audio_files))

    track_ids = list(audio_files.keys())
    spotify_map = {}

    with ThreadPoolExecutor(max_workers=12) as executor:
        for tid, meta in executor.map(get_yandex_meta, track_ids):
            if meta:
                spotify_map[meta] = audio_files[tid]

    print("Mapped tracks:", len(spotify_map))

    with open("spotify_map.json", "w", encoding="utf-8") as f:
        json.dump(spotify_map, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
