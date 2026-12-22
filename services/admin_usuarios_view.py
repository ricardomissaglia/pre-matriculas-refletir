import streamlit as st
import pandas as pd
from core.database import executar_com_retry
from core.security import hash_texto, MENUS_SISTEMA
from core.validators import validar_e_formatar_celular, validar_e_formatar_fixo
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
            nome = c1.text_input("Nome Completo *", placeholder="Ex: Maria Silva")
            email = c2.text_input("E-mail de Login *", placeholder="Ex: maria@refletir.com.br")
            senha = c3.text_input("Senha Inicial *", type="password", placeholder="Crie uma senha")
            t1, t2, t3 = st.columns(3)
            celular = t1.text_input("Celular / WhatsApp *", placeholder="(11) 9 9999-9999")
            tel_fixo = t2.text_input("Telefone Fixo (Opcional)", placeholder="(11) 3333-4444")
            setor = t3.text_input("Setor / Cargo *", value="Comercial / Vendas" if tipo_filtro == "INTERNO" else "Consultor Parceiro")
            c5, c6 = st.columns(2)
            perfil = c5.selectbox("Nível de Acesso *", ["STAFF", "ADMIN"] if tipo_filtro == "INTERNO" else ["PARCEIRO"])
            canal_nome = c6.selectbox("Canal Vinculado *", list(map_canais.keys())) if map_canais else None
            menus_sel = st.multiselect("Menus Permitidos (se ADMIN, tem acesso total):", list(MENUS_SISTEMA.keys()), default=["PRE_MATRICULA"], format_func=lambda k: MENUS_SISTEMA[k])
            if st.form_submit_button("Cadastrar Usuário", type="primary"):
                ok_tels, cel_fmt, fixo_fmt = _validar_telefones_usuario(celular, tel_fixo)
                if not nome or not email or not senha or not canal_nome:
                    st.error("Preencha todos os campos obrigatórios (*).")
                elif not ok_tels:
                    st.error(f"⛔ {cel_fmt}")
                else:
                    menus_str = "TODOS" if perfil == "ADMIN" else ",".join(menus_sel)
                    try:
                        executar_com_retry(lambda c: c.execute(
                            "INSERT INTO usuarios_sistema (nome, email, senha_hash, tipo_usuario, setor_cargo, perfil, canal_id, canal_vinculado, telefone_fixo, celular, menus_permitidos, ativo) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)",
                            [nome.strip(), email.strip().lower(), hash_texto(senha), tipo_filtro, setor.strip(), perfil, map_canais[canal_nome], canal_nome, fixo_fmt, cel_fmt, menus_str]
                        ))
                        st.cache_data.clear()
                        st.success("✅ Usuário cadastrado com sucesso!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Erro ao cadastrar (e-mail já em uso?): {e}")

    with t_edit:
        if rows:
            op_u = {f"#{uid} - {unome} ({uemail})": (uid, unome, uemail, usetor, uperfil, ucanal, umenus, uativo, ucel, ufixo)
                    for uid, unome, uemail, usetor, uperfil, ucanal, umenus, uativo, _, _, ucel, ufixo in rows}
            sel_u = st.selectbox("Selecione o Usuário:", list(op_u.keys()), key=f"sel_u_{tipo_filtro}")
            uid, unome, uemail, usetor, uperfil, ucanal, umenus, uativo, ucel, ufixo = op_u[sel_u]
            perfis_lista = ["ADMIN", "STAFF", "PARCEIRO"]
            with st.form(f"form_edit_user_{tipo_filtro}"):
                c1, c2, c3 = st.columns([2, 2, 1])
                e_nome = c1.text_input("Nome", value=unome)
                e_setor = c2.text_input("Setor/Cargo", value=usetor or "")
                e_ativo = c3.checkbox("Ativo", value=bool(uativo))
                et1, et2, et3 = st.columns(3)
                e_cel = et1.text_input("Celular / WhatsApp *", value=ucel or "", placeholder="(11) 9 9999-9999")
                e_fixo = et2.text_input("Telefone Fixo (Opcional)", value=ufixo or "", placeholder="(11) 3333-4444")
                nova_senha = et3.text_input("Nova Senha", type="password", placeholder="Deixe vazio para manter a atual")
                c4, c5 = st.columns(2)
                e_perfil = c4.selectbox("Perfil", perfis_lista, index=perfis_lista.index(uperfil) if uperfil in perfis_lista else 1)
                lista_c = list(map_canais.keys())
                idx_c = lista_c.index(ucanal) if ucanal in lista_c else 0
                e_canal = c5.selectbox("Canal", lista_c, index=idx_c) if lista_c else None
                menus_atuais = list(MENUS_SISTEMA.keys()) if umenus == "TODOS" else [m for m in (umenus or "").split(",") if m in MENUS_SISTEMA]
                e_menus = st.multiselect("Menus Permitidos:", list(MENUS_SISTEMA.keys()), default=menus_atuais, format_func=lambda k: MENUS_SISTEMA[k])
                if st.form_submit_button("💾 Atualizar Usuário & Senha", type="primary"):
                    ok_tels, cel_fmt, fixo_fmt = _validar_telefones_usuario(e_cel, e_fixo)
                    if not ok_tels:
                        st.error(f"⛔ {cel_fmt}")
                    else:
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

            # Área de Exclusão Definitiva (com proteção contra autoexclusão)
            with st.expander("🗑️ Excluir Usuário Definitivamente"):
                usuario_logado_id = st.session_state.get("usuario", {}).get("id")
                if uid == usuario_logado_id:
                    st.warning("🔒 Você não pode excluir o próprio usuário que está logado no momento.")
                else:
                    st.caption("Atenção: Se este usuário já realizou pré-matrículas, prefira desmarcar a opção **Ativo** acima para preservar o histórico.")
                    confirmar_exclusao = st.checkbox(f"Confirmo que desejo excluir permanentemente **{unome}** ({uemail})", key=f"chk_del_u_{tipo_filtro}_{uid}")
                    if st.button("🗑️ Excluir Usuário", disabled=not confirmar_exclusao, key=f"btn_del_u_{tipo_filtro}_{uid}"):
                        try:
                            executar_com_retry(lambda c: c.execute("DELETE FROM usuarios_sistema WHERE id = ?", [uid]))
                            st.cache_data.clear()
                            st.success("Usuário excluído com sucesso!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"⛔ Não foi possível excluir (possível vínculo no banco). Desative o usuário na opção 'Ativo'. Detalhe: {e}")
