import re
import time
from typing import Optional, Dict, Any
from playwright.sync_api import Page

def obter_alvos(page: Page):
    """Retorna a página principal e todos os frames/iframes ativos."""
    return [page] + page.frames

def clicar_elemento(page: Page, seletor: str) -> bool:
    """Clica em um elemento na página principal ou em qualquer frame."""
    for alvo in obter_alvos(page):
        try:
            loc = alvo.locator(seletor).first
            if loc.count() > 0 and loc.is_visible(timeout=1500):
                loc.click(force=True)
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

def obter_numero_processo_ativo(page: Page) -> str:
    """
    Captura o número do processo ativo buscando nos seletores do SEI
    ou aplicando regex de formato de processo no texto dos frames.
    """
    seletores = [
        "#lblProcedimento", 
        "#txtNumProcesso", 
        ".infraArvoreNoSelecionado", 
        "#lblProcesso",
        "span[id*='Procedimento']",
        "a[id*='Procedimento']"
    ]
    
    for alvo in obter_alvos(page):
        for sel in seletores:
            try:
                loc = alvo.locator(sel).first
                if loc.count() > 0 and loc.is_visible():
                    txt = loc.inner_text().strip()
                    if txt and any(c.isdigit() for c in txt) and ('/' in txt or '-' in txt or '.' in txt):
                        return txt
            except Exception:
                continue

    padrao_processo = r'\b\d{4,7}\.\d{4,8}/\d{4}-\d{2}\b|\b\d{5,7}/\d{4}-\d{2}\b'
    for alvo in obter_alvos(page):
        try:
            texto_frame = alvo.content()
            match = re.search(padrao_processo, texto_frame)
            if match:
                return match.group(0)
        except Exception:
            continue

    return ""

