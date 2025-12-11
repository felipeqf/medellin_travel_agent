from langchain.tools import tool
from pydantic import BaseModel, Field, HttpUrl, field_validator, ConfigDict
from src.modules.tools.spotify_api import search_playlists, get_spotify_token
from src.config.logs import logger
from dotenv import load_dotenv
import os

load_dotenv()

CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")

class SpotifyPlaylistInput(BaseModel):
    """
    Input model for the tool.
    Requires a single genre.
    """

    genre: str = Field(
        description="Required music genre (e.g., rock, jazz, reggaeton, salsa, hip hop, vallenato, colombian music)."
    )

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    @field_validator("genre")
    @classmethod
    def normalize_genre(cls, v: str):
        if not v.strip():
            raise ValueError("Genre cannot be empty.")
        return v.lower().strip()


class SpotifyPlaylistOutput(BaseModel):
    """
    Output model: returns only a playlist URL.
    """

    playlist_url: HttpUrl = Field(description="URL to a Spotify playlist.")

    model_config = ConfigDict(
        frozen=True,
        extra="forbid"
    )


def get_followers(pl):
    followers = pl.get("followers", {})
    if isinstance(followers, dict):
        return followers.get("total", 0)
    return 0


@tool(args_schema=SpotifyPlaylistInput)
def get_playlist_by_genre(genre: str) -> str:
    """
    Searches Spotify for playlists matching the given music genre and returns the URL of the most popular one.
    
    This tool finds real Spotify playlists based on genre. Perfect for travel itineraries that need music recommendations.
    
    Args:
        genre: A music genre like 'reggaeton', 'salsa', 'colombian hip hop', 'vallenato', 'rock', 'jazz', etc.
    
    Returns:
        A string with the Spotify playlist URL that can be included in the travel itinerary.
    
    Example:
        Input: "reggaeton"
        Output: "https://open.spotify.com/playlist/37i9dQZF1DX8mBRYewE6or"
    """

    if not CLIENT_ID or not CLIENT_SECRET:
        return "Error: SPOTIFY_CLIENT_ID or SPOTIFY_CLIENT_SECRET not configured in environment variables."

    try:
        # Fetch token dynamically to handle expiration and startup
        token = get_spotify_token(CLIENT_ID, CLIENT_SECRET)
    except Exception as e:
        return f"Error: Could not authenticate with Spotify. {str(e)}"

    try:
        playlists = search_playlists(
            token=token,
            query=genre,
            market="CO",
            limit=5
        )
    except Exception as e:
        return f"Error: Could not search Spotify for genre '{genre}'. {str(e)}"

    if not playlists:
        return f"No playlists found for genre '{genre}'. Try a different genre like 'reggaeton', 'salsa', or 'rock'."

    # Filter only dictionary results
    valid_playlists = [p for p in playlists if isinstance(p, dict)]
    if not valid_playlists:
        return "No valid playlists returned from Spotify. Try again with a different genre."

    # Pick the playlist with the highest follower count
    try:
        best = sorted(valid_playlists, key=get_followers, reverse=True)[0]
        url = best["external_urls"]["spotify"]
        playlist_name = best.get("name", "Unknown Playlist")
        
        return f"Spotify Playlist: {playlist_name}\nURL: {url}"
    except Exception as e:
        return f"Error processing Spotify results: {str(e)}"
