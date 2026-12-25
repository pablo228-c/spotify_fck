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
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read().decode("utf-8")

def main():
    tree_data = json.loads(fetch_text(TREE_URL))
    audio_files = {}
    for item in tree_data.get("tree", []):
        path = item.get("path", "")
        if path.startswith("tracks/") and "." in path:
            filename = path.split("/")[-1]
            track_id = filename.rsplit(".", 1)[0]
            audio_files[track_id] = RAW_BASE + path

    print("Files found:", len(audio_files))

    readme = fetch_text(README_URL)
    spotify_map = {}

    for line in readme.splitlines():
        if "|" not in line:
            continue
        id_match = re.search(r"\b(\d{6,12})\b", line)
        if not id_match:
            continue
        track_id = id_match.group(1)
        if track_id not in audio_files:
            continue

        cols = [c.strip() for c in line.strip("|").split("|")]
        clean_cols = []
        for c in cols:
            c_clean = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", c).strip()
            if c_clean and c_clean != track_id and not c_clean.startswith("---"):
                clean_cols.append(c_clean)

        if len(clean_cols) >= 2:
            col1, col2 = clean_cols[0].lower(), clean_cols[1].lower()
            spotify_map[col1 + " - " + col2] = audio_files[track_id]
            spotify_map[col2 + " - " + col1] = audio_files[track_id]

    print("Mapped tracks:", len(spotify_map))

    with open("spotify_map.json", "w", encoding="utf-8") as f:
        json.dump(spotify_map, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
