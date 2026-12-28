import streamlit as st
import pandas as pd
from core.database import executar_com_retry
from core.tooltips import tip
from services.admin_canais_view import carregar_dados_cadastros

def _fmt_brl(val: float) -> str:
    return f"R$ {val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def aba_planos(dados=None):
    st.subheader("💲 Parametrização de Planos, Valores & Comissões")
    st.caption("Configure as regras por curso/modalidade. Planos marcados como **VIP** liberam valor mensal e duração livres na Pré-Matrícula.")

    dados = dados or carregar_dados_cadastros()
    rows = dados.get("planos", [])
    cursos_opcoes = ["TODOS"] + [f"{csigla} - {cnome}" for _, csigla, cnome, _, cativo in dados["cursos"] if cativo == 1]

    if rows:
        tabela = []
        for pid, csigla, nome_p, eh_vip, meses, fpag, bruto, desc, tx_mat, tx_matr, com_pct, ativo in rows:
            liq = max(0.0, bruto - desc)
            val_txt = "Livre (VIP)" if eh_vip else f"{_fmt_brl(bruto)} (c/ desc: {_fmt_brl(liq)})"
            prazo_txt = "Livre (VIP)" if eh_vip else f"{meses} meses"
            tabela.append([
                pid, csigla, nome_p, "⭐ VIP" if eh_vip else "📘 Regular", prazo_txt, fpag,
                val_txt, _fmt_brl(tx_mat), _fmt_brl(tx_matr), f"{com_pct:.1f}%", "✅ Sim" if ativo else "❌ Não"
            ])
        st.dataframe(
            pd.DataFrame(tabela, columns=["ID", "Curso", "Plano", "Tipo", "Duração", "Pagamento", "Mensalidade", "Tx. Matrícula", "Tx. Material", "Comissão", "Ativo"]),
            use_container_width=True, hide_index=True
        )

    t_ins, t_edit = st.tabs(["➕ Novo Plano Comercial", "✏️ Editar / Ativar / Excluir Plano"])
    formas_lista = ["Boleto / Recorrência", "PIX / À Vista", "Cartão de Crédito", "Todas as Formas"]

    with t_ins:
        with st.form("form_novo_plano"):
            c1, c2, c3 = st.columns([2, 2, 1])
            curso_sel = c1.selectbox("Curso Vinculado *", cursos_opcoes, help="Escolha o curso específico ou TODOS para aplicar o plano a qualquer modalidade.")
            nome_plano = c2.text_input("Nome do Plano * (ex: Regular 24 Meses, VIP Personalizado)", help=tip("plano_nome"))
            eh_vip = c3.checkbox("⭐ Plano VIP (Valor e prazo livres na venda)", help=tip("plano_vip"))
            p1, p2, p3 = st.columns(3)
            duracao = p1.number_input("Duração Padrão (meses)", min_value=1, max_value=60, value=12, help=tip("plano_duracao"))
            forma_pag = p2.selectbox("Forma de Pagamento *", formas_lista, help=tip("plano_forma_pgto"))
            comissao = p3.number_input("Comissão Padrão (%)", min_value=0.0, max_value=100.0, value=10.0, step=0.5, help=tip("pct_recorrente"))
            v1, v2, v3, v4 = st.columns(4)
            bruto = v1.number_input("Mensalidade Bruta (R$)", min_value=0.0, value=199.90, step=10.0, help=tip("plano_valor_bruto"))
            desc = v2.number_input("Desc. Pontualidade (R$)", min_value=0.0, value=50.00, step=5.0, help=tip("plano_desc_pont"))
            tx_mat = v3.number_input("Taxa Matrícula Padrão (R$)", min_value=0.0, value=0.0, step=10.0, help=tip("tx_matricula"))
            tx_matr = v4.number_input("Taxa Material Padrão (R$)", min_value=0.0, value=300.0, step=10.0, help=tip("tx_material"))
            if st.form_submit_button("Salvar Plano Comercial", type="primary"):
                if not nome_plano.strip():
                    st.error("Informe o nome do plano.")
                else:
                    sigla_gravar = "TODOS" if curso_sel == "TODOS" else curso_sel.split(" - ")[0].strip()
                    executar_com_retry(lambda c: c.execute(
                        """INSERT INTO planos_comerciais
                           (curso_sigla, nome_plano, eh_vip, duracao_meses, forma_pagamento, valor_mensal_bruto, desconto_pontualidade, taxa_matricula_padrao, taxa_material_padrao, comissao_pct, ativo)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)""",
                        [sigla_gravar, nome_plano.strip(), 1 if eh_vip else 0, int(duracao), forma_pag, float(bruto), float(desc), float(tx_mat), float(tx_matr), float(comissao)]
                    ))
                    st.cache_data.clear()
                    st.success("✅ Plano comercial cadastrado!")
                    st.rerun()

    with t_edit:
        if rows:
            op_p = {f"#{pid} - [{csigla}] {nome_p} ({fpag})": (pid, csigla, nome_p, eh_vip, meses, fpag, bruto, desc, tx_mat, tx_matr, com_pct, ativo)
                    for pid, csigla, nome_p, eh_vip, meses, fpag, bruto, desc, tx_mat, tx_matr, com_pct, ativo in rows}
            sel = st.selectbox("Selecione o Plano para editar:", list(op_p.keys()), key="sel_plano_editar", help="Escolha o plano comercial cadastrado que deseja ajustar ou excluir.")
            pid, csigla, nome_p, eh_vip, meses, fpag, bruto, desc, tx_mat, tx_matr, com_pct, ativo = op_p[sel]

            opcoes_edit_curso = list(cursos_opcoes)
            match_atual = next((op for op in opcoes_edit_curso if op == csigla or op.startswith(f"{csigla} - ")), None)
            if not match_atual:
                opcoes_edit_curso.append(csigla)
                match_atual = csigla

            with st.form(f"form_edit_plano_{pid}"):
                c1, c2, c3, c4 = st.columns([2, 2, 1, 1])
                e_curso_sel = c1.selectbox("Sigla Curso (ou TODOS)", opcoes_edit_curso, index=opcoes_edit_curso.index(match_atual), key=f"ec_{pid}", help=tip("curso_sigla"))
                e_nome = c2.text_input("Nome do Plano", value=nome_p, key=f"en_{pid}", help=tip("plano_nome"))
                e_vip = c3.checkbox("⭐ VIP", value=bool(eh_vip), key=f"ev_{pid}", help=tip("plano_vip"))
                e_ativo = c4.checkbox("Ativo", value=bool(ativo), key=f"ea_{pid}", help="Desmarque para ocultar este plano nas novas vendas sem apagar contratos antigos.")
                p1, p2, p3 = st.columns(3)
                e_dur = p1.number_input("Duração (meses)", min_value=1, max_value=60, value=int(meses or 12), key=f"ed_{pid}", help=tip("plano_duracao"))
                e_fpag = p2.selectbox("Forma Pagamento", formas_lista, index=formas_lista.index(fpag) if fpag in formas_lista else 0, key=f"ef_{pid}", help=tip("plano_forma_pgto"))
                e_com = p3.number_input("Comissão (%)", min_value=0.0, max_value=100.0, value=float(com_pct or 0.0), step=0.5, key=f"ecom_{pid}", help=tip("pct_recorrente"))
                v1, v2, v3, v4 = st.columns(4)
                e_bruto = v1.number_input("Mensalidade Bruta (R$)", min_value=0.0, value=float(bruto or 0.0), step=10.0, key=f"eb_{pid}", help=tip("plano_valor_bruto"))
                e_desc = v2.number_input("Desc. Pontualidade (R$)", min_value=0.0, value=float(desc or 0.0), step=5.0, key=f"edesc_{pid}", help=tip("plano_desc_pont"))
                e_tx_mat = v3.number_input("Taxa Matrícula (R$)", min_value=0.0, value=float(tx_mat or 0.0), step=10.0, key=f"etm_{pid}", help=tip("tx_matricula"))
                e_tx_matr = v4.number_input("Taxa Material (R$)", min_value=0.0, value=float(tx_matr or 0.0), step=10.0, key=f"etmat_{pid}", help=tip("tx_material"))
                b1, b2 = st.columns(2)
                if b1.form_submit_button("💾 Salvar Alterações", type="primary"):
                    sigla_edit_gravar = "TODOS" if e_curso_sel == "TODOS" else e_curso_sel.split(" - ")[0].strip()
                    executar_com_retry(lambda c: c.execute(
                        """UPDATE planos_comerciais SET curso_sigla=?, nome_plano=?, eh_vip=?, duracao_meses=?, forma_pagamento=?,
                           valor_mensal_bruto=?, desconto_pontualidade=?, taxa_matricula_padrao=?, taxa_material_padrao=?, comissao_pct=?, ativo=? WHERE id=?""",
                        [sigla_edit_gravar, e_nome.strip(), 1 if e_vip else 0, int(e_dur), e_fpag, float(e_bruto), float(e_desc), float(e_tx_mat), float(e_tx_matr), float(e_com), 1 if e_ativo else 0, pid]
                    ))
                    st.cache_data.clear()
                    st.success("✅ Plano atualizado!")
                    st.rerun()
                if b2.form_submit_button("🗑️ Excluir Plano"):
                    executar_com_retry(lambda c: c.execute("DELETE FROM planos_comerciais WHERE id=?", [pid]))
                    st.cache_data.clear()
                    st.success("Plano excluído!")
                    st.rerun()



