import re
import time
from typing import Dict, Any
from playwright.sync_api import Page
from src.actions.create_document import (
    obter_alvos, 
    clicar_elemento, 
    obter_numero_processo_ativo,
    selecionar_radio_ou_checkbox,
    selecionar_opcao_dropdown
)

def incluir_termo_abertura_no_processo(
    page: Page,
    nome_empresa: str,
    codigo_empresa: str,
    cnpj_empresa: str,
    nivel_acesso: str = "Restrito",
    hipotese_legal: str = "Documento Preparatório"
) -> Dict[str, Any]:
    """
    Cria um Termo de Abertura (Project Charter) no processo ativo do SEI, 
    insere informações da empresa, salva corretamente, fecha a aba e retorna ao processo.
    """
    resultado = {
        "sucesso": False,
        "numero_processo": ""
    }

    print(f"Iniciando inclusão do Termo de Abertura para: {nome_empresa}...")

    # Garante que estamos na página principal do processo antes de iniciar
    try:
        pages = page.context.pages
        if len(pages) > 1:
            for p in pages[1:]:
                if not p.is_closed():
                    p.close()
        page = pages[0]
        page.bring_to_front()
    except Exception:
        pass

    numero_processo = obter_numero_processo_ativo(page)
    resultado["numero_processo"] = numero_processo

    sucesso_clique = False
    seletores_incluir = [
        "a[href*='documento_escolher_tipo']",
        "img[title='Incluir Documento']",
        "a:has-text('Incluir Documento')"
    ]
    for sel in seletores_incluir:
        if clicar_elemento(page, sel):
            sucesso_clique = True
            break

    if not sucesso_clique:
        print("[ERRO] Não foi possível encontrar o botão 'Incluir Documento'.")
        return resultado

    page.wait_for_timeout(1500)

    for alvo in obter_alvos(page):
        try:
            filtro = alvo.locator("#txtFiltro").first
            if filtro.count() > 0 and filtro.is_visible(timeout=2000):
                filtro.click(force=True)
                filtro.fill("Termo de Abertura")
                break
        except Exception:
            continue

    page.wait_for_timeout(1000)

    clicado = False
    for alvo in obter_alvos(page):
        try:
            link = alvo.get_by_role("link", name="Termo de Abertura", exact=True)
            if link.count() > 0 and link.is_visible():
                link.click(force=True)
                clicado = True
                break
        except Exception:
            pass

    if not clicado:
        for alvo in obter_alvos(page):
            try:
                link = alvo.locator("a:text-is('Termo de Abertura')").first
                if link.count() > 0:
                    link.click(force=True)
                    clicado = True
                    break
            except Exception:
                continue

    if not clicado:
        print("[ERRO] Não foi possível selecionar a opção 'Termo de Abertura'.")
        return resultado

    page.wait_for_timeout(2000)

    descricao_doc = f"Termo de Abertura - {nome_empresa}"
    for alvo in obter_alvos(page):
        try:
            loc = alvo.locator("#txtDescrição, #txtDescricao").first
            if loc.count() > 0 and loc.is_visible():
                loc.fill(descricao_doc)
                break
        except Exception:
            continue

    if nivel_acesso == "Restrito":
        if selecionar_radio_ou_checkbox(page, "#optRestrito"):
            page.wait_for_timeout(1000)
            selecionar_opcao_dropdown(page, "#selHipoteseLegal", hipotese_legal)
            print(" -> Acesso Restrito e Documento Preparatório selecionados com sucesso!")
            
    print("Confirmando formulário e abrindo editor do Termo de Abertura...")
    editor_page = page
    try:
        with page.context.expect_page(timeout=5000) as page_info:
            clicar_elemento(page, "#btnSalvar") or clicar_elemento(page, "button:has-text('Salvar')") or clicar_elemento(page, "input[value='Confirmar Dados']")
        editor_page = page_info.value
        editor_page.wait_for_load_state("domcontentloaded")
        editor_page.wait_for_timeout(1000) # Reduzido também para ganhar velocidade
    except Exception:
        editor_page.wait_for_timeout(2000)

        print("Preenchendo o conteúdo do Termo de Abertura...")

    texto_termo = (
        f"Procede-se à abertura do presente processo administrativo com a finalidade de "
        f"promover a instrução individualizada das providências relacionadas à regularidade "
        f"fiscal, social e trabalhista da {nome_empresa}, bem como às eventuais pendências "
        f"identificadas em seu Certificado de Registro Cadastral – CRC.<br><br>"
        f"A instauração decorre do levantamento realizado pela Diretoria de Regulação do "
        f"Transporte Coletivo – DRTC/SEINFRA, consolidado no Relatório Técnico nº 3/SEINFRA/DRTC/2026, "
        f"com data-base de agosto de 2026, no qual foram apuradas as situações de regularidade "
        f"das empresas delegatárias do Sistema de Transporte Coletivo Rodoviário Intermunicipal "
        f"de Passageiros do Estado de Minas Gerais.<br><br>"
        f"O presente processo destina-se ao acompanhamento e à regularização das ocorrências "
        f"identificadas, mediante a adoção das providências administrativas cabíveis, inclusive "
        f"a notificação da delegatária para apresentação de documentos e esclarecimentos, quando "
        f"necessária, servindo, ainda, como instrução preparatória para a aplicação de eventuais "
        f"sanções administrativas."
    )

    js_preenche_termo = """
    (texto) => {

        let ck =
            window.CKEDITOR ||
            (window.parent && window.parent.CKEDITOR) ||
            (window.top && window.top.CKEDITOR);

        if (!ck)
            return "SEM_CKEDITOR";

        for (const nome of Object.keys(ck.instances)) {

            try {

                const editor = ck.instances[nome];

                const html = editor.getData() || "";

                if (html.indexOf("DIGITE SEU TEXTO AQUI") >= 0) {

                    editor.setData(
                        "<p>" + texto + "</p>"
                    );

                    editor.updateElement();

                    return "ALTEROU_" + nome;
                }

            } catch(e) {}
        }

        return "NAO_ACHOU";
    }
    """

    preenchido = False

    for alvo in [editor_page] + editor_page.frames:

        try:

            resultado_js = alvo.evaluate(
                js_preenche_termo,
                texto_termo
            )

            print("Resultado:", resultado_js)

            if resultado_js == "OK_ENCONTRADO":
                preenchido = True
                break

        except Exception as e:
            print("Erro:", e)

    if not preenchido:
        print("[ERRO] Não foi encontrado o texto 'DIGITE SEU TEXTO AQUI'.")

    preenchido = False

    for alvo in [editor_page] + editor_page.frames:
        try:
            resultado_js = alvo.evaluate(
                js_preenche_termo,
                texto_termo
            )

            print("Resultado:", resultado_js)

            if resultado_js == "OK":
                preenchido = True
                break

        except Exception as e:
            print("Erro:", e)

    if not preenchido:
        print("[ERRO] Não foi possível localizar o CKEditor.")

    editor_page.wait_for_timeout(1000)

    print("Salvando alterações do Termo de Abertura...")

    salvo = False
    alvos_editor = [editor_page] + editor_page.frames

    for alvo in alvos_editor:
        try:
            btn_salvar = alvo.locator(
                "#btnSalvar, a#btnSalvar, img[title*='Salvar'], .cke_button__save"
            ).first

            if btn_salvar.count() > 0 and btn_salvar.is_visible():
                btn_salvar.click(force=True)
                salvo = True
                break

        except Exception:
            continue

    if not salvo:
        print("[ERRO] Não foi possível clicar no botão Salvar do Termo de Abertura.")
        return resultado

    editor_page.wait_for_timeout(3000)
    # Fecha a aba do editor se ela for separada e garante retorno à aba original do processo

    try:
        all_pages = page.context.pages
        if len(all_pages) > 1 and editor_page != page:
            if not editor_page.is_closed():
                editor_page.close()
        page = all_pages[0]
        page.bring_to_front()
    except Exception:
        pass

    resultado["sucesso"] = True
    print(f" -> Termo de Abertura salvo com SUCESSO e aba fechada para {nome_empresa}!")
    return resultado