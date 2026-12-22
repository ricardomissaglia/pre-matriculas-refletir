import streamlit as st
import pandas as pd
from core.database import executar_com_retry
from core.validators import validar_cpf_ou_cnpj, limpar_numeros

@st.cache_data(ttl=60, show_spinner=False)
def carregar_dados_cadastros():
    """Busca todas as tabelas de apoio em UMA ÚNICA viagem HTTP (batch) ao Turso."""
    def _fetch(client):
        res_canais, res_users, res_cursos, res_profs, res_vinc, res_planos = client.batch([
            "SELECT id, nome, tipo, cnpj_cpf, responsavel_nome, email_contato, ativo FROM canais_venda ORDER BY id ASC",
            """SELECT u.id, u.nome, u.email, u.setor_cargo, u.perfil, COALESCE(c.nome, '-'), u.menus_permitidos, u.ativo, u.canal_id, u.tipo_usuario, u.celular, u.telefone_fixo
               FROM usuarios_sistema u LEFT JOIN canais_venda c ON u.canal_id = c.id ORDER BY u.id ASC""",
            "SELECT id, sigla, nome, modalidade, ativo FROM cursos ORDER BY nome ASC",
            "SELECT id, nome, email, telefone, ativo FROM professores ORDER BY nome ASC",
            """SELECT pc.professor_id, pc.curso_id, c.sigla, c.nome FROM professor_cursos pc
               JOIN cursos c ON pc.curso_id = c.id""",
            """SELECT id, curso_sigla, nome_plano, eh_vip, duracao_meses, forma_pagamento, valor_mensal_bruto,
               desconto_pontualidade, taxa_matricula_padrao, taxa_material_padrao, comissao_pct, ativo
               FROM planos_comerciais ORDER BY id ASC"""
        ])
        return {
            "canais": res_canais.rows,
            "usuarios": res_users.rows,
            "cursos": res_cursos.rows,
            "professores": res_profs.rows,
            "vinculos": res_vinc.rows,
            "planos": res_planos.rows,
        }
    return executar_com_retry(_fetch)

def _validar_doc_opcional(doc_raw: str):
    doc_limpo = limpar_numeros(doc_raw or "")
    if not doc_limpo:
        return True, ""
    valido, _ = validar_cpf_ou_cnpj(doc_limpo)
    return valido, doc_limpo

def aba_canais(dados=None):
    st.subheader("🏢 Gestão de Canais de Venda")
    dados = dados or carregar_dados_cadastros()
    rows = dados["canais"]

    if rows:
        df = pd.DataFrame(rows, columns=["ID", "Nome do Canal", "Tipo", "CNPJ/CPF", "Responsável", "E-mail", "Ativo"])
        df["Ativo"] = df["Ativo"].map({1: "✅ Sim", 0: "❌ Não"})
        st.dataframe(df, use_container_width=True, hide_index=True)

    c_ins, c_edit = st.tabs(["➕ Novo Canal", "✏️ Editar / Ativar / Excluir Canal"])

    with c_ins:
        with st.form("form_novo_canal"):
            col1, col2 = st.columns(2)
            nome = col1.text_input("Nome do Canal *")
            tipo = col2.selectbox("Tipo *", ["INTERNO", "PARCEIRO_PJ", "PARCEIRO_PF", "INDICACAO"])
            col3, col4, col5 = st.columns(3)
            doc = col3.text_input("CNPJ ou CPF (Opcional)")
            resp = col4.text_input("Responsável Comercial")
            email = col5.text_input("E-mail de Contato")
            if st.form_submit_button("Salvar Novo Canal", type="primary"):
                ok_doc, doc_limpo = _validar_doc_opcional(doc)
                if not nome.strip():
                    st.error("Informe o nome do canal.")
                elif not ok_doc:
                    st.error("⛔ CPF ou CNPJ inválido. Verifique os dígitos.")
                else:
                    try:
                        executar_com_retry(lambda c: c.execute(
                            "INSERT INTO canais_venda (nome, tipo, cnpj_cpf, responsavel_nome, email_contato, ativo) VALUES (?, ?, ?, ?, ?, 1)",
                            [nome.strip(), tipo, doc_limpo, resp.strip(), email.strip()]
                        ))
                        st.cache_data.clear()
                        st.success("✅ Canal cadastrado!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Erro ao salvar (verifique se o nome já existe): {e}")

    with c_edit:
        if rows:
            opcoes = {f"#{cid} - {cnome}": (cid, cnome, ctipo, cdoc, cresp, cemail, cativo) for cid, cnome, ctipo, cdoc, cresp, cemail, cativo in rows}
            sel = st.selectbox("Selecione o Canal para alterar:", list(opcoes.keys()))
            cid, cnome, ctipo, cdoc, cresp, cemail, cativo = opcoes[sel]
            tipos_lista = ["INTERNO", "PARCEIRO_PJ", "PARCEIRO_PF", "INDICACAO"]
            with st.form("form_edit_canal"):
                col1, col2, col3 = st.columns([2, 1, 1])
                e_nome = col1.text_input("Nome do Canal", value=cnome)
                e_tipo = col2.selectbox("Tipo", tipos_lista, index=tipos_lista.index(ctipo) if ctipo in tipos_lista else 0)
                e_ativo = col3.checkbox("Canal Ativo", value=bool(cativo))
                col4, col5, col6 = st.columns(3)
                e_doc = col4.text_input("CNPJ/CPF", value=cdoc or "")
                e_resp = col5.text_input("Responsável", value=cresp or "")
                e_email = col6.text_input("E-mail", value=cemail or "")
                b1, b2 = st.columns(2)
                if b1.form_submit_button("💾 Salvar Alterações", type="primary"):
                    ok_doc, doc_limpo = _validar_doc_opcional(e_doc)
                    if not ok_doc:
                        st.error("⛔ CPF ou CNPJ inválido. Verifique os dígitos.")
                    else:
                        executar_com_retry(lambda c: c.execute(
                            "UPDATE canais_venda SET nome=?, tipo=?, cnpj_cpf=?, responsavel_nome=?, email_contato=?, ativo=? WHERE id=?",
                            [e_nome.strip(), e_tipo, doc_limpo, e_resp.strip(), e_email.strip(), 1 if e_ativo else 0, cid]
                        ))
                        st.cache_data.clear()
                        st.success("✅ Canal atualizado!")
                        st.rerun()
                if b2.form_submit_button("🗑️ Excluir Canal"):
                    try:
                        executar_com_retry(lambda c: c.execute("DELETE FROM canais_venda WHERE id=?", [cid]))
                        st.cache_data.clear()
                        st.success("Canal excluído!")
                        st.rerun()
                    except Exception:
                        st.error("⛔ Integridade Referencial: Este canal possui usuários vinculados. Desmarque 'Canal Ativo' para inativá-lo sem perder histórico.")

