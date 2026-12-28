import streamlit as st
from core.database import init_db
from core.security import exigir_acesso
from core.layout import renderizar_menu
from core.error_handler import bloco_seguro
from services.admin_canais_view import carregar_dados_cadastros, aba_canais
from services.admin_usuarios_view import aba_usuarios
from services.admin_cursos_profs_view import aba_cursos, aba_professores
from services.admin_planos_view import aba_planos
from services.admin_manutencao_view import aba_manutencao_adm

with bloco_seguro("Inicialização de Cadastros & Acessos", parar_pagina=True):
    init_db()
    exigir_acesso("CADASTROS")
    renderizar_menu(mostrar_voltar=True)

usuario = st.session_state.get("usuario") or {}
eh_admin = usuario.get("perfil", "").upper() == "ADMIN"

st.title("⚙️ Cadastros & Controle de Acessos")
st.caption("Configure cursos, professores, canais de venda, usuários internos, parceiros e planos comerciais.")

with bloco_seguro("Carregamento dos Dados de Cadastros", parar_pagina=True):
    dados_cadastros = carregar_dados_cadastros()

nomes_abas = [
    "📚 Cursos",
    "👨‍🏫 Professores",
    "🏢 Canais de Venda",
    "👥 Usuários Internos",
    "🤝 Usuários dos Canais",
    "💳 Planos & Valores",
]
if eh_admin:
    nomes_abas.append("🛠️ Manutenção ADM")

abas = st.tabs(nomes_abas)

with abas[0]:
    aba_cursos(dados_cadastros)
with abas[1]:
    aba_professores(dados_cadastros)
with abas[2]:
    aba_canais(dados_cadastros)
with abas[3]:
    aba_usuarios("INTERNO", dados_cadastros)
with abas[4]:
    aba_usuarios("CANAL", dados_cadastros)
with abas[5]:
    aba_planos(dados_cadastros)

if eh_admin:
    with abas[6]:
        aba_manutencao_adm()
