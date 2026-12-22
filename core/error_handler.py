import os
import uuid
import logging
from logging.handlers import RotatingFileHandler
from contextlib import contextmanager
from functools import wraps
import streamlit as st
from core.error_catalog import traduzir_erro

# Configura logger persistente em arquivo (máx. 2MB por arquivo, mantém 3 backups)
os.makedirs("logs", exist_ok=True)
_logger = logging.getLogger("instituto_refletir")
if not _logger.handlers:
    _logger.setLevel(logging.ERROR)
    handler = RotatingFileHandler("logs/erros_sistema.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8")
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    handler.setFormatter(formatter)
    _logger.addHandler(handler)

def exibir_aviso_inteligente(exc: Exception, contexto: str = ""):
    """Mostra mensagem humana na tela e grava rastreio completo no log técnico."""
    protocolo = f"ERR-{uuid.uuid4().hex[:6].upper()}"
    info = traduzir_erro(exc)

    usuario = st.session_state.get("usuario") or {}
    quem = f"{usuario.get('email', 'Visitante/Público')} (ID:{usuario.get('id', '-')})"

    # Grava no arquivo logs/erros_sistema.log e no terminal
    _logger.error(
        f"[{protocolo}] Tela/Ação: {contexto} | Usuário: {quem} | Erro: {info['tecnico']}",
        exc_info=True
    )

    with st.container(border=True):
        if info["nivel"] == "warning":
            st.warning(f"**{info['titulo']}**\n\n{info['mensagem']}")
        else:
            st.error(f"**{info['titulo']}**\n\n{info['mensagem']}")

        if info["dica"]:
            st.caption(f"💡 **O que fazer:** {info['dica']}")
        st.caption(f"🔖 Protocolo de suporte: `{protocolo}`")

@contextmanager
def bloco_seguro(contexto: str = "Operação", parar_pagina: bool = False):
    """Protege blocos de botão, envio de formulário ou gravação no banco."""
    try:
        yield
    except Exception as exc:
        exibir_aviso_inteligente(exc, contexto=contexto)
        if parar_pagina:
            st.stop()

def proteger_pagina(nome_tela: str):
    """Decorador para envolver páginas ou views inteiras contra quedas bruscas."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as exc:
                exibir_aviso_inteligente(exc, contexto=nome_tela)
                if st.button("🔄 Tentar novamente", key=f"retry_{nome_tela}"):
                    st.rerun()
        return wrapper
    return decorator
