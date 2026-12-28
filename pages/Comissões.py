import streamlit as st
import pandas as pd
from core.database import init_db, executar_com_retry
from core.security import exigir_acesso
from core.layout import renderizar_menu
from core.error_catalog import ErroAmigavel
from core.error_handler import bloco_seguro
from core.tooltips import tip

with bloco_seguro("Inicialização do Módulo de Comissões", parar_pagina=True):
    init_db()
    exigir_acesso("COMISSOES")
    renderizar_menu(mostrar_voltar=True)

usuario = st.session_state["usuario"]
perfil = (usuario.get("perfil") or "STAFF").upper()
eh_admin = perfil == "ADMIN"
eh_parceiro = perfil == "PARCEIRO"
canal_user = (usuario.get("canal") or usuario.get("canal_vinculado") or "").strip()
nome_user = (usuario.get("nome") or "").strip()

st.title("🤝 Gestão de Comissões & Regras Parametrizadas")

with bloco_seguro("Carregamento do Extrato de Comissões", parar_pagina=True):
    if eh_admin:
        rows_com = executar_com_retry(lambda c: c.execute("""
            SELECT id, ra, aluno_nome, canal, beneficiario_nome, modalidade_nome,
                   tipo_lancamento, base_calculo, percentual_aplicado, valor_comissao,
                   competencia, status, observacao
            FROM comissoes ORDER BY id DESC
        """)).rows
    elif eh_parceiro:
        rows_com = executar_com_retry(lambda c: c.execute("""
            SELECT id, ra, aluno_nome, canal, beneficiario_nome, modalidade_nome,
                   tipo_lancamento, base_calculo, percentual_aplicado, valor_comissao,
                   competencia, status, observacao
            FROM comissoes WHERE canal = ? OR beneficiario_nome = ? ORDER BY id DESC
        """, [canal_user, nome_user])).rows
    else:
        rows_com = executar_com_retry(lambda c: c.execute("""
            SELECT id, ra, aluno_nome, canal, beneficiario_nome, modalidade_nome,
                   tipo_lancamento, base_calculo, percentual_aplicado, valor_comissao,
                   competencia, status, observacao
            FROM comissoes WHERE beneficiario_nome = ? ORDER BY id DESC
        """, [nome_user])).rows

