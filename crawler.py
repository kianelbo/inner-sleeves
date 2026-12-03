import os
from time import sleep

import psycopg
import requests

DEEZER_BASE_URL = "https://api.deezer.com"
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
    database_url = os.environ["DATABASE_URL"]
    with psycopg.connect(database_url) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT id, title, artist FROM albums "
                "WHERE is_used = FALSE ORDER BY RANDOM() LIMIT 1"
            )
            album_row = cursor.fetchone()

    if album_row is None:
        raise RuntimeError("No unused albums found in the remote database")

    album_id, title, artist = album_row

    # Get cover image and preview track and album info from Deezer
    response = requests.get(f"{DEEZER_BASE_URL}/search", params={"q": f"{artist} {title}"})
    response.raise_for_status()
    deezer_data = response.json()["data"][0]
    preview_track_path = download_file(deezer_data["preview"])
    cover_path = download_file(deezer_data["album"]["cover_xl"])
    year, listeners_count = get_album_info(deezer_data["album"]["id"])

    return {
        "id": album_id,
        "year": year,
        "artist": artist,
        "title": title,
        "listeners_count": listeners_count,
        "cover_path": cover_path,
        "preview_track_path": preview_track_path,
    }


def mark_album_as_used(album_id):
    database_url = os.environ["DATABASE_URL"]
    with psycopg.connect(database_url) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE albums SET is_used = TRUE WHERE id = %s AND is_used = FALSE",
                (album_id,),
            )
            if cursor.rowcount != 1:
                raise RuntimeError(f"Album {album_id} was marked as used before processing completed")
