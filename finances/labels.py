"""Rótulos em português dos códigos do provedor (RF24.14 e RF24.15).

O código original fica guardado; o que não estiver aqui aparece como veio.
"""

from collections.abc import Mapping

INVESTMENT_TYPES = {
    "FIXED_INCOME": "Renda fixa",
    "MUTUAL_FUND": "Fundo de investimento",
    "SECURITY": "Previdência",
    "EQUITY": "Renda variável",
    "ETF": "ETF",
    "COE": "COE",
    "OTHER": "Outro",
}
INVESTMENT_SUBTYPES = {
    "INVESTMENT_FUND": "Fundo de investimento",
    "MULTIMARKET_FUND": "Fundo multimercado",
    "FIXED_INCOME_FUND": "Fundo de renda fixa",
    "STOCK_FUND": "Fundo de ações",
    "ETF_FUND": "Fundo de índice",
    "OFFSHORE_FUND": "Fundo no exterior",
    "FIP_FUND": "Fundo em participações",
    "EXCHANGE_FUND": "Fundo cambial",
    "FI_INFRA": "FI-Infra",
    "FI_AGRO": "Fiagro",
    "RETIREMENT": "Previdência",
    "STOCK": "Ações",
    "ETF": "ETF",
    "REAL_ESTATE_FUND": "Fundo imobiliário",
    "BDR": "BDR",
    "DERIVATIVES": "Derivativos",
    "OPTION": "Opções",
    "TREASURY": "Tesouro Direto",
    "LCI": "LCI",
    "LCA": "LCA",
    "CDB": "CDB",
    "CRI": "CRI",
    "CRA": "CRA",
    "CORPORATE_DEBT": "Dívida corporativa",
    "LC": "Letra de câmbio",
    "DEBENTURES": "Debêntures",
    "STRUCTURED_NOTE": "Nota estruturada",
    "OTHER": "Outro",
}
INVESTMENT_STATUSES = {
    "ACTIVE": "Ativa",
    "PENDING": "Pendente",
    "TOTAL_WITHDRAWAL": "Resgatada",
}
RATE_TYPES = {
    "CDI": "CDI",
    "SELIC": "Selic",
    "IPCA": "IPCA",
    "IGPM": "IGP-M",
    "EURO": "Euro",
    "DOLAR": "Dólar",
}
#: "103% do CDI", "100% da Selic".
RATE_ARTICLES = {"SELIC": "da"}
RATE_PERIODICITIES = {
    "DAILY": "Diária",
    "MONTHLY": "Mensal",
    "YEARLY": "Anual",
    "ANNUAL": "Anual",
}
LOAN_KINDS = {
    "LOAN": "Empréstimo",
    "FINANCING": "Financiamento",
    "INVOICE_FINANCING": "Antecipação de recebíveis",
    "UNARRANGED_ACCOUNT_OVERDRAFT": "Adiantamento a depositante",
}
#: Modalidades do Open Finance Brasil.
LOAN_TYPES = {
    "CHEQUE_ESPECIAL": "Cheque especial",
    "CONTA_GARANTIDA": "Conta garantida",
    "ADIANTAMENTO_A_DEPOSITANTES": "Adiantamento a depositantes",
    "CREDITO_PESSOAL_SEM_CONSIGNACAO": "Crédito pessoal sem consignação",
    "CREDITO_PESSOAL_COM_CONSIGNACAO": "Crédito consignado",
    "HOME_EQUITY": "Crédito com garantia de imóvel",
    "MICROCREDITO_PRODUTIVO_ORIENTADO": "Microcrédito produtivo orientado",
    "CAPITAL_GIRO_TETO_ROTATIVO": "Capital de giro rotativo",
    "CAPITAL_GIRO_PRAZO_VENCIMENTO_ATE_365_DIAS": "Capital de giro até 365 dias",
    "CAPITAL_GIRO_PRAZO_VENCIMENTO_SUPERIOR_365_DIAS": "Capital de giro acima de 365 dias",
    "AQUISICAO_BENS_VEICULOS_AUTOMOTORES": "Financiamento de veículo",
    "AQUISICAO_BENS_OUTROS_BENS": "Financiamento de bens",
    "FINANCIAMENTO_HABITACIONAL_SFH": "Financiamento habitacional (SFH)",
    "FINANCIAMENTO_HABITACIONAL_EXCETO_SFH": "Financiamento habitacional",
    "CUSTEIO": "Crédito rural de custeio",
    "INVESTIMENTO": "Crédito rural de investimento",
    "INDUSTRIALIZACAO": "Crédito rural de industrialização",
    "COMERCIALIZACAO": "Crédito rural de comercialização",
}
INSTALLMENT_PERIODICITIES = {
    "WITHOUT_REGULAR_PERIODICITY": "Sem periodicidade regular",
    "WEEKLY": "Semanal",
    "FORTNIGHTLY": "Quinzenal",
    "MONTHLY": "Mensal",
    "BIMONTHLY": "Bimestral",
    "QUARTERLY": "Trimestral",
    "SEMESTERLY": "Semestral",
    "YEARLY": "Anual",
    "OTHERS": "Outra",
}
#: A documentação da Pluggy mostra "AA"; o SDK, ``YEARLY``.
LOAN_RATE_PERIODS = {"YEARLY": "ao ano", "AA": "ao ano", "MONTHLY": "ao mês", "AM": "ao mês"}
LOAN_RATE_TYPES = {"PRE_FIXED": "pré-fixada", "POST_FIXED": "pós-fixada"}


def label(labels: Mapping[str, str], code: str) -> str:
    """O rótulo do código; sem rótulo, o próprio código."""
    return labels.get(code, code)