tabs = ["📊 Extrato & Repasses"] if not eh_admin else ["📊 Extrato & Repasses", "⚙️ Regras de Comissão & Vínculos"]
abas = st.tabs(tabs)
with abas[0]:
    if not rows_com:
        st.info("Nenhuma comissão registrada para o seu perfil até o momento.")
    else:
        df_c = pd.DataFrame(rows_com, columns=[
            "ID", "RA", "Aluno", "Canal", "Beneficiário", "Regra Aplicada",
            "Tipo", "Base (R$)", "%", "Comissão (R$)", "Competência", "Status", "Obs"
        ])

        liberado = float(df_c[df_c["Status"] == "LIBERADA"]["Comissão (R$)"].sum())
        pago = float(df_c[df_c["Status"] == "PAGA"]["Comissão (R$)"].sum())
        estornado = float(df_c[df_c["Status"] == "ESTORNADA"]["Comissão (R$)"].sum())

        k1, k2, k3 = st.columns(3)
        k1.container(border=True).metric("⏳ Liberado para Repasse", f"R$ {liberado:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
        k2.container(border=True).metric("✅ Repasses Já Pagos", f"R$ {pago:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
        k3.container(border=True).metric("↩️ Estornadas", f"R$ {estornado:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))

        st.divider()
        f1, f2, f3 = st.columns(3)
        comps = sorted(df_c["Competência"].unique().tolist(), reverse=True)
        sel_comp = f1.multiselect("Competência (Mês/Ano):", comps, default=comps, help=tip("filtro_competencia"))
        benefs = sorted(df_c["Beneficiário"].unique().tolist())
        sel_benef = f2.multiselect("Beneficiário:", benefs, default=benefs, help=tip("vendedor_resp"))
        sel_st = f3.multiselect("Status:", ["LIBERADA", "PAGA", "ESTORNADA"], default=["LIBERADA", "PAGA"], help="Filtre entre comissões pendentes de repasse (LIBERADA), já quitadas (PAGA) ou revertidas (ESTORNADA).")

        df_view = df_c[
            df_c["Competência"].isin(sel_comp) &
            df_c["Beneficiário"].isin(sel_benef) &
            df_c["Status"].isin(sel_st)
        ]
        st.dataframe(df_view, use_container_width=True, hide_index=True)

        if eh_admin:
            st.divider()
            st.subheader("💸 Registrar Pagamento de Repasse")
            pendentes_repasse = df_view[df_view["Status"] == "LIBERADA"]
            if pendentes_repasse.empty:
                st.caption("Nenhum lançamento liberado no filtro atual para liquidar.")
            else:
                op_rep = {
                    f"#{r['ID']} | {r['Beneficiário']} — {r['Tipo']} ({r['Aluno']}) | R$ {r['Comissão (R$)']:.2f}": int(r["ID"])
                    for _, r in pendentes_repasse.iterrows()
                }
                selecionados_rep = st.multiselect("Selecione os lançamentos para marcar como PAGOS:", list(op_rep.keys()), help="Selecione as comissões já pagas ao parceiro/consultor para atualizar o status para PAGA.")
                if st.button("✅ Confirmar Pagamento dos Repasses Selecionados", type="primary", disabled=not selecionados_rep):
                    with bloco_seguro("Liquidação de Repasses de Comissão"):
                        ids_pagar = [op_rep[k] for k in selecionados_rep]
                        executar_com_retry(lambda c: c.batch([
                            ("UPDATE comissoes SET status = 'PAGA' WHERE id = ?", [cid]) for cid in ids_pagar
                        ]))
                        st.cache_data.clear()
                        st.success(f"✅ {len(ids_pagar)} lançamento(s) marcado(s) como PAGO!")
                        st.rerun()
if eh_admin:
    with abas[1]:
        with bloco_seguro("Carregamento de Modalidades e Vínculos", parar_pagina=True):
            dados_cfg = executar_com_retry(lambda c: c.batch([
                "SELECT id, nome, descricao, pct_matricula, pct_material, pct_primeira_mensalidade, pct_recorrente, meses_recorrencia, dias_estorno, ativo FROM modalidades_comissao ORDER BY id ASC",
                "SELECT id, nome, tipo, modalidade_comissao_id FROM canais_venda WHERE ativo = 1 ORDER BY nome ASC",
                "SELECT id, nome, email, perfil, canal_vinculado, modalidade_comissao_id FROM usuarios_sistema WHERE ativo = 1 ORDER BY nome ASC"
            ]))
            mods = dados_cfg[0].rows
            canais = dados_cfg[1].rows
            users = dados_cfg[2].rows

        map_mod_nome = {m[0]: m[1] for m in mods}
        map_mod_nome[None] = "Herdar do Canal / Padrão"

        st.subheader("1. Modalidades de Comissão Cadastradas")
        if mods:
            df_mods = pd.DataFrame([
                [m[0], m[1], f"{m[3]:.1f}%", f"{m[4]:.1f}%", f"{m[5]:.1f}%", f"{m[6]:.1f}%", f"{m[7]} meses", f"{m[8]} dias", "✅ Sim" if m[9] else "❌ Não"]
                for m in mods
            ], columns=["ID", "Nome da Regra", "% Matrícula", "% Material", "% 1ª Mensalidade", "% Recorrente", "Prazo Recorrência", "Janela Estorno", "Ativa"])
            st.dataframe(df_mods, use_container_width=True, hide_index=True)

        c_nova, c_vinc = st.tabs(["➕ Criar Nova Regra de Comissão", "🔗 Vincular Regras a Usuários & Canais"])

        with c_nova:
            with st.form("form_nova_modalidade"):
                n1, n2 = st.columns([2, 3])
                m_nome = n1.text_input("Nome da Modalidade *", placeholder="Ex: Parceiro Ouro (50% Mat + 15% Rec)", help="Nome identificador da regra de comissionamento.")
                m_desc = n2.text_input("Descrição / Observação", placeholder="Ex: Válido para agências parceiras com meta mensal", help="Resumo das condições comerciais ou critérios de elegibilidade desta regra.")

                p1, p2, p3, p4 = st.columns(4)
                p_mat = p1.number_input("% Taxa Matrícula", min_value=0.0, max_value=100.0, value=0.0, step=1.0, help=tip("pct_matricula"))
                p_mat_did = p2.number_input("% Taxa Material", min_value=0.0, max_value=100.0, value=0.0, step=1.0, help=tip("pct_material"))
                p_1a = p3.number_input("% 1ª Mensalidade", min_value=0.0, max_value=100.0, value=10.0, step=1.0, help=tip("pct_1a_mensalidade"))
                p_rec = p4.number_input("% Recorrente (Demais)", min_value=0.0, max_value=100.0, value=10.0, step=1.0, help=tip("pct_recorrente"))

                p5, p6 = st.columns(2)
                m_meses = p5.number_input("Duração da Recorrência (Meses)", min_value=1, max_value=60, value=12, step=1, help=tip("plano_duracao"))
                m_estorno = p6.number_input("Janela de Estorno sem Motivo (Dias)", min_value=0, max_value=90, value=7, step=1, help=tip("dias_estorno"))

                if st.form_submit_button("💾 Salvar Modalidade de Comissão", type="primary"):
                    with bloco_seguro("Cadastro de Modalidade de Comissão"):
                        if not m_nome.strip():
                            raise ErroAmigavel(
                                titulo="Nome da regra obrigatório",
                                mensagem="Informe um nome claro para identificar esta modalidade de comissão.",
                                dica="Ex: Comercial Interno 10% ou Parceiro PJ 50%+10%."
                            )
                        executar_com_retry(lambda c: c.execute("""
                            INSERT INTO modalidades_comissao (nome, descricao, pct_matricula, pct_material, pct_primeira_mensalidade, pct_recorrente, meses_recorrencia, exigir_liquidacao, dias_estorno, ativo)
                            VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, 1)
                        """, [m_nome.strip(), m_desc.strip(), p_mat, p_mat_did, p_1a, p_rec, int(m_meses), int(m_estorno)]))
                        st.cache_data.clear()
                        st.success("✅ Modalidade de comissão criada com sucesso!")
                        st.rerun()

        with c_vinc:
            st.caption("💡 **Regra de prioridade:** Se o **Usuário** tiver uma regra exclusiva definida abaixo, ela prevalece. Caso contrário, ele herda automaticamente a regra do **Canal de Venda**.")
            op_mods = {f"#{m[0]} — {m[1]}": m[0] for m in mods if m[9] == 1}
            lista_op_mods = ["(Sem regra específica / Herdar)"] + list(op_mods.keys())

            col_v1, col_v2 = st.columns(2, gap="large")

            with col_v1:
                st.markdown("**👤 Regra Individual por Usuário / Vendedor**")
                op_users = {f"#{u[0]} — {u[1]} ({u[4]}) | Atual: {map_mod_nome.get(u[5], '-')}": u[0] for u in users}
                sel_u_vinc = st.selectbox("Selecione o Usuário:", list(op_users.keys()), key="sel_u_comissao", help="Escolha o usuário que receberá uma regra individualizada.")
                sel_m_u = st.selectbox("Regra de Comissão para este Usuário:", lista_op_mods, key="sel_m_u_comissao", help="Selecione a regra exclusiva ou deixe para herdar a regra padrão do canal.")
                if st.button("Salvar Vínculo no Usuário", type="primary", use_container_width=True):
                    with bloco_seguro("Vínculo de Comissão no Usuário"):
                        mod_id_u = op_mods.get(sel_m_u)
                        executar_com_retry(lambda c: c.execute(
                            "UPDATE usuarios_sistema SET modalidade_comissao_id = ? WHERE id = ?",
                            [mod_id_u, op_users[sel_u_vinc]]
                        ))
                        st.cache_data.clear()
                        st.success("✅ Regra individual do usuário atualizada!")
                        st.rerun()

            with col_v2:
                st.markdown("**🏢 Regra Padrão por Canal de Venda**")
                op_canais = {f"#{ca[0]} — {ca[1]} | Atual: {map_mod_nome.get(ca[3], '-')}": ca[0] for ca in canais}
                sel_c_vinc = st.selectbox("Selecione o Canal:", list(op_canais.keys()), key="sel_c_comissao", help="Escolha o canal comercial cuja regra padrão será configurada.")
                sel_m_c = st.selectbox("Regra Padrão para este Canal:", lista_op_mods, key="sel_m_c_comissao", help=tip("canal_modalidade"))
                if st.button("Salvar Vínculo no Canal", type="primary", use_container_width=True):
                    with bloco_seguro("Vínculo de Comissão no Canal"):
                        mod_id_c = op_mods.get(sel_m_c)
                        executar_com_retry(lambda c: c.execute(
                            "UPDATE canais_venda SET modalidade_comissao_id = ? WHERE id = ?",
                            [mod_id_c, op_canais[sel_c_vinc]]
                        ))
                        st.cache_data.clear()
                        st.success("✅ Regra padrão do canal atualizada!")
                        st.rerun()
