from pathlib import Path
import pandas as pd

def ler_empresas_excel(caminho_arquivo: str = "data/entrada/dim_selected_companies.xlsx") -> list[dict]:
    """
    Lê a planilha dim_selected_companies.xlsx e retorna os dados das empresas
    estruturados pelas colunas: company_code, company_name, company_cnpj e prosecutor.
    """
    path = Path(caminho_arquivo)
    if not path.exists():
        raise FileNotFoundError(f"Arquivo Excel não encontrado no caminho: {path.resolve()}")
    
    df = pd.read_excel(path)
    
    # Valida se a coluna principal existe
    if "company_name" not in df.columns:
        raise KeyError(f"A coluna 'company_name' não foi encontrada na planilha. Colunas detectadas: {list(df.columns)}")

    empresas = []
    for _, row in df.dropna(subset=["company_name"]).iterrows():
        nome = str(row["company_name"]).strip()
        if nome:
            empresas.append({
                "code": str(row.get("company_code", "")).strip(),
                "name": nome,
                "cnpj": str(row.get("company_cnpj", "")).strip(),
                "prosecutor": str(row.get("prosecutor", "")).strip()
            })

    return empresas