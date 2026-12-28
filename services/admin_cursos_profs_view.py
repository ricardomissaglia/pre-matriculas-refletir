import streamlit as st
import pandas as pd
from core.database import executar_com_retry
from core.validators import validar_e_normalizar_email, validar_e_formatar_celular
from core.error_catalog import ErroAmigavel
from core.error_handler import bloco_seguro
from core.tooltips import tip
from services.admin_canais_view import carregar_dados_cadastros

def aba_cursos(dados=None):
    st.subheader("📚 Catálogo de Cursos & Modalidades")
    dados = dados or carregar_dados_cadastros()
    rows = dados.get("cursos", [])

    if rows:
        df = pd.DataFrame(rows, columns=["ID", "Sigla", "Nome do Curso", "Modalidade", "Ativo"])
        df["Ativo"] = df["Ativo"].map({1: "✅ Sim", 0: "❌ Não"})
        st.dataframe(df, use_container_width=True, hide_index=True)

    c_ins, c_edit = st.tabs(["➕ Novo Curso", "✏️ Editar / Ativar / Excluir Curso"])
    modalidades_lista = ["Online Ao Vivo", "Presencial", "Híbrido", "Mentoria Individual"]

    with c_ins:
        with st.form("form_novo_curso"):
            col1, col2, col3 = st.columns([1, 2.5, 1.5])
            sigla = col1.text_input("Sigla *", placeholder="Ex: EOL", help=tip("curso_sigla")).upper()
            nome = col2.text_input("Nome Oficial do Curso *", placeholder="Ex: Escrita & Oratória Líder", help=tip("curso_nome"))
            mod = col3.selectbox("Modalidade *", modalidades_lista, help=tip("curso_modalidade"))
            if st.form_submit_button("Salvar Novo Curso", type="primary"):
                with bloco_seguro("Cadastro de Novo Curso"):
                    if not sigla.strip() or not nome.strip():
                        raise ErroAmigavel(
                            titulo="Campos obrigatórios incompletos",
                            mensagem="Informe a Sigla e o Nome Oficial do Curso.",
                            dica="Preencha os campos marcados com asterisco (*)."
                        )
                    if any(r[1].upper() == sigla.strip().upper() for r in rows):
                        raise ErroAmigavel(
                            titulo="Sigla de curso já cadastrada",
                            mensagem=f"Já existe um curso cadastrado com a sigla **{sigla.strip().upper()}**.",
                            dica="Escolha uma sigla exclusiva (ex: EOL2) ou edite o curso existente."
                        )
                    executar_com_retry(lambda c: c.execute(
                        "INSERT INTO cursos (sigla, nome, modalidade, ativo) VALUES (?, ?, ?, 1)",
                        [sigla.strip().upper(), nome.strip(), mod]
                    ))
                    st.cache_data.clear()
                    st.success("✅ Curso cadastrado com sucesso!")
                    st.rerun()

    with c_edit:
        if rows:
            op_c = {f"#{cid} - [{csigla}] {cnome}": (cid, csigla, cnome, cmod, cativo) for cid, csigla, cnome, cmod, cativo in rows}
            sel = st.selectbox("Selecione o Curso:", list(op_c.keys()), help="Escolha o curso cadastrado que deseja alterar.")
            cid, csigla, cnome, cmod, cativo = op_c[sel]
            with st.form("form_edit_curso"):
                col1, col2, col3, col4 = st.columns([1, 2.5, 1.5, 0.8])
                e_sigla = col1.text_input("Sigla *", value=csigla, help=tip("curso_sigla")).upper()
                e_nome = col2.text_input("Nome do Curso *", value=cnome, help=tip("curso_nome"))
                e_mod = col3.selectbox("Modalidade", modalidades_lista, index=modalidades_lista.index(cmod) if cmod in modalidades_lista else 0, help=tip("curso_modalidade"))
                e_ativo = col4.checkbox("Ativo", value=bool(cativo), help="Desmarque para ocultar este curso em novas pré-matrículas.")
                b1, b2 = st.columns(2)
                if b1.form_submit_button("💾 Salvar Alterações", type="primary"):
                    with bloco_seguro("Edição de Curso"):
                        if not e_sigla.strip() or not e_nome.strip():
                            raise ErroAmigavel(titulo="Campos obrigatórios", mensagem="Sigla e Nome não podem ficar vazios.")
                        executar_com_retry(lambda c: c.execute(
                            "UPDATE cursos SET sigla=?, nome=?, modalidade=?, ativo=? WHERE id=?",
                            [e_sigla.strip().upper(), e_nome.strip(), e_mod, 1 if e_ativo else 0, cid]
                        ))
                        st.cache_data.clear()
                        st.success("✅ Curso atualizado!")
                        st.rerun()
                if b2.form_submit_button("🗑️ Excluir Curso"):
                    with bloco_seguro("Exclusão de Curso"):
                        executar_com_retry(lambda c: c.execute("DELETE FROM cursos WHERE id=?", [cid]))
                        st.cache_data.clear()
                        st.success("Curso excluído!")
                        st.rerun()
