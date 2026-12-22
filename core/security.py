import streamlit as st
import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from core.database import db_transaction

# Catálogo oficial de menus do sistema para permissionamento
MENUS_SISTEMA = {
    "PRE_MATRICULA": "📝 Nova Pré-Matrícula",
    "VALIDACAO_RA": "✅ Fila Validação RA",
    "FINANCEIRO": "💰 Financeiro",
    "COMISSOES": "🤝 Comissões",
    "CADASTROS": "⚙️ Cadastros & Acessos"
}

def gerar_token_acesso():
    token_puro = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token_puro.encode()).hexdigest()
    expira_em = (datetime.now(timezone.utc) + timedelta(hours=3)).isoformat()
    return token_puro, token_hash, expira_em

def hash_texto(texto: str) -> str:
    return hashlib.sha256(texto.encode()).hexdigest()

def token_esta_valido(expira_em_iso: str, usado: int) -> tuple[bool, str]:
    if usado == 1:
        return False, "Este link já foi utilizado para envio de cadastro."
    expira_dt = datetime.fromisoformat(expira_em_iso)
    if datetime.now(timezone.utc) > expira_dt:
        return False, "Este link expirou (validade de 3 horas). Solicite um novo link ao consultor."
    return True, "Token válido."

def autenticar_usuario(email: str, senha: str):
    s_hash = hash_texto(senha)
    with db_transaction() as client:
        res = client.execute("""
            SELECT u.id, u.nome, u.email, u.tipo_usuario, u.setor_cargo, u.perfil, 
                   u.canal_id, COALESCE(c.nome, u.canal_vinculado, 'Sem Canal'), u.menus_permitidos
            FROM usuarios_sistema u
            LEFT JOIN canais_venda c ON u.canal_id = c.id
            WHERE u.email = ? AND u.senha_hash = ? AND u.ativo = 1
        """, [email.strip().lower(), s_hash])
        
    if res.rows:
        u = res.rows[0]
        menus_raw = u[8] or "TODOS"
        lista_menus = list(MENUS_SISTEMA.keys()) if menus_raw == "TODOS" else [m.strip() for m in menus_raw.split(",") if m.strip()]
        return {
            "id": u[0],
            "nome": u[1],
            "email": u[2],
            "tipo_usuario": u[3],
            "setor_cargo": u[4],
            "perfil": u[5],
            "canal_id": u[6],
            "canal": u[7],
            "menus": lista_menus
        }
    return None

def exigir_acesso(menu_chave: str):
    """Valida se o usuário está logado e se tem permissão no menu específico."""
    if "usuario" not in st.session_state or st.session_state["usuario"] is None:
        st.warning("🔒 Faça login na página inicial para acessar este módulo.")
        st.stop()
    
    usuario = st.session_state["usuario"]
    if usuario["perfil"] == "ADMIN":
        return
        
    if menu_chave not in usuario.get("menus", []):
        st.error("⛔ Seu usuário não possui permissão de acesso a este módulo.")
        st.stop()

# Mantém compatibilidade com páginas antigas enquanto atualizamos
def exigir_perfil(perfis_permitidos: list[str]):
    if "usuario" not in st.session_state or st.session_state["usuario"] is None:
        st.warning("🔒 Faça login na página inicial para acessar este módulo.")
        st.stop()
