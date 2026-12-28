import streamlit as st
from datetime import date, timedelta
from core.database import executar_com_retry
from core.tooltips import tip

@st.cache_data(ttl=60, show_spinner=False)
def carregar_dados_pre_matricula():
    """Busca cursos, canais, usuarios e planos ativos em 1 única viagem batch."""
    def _fetch(client):
        res_cursos, res_canais, res_users, res_planos = client.batch([
            "SELECT sigla, nome FROM cursos WHERE ativo = 1 ORDER BY nome ASC",
            "SELECT id, nome, responsavel_nome FROM canais_venda WHERE ativo = 1 ORDER BY nome ASC",
            "SELECT id, nome, setor_cargo, canal_vinculado FROM usuarios_sistema WHERE ativo = 1 ORDER BY nome ASC",
            """SELECT id, curso_sigla, nome_plano, eh_vip, duracao_meses, forma_pagamento,
               valor_mensal_bruto, desconto_pontualidade, taxa_matricula_padrao, taxa_material_padrao, comissao_pct
               FROM planos_comerciais WHERE ativo = 1 ORDER BY eh_vip ASC, duracao_meses ASC, id ASC"""
        ])
        return {
            "cursos": res_cursos.rows,
            "canais": res_canais.rows,
            "usuarios": res_users.rows,
            "planos": res_planos.rows,
        }
    return executar_com_retry(_fetch)

