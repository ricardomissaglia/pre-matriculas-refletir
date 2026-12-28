import streamlit as st
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from contextlib import contextmanager
import hashlib
import time

class _ResultSet:
    def __init__(self, columns=None, rows=None):
        self.columns = columns or []
        self.rows = rows or []

class TursoHTTPClient:
    """Cliente síncrono ultra-rápido usando requests.Session + Keep-Alive."""
    def __init__(self, base_url: str, token: str):
        self.endpoint = base_url.rstrip("/") + "/v2/pipeline"
        self.headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        self.session = requests.Session()
        retry = Retry(total=4, backoff_factor=0.3, status_forcelist=[429, 500, 502, 503, 504], allowed_methods=["POST"])
        adapter = HTTPAdapter(max_retries=retry, pool_connections=10, pool_maxsize=10)
        self.session.mount("https://", adapter)

    @staticmethod
    def _encode_arg(val):
        if val is None:
            return {"type": "null"}
        if isinstance(val, bool):
            return {"type": "integer", "value": "1" if val else "0"}
        if isinstance(val, int):
            return {"type": "integer", "value": str(val)}
        if isinstance(val, float):
            return {"type": "float", "value": val}
        return {"type": "text", "value": str(val)}

    @staticmethod
    def _decode_val(cell):
        t = cell.get("type")
        if t == "null":
            return None
        if t == "integer":
            return int(cell["value"])
        if t == "float":
            return float(cell["value"])
        return cell.get("value")

    def _parse_response(self, res_item):
        if res_item.get("type") == "error":
            raise RuntimeError(res_item.get("error", {}).get("message", "Erro SQL no Turso"))
        result = res_item.get("response", {}).get("result", {})
        cols = [c["name"] for c in result.get("cols", [])]
        rows = [tuple(self._decode_val(cell) for cell in row) for row in result.get("rows", [])]
        return _ResultSet(cols, rows)

    def batch(self, statements):
        reqs = []
        for stmt in statements:
            if isinstance(stmt, tuple):
                sql, args = stmt[0], stmt[1]
            else:
                sql, args = stmt, []
            reqs.append({"type": "execute", "stmt": {"sql": sql, "args": [self._encode_arg(a) for a in args]}})
        reqs.append({"type": "close"})

        resp = self.session.post(self.endpoint, json={"requests": reqs}, headers=self.headers, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        return [self._parse_response(r) for r in data.get("results", [])[:-1]]

    def execute(self, sql: str, args=None):
        return self.batch([(sql, args or [])])[0]

    def close(self):
        pass

@st.cache_resource
def _get_persistent_client():
    url = st.secrets["turso"]["url"].replace("libsql://", "https://")
    token = st.secrets["turso"]["auth_token"]
    return TursoHTTPClient(url, token)

def get_client():
    return _get_persistent_client()

@contextmanager
def db_transaction():
    yield _get_persistent_client()

def executar_com_retry(fn_banco, tentativas: int = 3):
    ultimo_erro = None
    for tentativa in range(tentativas):
        try:
            return fn_banco(_get_persistent_client())
        except Exception as e:
            ultimo_erro = e
            _get_persistent_client.clear()
            time.sleep(0.2 * (tentativa + 1))
    raise ultimo_erro

@st.cache_resource
def init_db():
    def _init(client):
        client.batch([
            "CREATE TABLE IF NOT EXISTS canais_venda (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT UNIQUE NOT NULL, tipo TEXT NOT NULL, cnpj_cpf TEXT, responsavel_nome TEXT, email_contato TEXT, modalidade_comissao_id INTEGER, ativo INTEGER DEFAULT 1)",
            "CREATE TABLE IF NOT EXISTS usuarios_sistema (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL, email TEXT UNIQUE NOT NULL, senha_hash TEXT NOT NULL, tipo_usuario TEXT NOT NULL DEFAULT 'INTERNO', setor_cargo TEXT DEFAULT 'Administração', perfil TEXT NOT NULL, canal_id INTEGER, canal_vinculado TEXT, telefone_fixo TEXT, celular TEXT, menus_permitidos TEXT DEFAULT 'TODOS', modalidade_comissao_id INTEGER, ativo INTEGER DEFAULT 1, FOREIGN KEY (canal_id) REFERENCES canais_venda(id))",
            "CREATE TABLE IF NOT EXISTS cursos (id INTEGER PRIMARY KEY AUTOINCREMENT, sigla TEXT UNIQUE NOT NULL, nome TEXT NOT NULL, modalidade TEXT, ativo INTEGER DEFAULT 1)",
            "CREATE TABLE IF NOT EXISTS planos_comerciais (id INTEGER PRIMARY KEY AUTOINCREMENT, curso_sigla TEXT NOT NULL, nome_plano TEXT NOT NULL, eh_vip INTEGER DEFAULT 0, duracao_meses INTEGER DEFAULT 12, forma_pagamento TEXT NOT NULL, valor_mensal_bruto REAL DEFAULT 0, desconto_pontualidade REAL DEFAULT 0, taxa_matricula_padrao REAL DEFAULT 0, taxa_material_padrao REAL DEFAULT 0, comissao_pct REAL DEFAULT 0, ativo INTEGER DEFAULT 1)",
            "CREATE TABLE IF NOT EXISTS professores (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL, email TEXT, telefone TEXT, ativo INTEGER DEFAULT 1)",
            "CREATE TABLE IF NOT EXISTS professor_cursos (id INTEGER PRIMARY KEY AUTOINCREMENT, professor_id INTEGER NOT NULL, curso_id INTEGER NOT NULL, UNIQUE(professor_id, curso_id), FOREIGN KEY (professor_id) REFERENCES professores(id), FOREIGN KEY (curso_id) REFERENCES cursos(id))",
            "CREATE TABLE IF NOT EXISTS pre_matriculas (id INTEGER PRIMARY KEY AUTOINCREMENT, canal TEXT NOT NULL, vendedor TEXT NOT NULL, cursos_json TEXT NOT NULL, condicoes_comerciais TEXT, nome_contato TEXT NOT NULL, email_contato TEXT NOT NULL, token_hash TEXT UNIQUE, token_expira_em TEXT, token_usado INTEGER DEFAULT 0, dados_cliente_json TEXT, status TEXT DEFAULT 'AGUARDANDO_CLIENTE', criado_em TEXT DEFAULT CURRENT_TIMESTAMP)",
            "CREATE TABLE IF NOT EXISTS matriculas (id INTEGER PRIMARY KEY AUTOINCREMENT, pre_matricula_id INTEGER NOT NULL, ra TEXT UNIQUE NOT NULL, aluno_nome TEXT NOT NULL, aluno_cpf TEXT, curso_sigla TEXT NOT NULL, turma TEXT NOT NULL, professor TEXT NOT NULL, dia_hora TEXT NOT NULL, status TEXT DEFAULT 'ATIVA', data_inicio TEXT, data_termino TEXT, proesc_ok INTEGER DEFAULT 0, ead_ok INTEGER DEFAULT 0, contrato_ok INTEGER DEFAULT 0, origem_base TEXT DEFAULT 'NOVA', observacao_academica TEXT, criado_em TEXT DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY (pre_matricula_id) REFERENCES pre_matriculas(id))",
            "CREATE TABLE IF NOT EXISTS sequencia_ra (ano INTEGER PRIMARY KEY, ultimo_numero INTEGER NOT NULL)",
            "CREATE TABLE IF NOT EXISTS modalidades_comissao (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT UNIQUE NOT NULL, descricao TEXT, pct_matricula REAL DEFAULT 0, pct_material REAL DEFAULT 0, pct_primeira_mensalidade REAL DEFAULT 0, pct_recorrente REAL DEFAULT 0, meses_recorrencia INTEGER DEFAULT 12, exigir_liquidacao INTEGER DEFAULT 1, dias_estorno INTEGER DEFAULT 7, ativo INTEGER DEFAULT 1)",
            "CREATE TABLE IF NOT EXISTS parcelas_financeiras (id INTEGER PRIMARY KEY AUTOINCREMENT, matricula_id INTEGER NOT NULL, pre_matricula_id INTEGER NOT NULL, ra TEXT NOT NULL, aluno_nome TEXT NOT NULL, canal TEXT NOT NULL, vendedor TEXT NOT NULL, tipo_parcela TEXT NOT NULL, numero_parcela INTEGER DEFAULT 1, vencimento TEXT NOT NULL, valor_bruto REAL NOT NULL, desconto_pontualidade REAL DEFAULT 0, valor_liquido REAL NOT NULL, valor_pago REAL DEFAULT 0, status TEXT DEFAULT 'PENDENTE', data_pagamento TEXT, forma_pagamento TEXT, observacao TEXT, criado_em TEXT DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY (matricula_id) REFERENCES matriculas(id))",
            "CREATE TABLE IF NOT EXISTS comissoes (id INTEGER PRIMARY KEY AUTOINCREMENT, parcela_id INTEGER NOT NULL, matricula_id INTEGER NOT NULL, ra TEXT NOT NULL, aluno_nome TEXT NOT NULL, canal TEXT NOT NULL, beneficiario_nome TEXT NOT NULL, modalidade_nome TEXT NOT NULL, tipo_lancamento TEXT NOT NULL, base_calculo REAL NOT NULL, percentual_aplicado REAL NOT NULL, valor_comissao REAL NOT NULL, competencia TEXT NOT NULL, status TEXT DEFAULT 'LIBERADA', observacao TEXT, criado_em TEXT DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY (parcela_id) REFERENCES parcelas_financeiras(id))"
        ])

        for sql_alter in (
            "ALTER TABLE usuarios_sistema ADD COLUMN telefone_fixo TEXT",
            "ALTER TABLE usuarios_sistema ADD COLUMN celular TEXT",
            "ALTER TABLE usuarios_sistema ADD COLUMN modalidade_comissao_id INTEGER",
            "ALTER TABLE canais_venda ADD COLUMN modalidade_comissao_id INTEGER",
            "ALTER TABLE matriculas ADD COLUMN data_inicio TEXT",
            "ALTER TABLE matriculas ADD COLUMN data_termino TEXT",
            "ALTER TABLE matriculas ADD COLUMN proesc_ok INTEGER DEFAULT 0",
            "ALTER TABLE matriculas ADD COLUMN ead_ok INTEGER DEFAULT 0",
            "ALTER TABLE matriculas ADD COLUMN contrato_ok INTEGER DEFAULT 0",
            "ALTER TABLE matriculas ADD COLUMN origem_base TEXT DEFAULT 'NOVA'",
            "ALTER TABLE matriculas ADD COLUMN observacao_academica TEXT"
        ):
            try:
                client.execute(sql_alter)
            except Exception:
                pass

        if not client.execute("SELECT id FROM modalidades_comissao LIMIT 1").rows:
            client.batch([
                (
                    "INSERT INTO modalidades_comissao (nome, descricao, pct_matricula, pct_material, pct_primeira_mensalidade, pct_recorrente, meses_recorrencia, exigir_liquidacao, dias_estorno) VALUES (?, ?, ?, ?, ?, ?, ?, 1, 7)",
                    ["Parceiro B2B Padrão (50% Matrícula + 10% Recorrente)", "50% na taxa de matrícula e 10% nas mensalidades pagas até 12 meses.", 50.0, 0.0, 10.0, 10.0, 12]
                ),
                (
                    "INSERT INTO modalidades_comissao (nome, descricao, pct_matricula, pct_material, pct_primeira_mensalidade, pct_recorrente, meses_recorrencia, exigir_liquidacao, dias_estorno) VALUES (?, ?, ?, ?, ?, ?, ?, 1, 7)",
                    ["Equipe Interna / Comercial (10% Recorrente)", "10% sobre mensalidades líquidas quitadas durante o contrato.", 0.0, 0.0, 10.0, 10.0, 12]
                )
            ])

        if not client.execute("SELECT id FROM canais_venda WHERE id = 1").rows:
            client.execute(
                "INSERT INTO canais_venda (id, nome, tipo, responsavel_nome, email_contato, ativo) VALUES (1, ?, 'INTERNO', ?, ?, 1)",
                ["Instituto Refletir (Administração)", "Administrador Refletir", "meumomento.agenda@gmail.com"]
            )

        if not client.execute("SELECT id FROM usuarios_sistema WHERE id = 1").rows:
            senha_padrao = hashlib.sha256("admin123".encode()).hexdigest()
            client.execute(
                "INSERT INTO usuarios_sistema (nome, email, senha_hash, tipo_usuario, setor_cargo, perfil, canal_id, canal_vinculado, menus_permitidos) VALUES (?, ?, ?, 'INTERNO', 'Diretoria', 'ADMIN', 1, 'Instituto Refletir (Administração)', 'TODOS')",
                ["Administrador Refletir", "meumomento.agenda@gmail.com", senha_padrao]
            )

        return True

    return executar_com_retry(_init)


