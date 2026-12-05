"""OAuth e leitura paginada pela Web API oficial via Spotipy."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from secrets import token_urlsafe
from urllib.parse import parse_qs, urlsplit

import spotipy
from spotipy.cache_handler import CacheHandler
from spotipy.oauth2 import SpotifyOAuth

from ..config import REDIRECT_URI, SCOPE


class LoginCancelled(Exception):
    pass


class SessionCacheHandler(CacheHandler):
    """Cache OAuth somente em RAM; desaparece ao fechar o aplicativo."""
    def __init__(self):
        self.token_info = None

    def get_cached_token(self):
        return self.token_info

    def save_token_to_cache(self, token_info):
        self.token_info = token_info


_session_cache = SessionCacheHandler()


def make_auth(client_id, client_secret):
    if not client_id or not client_secret:
        raise ValueError("Informe o Client ID e o Client Secret do Spotify.")
    return SpotifyOAuth(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=REDIRECT_URI,
        scope=SCOPE,
        cache_handler=_session_cache,
        open_browser=False,
    )


def client(client_id, client_secret):
    auth = make_auth(client_id, client_secret)
    token = auth.validate_token(auth.cache_handler.get_cached_token())
    if not token:
        raise LoginCancelled("Sessão não encontrada. Clique em Conectar ao Spotify.")
    return spotipy.Spotify(auth_manager=auth, requests_timeout=20, retries=3, status_retries=3, backoff_factor=1)


def login(open_url, client_id, client_secret):
    """Aguarda o callback local; credenciais e token ficam apenas em memória."""
    auth = make_auth(client_id, client_secret)
    state = token_urlsafe(32)
    received = {}

    class CallbackHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urlsplit(self.path)
            if parsed.path != "/callback":
                self.send_error(404)
                return
            params = parse_qs(parsed.query)
            received.update({key: value[0] for key, value in params.items() if value})
            success = received.get("state") == state and bool(received.get("code"))
            self.send_response(200 if success else 400)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            message = "Autorização concluída. Volte ao aplicativo." if success else "Autorização não concluída. Volte ao aplicativo."
            self.wfile.write(f"<html><body><h2>{message}</h2></body></html>".encode("utf-8"))

        def log_message(self, *_args):
            pass

    try:
        server = HTTPServer(("127.0.0.1", 8888), CallbackHandler)
    except OSError as exc:
        raise RuntimeError("A porta 8888 está ocupada. Feche o programa que a usa e tente novamente.") from exc
    try:
        server.timeout = 180
        open_url(auth.get_authorize_url(state=state))
        server.handle_request()
    finally:
        server.server_close()
    if received.get("state") != state:
        raise LoginCancelled("Login cancelado ou tempo de espera esgotado. Tente novamente.")
    if received.get("error") or not received.get("code"):
        raise LoginCancelled("A autorização foi cancelada no Spotify.")
    auth.get_access_token(code=received["code"], check_cache=False)
    return client(client_id, client_secret).current_user().get("display_name") or "Spotify"

def list_playlists(client_id, client_secret):
    spotify = client(client_id, client_secret)
    playlists = []
    offset = 0
    while True:
        page = spotify.current_user_playlists(limit=50, offset=offset)
        items = page.get("items") or []
        for playlist in items:
            if not playlist or not playlist.get("id"):
                continue
            count_info = playlist.get("items") or playlist.get("tracks") or {}
            playlists.append({
                "id": playlist["id"],
                "name": playlist.get("name") or "Playlist sem nome",
                "total": count_info.get("total"),
            })
        offset += len(items)
        if not page.get("next") or not items:
            break
    return playlists


def iter_playlist_items(playlist_id, client_id, client_secret):
    spotify = client(client_id, client_secret)
    offset = 0
    while True:
        # Spotipy ainda não oferece um wrapper público para o endpoint /items.
        # _get preserva OAuth, refresh, timeout e retry da biblioteca.
        page = spotify._get(f"playlists/{playlist_id}/items", limit=50, offset=offset)
        items = page.get("items") or []
        total = page.get("total") or 0
        for item in items:
            yield offset + 1, total, item
            offset += 1
        if not page.get("next") or not items:
            break


def normalize_item(position, raw):
    """Retorna uma linha de música ou None para episódios."""
    item = raw.get("item", raw.get("track")) if isinstance(raw, dict) else None
    if item and item.get("type") == "episode":
        return None
    if not item or not isinstance(item, dict):
        return {"number": position, "name": "Faixa removida ou indisponível", "artist": "", "album": "", "duration": "", "url": "", "id": ""}
    artists = ", ".join(a.get("name", "") for a in (item.get("artists") or []) if isinstance(a, dict) and a.get("name"))
    duration_ms = item.get("duration_ms")
    duration = f"{duration_ms // 60000:02d}:{(duration_ms // 1000) % 60:02d}" if isinstance(duration_ms, int) and duration_ms >= 0 else ""
    return {
        "number": position,
        "name": item.get("name") or "Faixa indisponível",
        "artist": artists,
        "album": (item.get("album") or {}).get("name") or "",
        "duration": duration,
        "url": (item.get("external_urls") or {}).get("spotify") or "",
        "id": item.get("id") or "",
    }
