"""Constantes públicas da integração Spotify.

As credenciais são informadas somente na interface e mantidas apenas na memória
enquanto o aplicativo estiver aberto. Nada é lido ou gravado em .env.
"""

SCOPE = "playlist-read-private playlist-read-collaborative"
REDIRECT_URI = "http://127.0.0.1:8888/callback"
