import time
from playwright.sync_api import Page

def realizar_login(page: Page, url: str, usuario: str, senha: str, orgao: str = "SEINFRA"):
    """
    Acessa o SEI MG, preenche Usuário, Senha e seleciona o Órgão no login.
    """
    print(f"Acessando a página de login do SEI MG: {url}...")
    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_timeout(1000)

    alvos = [page] + page.frames

    # 1. Preencher Usuário (#txtUsuario)
    print("Preenchendo Usuário...")
    for alvo in alvos:
        loc = alvo.locator("#txtUsuario").first
        if loc.count() > 0 and loc.is_visible():
            loc.fill("")
            loc.fill(usuario)
            break

    # 2. Preencher Senha (#pwdSenha)
    print("Preenchendo Senha...")
    for alvo in alvos:
        loc = alvo.locator("#pwdSenha").first
        if loc.count() > 0 and loc.is_visible():
            loc.fill("")
            loc.fill(senha)
            break

    # 3. Selecionar o Órgão no Dropdown (#selOrgao)
    print(f"Selecionando Órgão: '{orgao}'...")
    orgao_selecionado = False
    for alvo in alvos:
        sel_orgao = alvo.locator("#selOrgao").first
        if sel_orgao.count() > 0 and sel_orgao.is_visible():
            # Tenta selecionar por Label
            try:
                sel_orgao.select_option(label=orgao, timeout=1000)
                orgao_selecionado = True
                break
            except Exception:
                pass

            # Tenta selecionar por busca parcial de texto nas options
            options = sel_orgao.locator("option").all()
            for opt in options:
                txt = opt.text_content() or ""
                val = opt.get_attribute("value") or ""
                if orgao.lower() in txt.lower():
                    sel_orgao.select_option(value=val)
                    orgao_selecionado = True
                    break

            if orgao_selecionado:
                break

    if not orgao_selecionado:
        print("[AVISO] Não foi possível selecionar o Órgão no dropdown do login.")

    page.wait_for_timeout(500)

    # 4. Clicar em Entrar / Login (#sbmLogin)
    print("Enviando credenciais...")
    for alvo in alvos:
        btn = alvo.locator("#sbmLogin, #btnLogin, button[type='submit']").first
        if btn.count() > 0:
            btn.click(force=True)
            break

    page.wait_for_load_state("domcontentloaded")
    page.wait_for_timeout(2000)
    print("Login executado com sucesso!")