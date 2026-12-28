import hashlib
import secrets
from datetime import datetime, timedelta
import streamlit as st

MENUS_SISTEMA = {
    "PRE_MATRICULA": "📝 Nova Pré-Matrícula",
    "VALIDACAO_RA": "✅ Fila Validação RA",
    "FINANCEIRO": "💰 Financeiro",
    "COMISSOES": "🤝 Comissões",
    "CADASTROS": "⚙️ Cadastros & Acessos",
}

def hash_texto(valor: str) -> str:
    return hashlib.sha256(valor.strip().encode("utf-8")).hexdigest()

def gerar_token_acesso(minutos_validade: int = 60) -> tuple[str, str, str]:
    """Gera (token_puro, token_hash, expira_em_iso) com validade padrão de 60 minutos."""
    token_puro = secrets.token_urlsafe(32)
    token_hash = hash_texto(token_puro)
    expira_em = (datetime.now() + timedelta(minutes=minutos_validade)).isoformat()
    return token_puro, token_hash, expira_em

def token_esta_valido(expira_em_str: str, usado: int) -> tuple[bool, str]:
    if usado:
        return False, "Este link já foi utilizado para concluir o cadastro."
    if datetime.now() > datetime.fromisoformat(expira_em_str):
        return False, "Este link expirou (validade de 60 minutos). Solicite um novo link ao vendedor."
    return True, "OK"

def autenticar_usuario(email: str, senha: str) -> dict | None:
    if not email or not senha:
        return None
    from core.database import executar_com_retry
    s_hash = hash_texto(senha)

    def _query(client):
        res = client.execute("""
            SELECT u.id, u.nome, u.email, u.tipo_usuario, u.setor_cargo, u.perfil,
                   COALESCE(c.nome, u.canal_vinculado, 'Instituto Refletir'), u.menus_permitidos
            FROM usuarios_sistema u
            LEFT JOIN canais_venda c ON u.canal_id = c.id
            WHERE u.email = ? AND u.senha_hash = ? AND u.ativo = 1
        """, [email.strip().lower(), s_hash])
        return res.rows[0] if res.rows else None

    row = executar_com_retry(_query)
    if not row:
        return None
    menus_raw = row[7] or ""
    menus = list(MENUS_SISTEMA.keys()) if menus_raw == "TODOS" else [m.strip() for m in menus_raw.split(",") if m.strip()]
    return {
        "id": row[0], "nome": row[1], "email": row[2], "tipo_usuario": row[3],
        "setor_cargo": row[4], "perfil": row[5], "canal": row[6], "menus": menus
    }

def exigir_acesso(menu_chave: str):
    if "usuario" not in st.session_state or not st.session_state["usuario"]:
        st.warning("🔒 Faça login para acessar o sistema.")
        st.stop()
    user = st.session_state["usuario"]
    if user["perfil"] != "ADMIN" and menu_chave not in user.get("menus", []):
        st.error("⛔ Seu perfil não possui permissão para acessar este módulo.")
        st.stop()
