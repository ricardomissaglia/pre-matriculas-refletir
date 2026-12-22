from core.database import init_db
from core.security import exigir_acesso
from core.layout import renderizar_menu
from core.error_handler import bloco_seguro
from services.manual_view import renderizar_manual_sistema

with bloco_seguro("Inicialização do Manual do Sistema", parar_pagina=True):
    init_db()
    if not __import__("streamlit").session_state.get("usuario"):
        exigir_acesso("PRE_MATRICULA")
    renderizar_menu(mostrar_voltar=True)

renderizar_manual_sistema()