def aba_professores(dados=None):
    st.subheader("👨‍🏫 Cadastro de Professores & Habilitação por Curso")
    dados = dados or carregar_dados_cadastros()
    profs = dados.get("professores", [])
    cursos = dados.get("cursos", [])
    vinculos = dados.get("vinculos", [])

    mapa_cursos_prof = {}
    for pid, _, csigla, _ in vinculos:
        mapa_cursos_prof.setdefault(pid, []).append(csigla)

    if profs:
        tabela_p = [
            [pid, pnome, pemail or "-", ptel or "-", ", ".join(mapa_cursos_prof.get(pid, [])) or "Nenhum vinculado", "✅ Sim" if pativo else "❌ Não"]
            for pid, pnome, pemail, ptel, pativo in profs
        ]
        st.dataframe(
            pd.DataFrame(tabela_p, columns=["ID", "Professor", "E-mail", "Celular", "Cursos Habilitados", "Ativo"]),
            use_container_width=True, hide_index=True
        )

    map_cursos_op = {f"{csigla} - {cnome}": cid for cid, csigla, cnome, _, cativo in cursos if cativo == 1}
    p_ins, p_edit = st.tabs(["➕ Novo Professor", "✏️ Editar / Vincular Cursos / Excluir"])

    with p_ins:
        with st.form("form_novo_prof"):
            c1, c2, c3 = st.columns(3)
            p_nome = c1.text_input("Nome Completo do Professor *", placeholder="Ex: Prof. Olívio Aniceto", help=tip("prof_nome"))
            p_email = c2.text_input("E-mail (Opcional)", placeholder="Ex: professor@refletir.com.br", help="Se informado, o sistema valida se o endereço de e-mail existe.")
            p_tel = c3.text_input("Celular / WhatsApp (Opcional)", placeholder="(11) 9 9999-9999", help=tip("usr_celular"))
            p_cursos_sel = st.multiselect("Cursos Habilitados *", list(map_cursos_op.keys()), help=tip("prof_cursos"))

            if st.form_submit_button("Cadastrar Professor", type="primary"):
                with bloco_seguro("Cadastro de Professor"):
                    if not p_nome.strip():
                        raise ErroAmigavel(titulo="Nome obrigatório", mensagem="Informe o nome completo do professor.")
                    email_norm = ""
                    if p_email.strip():
                        ok_em, res_em = validar_e_normalizar_email(p_email)
                        if not ok_em:
                            raise ErroAmigavel(titulo="E-mail inválido", mensagem=res_em)
                        email_norm = res_em
                    tel_fmt = ""
                    if p_tel.strip():
                        ok_tel, res_tel = validar_e_formatar_celular(p_tel)
                        if not ok_tel:
                            raise ErroAmigavel(titulo="Celular inválido", mensagem=res_tel)
                        tel_fmt = res_tel

                    res_p = executar_com_retry(lambda c: c.execute(
                        "INSERT INTO professores (nome, email, telefone, ativo) VALUES (?, ?, ?, 1) RETURNING id",
                        [p_nome.strip(), email_norm, tel_fmt]
                    ))
                    novo_pid = res_p.rows[0][0]
                    if p_cursos_sel:
                        executar_com_retry(lambda c: c.batch([
                            ("INSERT INTO professor_cursos (professor_id, curso_id) VALUES (?, ?)", [novo_pid, map_cursos_op[lbl]])
                            for lbl in p_cursos_sel
                        ]))
                    st.cache_data.clear()
                    st.success("✅ Professor cadastrado e vinculado aos cursos!")
                    st.rerun()
    with p_edit:
        if profs:
            op_p = {f"#{pid} - {pnome}": (pid, pnome, pemail, ptel, pativo) for pid, pnome, pemail, ptel, pativo in profs}
            sel_p = st.selectbox("Selecione o Professor:", list(op_p.keys()), help="Escolha o docente que deseja editar ou vincular a novos cursos.")
            pid, pnome, pemail, ptel, pativo = op_p[sel_p]
            siglas_atuais = set(mapa_cursos_prof.get(pid, []))
            default_cursos = [lbl for lbl in map_cursos_op.keys() if lbl.split(" - ")[0] in siglas_atuais]

            with st.form("form_edit_prof"):
                c1, c2, c3, c4 = st.columns([2, 2, 1.5, 0.8])
                e_nome = c1.text_input("Nome Completo *", value=pnome, help=tip("prof_nome"))
                e_email = c2.text_input("E-mail", value=pemail or "", help="Validação de e-mail real ativa quando preenchido.")
                e_tel = c3.text_input("Celular / WhatsApp", value=ptel or "", placeholder="(11) 9 9999-9999", help=tip("usr_celular"))
                e_ativo = c4.checkbox("Ativo", value=bool(pativo), help="Desmarque para ocultar o professor na Fila de Validação de RA.")
                e_cursos = st.multiselect("Cursos Habilitados:", list(map_cursos_op.keys()), default=default_cursos, help=tip("prof_cursos"))

                b1, b2 = st.columns(2)
                if b1.form_submit_button("💾 Salvar Alterações", type="primary"):
                    with bloco_seguro("Edição de Professor"):
                        if not e_nome.strip():
                            raise ErroAmigavel(titulo="Nome obrigatório", mensagem="O nome do professor não pode ficar vazio.")
                        email_norm = ""
                        if e_email.strip():
                            ok_em, res_em = validar_e_normalizar_email(e_email)
                            if not ok_em:
                                raise ErroAmigavel(titulo="E-mail inválido", mensagem=res_em)
                            email_norm = res_em
                        tel_fmt = ""
                        if e_tel.strip():
                            ok_tel, res_tel = validar_e_formatar_celular(e_tel)
                            if not ok_tel:
                                raise ErroAmigavel(titulo="Celular inválido", mensagem=res_tel)
                            tel_fmt = res_tel

                        cmds = [
                            ("UPDATE professores SET nome=?, email=?, telefone=?, ativo=? WHERE id=?", [e_nome.strip(), email_norm, tel_fmt, 1 if e_ativo else 0, pid]),
                            ("DELETE FROM professor_cursos WHERE professor_id=?", [pid]),
                        ]
                        for lbl in e_cursos:
                            cmds.append(("INSERT INTO professor_cursos (professor_id, curso_id) VALUES (?, ?)", [pid, map_cursos_op[lbl]]))
                        executar_com_retry(lambda c: c.batch(cmds))
                        st.cache_data.clear()
                        st.success("✅ Dados e vínculos do professor atualizados!")
                        st.rerun()

                if b2.form_submit_button("🗑️ Excluir Professor"):
                    with bloco_seguro("Exclusão de Professor"):
                        executar_com_retry(lambda c: c.batch([
                            ("DELETE FROM professor_cursos WHERE professor_id=?", [pid]),
                            ("DELETE FROM professores WHERE id=?", [pid]),
                        ]))
                        st.cache_data.clear()
                        st.success("Professor excluído!")
                        st.rerun()
