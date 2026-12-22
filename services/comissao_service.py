from datetime import date
from core.database import executar_com_retry

def resolver_modalidade_venda(client, canal_nome: str, vendedor_label: str):
    """Busca a regra de comissão: 1º no Usuário/Vendedor, 2º no Canal de Venda, 3º Padrão ativo."""
    nome_limpo = (vendedor_label or "").split(" (")[0].strip()

    res_u = client.execute("""
        SELECT m.id, m.nome, m.pct_matricula, m.pct_material, m.pct_primeira_mensalidade,
               m.pct_recorrente, m.meses_recorrencia, m.exigir_liquidacao, m.dias_estorno
        FROM usuarios_sistema u
        JOIN modalidades_comissao m ON u.modalidade_comissao_id = m.id
        WHERE u.nome = ? AND m.ativo = 1 LIMIT 1
    """, [nome_limpo])
    if res_u.rows:
        return res_u.rows[0]

    res_c = client.execute("""
        SELECT m.id, m.nome, m.pct_matricula, m.pct_material, m.pct_primeira_mensalidade,
               m.pct_recorrente, m.meses_recorrencia, m.exigir_liquidacao, m.dias_estorno
        FROM canais_venda c
        JOIN modalidades_comissao m ON c.modalidade_comissao_id = m.id
        WHERE c.nome = ? AND m.ativo = 1 LIMIT 1
    """, [canal_nome])
    if res_c.rows:
        return res_c.rows[0]

    res_padrao = client.execute("""
        SELECT id, nome, pct_matricula, pct_material, pct_primeira_mensalidade,
               pct_recorrente, meses_recorrencia, exigir_liquidacao, dias_estorno
        FROM modalidades_comissao WHERE ativo = 1 ORDER BY id ASC LIMIT 1
    """)
    return res_padrao.rows[0] if res_padrao.rows else None

def gerar_comissao_por_baixa(client, parcela_id: int, valor_pago: float, data_pagamento_iso: str):
    """Gera o crédito de comissão conforme o tipo da parcela quitada e a regra do vendedor/canal."""
    ja_gerou = client.execute(
        "SELECT COUNT(*) FROM comissoes WHERE parcela_id = ? AND valor_comissao > 0", [parcela_id]
    ).rows[0][0]
    if ja_gerou > 0 or valor_pago <= 0:
        return

    res_p = client.execute("""
        SELECT matricula_id, ra, aluno_nome, canal, vendedor, tipo_parcela, numero_parcela
        FROM parcelas_financeiras WHERE id = ?
    """, [parcela_id])
    if not res_p.rows:
        return

    mat_id, ra, aluno_nome, canal, vendedor, tipo_parcela, num_parcela = res_p.rows[0]
    mod = resolver_modalidade_venda(client, canal, vendedor)
    if not mod:
        return

    _, mod_nome, pct_mat, pct_material, pct_1a, pct_rec, meses_rec, _, _ = mod
    num_parcela = int(num_parcela or 1)

    pct_aplicar = 0.0
    tipo_lanc = ""

    if tipo_parcela == "TAXA_MATRICULA":
        pct_aplicar = float(pct_mat or 0)
        tipo_lanc = "CRÉDITO MATRÍCULA"
    elif tipo_parcela == "TAXA_MATERIAL":
        pct_aplicar = float(pct_material or 0)
        tipo_lanc = "CRÉDITO MATERIAL"
    elif tipo_parcela == "MENSALIDADE":
        if num_parcela == 1:
            pct_aplicar = float(pct_1a or 0)
            tipo_lanc = "CRÉDITO 1ª MENSALIDADE"
        elif num_parcela <= int(meses_rec or 12):
            pct_aplicar = float(pct_rec or 0)
            tipo_lanc = f"CRÉDITO RECORRENTE ({num_parcela}ª)"

    if pct_aplicar <= 0:
        return

    valor_comissao = round(valor_pago * (pct_aplicar / 100.0), 2)
    competencia = (data_pagamento_iso or date.today().isoformat())[:7]
    beneficiario = (vendedor or canal).split(" (")[0].strip()

    client.execute("""
        INSERT INTO comissoes (parcela_id, matricula_id, ra, aluno_nome, canal, beneficiario_nome,
                               modalidade_nome, tipo_lancamento, base_calculo, percentual_aplicado,
                               valor_comissao, competencia, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'LIBERADA')
    """, [parcela_id, mat_id, ra, aluno_nome, canal, beneficiario, mod_nome, tipo_lanc, valor_pago, pct_aplicar, valor_comissao, competencia])

def estornar_comissao_da_parcela(client, parcela_id: int, motivo: str):
    """Lança estorno compensatório para comissões geradas por uma parcela estornada."""
    res_c = client.execute("""
        SELECT matricula_id, ra, aluno_nome, canal, beneficiario_nome, modalidade_nome,
               base_calculo, percentual_aplicado, valor_comissao, status
        FROM comissoes WHERE parcela_id = ? AND valor_comissao > 0 AND status != 'ESTORNADA'
    """, [parcela_id])

    comp_hoje = date.today().isoformat()[:7]
    for row in res_c.rows:
        mat_id, ra, aluno_nome, canal, benef, mod_nome, base_calc, pct, val_com, status_atual = row
        client.execute("UPDATE comissoes SET status = 'ESTORNADA' WHERE parcela_id = ? AND valor_comissao > 0", [parcela_id])
        if status_atual == "PAGA":
            client.execute("""
                INSERT INTO comissoes (parcela_id, matricula_id, ra, aluno_nome, canal, beneficiario_nome,
                                       modalidade_nome, tipo_lancamento, base_calculo, percentual_aplicado,
                                       valor_comissao, competencia, status, observacao)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'ESTORNO COMPENSATÓRIO', ?, ?, ?, ?, 'LIBERADA', ?)
            """, [parcela_id, mat_id, ra, aluno_nome, canal, benef, mod_nome, base_calc, pct, -abs(val_com), comp_hoje, motivo])
