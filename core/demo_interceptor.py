import streamlit as st
import core.database as db_mod
import services.brevo_service as brevo_mod
from services.demo_provider import simular_consulta_demo, FakeResult

class _DemoClient:
    """Cliente de banco em memória que responde leituras com dados fictícios e simula gravações."""
    def execute(self, sql: str, params=None):
        q = (sql or "").strip().upper()
        if q.startswith("SELECT"):
            return simular_consulta_demo(sql, params)
        st.toast("🎭 Modo Demonstração: operação simulada em memória (nenhum dado real foi alterado).")
        if "RETURNING ID" in q:
            return FakeResult([(999,)])
        return FakeResult([])

    def batch(self, statements):
        resultados = []
        for item in statements:
            if isinstance(item, tuple):
                sql, params = item[0], item[1]
            else:
                sql, params = item, None
            resultados.append(self.execute(sql, params))
        return resultados

_executar_original = db_mod.executar_com_retry
_init_db_original = db_mod.init_db
_enviar_link_original = brevo_mod.enviar_link_cliente

def _executar_com_demo(operacao, tentativas: int = 3):
    if st.session_state.get("modo_demo"):
        return operacao(_DemoClient())
    return _executar_original(operacao, tentativas=tentativas)

def _init_db_com_demo():
    if st.session_state.get("modo_demo"):
        return
    return _init_db_original()

def _enviar_link_com_demo(*args, **kwargs):
    if st.session_state.get("modo_demo"):
        st.toast("🎭 Modo Demonstração: disparo de e-mail simulado com sucesso.")
        return True
    return _enviar_link_original(*args, **kwargs)

def ativar_interceptador_demo():
    """Ativa a camada de isolamento do Modo Demonstração sem alterar o banco real."""
    db_mod.executar_com_retry = _executar_com_demo
    db_mod.init_db = _init_db_com_demo
    brevo_mod.enviar_link_cliente = _enviar_link_com_demo
