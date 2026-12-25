import io
import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from mutagen import File as MutagenFile

REPO = "Hazzz895/FckCensorData"
BRANCH = "main"
PROTO = "https" + "://"
RAW_HOST = "raw." + "githubusercontent" + ".com/"
API_HOST = "api." + "github" + ".com/"

RAW_BASE = PROTO + RAW_HOST + REPO + "/" + BRANCH + "/"
TREE_URL = PROTO + API_HOST + "repos/" + REPO + "/git/trees/" + BRANCH + "?recursive=1"
README_URL = RAW_BASE + "README.md"
LIST_URL = RAW_BASE + "list_v2.json"

def fetch_bytes(url, timeout=15, max_bytes=None):
    headers = {"User-Agent": "Mozilla/5.0"}
    if max_bytes:
        headers["Range"] = f"bytes=0-{max_bytes}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()

def extract_tag_meta(item):
    track_id, file_url = item
    try:
        # Скачиваем первые 256 КБ файла, где хранятся ID3/Vorbis/FLAC теги
        chunk = fetch_bytes(file_url, timeout=10, max_bytes=262144)
        audio = MutagenFile(io.BytesIO(chunk), easy=True)
        if audio:
            artist = audio.get("artist") or audio.get("albumartist")
            title = audio.get("title")
            if artist and title:
                a_str = ", ".join(artist) if isinstance(artist, list) else str(artist)
                t_str = title[0] if isinstance(title, list) else str(title)
                if a_str.strip() and t_str.strip():
                    return track_id, (a_str + " - " + t_str).lower().strip()
    except Exception:
        pass
    return track_id, None

def main():
    tree_data = json.loads(fetch_bytes(TREE_URL, timeout=20).decode("utf-8"))
    audio_files = {}
    for item in tree_data.get("tree", []):
        path = item.get("path", "")
        if path.startswith("tracks/") and "." in path:
            filename = path.split("/")[-1]
            track_id = filename.rsplit(".", 1)[0]
            audio_files[track_id] = RAW_BASE + path

    print("Files found in tracks/:", len(audio_files))

    spotify_map = {}

    # 1. Пробуем вытащить метаданные из list_v2.json, если они там прописаны
    try:
        list_v2 = json.loads(fetch_bytes(LIST_URL, timeout=15).decode("utf-8"))
        for source in list_v2.get("sources", []):
            for tid, info in source.get("tracks", {}).items():
                if tid in audio_files and isinstance(info, dict):
                    title = info.get("title")
                    artists = info.get("artists")
                    if title and artists:
                        a_names = [a.get("name", "") if isinstance(a, dict) else str(a) for a in artists]
                        a_str = ", ".join(filter(None, a_names))
                        if a_str:
                            spotify_map[(a_str + " - " + title).lower().strip()] = audio_files[tid]
    except Exception as e:
        print("list_v2 parse note:", e)

    # 2. Читаем встроенные аудиотеги из самих файлов в 15 потоков
    with ThreadPoolExecutor(max_workers=15) as executor:
        for tid, meta in executor.map(extract_tag_meta, audio_files.items()):
            if meta:
                spotify_map[meta] = audio_files[tid]

    print("Total mapped tracks:", len(spotify_map))

    with open("spotify_map.json", "w", encoding="utf-8") as f:
        json.dump(spotify_map, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
