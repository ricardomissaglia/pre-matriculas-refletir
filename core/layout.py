import os
import base64
import streamlit as st

def aplicar_estilo_global():
    """Padroniza fontes, compacta espaçamentos e mantém o layout alinhado em 100% de zoom."""
    st.markdown("""
    <style>
        .block-container {
            padding-top: 3.1rem !important;
            padding-bottom: 1.5rem !important;
            padding-left: 1.5rem !important;
            padding-right: 1.5rem !important;
            max-width: 100% !important;
        }
        [data-testid="stVerticalBlock"] { gap: 0.55rem !important; }
        h1 { font-size: 1.35rem !important; font-weight: 700 !important; margin-bottom: 0.15rem !important; }
        h2 { font-size: 1.12rem !important; font-weight: 600 !important; margin-bottom: 0.15rem !important; }
        h3 { font-size: 0.98rem !important; font-weight: 600 !important; margin-bottom: 0.10rem !important; }
        h4 { font-size: 0.90rem !important; font-weight: 600 !important; }
        label, .stMarkdown p { font-size: 0.84rem !important; }
        [data-testid="stVerticalBlockBorderWrapper"] > div { padding: 0.50rem 0.65rem !important; }
        [data-testid="stMetric"] {
            text-align: center !important; display: flex !important; flex-direction: column !important;
            align-items: center !important; justify-content: center !important; padding: 0.10rem 0 !important;
        }
        [data-testid="stMetricLabel"] { justify-content: center !important; width: 100% !important; }
        [data-testid="stMetricLabel"] p {
            font-size: 0.75rem !important; text-align: center !important;
            white-space: nowrap !important; line-height: 1.15 !important;
        }
        [data-testid="stMetricValue"] {
            font-size: 1.10rem !important; font-weight: 700 !important; text-align: center !important;
            line-height: 1.15 !important; overflow: visible !important; text-overflow: unset !important; white-space: nowrap !important;
        }
        [data-testid="stMetricValue"] > div { overflow: visible !important; text-overflow: unset !important; }
        .stButton > button {
            padding: 0.35rem 0.6rem !important; font-size: 0.80rem !important;
            white-space: nowrap !important; min-height: 2.1rem !important;
        }
        .stButton > button p { font-size: 0.80rem !important; white-space: nowrap !important; }
        [data-testid="stDataFrame"] { font-size: 0.81rem !important; }
        button[data-baseweb="tab"] p { font-size: 0.83rem !important; font-weight: 600 !important; }

        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0b1324 0%, #101c33 100%) !important;
            border-right: 1px solid #1e293b !important;
        }
        [data-testid="stSidebar"] > div:first-child { padding-top: 0.65rem !important; }
        [data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0.42rem !important; }
        .nav-titulo-sidebar {
            color: #7dd3fc !important;
            font-weight: 700 !important;
            font-size: 0.72rem !important;
            letter-spacing: 0.9px !important;
            text-transform: uppercase !important;
            margin: 14px 0 10px 4px !important;
            padding: 2px 0 8px 0 !important;
            line-height: 1.4 !important;
            display: block !important;
        }

        [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {
            border-radius: 8px !important;
            padding: 0.38rem 0.75rem !important;
            min-height: 2.10rem !important;
            background-color: rgba(30, 41, 59, 0.70) !important;
            border: 1px solid rgba(56, 189, 248, 0.25) !important;
            margin-bottom: 5px !important;
            transition: all 0.18s ease-in-out !important;
        }
        [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {
            background: linear-gradient(90deg, rgba(2, 132, 199, 0.45) 0%, rgba(14, 165, 233, 0.25) 100%) !important;
            border-color: #38bdf8 !important;
            transform: translateX(3px) !important;
        }
        [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p,
        [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] span {
            color: #f8fafc !important;
            font-weight: 600 !important;
            font-size: 0.84rem !important;
            line-height: 1.2 !important;
        }
        [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] {
            background: linear-gradient(90deg, #0284c7 0%, #0369a1 100%) !important;
            border-color: #7dd3fc !important;
            box-shadow: 0 3px 10px rgba(2, 132, 199, 0.38) !important;
        }
    </style>
    """, unsafe_allow_html=True)

    url_site = "https://www.itrustyou.com.br"
    st.markdown(
        f"""
        <div style="width: 100%; box-sizing: border-box; background: linear-gradient(90deg, #0b1324 0%, #13203b 100%);
                    border: 1px solid #1e293b; border-radius: 8px; padding: 6px 14px; margin-bottom: 8px;
                    display: flex; flex-wrap: nowrap; justify-content: space-between; align-items: center; gap: 6px; overflow: hidden;">
            <div style="white-space: nowrap;">
                <span style="color: #f8fafc; font-weight: 700; font-size: 0.80rem;">🎓 INSTITUTO REFLETIR</span>
                <span style="color: #94a3b8; font-size: 0.70rem; margin-left: 6px;">Gestão de Matrículas &amp; Comissões</span>
            </div>
            <div style="white-space: nowrap;">
                <a href="{url_site}" target="_blank" style="background: #0f1f38; border: 1px solid #0284c7; color: #38bdf8;
                   padding: 2px 10px; border-radius: 999px; font-size: 0.72rem; font-weight: 600; text-decoration: none; display: inline-block;">
                    🌐 https://www.itrustyou.com.br
                </a>
            </div>
            <div style="text-align: right; white-space: nowrap;">
                <span style="color: #ffffff; font-weight: 700; font-size: 0.78rem;">Missaglia's ® ❤️ 🔑</span>
                <span style="color: #94a3b8; font-size: 0.69rem; margin-left: 6px;">rickmissaglia@gmail.com • (11) 97583-1934</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

def _carregar_banner_base64() -> str:
    caminho = os.path.join("assets", "sidebar_banner.png")
    if not os.path.exists(caminho):
        return ""
    with open(caminho, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")

def renderizar_sidebar(paginas: list, usuario: dict):
    """Renderiza a sidebar com Cartão Institucional + Banner integrado no TOPO ABSOLUTO."""
    pg = st.navigation(paginas, position="hidden")

    with st.sidebar:
        nome_usuario = usuario.get("nome", "Usuário")
        canal_usuario = usuario.get("canal", "Instituto Refletir")
        cargo_usuario = usuario.get("setor_cargo") or usuario.get("perfil", "Operador")
        b64 = _carregar_banner_base64()

        fundo_card = (
            f"background-image: linear-gradient(180deg, rgba(11, 19, 36, 0.78) 0%, rgba(15, 23, 42, 0.94) 100%), url('data:image/png;base64,{b64}'); "
            "background-size: cover; background-position: center 20%;"
            if b64 else
            "background: linear-gradient(135deg, #13203b 0%, #0f172a 100%);"
        )

        st.markdown(
            f"""
            <div style="{fundo_card} border: 1.5px solid #0284c7; border-radius: 12px;
                        padding: 14px 12px; margin-bottom: 0px; box-shadow: 0 6px 16px rgba(2, 132, 199, 0.28);">
                <div style="color: #38bdf8; font-weight: 800; font-size: 0.96rem; letter-spacing: 0.4px; text-shadow: 0 1px 4px #000;">
                    🎓 INSTITUTO REFLETIR
                </div>
                <div style="color: #cbd5e1; font-size: 0.72rem; margin-bottom: 10px; border-bottom: 1px solid rgba(56, 189, 248, 0.3); padding-bottom: 6px;">
                    Plataforma de Pré-Matrículas &amp; Gestão
                </div>
                <div style="color: #ffffff; font-weight: 700; font-size: 0.84rem; line-height: 1.3; text-shadow: 0 1px 3px #000;">👤 {nome_usuario}</div>
                <div style="color: #e2e8f0; font-size: 0.74rem; margin-top: 2px; text-shadow: 0 1px 3px #000;">🏢 {canal_usuario}</div>
                <div style="margin-top: 8px;">
                    <span style="background: rgba(2, 132, 199, 0.45); border: 1px solid #38bdf8; color: #ffffff;
                                 padding: 2px 9px; border-radius: 999px; font-size: 0.69rem; font-weight: 700;">
                        {cargo_usuario}
                    </span>
                </div>
            </div>
            <p class="nav-titulo-sidebar">🧭 NAVEGAÇÃO DO SISTEMA</p>
            """,
            unsafe_allow_html=True
        )

        for pagina in paginas:
            st.page_link(pagina, icon=pagina.icon, use_container_width=True)

        st.markdown("<div style='margin-top: 12px; border-top: 1px solid #1e293b; padding-top: 10px;'></div>", unsafe_allow_html=True)
        if st.button("Sair do Sistema (Logout)", use_container_width=True):
            st.session_state["usuario"] = None
            st.cache_data.clear()
            st.rerun()

    return pg

def renderizar_menu(mostrar_voltar: bool = False):
    """Exibe o botão Voltar quando solicitado."""
    usuario = st.session_state.get("usuario")
    if not usuario:
        return
    if mostrar_voltar and "home_page" in st.session_state:
        if st.button("⬅️ Voltar ao Painel Inicial"):
            st.switch_page(st.session_state["home_page"])