def gerar_corpo_oficio_html(nome_empresa: str, cnpj_empresa: str) -> str:
    """Gera o corpo do texto e a tabela com padronização de fonte Arial 11pt."""
    estilo_p = "font-family: Arial, sans-serif; font-size: 11pt; text-align: justify; line-height: 1.25; margin-top: 0; margin-bottom: 12px; color: #000000;"
    estilo_td = "padding: 6px; font-family: Arial, sans-serif; font-size: 11pt; color: #000000;"
    estilo_th = "text-align: left; background-color: #e6e6e6; padding: 8px; font-family: Arial, sans-serif; font-size: 11pt; color: #000000;"

    return f"""<p style="{estilo_p}">Com cordiais cumprimentos, comunicamos a instauração do presente processo, que visa reunir os comprovantes da manutenção da regularidade fiscal, social e trabalhista da empresa <strong>{nome_empresa}</strong>, inscrita no CNPJ nº <strong>{cnpj_empresa}</strong>, em observância às disposições do Contrato de Concessão, do Decreto Estadual nº 44.603/2007 e da Lei Federal nº 8.987/1995, que dispõe sobre o regime de concessão e permissão da prestação de serviços públicos previsto no art. 175 da Constituição Federal.</p>
    <p style="{estilo_p}">Nesse contexto, solicitamos a apresentação da documentação comprobatória de sua regularidade fiscal, social e trabalhista, devidamente válida e atualizada, no âmbito do presente processo.</p>
    <p style="{estilo_p}">Com o objetivo de assegurar a apresentação dos documentos necessários e otimizar o procedimento para registro e análise, solicitamos que a resposta a ser apresentada contenha, devidamente preenchido, o seguinte quadro:</p>
    
    <table border="1" cellpadding="6" cellspacing="0" style="border-collapse: collapse; width: 100%; border: 1px solid #000000; font-family: Arial, sans-serif; font-size: 11pt; margin-top: 35px; margin-bottom: 35px;">
      <tbody>
        <tr>
          <td colspan="2" style="background-color: #f2f2f2; padding: 8px; font-family: Arial, sans-serif; font-size: 11pt;">
            <strong>Empresa:</strong> {nome_empresa}<br>
            <strong>CNPJ:</strong> {cnpj_empresa}
          </td>
        </tr>
        <tr>
          <th style="width: 50%; {estilo_th}">Regularidade a ser comprovada</th>
          <th style="width: 50%; {estilo_th}">Situação</th>
        </tr>
        <tr>
          <td style="{estilo_td}">Regularidade fiscal com a fazenda federal</td>
          <td style="{estilo_td}">( &nbsp; ) Negativa &nbsp;&nbsp; ( &nbsp; ) Positiva c/ efeito Negativa &nbsp;&nbsp; Vigência até __/__/____</td>
        </tr>
        <tr>
          <td style="{estilo_td}">Regularidade fiscal com a fazenda estadual de Minas Gerais</td>
          <td style="{estilo_td}">( &nbsp; ) Negativa &nbsp;&nbsp; ( &nbsp; ) Positiva c/ efeito Negativa &nbsp;&nbsp; Vigência até __/__/____</td>
        </tr>
        <tr>
          <td style="{estilo_td}">Regularidade fiscal com a fazenda municipal da sede da empresa</td>
          <td style="{estilo_td}">( &nbsp; ) Negativa &nbsp;&nbsp; ( &nbsp; ) Positiva c/ efeito Negativa &nbsp;&nbsp; Vigência até __/__/____</td>
        </tr>
        <tr>
          <td style="{estilo_td}">Regularidade com o FGTS</td>
          <td style="{estilo_td}">Validade: __/__/____ a __/__/____</td>
        </tr>
        <tr>
          <td style="{estilo_td}">Certidão negativa de falência ou concordata – (com data não anterior a 30 dias)</td>
          <td style="{estilo_td}">( &nbsp; ) Consta &nbsp;&nbsp; ( &nbsp; ) Nada Consta &nbsp;&nbsp; Expedida em __/__/____</td>
        </tr>
        <tr>
          <td style="{estilo_td}">Regularidade perante a Justiça do Trabalho</td>
          <td style="{estilo_td}">( &nbsp; ) Negativa &nbsp;&nbsp; ( &nbsp; ) Positiva c/ efeito Negativa &nbsp;&nbsp; Vigência até __/__/____</td>
        </tr>
        <tr>
          <td style="{estilo_td}">Regularidade no Cadastro Nacional da Pessoa Jurídica - CNPJ</td>
          <td style="{estilo_td}">( &nbsp; ) Ativo &nbsp;&nbsp; ( &nbsp; ) Suspenso &nbsp;&nbsp; ( &nbsp; ) Inapto &nbsp;&nbsp; ( &nbsp; ) Baixado &nbsp;&nbsp; ( &nbsp; ) Nulo</td>
        </tr>
        <tr>
          <td style="{estilo_td}">Certificado de Registro Cadastral - CRC emitido pelo DER-MG</td>
          <td style="{estilo_td}">( &nbsp; ) Vigente &nbsp;&nbsp; ( &nbsp; ) Vencido</td>
        </tr>
        <tr>
          <td style="{estilo_td}">Situação geral</td>
          <td style="{estilo_td}">( &nbsp; ) Regular &nbsp;&nbsp; ( &nbsp; ) Não Regular</td>
        </tr>
      </tbody>
    </table>

    <p style="{estilo_p}">Diante do exposto, concedemos o prazo de 30 (trinta) dias para apresentação da documentação comprobatória solicitada, observando-se a validade vigente dos documentos apresentados.</p>
    <p style="{estilo_p}">Destacamos, ainda, que a legislação estabelece prazo para que a concessionária, quando intimada pelo Poder Concedente, comprove sua regularidade fiscal, conforme disposto no inciso VI do art. 38 da Lei Federal nº 8.987/1995, sob pena de instauração de processo administrativo destinado à apuração da inadimplência e à adoção das medidas cabíveis.</p>
    <p style="{estilo_p}; margin-bottom: 0px;">Sendo o que temos para o momento, permanecemos à disposição.</p>"""

