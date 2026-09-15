import re
import time
from typing import Optional
from playwright.sync_api import Page

def obter_alvos(page: Page):
    """Retorna a página e todos os frames/iframes ativos."""
    return [page] + page.frames

def preencher_campo(page: Page, seletor: str, texto: str, delay_tipo: int = 0) -> bool:
    """Preenche um campo de texto ou textarea na página ou em seus frames."""
    for alvo in obter_alvos(page):
        try:
            loc = alvo.locator(seletor).first
            if loc.count() > 0 and loc.is_visible(timeout=1500):
                loc.click(force=True)
                loc.fill("")
                if delay_tipo > 0:
                    loc.type(texto, delay=delay_tipo)
                else:
                    loc.fill(texto)
                return True
        except Exception:
            continue
    return False

def selecionar_radio_ou_checkbox(page: Page, seletor: str) -> bool:
    """Marca um radio ou checkbox de forma forçada."""
    for alvo in obter_alvos(page):
        try:
            loc = alvo.locator(seletor).first
            if loc.count() > 0:
                try:
                    loc.check(force=True, timeout=1500)
                    return True
                except Exception:
                    pass

                try:
                    loc.click(force=True, timeout=1500)
                    return True
                except Exception:
                    pass

                alvo.eval_on_selector(
                    seletor, 
                    "el => { el.checked = true; el.dispatchEvent(new Event('change', { bubbles: true })); el.click(); }"
                )
                return True
        except Exception:
            continue
    return False

def selecionar_opcao_dropdown(page: Page, seletor: str, texto_ou_valor: str) -> bool:
    """Seleciona uma opção no dropdown buscando por label, value ou texto parcial."""
    for alvo in obter_alvos(page):
        try:
            loc = alvo.locator(seletor).first
            if loc.count() > 0:
                try:
                    loc.select_option(label=texto_ou_valor, timeout=1000)
                    return True
                except Exception:
                    pass

                try:
                    loc.select_option(value=texto_ou_valor, timeout=1000)
                    return True
                except Exception:
                    pass

                options = loc.locator("option").all()
                for opt in options:
                    txt = opt.text_content() or ""
                    val = opt.get_attribute("value") or ""
                    if texto_ou_valor.lower() in txt.lower() or (val and texto_ou_valor.lower() == val.lower()):
                        loc.select_option(value=val, timeout=1000)
                        return True
        except Exception:
            continue
    return False

def clicar_elemento(page: Page, seletor: str) -> bool:
    """Clica em um elemento na página principal ou em qualquer frame."""
    for alvo in obter_alvos(page):
        try:
            loc = alvo.locator(seletor).first
            if loc.count() > 0 and loc.is_visible(timeout=1500):
                loc.click(force=True, timeout=2000)
                return True
        except Exception:
            continue
    return False

def selecionar_tipo_processo_sei(page: Page, nome_tipo: str) -> bool:
    """Localiza o campo #txtFiltro em todos os frames e clica no tipo de processo."""
    filtro_encontrado = False
    start_time = time.time()
    
    while time.time() - start_time < 15:
        for alvo in obter_alvos(page):
            try:
                filtro = alvo.locator("#txtFiltro").first
                if filtro.count() > 0 and filtro.is_visible():
                    filtro.click(force=True)
                    filtro.fill("")
                    filtro.type(nome_tipo, delay=30)
                    alvo.keyboard.press("Enter")
                    filtro_encontrado = True
                    break
            except Exception:
                continue
        if filtro_encontrado:
            break
        page.wait_for_timeout(500)

    page.wait_for_timeout(1000)

    for alvo in obter_alvos(page):
        try:
            link = alvo.locator(f"a:has-text('{nome_tipo}')").first
            if link.count() > 0:
                link.click(force=True)
                return True
        except Exception:
            pass

    return False

def extrair_numero_processo(page: Page) -> Optional[str]:
    """Captura o número do processo gerado após a criação no SEI."""
    page.wait_for_timeout(3500)
    padrao_proc = re.compile(r"\b\d{4,7}\.\d{2,8}/\d{4}-\d{2}\b")

    seletores = [
        "#lblProcedimento",
        "#lblProcesso",
        "a.arvoreNoSelecionado",
        "span[id*='Procedimento']",
        "#txtPesquisaRapida",
        ".infraCaption"
    ]

    for alvo in obter_alvos(page):
        for sel in seletores:
            try:
                locs = alvo.locator(sel).all()
                for loc in locs:
                    txt = loc.text_content() or loc.get_attribute("value") or ""
                    match = padrao_proc.search(txt)
                    if match:
                        return match.group(0)
            except Exception:
                continue

    for alvo in obter_alvos(page):
        try:
            match = padrao_proc.search(alvo.content())
            if match:
                return match.group(0)
        except Exception:
            continue

    return None

def iniciar_e_preencher_processo(
    page: Page,
    especificacao: str = "Levantamento da Regularidade - Delegatária Intermunicipal",
    prioridade: str = "Urgente",
    observacoes: str = "Processo instaurado para levantamento e verificação da regularidade fiscal, social e trabalhista de empresa operadora do Sistema de Transporte Coletivo Rodoviário Intermunicipal de Passageiros, mediante consulta às certidões e demais documentos comprobatórios exigidos pela legislação vigente.",
    nivel_acesso: str = "Restrito",
    hipotese_legal: str = "Documento Preparatório",
    modo_teste: bool = False
) -> str:
    page.wait_for_timeout(1000)

    print("Navegando para 'Iniciar Processo'...")
    if not clicar_elemento(page, "#linkMenu16"):
        for alvo in obter_alvos(page):
            try:
                alvo.get_by_role("link", name="Iniciar Processo", exact=True).click(force=True)
                break
            except Exception:
                continue

    page.wait_for_timeout(1500)

    tipo_processo = "SEINFRA: Transporte Intermunicipal - Empresa"
    print(f"Buscando e selecionando tipo de processo: '{tipo_processo}'...")
    
    if not selecionar_tipo_processo_sei(page, tipo_processo):
        raise RuntimeError(f"Não foi possível localizar o tipo de processo '{tipo_processo}'.")

    page.wait_for_timeout(2000)

    print("Preenchendo formulário...")
    preencher_campo(page, "#txtDescricao", especificacao)
    selecionar_opcao_dropdown(page, "#selTipoPrioridade", prioridade)
    preencher_campo(page, "#txaObservacoes", observacoes)

    if selecionar_radio_ou_checkbox(page, "#optRestrito"):
        page.wait_for_timeout(1000)
        selecionar_opcao_dropdown(page, "#selHipoteseLegal", hipotese_legal)

    page.wait_for_timeout(1000)

    if modo_teste:
        print("\n[MODO DE TESTE ATIVO] Formulário preenchido sem salvar.")
        return "PROCESSO_TESTE_SEM_NUMERO"
    else:
        print("Salvando e gerando o processo no SEI...")
        clicar_elemento(page, "#btnSalvar") or clicar_elemento(page, "button:has-text('Salvar')")
        
        num_processo = extrair_numero_processo(page)
        if num_processo:
            print(f" -> Processo criado com SUCESSO! Número: {num_processo}")
            return num_processo
        else:
            print(" -> Processo salvo, mas o número não pôde ser lido automaticamente.")
            return "CRIADO_NUMERO_NAO_CAPTURADO"