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
        [data-testid="stVerticalBlock"] {
            gap: 0.55rem !important;
        }
        h1 { font-size: 1.35rem !important; font-weight: 700 !important; margin-bottom: 0.15rem !important; }
        h2 { font-size: 1.12rem !important; font-weight: 600 !important; margin-bottom: 0.15rem !important; }
        h3 { font-size: 0.98rem !important; font-weight: 600 !important; margin-bottom: 0.10rem !important; }
        h4 { font-size: 0.90rem !important; font-weight: 600 !important; }

        label, .stMarkdown p {
            font-size: 0.84rem !important;
        }

        [data-testid="stVerticalBlockBorderWrapper"] > div {
            padding: 0.50rem 0.65rem !important;
        }

        [data-testid="stMetric"] {
            text-align: center !important;
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            justify-content: center !important;
            padding: 0.10rem 0 !important;
        }
        [data-testid="stMetricLabel"] {
            justify-content: center !important;
            width: 100% !important;
        }
        [data-testid="stMetricLabel"] p {
            font-size: 0.75rem !important;
            text-align: center !important;
            white-space: nowrap !important;
            line-height: 1.15 !important;
        }
        [data-testid="stMetricValue"] {
            font-size: 1.10rem !important;
            font-weight: 700 !important;
            text-align: center !important;
            line-height: 1.15 !important;
            overflow: visible !important;
            text-overflow: unset !important;
            white-space: nowrap !important;
        }
        [data-testid="stMetricValue"] > div {
            overflow: visible !important;
            text-overflow: unset !important;
        }

        /* Impede botões de quebrar texto em 2 ou 3 linhas no zoom 100% */
        .stButton > button {
            padding: 0.35rem 0.6rem !important;
            font-size: 0.80rem !important;
            white-space: nowrap !important;
            min-height: 2.1rem !important;
        }
        .stButton > button p {
            font-size: 0.80rem !important;
            white-space: nowrap !important;
        }

        [data-testid="stDataFrame"] {
            font-size: 0.81rem !important;
        }
        button[data-baseweb="tab"] p {
            font-size: 0.83rem !important;
            font-weight: 600 !important;
        }
    </style>
    """, unsafe_allow_html=True)

    url_site = "https://www.itrustyou.com.br"
    st.markdown(
        f"""
        <div style="width: 100%; box-sizing: border-box;
                    background: linear-gradient(90deg, #0b1324 0%, #13203b 100%);
                    border: 1px solid #1e293b; border-radius: 8px;
                    padding: 6px 14px; margin-bottom: 8px;
                    display: flex; flex-wrap: nowrap; justify-content: space-between; align-items: center; gap: 6px; overflow: hidden;">
            <div style="white-space: nowrap;">
                <span style="color: #f8fafc; font-weight: 700; font-size: 0.80rem;">
                    🎓 INSTITUTO REFLETIR
                </span>
                <span style="color: #94a3b8; font-size: 0.70rem; margin-left: 6px;">
                    Gestão de Matrículas &amp; Comissões
                </span>
            </div>
            <div style="white-space: nowrap;">
                <a href="{url_site}" target="_blank"
                   style="background: #0f1f38; border: 1px solid #0284c7; color: #38bdf8;
                          padding: 2px 10px; border-radius: 999px; font-size: 0.72rem;
                          font-weight: 600; text-decoration: none; display: inline-block;">
                    🌐 https://www.itrustyou.com.br
                </a>
            </div>
            <div style="text-align: right; white-space: nowrap;">
                <span style="color: #ffffff; font-weight: 700; font-size: 0.78rem;">
                    Missaglia's ® ❤️ 🔑
                </span>
                <span style="color: #94a3b8; font-size: 0.69rem; margin-left: 6px;">
                    rickmissaglia@gmail.com • (11) 97583-1934
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

def renderizar_menu(mostrar_voltar: bool = False):
    """Exibe o botão Voltar quando solicitado."""
    usuario = st.session_state.get("usuario")
    if not usuario:
        return

    if mostrar_voltar and "home_page" in st.session_state:
        if st.button("⬅️ Voltar ao Painel Inicial"):
            st.switch_page(st.session_state["home_page"])
