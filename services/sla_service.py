from datetime import datetime
from core.database import executar_com_retry

ETAPAS_ORDEM = [
    ("1_PRE_MATRICULA", "1. Pré-Matrícula Criada"),
    ("2_FICHA_CLIENTE", "2. Ficha Preenchida (Portal)"),
    ("3_EMAIL_SECRETARIA", "3. E-mail Enviado Secretaria"),
    ("4_VALIDACAO_RA", "4. Validação & RA Emitido"),
    ("5_CONFIRMACAO_PGTO", "5. Pagamento Confirmado (ADM)"),
    ("6_REPASSE_COMISSAO", "6. Comissão Liquidada"),
]

def garantir_tabela_logs_sla(client):
    client.execute("""
        CREATE TABLE IF NOT EXISTS logs_etapas_matricula (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pre_matricula_id INTEGER NOT NULL,
            etapa_codigo TEXT NOT NULL,
            etapa_nome TEXT NOT NULL,
            canal TEXT,
            operador_nome TEXT,
            detalhe TEXT,
            ocorrido_em TEXT NOT NULL,
            UNIQUE(pre_matricula_id, etapa_codigo)
        )
    """)

def registrar_etapa_sla(pre_matricula_id: int, etapa_codigo: str, canal: str = "", operador_nome: str = "", detalhe: str = "", ocorrido_em: str = None):
    """Grava o marco temporal de uma etapa do funil sem duplicar."""
    mapa_nomes = dict(ETAPAS_ORDEM)
    etapa_nome = mapa_nomes.get(etapa_codigo, etapa_codigo)
    ts = ocorrido_em or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _gravar(client):
        garantir_tabela_logs_sla(client)
        client.execute("""
            INSERT OR IGNORE INTO logs_etapas_matricula
            (pre_matricula_id, etapa_codigo, etapa_nome, canal, operador_nome, detalhe, ocorrido_em)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [pre_matricula_id, etapa_codigo, etapa_nome, (canal or "").strip(), (operador_nome or "").strip(), (detalhe or "").strip(), ts])

    executar_com_retry(_gravar)
def sincronizar_logs_retroativos():
    """Reconstrói os marcos temporais das pré-matrículas, matrículas e pagamentos já existentes."""
    def _sync(client):
        garantir_tabela_logs_sla(client)
        pres = client.execute("""
            SELECT id, canal, vendedor, nome_contato, status, criado_em
            FROM pre_matriculas ORDER BY id ASC
        """).rows

        for pre_id, canal, vendedor, aluno_contato, status_pre, criado_em in pres:
            ts_pre = str(criado_em or datetime.now().strftime("%Y-%m-%d %H:%M:%S")).replace("T", " ")[:19]
            client.execute("""
                INSERT OR IGNORE INTO logs_etapas_matricula
                (pre_matricula_id, etapa_codigo, etapa_nome, canal, operador_nome, detalhe, ocorrido_em)
                VALUES (?, '1_PRE_MATRICULA', '1. Pré-Matrícula Criada', ?, ?, ?, ?)
            """, [pre_id, canal, vendedor, f"Lead: {aluno_contato}", ts_pre])

            if status_pre in ("EM_VALIDACAO", "APROVADA"):
                client.execute("""
                    INSERT OR IGNORE INTO logs_etapas_matricula
                    (pre_matricula_id, etapa_codigo, etapa_nome, canal, operador_nome, detalhe, ocorrido_em)
                    VALUES (?, '2_FICHA_CLIENTE', '2. Ficha Preenchida (Portal)', ?, 'Aluno/Responsável', 'Ficha enviada no portal', ?)
                """, [pre_id, canal, ts_pre])
                client.execute("""
                    INSERT OR IGNORE INTO logs_etapas_matricula
                    (pre_matricula_id, etapa_codigo, etapa_nome, canal, operador_nome, detalhe, ocorrido_em)
                    VALUES (?, '3_EMAIL_SECRETARIA', '3. E-mail Enviado Secretaria', ?, 'Sistema Brevo', 'Notificação enviada à secretaria', ?)
                """, [pre_id, canal, ts_pre])

        mats = client.execute("""
            SELECT m.id, m.pre_matricula_id, m.ra, m.aluno_nome, m.criado_em, p.canal
            FROM matriculas m JOIN pre_matriculas p ON m.pre_matricula_id = p.id
        """).rows
        for mat_id, pre_id, ra, aluno_nome, m_criado, canal in mats:
            ts_mat = str(m_criado or datetime.now().strftime("%Y-%m-%d %H:%M:%S")).replace("T", " ")[:19]
            client.execute("""
                INSERT OR IGNORE INTO logs_etapas_matricula
                (pre_matricula_id, etapa_codigo, etapa_nome, canal, operador_nome, detalhe, ocorrido_em)
                VALUES (?, '4_VALIDACAO_RA', '4. Validação & RA Emitido', ?, 'Secretaria / Staff', ?, ?)
            """, [pre_id, canal, f"RA: {ra} ({aluno_nome})", ts_mat])

        pgtos = client.execute("""
            SELECT pre_matricula_id, canal, aluno_nome, MIN(data_pagamento)
            FROM parcelas_financeiras WHERE status = 'PAGA' AND data_pagamento IS NOT NULL
            GROUP BY pre_matricula_id, canal, aluno_nome
        """).rows
        for pre_id, canal, aluno_nome, dt_pg in pgtos:
            ts_pg = f"{str(dt_pg)[:10]} 12:00:00"
            client.execute("""
                INSERT OR IGNORE INTO logs_etapas_matricula
                (pre_matricula_id, etapa_codigo, etapa_nome, canal, operador_nome, detalhe, ocorrido_em)
                VALUES (?, '5_CONFIRMACAO_PGTO', '5. Pagamento Confirmado (ADM)', ?, 'Gestão ADM', ?, ?)
            """, [pre_id, canal, f"Confirmado: {aluno_nome}", ts_pg])

    executar_com_retry(_sync)

def formatar_duracao(segundos: float | None) -> str:
    if segundos is None or segundos < 0:
        return "-"
    mins = int(segundos // 60)
    if mins < 1:
        return "< 1 min"
    if mins < 60:
        return f"{mins} min"
    horas = mins // 60
    rem_mins = mins % 60
    if horas < 24:
        return f"{horas}h {rem_mins:02d}m"
    dias = horas // 24
    rem_horas = horas % 24
    return f"{dias}d {rem_horas}h"
