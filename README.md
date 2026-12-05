# Spotify Playlist Exporter

Aplicação desktop em Python com interface Qt Quick/QML para autenticar com OAuth na API oficial do Spotify e exportar as músicas de uma playlist para Excel. O programa lê apenas metadados; não baixa áudio.

## Requisitos

- Windows, macOS ou Linux com Python 3.10 ou superior.
- Conta Spotify e aplicativo criado no [Spotify Developer Dashboard](https://developer.spotify.com/dashboard).
- Internet durante a autenticação e a exportação.
- Em modo de desenvolvimento, o Spotify atualmente exige que o proprietário do aplicativo tenha Spotify Premium e limita os usuários autorizados. Consulte a [documentação atual do Spotify](https://developer.spotify.com/documentation/web-api/tutorials/february-2026-migration-guide).

## Instalação passo a passo

1. Instale Python em [python.org/downloads](https://www.python.org/downloads/). No Windows, marque **Add python.exe to PATH** durante a instalação. Confira com `python --version` (ou `py --version`).
2. Abra um terminal na pasta `spotify_playlist_exporter`.
3. Crie um ambiente virtual:

   **Windows (PowerShell)**

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   **macOS/Linux**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   Se o PowerShell impedir a ativação, execute `Set-ExecutionPolicy -Scope Process Bypass` nesse terminal e tente novamente.

4. Instale as dependências:

   ```bash
   python -m pip install -r requirements.txt
   ```

5. No [Spotify Developer Dashboard](https://developer.spotify.com/dashboard), crie um aplicativo. Copie **Client ID** e **Client Secret** das configurações do aplicativo. Em **Redirect URIs**, adicione exatamente `http://127.0.0.1:8888/callback` e salve. O endereço de loopback com `127.0.0.1` é exigido pela [documentação de Redirect URIs](https://developer.spotify.com/documentation/web-api/concepts/redirect_uri).
6. Copie `.env.example` para `.env` na mesma pasta. Preencha os valores, mantendo a URI exatamente igual à cadastrada:

   ```dotenv
   SPOTIFY_CLIENT_ID=seu_client_id
   SPOTIFY_CLIENT_SECRET=seu_client_secret
   SPOTIFY_REDIRECT_URI=http://127.0.0.1:8888/callback
   ```

7. Inicie a aplicação:

   ```bash
   python main.py
   ```

   No Windows, você também pode dar dois cliques em `Spotify Playlist Exporter.pyw` para abrir sem console, desde que Python e as dependências estejam instalados. O `.pyw` é um iniciador, não um `.exe` independente.

8. Clique em **Conectar ao Spotify**, autorize no navegador, escolha uma playlist e clique em **Exportar para Excel**. Selecione o arquivo de destino na caixa de diálogo.
9. Para procurar essas músicas no SoundCloud, clique em **Escolher Excel** na seção **Encontrar no SoundCloud**. Abra a planilha exportada e salve uma nova cópia. A aba **SoundCloud** terá um link de busca por música.

## Como funciona

- O SpotifyOAuth do Spotipy cuida do código OAuth, do armazenamento local do token e da renovação quando ele expira. O callback roda apenas em `127.0.0.1:8888` e aguarda até 3 minutos.
- As playlists e os itens são lidos em páginas. A API atual aceita no máximo 50 itens por página para `/playlists/{id}/items`; o aplicativo continua até `next` ser nulo, inclusive acima de 1000 músicas.
- Faixas removidas ou sem metadados viram uma linha identificada como indisponível, preservando sua posição. Episódios são ignorados e contabilizados ao final, pois o arquivo é uma lista de músicas.
- O número na primeira coluna é a posição original na playlist. Se houver episódios, a sequência pode ter lacunas.
- A planilha recebe cabeçalho, filtros, primeira linha congelada, cores alternadas e links clicáveis. O arquivo só substitui o destino ao final de uma gravação bem-sucedida.
- Todas as chamadas de rede e a criação da planilha rodam em `QThread`, mantendo a janela responsiva.

## Sobre MP3

A API oficial do Spotify fornece metadados e links, mas não oferece as faixas como arquivos MP3. Uma planilha exportada por este aplicativo não contém áudio e não pode ser convertida em músicas. Para obter arquivos MP3, use apenas arquivos que você já possui ou uma fonte que autorize explicitamente o download. O modo offline do aplicativo Spotify também não produz MP3s exportáveis.

No SoundCloud, abra cada link de busca, confira se a faixa corresponde à gravação desejada e procure o botão **Download file**. Você precisa estar conectado à sua conta SoundCloud. O botão só aparece nas faixas em que o artista habilitou downloads; o arquivo será entregue no formato original publicado, que pode não ser MP3. O aplicativo não baixa áudio nem converte streams. Veja a [ajuda oficial do SoundCloud](https://help.soundcloud.com/hc/pt-br/articles/115003448787-Baixando-faixas).

## Simulação headless offline

Para testar o processamento da planilha sem navegador, rede ou download, execute:

```bash
python headless_demo.py "caminho/para/playlist.xlsx"
```

O script cria `playlist_simulacao.json` ao lado do Excel, com uma URL fictícia sob `example.invalid` para cada faixa válida. Ele não acessa essas URLs. Use `--relatorio "caminho/relatorio.json"` para escolher outro destino.

## Problemas comuns

- **Login cancelado:** clique novamente em Conectar. Se o navegador não abrir, confirme que há um navegador padrão configurado.
- **Porta 8888 ocupada:** feche o programa que a usa e tente novamente.
- **Erro 403:** a API atual só permite ler os itens de playlists que você possui ou das quais é colaborador, mesmo que outras playlists seguidas apareçam na lista.
- **Erro 401:** reconecte a conta. A renovação normal do token é automática.
- **Erro ao salvar:** escolha uma pasta com permissão de escrita e feche o arquivo caso esteja aberto no Excel.

## Segurança

Não publique `.env` nem `.spotify_cache`. Ambos constam do `.gitignore`; o Client Secret nunca deve ser enviado ao GitHub. O aplicativo não registra credenciais nem tokens na interface.

## Arquivos

```text
spotify_playlist_exporter/
├── main.py             # inicia o QApplication
├── Main.qml            # layout e componentes visuais Qt Quick
├── spotify_api.py      # OAuth, API, paginação e normalização
├── soundcloud_finder.py # cria buscas SoundCloud a partir do Excel
├── headless_demo.py    # simulação offline com URLs fictícias
├── excel_exporter.py   # formatação e gravação do XLSX
├── interface.py        # ponte QML/Python e tarefas em QThread
├── config.py           # lê e valida o .env
├── requirements.txt    # dependências Python
├── README.md           # este guia
├── .gitignore          # exclui credenciais, cache e arquivos locais
└── .env.example        # modelo de configuração
```

## Estrutura do projeto

```text
spotify_playlist_exporter/
├── app/
│   ├── main.py              # inicialização da aplicação
│   ├── backend.py           # ponte entre QML e regras do app
│   ├── config.py            # constantes públicas (sem segredos)
│   ├── services/            # Spotify, Excel, seleção e SoundCloud
│   ├── utils/               # caminhos e utilitários
│   └── ui/Main.qml          # interface
├── tools/                   # scripts auxiliares/testes manuais
├── main.py                  # execução pelo terminal
├── Spotify Playlist Exporter.pyw  # execução sem CMD
├── requirements.txt
└── README.md
```

## Pastas criadas automaticamente

Ao abrir o `.pyw` (e também quando o aplicativo for empacotado como `.exe`), o programa cria automaticamente em **Downloads**:

```text
Downloads/
└── Spotify Playlist Exporter/
    ├── 01 - Playlists/
    ├── 02 - Playlist Selecionada/
    └── 03 - MP3/
```

- **01 - Playlists**: recebe as playlists completas exportadas em Excel.
- **02 - Playlist Selecionada**: recebe o Excel apenas com as músicas marcadas.
- **03 - MP3**: recebe os MP3 baixados pelo spotDL.

Os arquivos recebem um sufixo `(2)`, `(3)` etc. quando já existe outro com o mesmo nome, evitando sobrescrita acidental.

As credenciais do Spotify continuam sendo solicitadas na interface e mantidas apenas na memória durante a execução; Client ID e Client Secret não são gravados nesses diretórios.
