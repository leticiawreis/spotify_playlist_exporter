import os
import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException


# ============================================================
# CONFIGURACOES
# ============================================================

URL_SITE = "https://spotidown.app/pt6"

LINK_SPOTIFY = (
    "https://open.spotify.com/track/5DxVulJZ8DYgRDKaC3dTLg"
)

CAMINHO_BRAVE = (
    r"C:\Program Files\BraveSoftware"
    r"\Brave-Browser\Application\brave.exe"
)

PASTA_DOWNLOAD = os.path.join(
    os.path.expanduser("~"),
    "Downloads",
    "Spotify"
)

XPATH_CAMPO_SPOTIFY = '//*[@id="url"]'
XPATH_DOWNLOAD = '//*[@id="icondl"]'


# ============================================================
# CRIAR PASTA DE DOWNLOAD
# ============================================================

os.makedirs(PASTA_DOWNLOAD, exist_ok=True)


# ============================================================
# CONFIGURAR BRAVE
# ============================================================

options = webdriver.ChromeOptions()

options.binary_location = CAMINHO_BRAVE

# Headless
options.add_argument("--headless=new")

# Resolucao virtual
options.add_argument("--window-size=1920,1080")

options.add_argument("--disable-gpu")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")


# ============================================================
# CONFIGURAR DOWNLOADS
# ============================================================

prefs = {
    "download.default_directory": PASTA_DOWNLOAD,
    "download.prompt_for_download": False,
    "download.directory_upgrade": True,
    "safebrowsing.enabled": True
}

options.add_experimental_option(
    "prefs",
    prefs
)


# ============================================================
# INICIAR BRAVE
# ============================================================

print("Iniciando Brave em modo headless...")

driver = webdriver.Chrome(
    options=options
)

wait = WebDriverWait(
    driver,
    60
)


try:

    # ========================================================
    # ABRIR SITE
    # ========================================================

    print("Abrindo site...")

    driver.get(URL_SITE)

    print("Site aberto.")


    # ========================================================
    # INSERIR LINK
    # ========================================================

    print("Procurando campo...")

    campo_spotify = wait.until(
        EC.presence_of_element_located(
            (
                By.XPATH,
                XPATH_CAMPO_SPOTIFY
            )
        )
    )

    campo_spotify.clear()

    campo_spotify.send_keys(
        LINK_SPOTIFY
    )

    print("Link do Spotify inserido.")


    # ========================================================
    # PRIMEIRO BOTAO DOWNLOAD
    # ========================================================

    print(
        "Procurando primeiro botao "
        "de download..."
    )

    botao_download = wait.until(
        EC.presence_of_element_located(
            (
                By.XPATH,
                XPATH_DOWNLOAD
            )
        )
    )

    # Leva o elemento para a area visivel
    driver.execute_script(
        """
        arguments[0].scrollIntoView({
            block: 'center',
            inline: 'center'
        });
        """,
        botao_download
    )

    time.sleep(1)


    # ========================================================
    # CLICAR VIA JAVASCRIPT
    # ========================================================

    print("Clicando no botao...")

    driver.execute_script(
        "arguments[0].click();",
        botao_download
    )

    print(
        "Primeiro botao de download "
        "clicado."
    )


    # ========================================================
    # AGUARDAR PROCESSAMENTO
    # ========================================================

    print(
        "Aguardando o site processar "
        "a musica..."
    )

    time.sleep(8)


    # ========================================================
    # DEBUG
    # ========================================================

    print("Titulo atual:")
    print(driver.title)

    print("URL atual:")
    print(driver.current_url)


    # ========================================================
    # PROCURAR LINKS/BOTOES DE DOWNLOAD GERADOS
    # ========================================================

    print(
        "Procurando opcoes de download "
        "geradas..."
    )

    elementos = driver.find_elements(
        By.XPATH,
        """
        //a[contains(
            translate(
                normalize-space(.),
                'ABCDEFGHIJKLMNOPQRSTUVWXYZ',
                'abcdefghijklmnopqrstuvwxyz'
            ),
            'download'
        )]
        |
        //a[contains(
            translate(
                normalize-space(.),
                'ABCDEFGHIJKLMNOPQRSTUVWXYZ',
                'abcdefghijklmnopqrstuvwxyz'
            ),
            'baixar'
        )]
        |
        //button[contains(
            translate(
                normalize-space(.),
                'ABCDEFGHIJKLMNOPQRSTUVWXYZ',
                'abcdefghijklmnopqrstuvwxyz'
            ),
            'download'
        )]
        |
        //button[contains(
            translate(
                normalize-space(.),
                'ABCDEFGHIJKLMNOPQRSTUVWXYZ',
                'abcdefghijklmnopqrstuvwxyz'
            ),
            'baixar'
        )]
        """
    )

    print(
        "Quantidade de opcoes encontradas:",
        len(elementos)
    )

    for numero, elemento in enumerate(
        elementos,
        start=1
    ):

        try:

            texto = elemento.text.strip()

            print(
                numero,
                "-",
                texto
            )

        except Exception:
            pass


    # ========================================================
    # TENTAR CLICAR EM "DOWNLOAD MP3" / "BAIXAR MP3"
    # ========================================================

    try:

        botao_mp3 = WebDriverWait(
            driver,
            30
        ).until(
            EC.presence_of_element_located(
                (
                    By.XPATH,
                    """
                    //a[
                        contains(
                            translate(
                                normalize-space(.),
                                'ABCDEFGHIJKLMNOPQRSTUVWXYZ',
                                'abcdefghijklmnopqrstuvwxyz'
                            ),
                            'mp3'
                        )
                    ]
                    |
                    //button[
                        contains(
                            translate(
                                normalize-space(.),
                                'ABCDEFGHIJKLMNOPQRSTUVWXYZ',
                                'abcdefghijklmnopqrstuvwxyz'
                            ),
                            'mp3'
                        )
                    ]
                    """
                )
            )
        )

        print(
            "Botao MP3 encontrado."
        )

        driver.execute_script(
            """
            arguments[0].scrollIntoView({
                block: 'center'
            });
            """,
            botao_mp3
        )

        time.sleep(1)

        driver.execute_script(
            "arguments[0].click();",
            botao_mp3
        )

        print(
            "Botao MP3 clicado."
        )


        # ====================================================
        # AGUARDAR DOWNLOAD
        # ====================================================

        print(
            "Aguardando download..."
        )

        time.sleep(15)

    except TimeoutException:

        print(
            "Nao encontrei automaticamente "
            "o segundo botao MP3."
        )


    # ========================================================
    # MOSTRAR ARQUIVOS DA PASTA
    # ========================================================

    print()
    print("Arquivos na pasta de download:")

    arquivos = os.listdir(
        PASTA_DOWNLOAD
    )

    if arquivos:

        for arquivo in arquivos:
            print(
                "-",
                arquivo
            )

    else:

        print(
            "Nenhum arquivo encontrado."
        )


except TimeoutException:

    print(
        "ERRO: algum elemento demorou "
        "demais para aparecer."
    )


except Exception as erro:

    print(
        "Ocorreu um erro:"
    )

    print(
        str(erro)
    )


finally:

    print(
        "Finalizando navegador..."
    )

    driver.quit()

    print(
        "Programa finalizado."
    )