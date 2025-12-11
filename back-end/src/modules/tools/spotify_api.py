import base64
import requests

def get_spotify_token(client_id: str, client_secret: str):
    auth = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()

    headers = {
        "Authorization": f"Basic {auth}",
        "Content-Type": "application/x-www-form-urlencoded"
    }

    data = {"grant_type": "client_credentials"}

    response = requests.post("https://accounts.spotify.com/api/token",
                             headers=headers, data=data)
    response.raise_for_status()
    return response.json()["access_token"]


def search_playlists(token: str, query: str, limit=1, market="US"):
    headers = {"Authorization": f"Bearer {token}"}

    params = {
        "q": query,
        "type": "playlist",
        "limit": limit,
        "market": market
    }

    response = requests.get("https://api.spotify.com/v1/search",
                            headers=headers, params=params)
    response.raise_for_status()

    return response.json()["playlists"]["items"]