def editar_modelo_existente(
    editor_page: Page,
    nome_empresa: str,
    cnpj_empresa: str,
    procurador: str,
    assunto_texto: str,
    numero_processo: str,
    nome_chefe: str,
    cargo_chefe: str,
    timeout_segundos: int = 30
) -> bool:

    corpo_html = gerar_corpo_oficio_html(nome_empresa, cnpj_empresa)

    payload = {
        "nomeEmpresa": nome_empresa,
        "procurador": procurador,
        "assuntoTexto": assunto_texto,
        "numeroProcesso": numero_processo,
        "nomeChefe": nome_chefe,
        "cargoChefe": cargo_chefe,
        "corpoHtml": corpo_html
    }

    js_edita_modelo = r"""
    (payload) => {
        let ck = window.CKEDITOR || (window.parent && window.parent.CKEDITOR) || (window.top && window.top.CKEDITOR);
        if (!ck) return { status: "sem_ckeditor" };

        const nomesInstancias = Object.keys(ck.instances);
        if (nomesInstancias.length === 0) return { status: "sem_instancias" };

        let inst = null;
        let html = "";

        for (const nome of nomesInstancias) {
            try {
                const i = ck.instances[nome];
                const data = i.getData() || "";

                const encontrouModelo = 
                    /Assunto:/i.test(data) || 
                    /\[\s*Inserir\s+texto/i.test(data) || 
                    /@nome_destinatario@/i.test(data) ||
                    /@tratamento_destinatario@/i.test(data) ||
                    /À/i.test(data);

                if (encontrouModelo) {
                    inst = i;
                    html = data;
                    break;
                }
            } catch(e) {}
        }

        if (!inst || !html) {
            return { status: "aguardando_conteudo_modelo" };
        }

        let atualizado = html;

        // 1. Substitui a tag [Inserir texto...] pelo corpo formatado
        atualizado = atualizado.replace(/\[\s*Inserir\s+texto[^\]]*\]\.?/gi, payload.corpoHtml);

        // 2. Monta o bloco reordenado com margem inferior ampliada no destinatário (margin-bottom: 30px)
        let refTexto = payload.numeroProcesso 
            ? '<br><strong>Referência:</strong> [Caso responda este Ofício, indicar expressamente o Processo nº 1300.01.' + payload.numeroProcesso + '].'
            : '';

        const blocoCabecalhoReordenado = 
            '<p style="font-family: Arial, sans-serif; font-size: 11pt; color: #000000; margin-top: 15px; margin-bottom: 25px;">' +
            '<strong>Assunto:</strong> ' + payload.assuntoTexto +
            refTexto +
            '</p>' +
            '<p style="font-family: Arial, sans-serif; font-size: 11pt; color: #000000; margin-top: 35px; margin-bottom: 35px;">' +
            'À<br>' +
            '<strong>' + payload.nomeEmpresa + '</strong><br>' +
            'P.p. ' + payload.procurador +
            '</p>' +
            '<p style="font-family: Arial, sans-serif; font-size: 11pt; color: #000000; margin-top: 0px; margin-bottom: 35px;">' +
            'Prezada Delegatária,' +
            '</p>';

        // 3. Substitui do início do Assunto / Destinatário até o início do texto principal
        const reSubstituiCabecalho = /(?:<p[^>]*>)?\s*(?:Assunto:|À|@tratamento_destinatario@)[\s\S]*?(?=(?:<p[^>]*>)?\s*Com cordiais|\n\s*Com cordiais)/i;

        if (reSubstituiCabecalho.test(atualizado)) {
            atualizado = atualizado.replace(reSubstituiCabecalho, blocoCabecalhoReordenado + '\n');
        } else {
            // Fallback de segurança
            atualizado = atualizado.replace(/@tratamento_destinatario@/gi, 'À');
            atualizado = atualizado.replace(/@nome_destinatario@/gi, '<strong>' + payload.nomeEmpresa + '</strong>');
            atualizado = atualizado.replace(/@cargo_destinatario@/gi, 'P.p. ' + payload.procurador);
            atualizado = atualizado.replace(/@endereco_destinatario@[^<]*/gi, '');
            atualizado = atualizado.replace(/@bairro_destinatario@[^<]*/gi, '');
            atualizado = atualizado.replace(/@cep_destinatario@[^<]*/gi, '');
            atualizado = atualizado.replace(/@cidade_destinatario@[^<]*/gi, '');
            atualizado = atualizado.replace(/@sigla_uf_destinatario@[^<]*/gi, '');
            atualizado = atualizado.replace(/CEP:\s*–?\s*\/?/gi, '');
            atualizado = atualizado.replace(/@vocativo_destinatario@/gi, 'Prezada Delegatária,');
        }

        // 4. Remove múltiplos parágrafos vazios ou quebras extras acumuladas
        atualizado = atualizado.replace(/(?:<p[^>]*>\s*(?:&nbsp;|<br\s*\/?>|\s)*<\/p>\s*){2,}/gi, '');

        // 5. Ajusta o Atenciosamente e Assinatura com margens controladas
        if (payload.nomeChefe) {
            const blocoAssinatura = 
                '<p style="font-family: Arial, sans-serif; font-size: 11pt; color: #000000; margin-top: 12px; margin-bottom: 0px;">Atenciosamente,</p>' +
                '<br>' +
                '<p style="text-align: center; margin-top: 15px; font-family: Arial, sans-serif; font-size: 11pt; color: #000000;"><strong>' + payload.nomeChefe + '</strong><br>' + payload.cargoChefe + '</p>';
            
            atualizado = atualizado.replace(/(?:<p[^>]*>\s*(?:&nbsp;|<br\s*\/?>|\s)*<\/p>\s*)*(?:<p[^>]*>)?\s*Atenciosamente,?\s*(?:<\/p>)?(?:\s*<p[^>]*>\s*(?:&nbsp;|<br\s*\/?>|\s)*<\/p>)*/gi, blocoAssinatura);
        }

        // 6. Normaliza fontes para Arial 11pt
        atualizado = atualizado.replace(/font-family:[^;"]+;?/gi, 'font-family: Arial, sans-serif;');
        atualizado = atualizado.replace(/font-size:[^;"]+;?/gi, 'font-size: 11pt;');

        inst.setData(atualizado);

        return { status: "sucesso" };
    }
    """

    tempo_inicial = time.time()

    while time.time() - tempo_inicial < timeout_segundos:
        alvos = [editor_page] + editor_page.frames
        for alvo in alvos:
            try:
                res = alvo.evaluate(js_edita_modelo, payload)
                if isinstance(res, dict) and res.get("status") == "sucesso":
                    print(" -> Modelo reordenado e formatado com sucesso!")
                    return True
            except Exception:
                continue
        time.sleep(1)

    print(" -> [AVISO] Não foi possível localizar o modelo para edição.")
    return False

