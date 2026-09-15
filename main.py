import os
import pandas as pd
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

from src.actions.login import realizar_login
from src.actions.create_process import iniciar_e_preencher_processo
from src.actions.create_document import incluir_oficio_no_processo, obter_numero_processo_ativo
from src.actions.create_project_charter import incluir_termo_abertura_no_processo

load_dotenv()

MODO_TESTE = False
LIMITE_EMPRESAS = 20 # Definir um número se quiser limitar para testes

NOME_CHEFE = os.getenv("NOME_CHEFE", "INSERIR AQUI O NOME")
CARGO_CHEFE = os.getenv("CARGO_CHEFE", "INSERIR AQUI O CARGO")

ENTRADA_XLSX = "data/input/dim_selected_companies.xlsx"
SAIDA_XLSX = "data/output/created_processes.xlsx"
STATE_FILE = "auth_state.json"  # Arquivo para salvar a sessão logada

def executar_orquestrador():
    if not os.path.exists(ENTRADA_XLSX):
        print(f"Arquivo de entrada não encontrado: {ENTRADA_XLSX}")
        return

    df_empresas = pd.read_excel(ENTRADA_XLSX)
    total_empresas_entrada = len(df_empresas)

    # Garante que a coluna status existe na planilha de entrada
    if "status" not in df_empresas.columns:
        df_empresas["status"] = ""

    # Filtra apenas as linhas onde a coluna status NÃO é "OK" (ignorando maiúsculas/minúsculas e espaços)
    mask_pendentes = df_empresas["status"].astype(str).str.strip().str.upper() != "OK"
    df_pendentes = df_empresas[mask_pendentes]

    if df_pendentes.empty:
        print("Nenhuma nova empresa para processar. Todas já possuem status OK na planilha de entrada!")
        return

    if LIMITE_EMPRESAS:
        df_pendentes = df_pendentes.head(LIMITE_EMPRESAS)

    print(f"Total na planilha de entrada: {total_empresas_entrada}")
    print(f"Já concluídas (OK): {total_empresas_entrada - len(df_empresas)}") # Nota: isso considera o total original
    print(f"A processar nesta execução: {len(df_pendentes)}\n")

    usuario = os.getenv("SEI_USER")
    senha = os.getenv("SEI_PASSWORD")
    url_sei = os.getenv("SEI_URL", "https://www.sei.mg.gov.br")

    if not usuario or not senha:
        print("Erro: As credenciais SEI_USER e SEI_PASSWORD precisam estar definidas no arquivo .env")
        return

    # Carrega histórico de saída existente, se houver
    resultados_saida = []
    if os.path.exists(SAIDA_XLSX):
        try:
            resultados_saida = pd.read_excel(SAIDA_XLSX).to_dict("records")
        except Exception:
            pass

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, channel="chrome")
        
        if os.path.exists(STATE_FILE):
            print("Carregando sessão salva anteriormente...")
            context = browser.new_context(storage_state=STATE_FILE)
        else:
            context = browser.new_context()

        page = context.new_page()

        print("Acessando o SEI MG...")
        page.goto(url_sei)
        page.wait_for_load_state("domcontentloaded")

        if page.locator("#txtUsuario, input[name='txtUsuario']").count() > 0:
            print("Sessão expirada ou inexistente. Realizando login...")
            realizar_login(page, url_sei, usuario, senha, orgao="SEINFRA")
            context.storage_state(path=STATE_FILE)
        else:
            print("Sessão reaproveitada com sucesso!")

        for index, row in df_pendentes.iterrows():
            codigo = str(row.get("company_code", "")).strip()
            nome = str(row.get("company_name", "")).strip()
            cnpj = str(row.get("company_cnpj", "")).strip()
            procurador = str(row.get("prosecutor", "")).strip()

            try:
                pages = page.context.pages
                if len(pages) > 1:
                    for pr in pages[1:]:
                        if not pr.is_closed():
                            pr.close()
                    page = pages[0]
                page.bring_to_front()
            except Exception:
                pass

            print(f"\n==================================================")
            print(f"Processando linha {index + 1}: Code {codigo} - {nome}")
            print(f"==================================================")

            num_processo = ""
            oficio_status = "Não Incluído"
            email_capturado = ""

            try:
                num_processo = iniciar_e_preencher_processo(
                    page=page,
                    especificacao="Levantamento da Regularidade - Delegatária Intermunicipal",
                    prioridade="Urgente",
                    nivel_acesso="Restrito",
                    hipotese_legal="Documento Preparatório",
                    modo_teste=MODO_TESTE
                )

                if not num_processo or "PROCESSO" in num_processo:
                    num_processo = obter_numero_processo_ativo(page)

                if num_processo:
                    res_termo = incluir_termo_abertura_no_processo(
                        page=page,
                        nome_empresa=nome,
                        codigo_empresa=codigo,
                        cnpj_empresa=cnpj,
                        nivel_acesso="Restrito",
                        hipotese_legal="Documento Preparatório"
                    )

                    res_oficio = incluir_oficio_no_processo(
                        page=page,
                        nome_empresa=nome,
                        codigo_empresa=codigo,
                        cnpj_empresa=cnpj,
                        procurador=procurador,
                        nome_chefe=NOME_CHEFE,
                        cargo_chefe=CARGO_CHEFE,
                        tipo_documento="Ofício",
                        nivel_acesso="Restrito",
                        hipotese_legal="Documento Preparatório"
                    )
                    
                    if isinstance(res_oficio, dict):
                        sucesso = res_oficio.get("sucesso", False)
                        email_capturado = res_oficio.get("email_destinatario", "")
                    
                        num_processo_oficio = res_oficio.get("numero_processo", "")
                        if num_processo_oficio and "PROCESSO" not in num_processo_oficio:
                            num_processo = num_processo_oficio
                        
                        oficio_status = "Incluído" if sucesso else "Falha na inclusão"
                    elif res_oficio:
                        oficio_status = "Incluído"

                if not num_processo or "PROCESSO" in num_processo:
                    num_processo = obter_numero_processo_ativo(page)

                deu_certo = bool(num_processo and "PROCESSO" not in num_processo and oficio_status == "Incluído")

                if deu_certo:
                    # ATUALIZA O STATUS DIRETAMENTE NA LINHA CORRESPONDENTE DA PLANILHA DE ENTRADA
                    df_empresas.loc[index, "status"] = "OK"
                    print(f" -> Linha {index + 1} marcada como 'OK' na planilha de entrada.")

                resultados_saida.append({
                    "Codigo_Delegataria": codigo,
                    "Nome_Delegataria": nome,
                    "CNPJ_Delegataria": cnpj,
                    "Procurador": procurador,
                    "Email_Destinatario": email_capturado,
                    "Numero_Processo_SEI": num_processo or "ERRO_AO_GERAR",
                    "Oficio_Status": oficio_status,
                    "Status_Geral": "Sucesso" if deu_certo else "Atenção/Falha"
                })

            except Exception as e:
                print(f"[ERRO CRÍTICO] Falha ao processar {nome}: {e}")
                resultados_saida.append({
                    "Codigo_Delegataria": codigo,
                    "Nome_Delegataria": nome,
                    "CNPJ_Delegataria": cnpj,
                    "Procurador": procurador,
                    "Email_Destinatario": "",
                    "Numero_Processo_SEI": "NÃO GERADO",
                    "Oficio_Status": "NÃO GERADO",
                    "Status_Geral": f"Erro: {str(e)}"
                })

            print("Retornando à tela inicial do SEI para a próxima empresa...")
            try:
                pages = page.context.pages
                if len(pages) > 1:
                    for p in pages[1:]:
                        if not p.is_closed():
                            p.close()
                page = pages[0]
                page.bring_to_front()

                home_selectors = [
                    "a[href*='acao=procedimento_trabalhar']",
                    "img[title='Controle de Processos']",
                    "img[title='Início']",
                    "#divInfraLogo",
                    ".infraLogo"
                ]
                
                clicou_home = False
                for sel in home_selectors:
                    loc = page.locator(sel).first
                    if loc.count() > 0 and loc.is_visible():
                        loc.click(force=True)
                        clicou_home = True
                        break
                
                if not clicou_home:
                    page.reload()
            except Exception as e:
                print(f"Aviso ao retornar à tela inicial: {e}")
                
            page.wait_for_timeout(2000)

        browser.close()

    # ==========================================================
    # SALVAMENTO INTELIGENTE DA PLANILHA DE SAÍDA
    # ==========================================================
    os.makedirs(os.path.dirname(SAIDA_XLSX), exist_ok=True)
    df_saida_novo = pd.DataFrame(resultados_saida)
    
    if os.path.exists(SAIDA_XLSX):
        try:
            df_saida_antiga = pd.read_excel(SAIDA_XLSX)
            dict_antigo = {str(row["CNPJ_Delegataria"]).strip(): row for _, row in df_saida_antiga.iterrows()}
            cnpjs_novos = {str(r["CNPJ_Delegataria"]).strip() for r in df_saida_novo}
            
            resultados_combinados = []
            
            # Preserva dados antigos válidos (caso tenham sido preenchidos manualmente ou em execuções anteriores)
            for cnpj_ant, row_ant in dict_antigo.items():
                if cnpj_ant in cnpjs_novos:
                    row_novo = next(r for r in resultados_saida if str(r["CNPJ_Delegataria"]).strip() == cnpj_ant)
                    
                    proc_antigo = str(row_ant.get("Numero_Processo_SEI", ""))
                    proc_novo = str(row_novo.get("Numero_Processo_SEI", ""))
                    
                    tem_proc_valido_antigo = proc_antigo and "NÃO" not in proc_antigo and "ERRO" not in proc_antigo
                    tem_proc_valido_novo = proc_novo and "NÃO" not in proc_novo and "ERRO" not in proc_novo
                    
                    # Se o antigo tinha um número válido e o novo veio vazio/erro, mantém o antigo (protegendo edições manuais)
                    if tem_proc_valido_antigo and not tem_proc_valido_novo:
                        resultados_combinados.append(row_ant)
                    else:
                        resultados_combinados.append(row_novo)
                else:
                    resultados_combinados.append(row_ant)
            
            # Adiciona novos registros que não existiam antes
            for r in resultados_saida:
                if str(r["CNPJ_Delegataria"]).strip() not in dict_antigo:
                    resultados_combinados.append(r)
                    
            df_saida_final = pd.DataFrame(resultados_combinados)
        except Exception as e:
            print(f"Aviso ao mesclar com a planilha de saída antiga: {e}")
            df_saida_final = df_saida_novo
    else:
        df_saida_final = df_saida_novo

    df_saida_final.to_excel(SAIDA_XLSX, index=False)
    print(f"Relatório de saída salvo com segurança em: {SAIDA_XLSX}")

    # ==========================================================
    # SALVA A PLANILHA DE ENTRADA ATUALIZADA COM OS STATUS "OK"
    # ==========================================================
    try:
        df_empresas.to_excel(ENTRADA_XLSX, index=False)
        print(f"Planilha de entrada atualizada com sucesso em: {ENTRADA_XLSX}")
    except Exception as e:
        print(f"Aviso ao salvar a planilha de entrada: {e}")

    print("\n==================================================")
    print(" EXECUÇÃO FINALIZADA COM SUCESSO!")
    print("==================================================")

if __name__ == "__main__":
    executar_orquestrador()