import json
import sqlite3
import requests

class ErroAmigavel(Exception):
    """Exceção controlada para regras de negócio com mensagem clara ao usuário."""
    def __init__(self, titulo: str, mensagem: str, dica: str = "", nivel: str = "warning"):
        self.titulo = titulo
        self.mensagem = mensagem
        self.dica = dica
        self.nivel = nivel  # "warning", "error" ou "info"
        super().__init__(mensagem)

def _extrair_status_http(exc: Exception) -> int | None:
    """Extrai o código HTTP real de respostas requests ou mensagens de erro."""
    resp = getattr(exc, "response", None)
    if resp is not None and getattr(resp, "status_code", None):
        return int(resp.status_code)
    msg = str(exc)
    for code in (400, 401, 403, 404, 405, 408, 429, 500, 502, 503, 504):
        if f" {code}" in msg or f"({code})" in msg or f"status {code}" in msg.lower() or f"error {code}" in msg.lower():
            return code
    return None

def traduzir_erro(exc: Exception) -> dict:
    """Analisa a exceção técnica e retorna orientação clara e acionável para o usuário final."""
    if isinstance(exc, ErroAmigavel):
        return {
            "titulo": exc.titulo,
            "mensagem": exc.mensagem,
            "dica": exc.dica,
            "nivel": exc.nivel,
            "tecnico": str(exc)
        }

    msg = str(exc).lower()
    status_http = _extrair_status_http(exc)

    # 1. Mapeamento completo dos códigos HTTP de falha (4xx e 5xx)
    if status_http == 400 or "bad request" in msg:
        return {
            "titulo": "Dados enviados em formato inválido (400)",
            "mensagem": "O servidor recusou a solicitação porque alguma informação está incompleta ou fora do padrão.",
            "dica": "Revise os campos preenchidos (datas, CPF, e-mail ou valores) e tente novamente.",
            "nivel": "warning",
            "tecnico": repr(exc)
        }

    if status_http == 401 or any(k in msg for k in ["unauthorized", "invalid token", "jwt"]):
        return {
            "titulo": "Sessão ou chave de acesso não autenticada (401)",
            "mensagem": "Não foi possível validar sua credencial de acesso junto ao servidor.",
            "dica": "Saia e entre novamente no sistema. Se persistir, avise o suporte informando o protocolo.",
            "nivel": "error",
            "tecnico": repr(exc)
        }

    if status_http == 403 or "forbidden" in msg:
        return {
            "titulo": "Acesso negado a este recurso (403)",
            "mensagem": "Seu usuário ou chave de integração não possui permissão para executar esta operação.",
            "dica": "Verifique seu nível de acesso com o Administrador do sistema.",
            "nivel": "error",
            "tecnico": repr(exc)
        }

    if status_http == 404 or "not found" in msg:
        return {
            "titulo": "Registro ou endereço não encontrado (404)",
            "mensagem": "O item ou serviço solicitado não existe mais ou foi movido.",
            "dica": "Atualize a página (F5) para carregar a lista mais recente e tente novamente.",
            "nivel": "warning",
            "tecnico": repr(exc)
        }

    if status_http == 405 or "method not allowed" in msg:
        return {
            "titulo": "Operação não permitida pelo serviço (405)",
            "mensagem": "O servidor externo recusou o tipo de requisição enviada pelo sistema.",
            "dica": "Informe o protocolo abaixo ao suporte técnico para ajuste de integração.",
            "nivel": "error",
            "tecnico": repr(exc)
        }

    if status_http in (408, 504) or isinstance(exc, requests.exceptions.Timeout) or any(k in msg for k in ["timeout", "timed out", "gateway timeout"]):
        return {
            "titulo": "O servidor demorou para responder (Timeout)",
            "mensagem": "A operação excedeu o tempo limite de espera por lentidão na rede ou no servidor.",
            "dica": "Aguarde alguns segundos e clique novamente no botão.",
            "nivel": "warning",
            "tecnico": repr(exc)
        }

    if status_http == 429 or "too many requests" in msg or "rate limit" in msg:
        return {
            "titulo": "Muitas solicitações em sequência (429)",
            "mensagem": "O serviço atingiu o limite temporário de consultas por segundo.",
            "dica": "Aguarde cerca de 15 segundos sem clicar repetidamente e tente de novo.",
            "nivel": "warning",
            "tecnico": repr(exc)
        }

    if status_http in (500, 502, 503) or any(k in msg for k in ["internal server error", "bad gateway", "service unavailable"]):
        return {
            "titulo": f"Serviço temporariamente indisponível ({status_http or '503'})",
            "mensagem": "O servidor de dados ou integração está passando por uma instabilidade momentânea.",
            "dica": "Aguarde 10 a 20 segundos e repita a operação. Se continuar, acione o suporte.",
            "nivel": "warning",
            "tecnico": repr(exc)
        }

    # 2. Queda de internet / Falha de rede sem código HTTP
    if isinstance(exc, requests.exceptions.ConnectionError) or any(k in msg for k in ["connection aborted", "name resolution", "network"]):
        return {
            "titulo": "Sem conexão com a internet ou servidor",
            "mensagem": "Não foi possível estabelecer comunicação externa neste instante.",
            "dica": "Verifique sua conexão Wi-Fi ou cabo de rede e tente novamente.",
            "nivel": "warning",
            "tecnico": repr(exc)
        }

    # 3. Duplicidade no Banco (UNIQUE constraint)
    if "unique constraint" in msg or "already exists" in msg:
        campo = "registro"
        if "email" in msg:
            campo = "e-mail"
        elif "cpf" in msg:
            campo = "CPF"
        elif "sigla" in msg:
            campo = "sigla"
        elif "ra" in msg:
            campo = "RA"
        elif "nome" in msg:
            campo = "nome"
        return {
            "titulo": f"Este {campo} já está cadastrado",
            "mensagem": f"Já existe um cadastro no sistema utilizando este mesmo {campo}.",
            "dica": f"Revise os dados digitados ou pesquise o {campo} existente para editá-lo.",
            "nivel": "warning",
            "tecnico": repr(exc)
        }

    # 4. Bloqueio por Vínculo no Banco (FOREIGN KEY)
    if "foreign key constraint" in msg:
        return {
            "titulo": "Exclusão bloqueada por vínculo ativo",
            "mensagem": "Este item está ligado a matrículas, alunos ou lançamentos já registrados.",
            "dica": "Para não perder o histórico, desative o cadastro em vez de excluí-lo.",
            "nivel": "warning",
            "tecnico": repr(exc)
        }

    # 5. Falha no Envio de E-mail (Brevo / SMTP)
    if any(k in msg for k in ["brevo", "smtp", "sender", "recipient", "mail", "e-mail inválido"]):
        return {
            "titulo": "Não foi possível enviar o e-mail agora",
            "mensagem": "O serviço de envio de e-mails recusou ou atrasou o disparo.",
            "dica": "Confira se o e-mail do destinatário está correto ou envie o link via WhatsApp.",
            "nivel": "warning",
            "tecnico": repr(exc)
        }

    # 6. Datas, Arquivos, Números e Sessão
    if any(k in msg for k in ["time data", "isoformat", "invalid date", "day is out of range"]):
        return {
            "titulo": "Data ou horário inválido",
            "mensagem": "O formato de data informado não pôde ser interpretado pelo sistema.",
            "dica": "Verifique se o dia, mês e ano estão preenchidos corretamente.",
            "nivel": "warning",
            "tecnico": repr(exc)
        }

    if isinstance(exc, (json.JSONDecodeError, UnicodeDecodeError, FileNotFoundError)) or "corrupted" in msg:
        return {
            "titulo": "Arquivo ilegível ou fora do padrão",
            "mensagem": "Não conseguimos ler o conteúdo do arquivo selecionado.",
            "dica": "Certifique-se de que o arquivo não está corrompido ou aberto em outro programa.",
            "nivel": "warning",
            "tecnico": repr(exc)
        }

    if isinstance(exc, ZeroDivisionError) or "could not convert string to float" in msg or "invalid literal for int" in msg:
        return {
            "titulo": "Valor numérico inválido",
            "mensagem": "Um dos campos de valor, parcela ou quantidade recebeu um formato inesperado.",
            "dica": "Confira se há campos numéricos vazios ou com letras.",
            "nivel": "warning",
            "tecnico": repr(exc)
        }

    if isinstance(exc, PermissionError) or "session_state" in msg:
        return {
            "titulo": "Sessão expirada ou acesso restrito",
            "mensagem": "Por segurança, sua sessão precisa ser renovada antes de continuar.",
            "dica": "Atualize a página (F5) e entre novamente com seu e-mail e senha.",
            "nivel": "warning",
            "tecnico": repr(exc)
        }

    # 7. Erro de Estrutura de Dados / Fallback Geral
    if isinstance(exc, (sqlite3.Error, KeyError, TypeError, AttributeError)):
        return {
            "titulo": "Inconsistência ao processar os dados",
            "mensagem": "O sistema encontrou uma informação inesperada ao montar esta operação.",
            "dica": "Tente recarregar a página. Se repetir, envie o protocolo abaixo ao suporte.",
            "nivel": "error",
            "tecnico": repr(exc)
        }

    return {
        "titulo": "Ocorreu um imprevisto no sistema",
        "mensagem": "A ação foi interrompida por segurança para proteger suas informações.",
        "dica": "Tente novamente em instantes. Caso continue, informe o protocolo ao administrador.",
        "nivel": "error",
        "tecnico": repr(exc)
    }