def incluir_oficio_no_processo(
    page: Page,
    nome_empresa: str,
    codigo_empresa: str,
    cnpj_empresa: str,
    procurador: str,
    nome_chefe: str = "LEANDRO ARCA GONZALVES DE ALVARENGA",
    cargo_chefe: str = "DIRETOR DE REGULAÇÃO DO TRANSPORTE COLETIVO",
    tipo_documento: str = "Ofício",
    nivel_acesso: str = "Restrito",
    hipotese_legal: str = "Documento Preparatório"
) -> Dict[str, Any]:

    resultado = {
        "sucesso": False,
        "email_destinatario": "",
        "numero_processo": ""
    }

    print(f"Iniciando inclusão de Ofício para: {nome_empresa}...")

    numero_processo = obter_numero_processo_ativo(page)
    resultado["numero_processo"] = numero_processo

    if numero_processo:
        print(f" -> Processo ativo identificado: {numero_processo}")
    else:
        print(" -> [AVISO] Não foi possível capturar o número do processo ativo de início.")

    assunto_oficio = "Solicita comprovação da manutenção da regularidade fiscal, social e trabalhista."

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

    if not resultado["numero_processo"]:
        resultado["numero_processo"] = obter_numero_processo_ativo(page)

    for alvo in obter_alvos(page):
        try:
            filtro = alvo.locator("#txtFiltro").first
            if filtro.count() > 0 and filtro.is_visible(timeout=2000):
                filtro.click(force=True)
                filtro.fill("Ofício")
                break
        except Exception:
            continue

    page.wait_for_timeout(1000)

    clicado = False
    for alvo in obter_alvos(page):
        try:
            link = alvo.get_by_role("link", name="Ofício", exact=True)
            if link.count() > 0 and link.is_visible():
                link.click(force=True)
                clicado = True
                break
        except Exception:
            pass

    if not clicado:
        for alvo in obter_alvos(page):
            try:
                link = alvo.locator("a:text-is('Ofício')").first
                if link.count() > 0:
                    link.click(force=True)
                    clicado = True
                    break
            except Exception:
                continue

    if not clicado:
        print("[ERRO] Não foi possível selecionar a opção 'Ofício'.")
        return resultado

    page.wait_for_timeout(2000)

    for alvo in obter_alvos(page):
        try:
            loc = alvo.locator("#txtDescrição, #txtDescricao").first
            if loc.count() > 0 and loc.is_visible():
                loc.fill(assunto_oficio)
                break
        except Exception:
            continue

    print("Pulando o preenchimento automático do destinatário no SEI...")
    resultado["email_destinatario"] = ""

    if nivel_acesso == "Restrito":
        if selecionar_radio_ou_checkbox(page, "#optRestrito"):
            page.wait_for_timeout(1000)
            selecionar_opcao_dropdown(page, "#selHipoteseLegal", hipotese_legal)
            print(" -> Acesso Restrito e Documento Preparatório selecionados com sucesso!")
            
    #print("\n=== DEBUG DESTINATÁRIO ===")

    #for frame in obter_alvos(page):

    #    try:
    #        campo = frame.locator("#txtDestinatario").first
    #
    #           if campo.count() > 0:
    #
    #               print(
    #                  "DESTINATARIO FINAL =",
    #                 campo.input_value()
    #            )
    #
    #       except Exception:
    #          pass
    #
    #    try:
    #
    #         print("\n=== INPUTS DA TELA ===")
    #
    #         inputs = frame.locator("input")
    #
    #         for i in range(inputs.count()):
    #
    #             try:
    #
    #                 inp = inputs.nth(i)
    #
    #                 print(
    #                  f"id={inp.get_attribute('id')} | "
    #               f"name={inp.get_attribute('name')} | "
    #            f"value={inp.input_value()}"
    #     )
    #
    #             except Exception:
    #              continue
    #
    #     except Exception:
    #      pass            

    print("Confirmando formulário e aguardando janela do editor...")
    
    print("Confirmando formulário e aguardando janela do editor...")
    try:
        with page.context.expect_page(timeout=5000) as page_info:
            clicar_elemento(page, "#btnSalvar") or clicar_elemento(page, "button:has-text('Salvar')") or clicar_elemento(page, "input[value='Confirmar Dados']")
        editor_page = page_info.value
        editor_page.wait_for_load_state("domcontentloaded")
        editor_page.wait_for_timeout(3000)
    except Exception:
        editor_page = page
        editor_page.wait_for_timeout(2000)

    print("Preenchendo e reordenando o modelo nativo do SEI...")
    sucesso_edicao = editar_modelo_existente(
        editor_page=editor_page,
        nome_empresa=nome_empresa,
        cnpj_empresa=cnpj_empresa,
        procurador=procurador,
        assunto_texto=assunto_oficio,
        numero_processo=resultado["numero_processo"],
        nome_chefe=nome_chefe,
        cargo_chefe=cargo_chefe
    )

    if not sucesso_edicao:
        print("[AVISO] Não foi possível aplicar todas as alterações no modelo.")

    editor_page.wait_for_timeout(1000)

    print("Salvando alterações...")
    salvo = False
    alvos_editor = [editor_page] + editor_page.frames
    for alvo in alvos_editor:
        try:
            btn_salvar = alvo.locator("#btnSalvar, a#btnSalvar, img[title*='Salvar'], .cke_button__save").first
            if btn_salvar.count() > 0 and btn_salvar.is_visible():
                btn_salvar.click(force=True)
                salvo = True
                break
        except Exception:
            continue

    if not salvo:
        print("[ERRO] Não foi possível clicar no botão Salvar.")
        return resultado

    editor_page.wait_for_timeout(3000)

    if editor_page != page and not editor_page.is_closed():
        editor_page.close()

    if not resultado["numero_processo"] or "PROCESSO" in resultado["numero_processo"]:
        resultado["numero_processo"] = obter_numero_processo_ativo(page)

    resultado["sucesso"] = True
    print(f" -> Ofício atualizado e salvo com SUCESSO para {nome_empresa}!")
    return resultado