def _fmt_brl(val: float) -> str:
    return f"R$ {val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def renderizar_bloco_comercial(cursos_escolhidos: list[str], planos_rows: list) -> tuple[str, dict[str, dict], bool]:
    """Renderiza os planos cadastrados de cada curso selecionado e calcula o resumo consolidado."""
    st.markdown("#### 3. Plano Comercial & Confirmação das Condições")

    if not cursos_escolhidos:
        st.info("Selecione ao menos 1 curso acima para exibir os planos disponíveis.")
        return "", {}, False

    if not planos_rows:
        txt = st.text_area("Condições Comerciais (cadastre planos em Cadastros -> Planos & Valores)", height=80, help=tip("condicoes_comerciais"))
        ok = st.checkbox("Confirmo que as condições acima estão corretas.", value=True, help="Marque para liberar o envio da pré-matrícula.")
        return txt.strip(), {}, ok

    planos_por_curso = {}
    resumos_cursos = []
    total_mensal_liq = 0.0
    total_taxas = 0.0

    abas_cursos = st.tabs([f"📘 {lbl}" for lbl in cursos_escolhidos])
    for idx, curso_label in enumerate(cursos_escolhidos):
        nome_c, sigla_c = curso_label.rsplit(" - ", 1)
        with abas_cursos[idx]:
            planos_curso = [p for p in planos_rows if p[1] in (sigla_c, "TODOS")] or planos_rows
            opcoes_p = {}
            for p in planos_curso:
                pid, csigla, nome_p, eh_vip, meses, fpag, bruto, desc, tx_mat, tx_matr, com_pct = p
                icone = "⭐" if eh_vip else "📘"
                liq_p = max(0.0, float(bruto) - float(desc))
                opcoes_p[f"{icone} {nome_p} ({_fmt_brl(liq_p)}/mês)"] = p

            sel_p = st.radio(
                f"Escolha a modalidade / plano cadastrado para {nome_c} *:",
                list(opcoes_p.keys()),
                horizontal=True,
                key=f"radio_plano_{sigla_c}_{idx}",
                help=tip("plano_comercial")
            )
            pid, csigla, nome_p, eh_vip, meses_padrao, fpag, bruto_padrao, desc_padrao, tx_mat_padrao, tx_matr_padrao, com_pct = opcoes_p[sel_p]

            c1, c2, c3, c4 = st.columns(4)
            if eh_vip:
                valor_bruto = c1.number_input("Mensalidade VIP (R$)", min_value=0.0, value=float(bruto_padrao or 149.90), step=10.0, key=f"vb_{sigla_c}_{pid}", help=tip("plano_valor_bruto"))
                desconto_pont = c2.number_input("Desc. Pontualidade (R$)", min_value=0.0, value=float(desc_padrao or 50.0), step=5.0, key=f"dp_{sigla_c}_{pid}", help=tip("plano_desc_pont"))
                duracao_meses = c3.number_input("Duração (meses)", min_value=1, max_value=60, value=int(meses_padrao or 6), key=f"dm_{sigla_c}_{pid}", help=tip("plano_duracao"))
                dt_inicio = c4.date_input("Início VIP", value=date.today(), key=f"di_{sigla_c}_{pid}", help="Data prevista para início das aulas do plano VIP.")
                dt_fim = dt_inicio + timedelta(days=30 * int(duracao_meses))
            else:
                valor_bruto = float(bruto_padrao)
                desconto_pont = float(desc_padrao)
                duracao_meses = int(meses_padrao)
                dt_inicio, dt_fim = None, None
                c1.metric("Bruto", _fmt_brl(valor_bruto))
                c2.metric("Pontualidade", _fmt_brl(desconto_pont))
                c3.metric("Até Vencimento", _fmt_brl(max(0.0, valor_bruto - desconto_pont)))
                c4.metric("Duração", f"{duracao_meses} meses")

            t1, t2 = st.columns(2)
            tx_matricula = t1.number_input("Taxa Matrícula (R$)", min_value=0.0, value=float(tx_mat_padrao or 0.0), step=10.0, key=f"tm_{sigla_c}_{pid}", help=tip("tx_matricula"))
            tx_material = t2.number_input("Taxa Material (R$)", min_value=0.0, value=float(tx_matr_padrao or 0.0), step=10.0, key=f"tmat_{sigla_c}_{pid}", help=tip("tx_material"))

            valor_liquido = max(0.0, valor_bruto - desconto_pont)
            total_mensal_liq += valor_liquido
            total_taxas += (tx_matricula + tx_material)

            detalhe = f"• {nome_c} ({sigla_c}): Plano {nome_p} ({fpag}, {duracao_meses}m) — {_fmt_brl(valor_liquido)}/mês até venc."
            if tx_matricula > 0:
                detalhe += f" | Matrícula: {_fmt_brl(tx_matricula)}"
            if tx_material > 0:
                detalhe += f" | Material: {_fmt_brl(tx_material)}"
            resumos_cursos.append(detalhe)

            planos_por_curso[curso_label] = {
                "plano_id": pid, "plano_nome": nome_p, "eh_vip": eh_vip, "forma_pagamento": fpag,
                "duracao_meses": duracao_meses, "valor_bruto": valor_bruto, "desconto_pontualidade": desconto_pont,
                "valor_liquido_mensal": valor_liquido, "taxa_matricula": tx_matricula, "taxa_material": tx_material,
                "comissao_pct": float(com_pct)
            }

    with st.container(border=True):
        st.markdown("**📋 Resumo Consolidado para Confirmação**")
        m1, m2, m3 = st.columns(3)
        m1.metric("Cursos Selecionados", len(cursos_escolhidos))
        m2.metric("Total Taxas Iniciais", _fmt_brl(total_taxas))
        m3.metric("Total Mensal (c/ Pontualidade)", _fmt_brl(total_mensal_liq))

        resumo_auto = "\n".join(resumos_cursos)
        condicoes_final = st.text_area(
            "Texto das condições (será enviado no e-mail do cliente — edite se quiser complementar):",
            value=resumo_auto,
            height=90,
            help=tip("condicoes_comerciais")
        )
        confirmado = st.checkbox(
            "✅ Confirmo que os cursos, horários e condições comerciais acima foram conferidos e acordados com o cliente.",
            value=False,
            key="chk_confirma_condicoes_pre",
            help="Confirmação obrigatória antes de gerar o link e disparar o e-mail ao cliente."
        )

    return condicoes_final.strip(), planos_por_curso, confirmado
