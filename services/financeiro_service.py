import json
from datetime import date, datetime
from core.database import executar_com_retry
from services.comissao_service import gerar_comissao_por_baixa, estornar_comissao_da_parcela
from services.sla_service import registrar_etapa_sla

def gerar_parcelas_da_matricula(matricula_id: int, dia_vencimento: int = 10) -> int:
    """Gera apenas os eventos iniciais comissionáveis: Taxa de Matrícula, Material Didático e 1ª Mensalidade."""
    def _gerar(client):
        ja_existe = client.execute(
            "SELECT COUNT(*) FROM parcelas_financeiras WHERE matricula_id = ?", [matricula_id]
        ).rows[0][0]
        if ja_existe > 0:
            return 0

        res = client.execute("""
            SELECT m.id, m.pre_matricula_id, m.ra, m.aluno_nome, m.curso_sigla, m.criado_em,
                   p.canal, p.vendedor, p.cursos_json
            FROM matriculas m
            JOIN pre_matriculas p ON m.pre_matricula_id = p.id
            WHERE m.id = ?
        """, [matricula_id])
        if not res.rows:
            return 0

        _, pre_id, ra, aluno_nome, curso_sigla, criado_em, canal, vendedor, cursos_json = res.rows[0]
        cursos = json.loads(cursos_json or "[]")
        curso_info = next((c for c in cursos if c.get("curso") == curso_sigla), cursos[0] if cursos else {})
        plano = curso_info.get("plano_comercial") or {}

        if not plano:
            res_p = client.execute("""
                SELECT id, nome_plano, duracao_meses, forma_pagamento, valor_mensal_bruto,
                       desconto_pontualidade, taxa_matricula_padrao, taxa_material_padrao
                FROM planos_comerciais WHERE curso_sigla = ? AND ativo = 1 ORDER BY id ASC LIMIT 1
            """, [curso_sigla])
            if res_p.rows:
                pr = res_p.rows[0]
                plano = {
                    "forma_pagamento": pr[3], "valor_bruto": pr[4],
                    "desconto_pontualidade": pr[5], "taxa_matricula": pr[6], "taxa_material": pr[7]
                }

        val_bruto = float(plano.get("valor_bruto") or 0.0)
        desc_pont = float(plano.get("desconto_pontualidade") or 0.0)
        val_liq = max(0.0, val_bruto - desc_pont)
        tx_mat = float(plano.get("taxa_matricula") or 0.0)
        tx_mat_did = float(plano.get("taxa_material") or 0.0)
        forma_padrao = plano.get("forma_pagamento") or "Boleto / PIX"

        try:
            dt_ref = datetime.fromisoformat(str(criado_em).replace("Z", "")).date()
        except Exception:
            dt_ref = date.today()

        inserts = []
        if tx_mat > 0:
            inserts.append((
                """INSERT INTO parcelas_financeiras (matricula_id, pre_matricula_id, ra, aluno_nome, canal, vendedor, tipo_parcela, numero_parcela, vencimento, valor_bruto, desconto_pontualidade, valor_liquido, forma_pagamento)
                   VALUES (?, ?, ?, ?, ?, ?, 'TAXA_MATRICULA', 1, ?, ?, 0, ?, ?)""",
                [matricula_id, pre_id, ra, aluno_nome, canal, vendedor, dt_ref.isoformat(), tx_mat, tx_mat, forma_padrao]
            ))

        if tx_mat_did > 0:
            inserts.append((
                """INSERT INTO parcelas_financeiras (matricula_id, pre_matricula_id, ra, aluno_nome, canal, vendedor, tipo_parcela, numero_parcela, vencimento, valor_bruto, desconto_pontualidade, valor_liquido, forma_pagamento)
                   VALUES (?, ?, ?, ?, ?, ?, 'TAXA_MATERIAL', 1, ?, ?, 0, ?, ?)""",
                [matricula_id, pre_id, ra, aluno_nome, canal, vendedor, dt_ref.isoformat(), tx_mat_did, tx_mat_did, forma_padrao]
            ))

        if val_bruto > 0:
            inserts.append((
                """INSERT INTO parcelas_financeiras (matricula_id, pre_matricula_id, ra, aluno_nome, canal, vendedor, tipo_parcela, numero_parcela, vencimento, valor_bruto, desconto_pontualidade, valor_liquido, forma_pagamento)
                   VALUES (?, ?, ?, ?, ?, ?, 'MENSALIDADE', 1, ?, ?, ?, ?, ?)""",
                [matricula_id, pre_id, ra, aluno_nome, canal, vendedor, dt_ref.isoformat(), val_bruto, desc_pont, val_liq, forma_padrao]
            ))

        if inserts:
            client.batch(inserts)
        return len(inserts)

    return executar_com_retry(_gerar)

def sincronizar_eventos_comissionaveis() -> int:
    """Remove parcelas recorrentes (2ª em diante) não pagas e garante os 3 eventos iniciais das matrículas."""
    def _sync(client):
        client.execute("DELETE FROM parcelas_financeiras WHERE tipo_parcela = 'MENSALIDADE' AND numero_parcela > 1 AND status = 'PENDENTE'")
        return client.execute("SELECT id FROM matriculas WHERE status = 'ATIVA'").rows

    mats = executar_com_retry(_sync)
    total = 0
    for (mid,) in mats:
        total += gerar_parcelas_da_matricula(mid)
    return total

def registrar_baixa_parcela(parcela_id: int, valor_recebido: float, data_pgto_iso: str, forma_pgto: str, obs: str = ""):
    """Confirma o recebimento (Matrícula, Material ou 1ª Mensalidade), libera a comissão e grava log SLA."""
    info_sla = {}

    def _baixar(client):
        res = client.execute(
            "SELECT status, pre_matricula_id, canal, aluno_nome FROM parcelas_financeiras WHERE id = ?",
            [parcela_id]
        )
        if not res.rows:
            raise ValueError("Lançamento não encontrado.")
        status_atual, pre_id, canal, aluno_nome = res.rows[0]
        if status_atual == "PAGA":
            raise ValueError("Este lançamento já foi confirmado.")

        client.execute("""
            UPDATE parcelas_financeiras
            SET valor_pago = ?, status = 'PAGA', data_pagamento = ?, forma_pagamento = ?, observacao = ?
            WHERE id = ?
        """, [round(valor_recebido, 2), data_pgto_iso, forma_pgto, obs.strip(), parcela_id])

        gerar_comissao_por_baixa(client, parcela_id, round(valor_recebido, 2), data_pgto_iso)
        info_sla["pre_id"] = pre_id
        info_sla["canal"] = canal
        info_sla["aluno"] = aluno_nome

    executar_com_retry(_baixar)

    if info_sla.get("pre_id"):
        registrar_etapa_sla(
            pre_matricula_id=info_sla["pre_id"],
            etapa_codigo="5_CONFIRMACAO_PGTO",
            canal=info_sla.get("canal", ""),
            operador_nome="Gestão ADM",
            detalhe=f"Confirmado recebimento: {info_sla.get('aluno', '')}"
        )

def estornar_baixa_parcela(parcela_id: int, motivo: str):
    """Estorna a confirmação de pagamento e reverte/compensa a comissão."""
    def _estornar(client):
        client.execute("""
            UPDATE parcelas_financeiras
            SET valor_pago = 0, status = 'PENDENTE', data_pagamento = NULL, observacao = ?
            WHERE id = ?
        """, [f"ESTORNADO: {motivo.strip()}", parcela_id])
        estornar_comissao_da_parcela(client, parcela_id, motivo.strip())

    executar_com_retry(_estornar)
