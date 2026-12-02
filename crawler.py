import random
from time import sleep
import requests

DEEZER_BASE_URL = "https://api.deezer.com"
LISTENBRAINZ_URL = "https://api.listenbrainz.org/1/stats/sitewide/release-groups?range=all_time&count=1000"
DOWNLOAD_MAX_ATTEMPTS = 3

def get_album_info(deezer_id):
    response = requests.get(f"{DEEZER_BASE_URL}/album/{deezer_id}")
    response.raise_for_status()
    data = response.json()

    year = data["release_date"].split("-")[0]
    listeners_count = int(data["fans"])

    return year, listeners_count

def download_file(url, out_path="./download"):
    for attempt in range(DOWNLOAD_MAX_ATTEMPTS):
        try:
            resp = requests.get(url)
            resp.raise_for_status()
            break
        except requests.RequestException:
            if attempt == DOWNLOAD_MAX_ATTEMPTS - 1:
                raise
            sleep(2**attempt)

    ext = resp.headers.get("Content-Type", "").lower().split("/")[-1]
    fname = f"{out_path}.{ext}"

    with open(fname, "wb") as f:
        f.write(resp.content)

    return fname

def get_random_album():
    # Get a random top album from listenbrainz
    response = requests.get(LISTENBRAINZ_URL)
    response.raise_for_status()
    albums = response.json()["payload"]["release_groups"]
    album = random.choice(albums)

    artist = album["artist_name"]
    title = album["release_group_name"]

    # Get cover image and preview track and album info from Deezer
    response = requests.get(f"{DEEZER_BASE_URL}/search", params={"q": f"{artist} {title}"})
    response.raise_for_status()
    deezer_data = response.json()["data"][0]
    preview_track_path = download_file(deezer_data["preview"])
    cover_path = download_file(deezer_data["album"]["cover_xl"])
    year, listeners_count = get_album_info(deezer_data["album"]["id"])

    return {
        "year": year,
        "artist": artist,
        "title": title,
        "listeners_count": listeners_count,
        "cover_path": cover_path,
        "preview_track_path": preview_track_path,
    }
