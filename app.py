import streamlit as st
from core.security import autenticar_usuario
from core.error_handler import bloco_seguro, proteger_pagina
from core.layout import aplicar_estilo_global
from core.demo_interceptor import ativar_interceptador_demo
from services.portal_cliente_view import renderizar_portal_cliente
from services.home_view import renderizar_dashboard

st.set_page_config(page_title="Instituto Refletir", page_icon="🎓", layout="wide")
ativar_interceptador_demo()
aplicar_estilo_global()

portal_protegido = proteger_pagina("Portal do Cliente")(renderizar_portal_cliente)
dashboard_protegido = proteger_pagina("Painel Inicial")(renderizar_dashboard)

# 1. ROTA DO CLIENTE (Quando ?token= estiver na URL)
if "token" in st.query_params:
    portal_protegido(st.query_params.get("token", ""))
    st.stop()

# 2. TELA DE LOGIN
def tela_login():
    _, col_centro, _ = st.columns([1, 2, 1])
    with col_centro:
        with st.container(border=True):
            st.subheader("🎓 Instituto Refletir")
            st.caption("Plataforma de Gestão de Matrículas, Canais e Comissões")
            st.divider()
            with st.form("form_login"):
                email = st.text_input("E-mail de acesso", placeholder="Ex: seunome@refletir.com.br")
                senha = st.text_input("Senha", type="password", placeholder="Digite sua senha")
                if st.form_submit_button("Entrar no Sistema", type="primary", use_container_width=True):
                    with bloco_seguro("Autenticação de Login"):
                        user_data = autenticar_usuario(email, senha)
                        if user_data:
                            st.session_state["modo_demo"] = False
                            st.session_state["usuario"] = user_data
                            st.cache_data.clear()
                            st.rerun()
                        else:
                            st.error("E-mail ou senha inválidos.")

            st.caption("Quer explorar o sistema sem precisar de cadastro?")
            if st.button("🎭 Modo Demonstração (Explorar sem Senha)", use_container_width=True):
                st.session_state["modo_demo"] = True
                st.session_state["usuario"] = {
                    "id": 999,
                    "nome": "Visitante Demonstração",
                    "email": "demo@itrustyou.com.br",
                    "perfil": "ADMIN",
                    "tipo_usuario": "INTERNO",
                    "setor_cargo": "Vitrine Executiva",
                    "canal": "Instituto Refletir (Direto)",
                    "menus": "TODOS",
                }
                st.cache_data.clear()
                st.rerun()

# 3. CONTROLE DE NAVEGAÇÃO NATIVA
if not st.session_state.get("usuario"):
    pg = st.navigation([st.Page(tela_login, title="Acesso ao Sistema", icon="🔐")], position="hidden")
    pg.run()
    st.stop()

usuario = st.session_state["usuario"]
menus = usuario.get("menus", [])
eh_admin = usuario.get("perfil") == "ADMIN"
eh_demo = st.session_state.get("modo_demo", False)

home_page = st.Page(dashboard_protegido, title="Painel Inicial", icon="📊", default=True)
st.session_state["home_page"] = home_page

paginas = [home_page]
if eh_admin or "PRE_MATRICULA" in menus or menus == "TODOS":
    paginas.append(st.Page("pages/Pre_Matricula.py", title="Nova Pré-Matrícula", icon="📝"))
if eh_admin or "VALIDACAO_RA" in menus or menus == "TODOS":
    paginas.append(st.Page("pages/Validacao_RA.py", title="Fila Validação RA", icon="✅"))
if eh_admin or "FINANCEIRO" in menus or menus == "TODOS":
    paginas.append(st.Page("pages/Financeiro.py", title="Financeiro", icon="💰"))
if eh_admin or "COMISSOES" in menus or menus == "TODOS":
    paginas.append(st.Page("pages/Comissões.py", title="Comissões", icon="🤝"))
if eh_admin or "CADASTROS" in menus or menus == "TODOS":
    paginas.append(st.Page("pages/Admin_Cadastro.py", title="Cadastros & Acessos", icon="⚙️"))

paginas.append(st.Page("pages/Manual_Sistema.py", title="Manual & Ajuda", icon="❓"))

with st.sidebar:
    st.markdown("### 🎓 Instituto Refletir")
    if eh_demo:
        st.warning("🎭 **MODO DEMONSTRAÇÃO**\n\nDados fictícios em memória.")
    st.caption(f"👤 **{usuario['nome']}** (`{usuario['canal']}`)")
    if st.button("Sair (Logout)", use_container_width=True):
        st.session_state["usuario"] = None
        st.session_state["modo_demo"] = False
        st.cache_data.clear()
        st.rerun()
    st.divider()

with bloco_seguro("Navegação e Carregamento de Página"):
    pg = st.navigation(paginas)
    pg.run()
