import streamlit as st
import pandas as pd
from core.database import executar_com_retry
from core.security import hash_texto, MENUS_SISTEMA
from core.validators import validar_e_formatar_celular, validar_e_formatar_fixo, validar_e_normalizar_email
from core.error_catalog import ErroAmigavel
from core.error_handler import bloco_seguro
from core.tooltips import tip
from services.admin_canais_view import carregar_dados_cadastros

def _validar_telefones_usuario(cel_raw: str, fixo_raw: str):
    ok_cel, res_cel = validar_e_formatar_celular(cel_raw)
    if not ok_cel:
        return False, res_cel, ""
    if (fixo_raw or "").strip():
        ok_fixo, res_fixo = validar_e_formatar_fixo(fixo_raw)
        if not ok_fixo:
            return False, res_fixo, ""
        return True, res_cel, res_fixo
    return True, res_cel, ""

def aba_usuarios(tipo_filtro: str, dados=None):
    """Gerencia tanto 'INTERNO' (Staff/Vendedores) quanto 'CANAL' (Parceiros externos)."""
    titulo = "👥 Usuários Internos (Staff / Vendedores / Admin)" if tipo_filtro == "INTERNO" else "🤝 Usuários dos Canais (Parceiros Externos)"
    st.subheader(titulo)

    dados = dados or carregar_dados_cadastros()
    rows = [u for u in dados["usuarios"] if u[9] == tipo_filtro]
    canais_ativos = [(cid, cnome) for cid, cnome, _, _, _, _, cativo in dados["canais"] if cativo == 1]

    if rows:
        dados_df = [[uid, unome, uemail, ucel or "-", ufixo or "-", usetor, uperfil, ucanal, "✅ Sim" if uativo else "❌ Não"]
                    for uid, unome, uemail, usetor, uperfil, ucanal, _, uativo, _, _, ucel, ufixo in rows]
        st.dataframe(
            pd.DataFrame(dados_df, columns=["ID", "Nome", "E-mail", "Celular", "Fixo", "Setor/Cargo", "Perfil", "Canal", "Ativo"]),
            use_container_width=True, hide_index=True
        )

    t_ins, t_edit = st.tabs(["➕ Novo Usuário", "✏️ Editar / Senha / Excluir"])
    map_canais = {cnome: cid for cid, cnome in canais_ativos}
    with t_ins:
        with st.form(f"form_novo_user_{tipo_filtro}"):
            c1, c2, c3 = st.columns(3)
            nome = c1.text_input("Nome Completo *", placeholder="Ex: Maria Silva", help=tip("usr_nome"))
            email = c2.text_input("E-mail de Login *", placeholder="Ex: maria@refletir.com.br", help=tip("usr_email"))
            senha = c3.text_input("Senha Inicial *", type="password", placeholder="Crie uma senha", help=tip("usr_senha"))
            t1, t2, t3 = st.columns(3)
            celular = t1.text_input("Celular / WhatsApp *", placeholder="(11) 9 9999-9999", help=tip("usr_celular"))
            tel_fixo = t2.text_input("Telefone Fixo (Opcional)", placeholder="(11) 3333-4444", help=tip("usr_telefone"))
            setor = t3.text_input("Setor / Cargo *", value="Comercial / Vendas" if tipo_filtro == "INTERNO" else "Consultor Parceiro", help=tip("usr_cargo"))
            c5, c6 = st.columns(2)
            perfil = c5.selectbox("Nível de Acesso *", ["STAFF", "ADMIN"] if tipo_filtro == "INTERNO" else ["PARCEIRO"], help=tip("usr_perfil"))
            canal_nome = c6.selectbox("Canal Vinculado *", list(map_canais.keys()), help=tip("canal_venda")) if map_canais else None
            menus_sel = st.multiselect("Menus Permitidos (se ADMIN, tem acesso total):", list(MENUS_SISTEMA.keys()), default=["PRE_MATRICULA"], format_func=lambda k: MENUS_SISTEMA[k], help=tip("usr_menus"))
            if st.form_submit_button("Cadastrar Usuário", type="primary"):
                with bloco_seguro("Cadastro de Novo Usuário"):
                    if not nome.strip() or not email.strip() or not senha.strip() or not canal_nome:
                        raise ErroAmigavel(
                            titulo="Campos obrigatórios em branco",
                            mensagem="Preencha Nome, E-mail, Senha, Celular e Canal Vinculado.",
                            dica="Revise os campos marcados com asterisco (*)."
                        )
                    ok_em, email_norm = validar_e_normalizar_email(email)
                    if not ok_em:
                        raise ErroAmigavel(titulo="E-mail inválido", mensagem=email_norm)

                    ok_tels, cel_fmt, fixo_fmt = _validar_telefones_usuario(celular, tel_fixo)
                    if not ok_tels:
                        raise ErroAmigavel(titulo="Telefone inválido", mensagem=cel_fmt)

                    existe = executar_com_retry(lambda c: c.execute("SELECT id FROM usuarios_sistema WHERE LOWER(email) = ?", [email_norm])).rows
                    if existe:
                        raise ErroAmigavel(
                            titulo="E-mail já cadastrado no sistema",
                            mensagem=f"O e-mail **{email_norm}** já está em uso por outro usuário.",
                            dica="Utilize outro e-mail ou edite o cadastro existente na aba ao lado."
                        )

                    menus_str = "TODOS" if perfil == "ADMIN" else ",".join(menus_sel)
                    executar_com_retry(lambda c: c.execute(
                        "INSERT INTO usuarios_sistema (nome, email, senha_hash, tipo_usuario, setor_cargo, perfil, canal_id, canal_vinculado, telefone_fixo, celular, menus_permitidos, ativo) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)",
                        [nome.strip(), email_norm, hash_texto(senha), tipo_filtro, setor.strip(), perfil, map_canais[canal_nome], canal_nome, fixo_fmt, cel_fmt, menus_str]
                    ))
                    st.cache_data.clear()
                    st.success("✅ Usuário cadastrado com sucesso!")
                    st.rerun()
    with t_edit:
        if rows:
            op_u = {f"#{uid} - {unome} ({uemail})": (uid, unome, uemail, usetor, uperfil, ucanal, umenus, uativo, ucel, ufixo)
                    for uid, unome, uemail, usetor, uperfil, ucanal, umenus, uativo, _, _, ucel, ufixo in rows}
            sel_u = st.selectbox("Selecione o Usuário:", list(op_u.keys()), key=f"sel_u_{tipo_filtro}", help="Escolha o usuário que deseja editar, redefinir senha ou excluir.")
            uid, unome, uemail, usetor, uperfil, ucanal, umenus, uativo, ucel, ufixo = op_u[sel_u]
            perfis_lista = ["ADMIN", "STAFF", "PARCEIRO"]
            with st.form(f"form_edit_user_{tipo_filtro}"):
                c1, c2, c3 = st.columns([2, 2, 1])
                e_nome = c1.text_input("Nome", value=unome, help=tip("usr_nome"))
                e_setor = c2.text_input("Setor/Cargo", value=usetor or "", help=tip("usr_cargo"))
                e_ativo = c3.checkbox("Ativo", value=bool(uativo), help="Desmarque para bloquear o login deste usuário sem apagar seu histórico de vendas.")
                et1, et2, et3 = st.columns(3)
                e_cel = et1.text_input("Celular / WhatsApp *", value=ucel or "", placeholder="(11) 9 9999-9999", help=tip("usr_celular"))
                e_fixo = et2.text_input("Telefone Fixo (Opcional)", value=ufixo or "", placeholder="(11) 3333-4444", help=tip("usr_telefone"))
                nova_senha = et3.text_input("Nova Senha", type="password", placeholder="Deixe vazio para manter a atual", help=tip("usr_senha"))
                c4, c5 = st.columns(2)
                e_perfil = c4.selectbox("Perfil", perfis_lista, index=perfis_lista.index(uperfil) if uperfil in perfis_lista else 1, help=tip("usr_perfil"))
                lista_c = list(map_canais.keys())
                idx_c = lista_c.index(ucanal) if ucanal in lista_c else 0
                e_canal = c5.selectbox("Canal", lista_c, index=idx_c, help=tip("canal_venda")) if lista_c else None
                menus_atuais = list(MENUS_SISTEMA.keys()) if umenus == "TODOS" else [m for m in (umenus or "").split(",") if m in MENUS_SISTEMA]
                e_menus = st.multiselect("Menus Permitidos:", list(MENUS_SISTEMA.keys()), default=menus_atuais, format_func=lambda k: MENUS_SISTEMA[k], help=tip("usr_menus"))
                if st.form_submit_button("💾 Atualizar Usuário & Senha", type="primary"):
                    with bloco_seguro("Edição de Usuário"):
                        ok_tels, cel_fmt, fixo_fmt = _validar_telefones_usuario(e_cel, e_fixo)
                        if not ok_tels:
                            raise ErroAmigavel(titulo="Telefone inválido", mensagem=cel_fmt)
                        menus_str = "TODOS" if e_perfil == "ADMIN" else ",".join(e_menus)
                        sql_upd = "UPDATE usuarios_sistema SET nome=?, setor_cargo=?, perfil=?, canal_id=?, canal_vinculado=?, telefone_fixo=?, celular=?, menus_permitidos=?, ativo=?"
                        params = [e_nome.strip(), e_setor.strip(), e_perfil, map_canais[e_canal], e_canal, fixo_fmt, cel_fmt, menus_str, 1 if e_ativo else 0]
                        if nova_senha.strip():
                            sql_upd += ", senha_hash=?"
                            params.append(hash_texto(nova_senha))
                        sql_upd += " WHERE id=?"
                        params.append(uid)
                        executar_com_retry(lambda c: c.execute(sql_upd, params))
                        st.cache_data.clear()
                        st.success("✅ Usuário atualizado com sucesso!")
                        st.rerun()

            with st.expander("🗑️ Excluir Usuário Definitivamente"):
                usuario_logado_id = st.session_state.get("usuario", {}).get("id")
                if uid == usuario_logado_id:
                    st.warning("🔒 Você não pode excluir o próprio usuário que está logado no momento.")
                else:
                    st.caption("Atenção: Se este usuário já realizou pré-matrículas, prefira desmarcar a opção **Ativo** acima para preservar o histórico.")
                    confirmar_exclusao = st.checkbox(f"Confirmo que desejo excluir permanentemente **{unome}** ({uemail})", key=f"chk_del_u_{tipo_filtro}_{uid}", help="Marque para habilitar o botão de exclusão definitiva.")
                    if st.button("🗑️ Excluir Usuário", disabled=not confirmar_exclusao, key=f"btn_del_u_{tipo_filtro}_{uid}"):
                        with bloco_seguro("Exclusão de Usuário"):
                            executar_com_retry(lambda c: c.execute("DELETE FROM usuarios_sistema WHERE id = ?", [uid]))
                            st.cache_data.clear()
                            st.success("Usuário excluído com sucesso!")
                            st.rerun()
