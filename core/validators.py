import re
from urllib.parse import quote
import requests
from email_validator import validate_email, EmailNotValidError

def limpar_numeros(valor: str) -> str:
    return re.sub(r"\D", "", valor or "")

def validar_e_normalizar_email(email_raw: str) -> tuple[bool, str]:
    """Valida formato e entregabilidade real (DNS/MX) do endereço de e-mail."""
    texto = (email_raw or "").strip()
    if not texto:
        return False, "Informe um endereço de e-mail."
    try:
        info = validate_email(texto, check_deliverability=True)
        return True, info.normalized.lower()
    except EmailNotValidError:
        return False, f"O e-mail '{texto}' é inválido ou o domínio não recebe mensagens. Verifique a digitação."

def validar_cpf(cpf_raw: str) -> bool:
    cpf = limpar_numeros(cpf_raw)
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return False
    for i in range(9, 11):
        soma = sum(int(cpf[num]) * ((i + 1) - num) for num in range(0, i))
        digito = ((soma * 10) % 11) % 10
        if digito != int(cpf[i]):
            return False
    return True

def validar_cnpj(cnpj_raw: str) -> bool:
    cnpj = limpar_numeros(cnpj_raw)
    if len(cnpj) != 14 or cnpj == cnpj[0] * 14:
        return False
    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    pesos2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    s1 = sum(int(cnpj[i]) * pesos1[i] for i in range(12))
    d1 = 0 if (s1 % 11) < 2 else 11 - (s1 % 11)
    s2 = sum(int(cnpj[i]) * pesos2[i] for i in range(13))
    d2 = 0 if (s2 % 11) < 2 else 11 - (s2 % 11)
    return int(cnpj[12]) == d1 and int(cnpj[13]) == d2

def validar_cpf_ou_cnpj(doc_raw: str) -> tuple[bool, str]:
    digitos = limpar_numeros(doc_raw)
    if len(digitos) == 11:
        return validar_cpf(digitos), "CPF"
    if len(digitos) == 14:
        return validar_cnpj(digitos), "CNPJ"
    return False, "INVÁLIDO"

def validar_e_formatar_celular(tel_raw: str) -> tuple[bool, str]:
    digitos = limpar_numeros(tel_raw)
    if digitos.startswith("55") and len(digitos) in (12, 13):
        digitos = digitos[2:]
    if len(digitos) != 11 or digitos[2] != "9":
        return False, "Celular inválido. Informe DDD + 9 dígitos (ex: (11) 9 9999-9999)."
    return True, f"({digitos[:2]}) {digitos[2]} {digitos[3:7]}-{digitos[7:]}"

def validar_e_formatar_fixo(tel_raw: str) -> tuple[bool, str]:
    digitos = limpar_numeros(tel_raw)
    if digitos.startswith("55") and len(digitos) == 12:
        digitos = digitos[2:]
    if len(digitos) != 10:
        return False, "Telefone fixo inválido. Informe DDD + 8 dígitos (ex: (11) 3333-4444)."
    return True, f"({digitos[:2]}) {digitos[2:6]}-{digitos[6:]}"

def validar_e_formatar_telefone(tel_raw: str) -> tuple[bool, str]:
    digitos = limpar_numeros(tel_raw)
    if len(digitos) == 10:
        return validar_e_formatar_fixo(digitos)
    return validar_e_formatar_celular(digitos)

def formatar_e_validar_cep(cep_raw: str) -> tuple[bool, str]:
    """Valida se o CEP tem 8 dígitos e retorna no formato padrão 99999-999."""
    digitos = limpar_numeros(cep_raw)
    if len(digitos) != 8:
        return False, "Informe um CEP válido com 8 números no formato 99999-999."
    return True, f"{digitos[:5]}-{digitos[5:]}"

def _get_json_seguro(url: str, timeout: int = 6) -> dict | list | None:
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    for verificar_ssl in (True, False):
        try:
            r = requests.get(url, headers=headers, timeout=timeout, verify=verificar_ssl)
            if r.status_code == 200:
                return r.json()
        except Exception:
            continue
    return None

def consultar_cep(cep_raw: str) -> dict | None:
    """Busca endereço completo em 4 APIs em cascata (ViaCEP, OpenCEP, BrasilAPI, AwesomeAPI)."""
    digitos = limpar_numeros(cep_raw)
    if len(digitos) != 8:
        return None

    # 1. ViaCEP
    url_viacep = f"https://viacep.com.br/ws/{digitos}/json/"
    d1 = _get_json_seguro(url_viacep)
    if isinstance(d1, dict) and not d1.get("erro") and d1.get("localidade"):
        end = f"{d1.get('logradouro', '')}, {d1.get('bairro', '')} - {d1.get('localidade', '')}/{d1.get('uf', '')}".strip(", -")
        return {"endereco_completo": end, "fonte": "ViaCEP"}

    # 2. OpenCEP
    url_opencep = f"https://opencep.com/v1/{digitos}"
    d2 = _get_json_seguro(url_opencep)
    if isinstance(d2, dict) and d2.get("localidade"):
        end = f"{d2.get('logradouro', '')}, {d2.get('bairro', '')} - {d2.get('localidade', '')}/{d2.get('uf', '')}".strip(", -")
        return {"endereco_completo": end, "fonte": "OpenCEP"}

    # 3. BrasilAPI
    url_brasilapi = f"https://brasilapi.com.br/api/cep/v1/{digitos}"
    d3 = _get_json_seguro(url_brasilapi)
    if isinstance(d3, dict) and d3.get("city"):
        end = f"{d3.get('street', '')}, {d3.get('neighborhood', '')} - {d3.get('city', '')}/{d3.get('state', '')}".strip(", -")
        return {"endereco_completo": end, "fonte": "BrasilAPI"}

    # 4. AwesomeAPI
    url_awesome = f"https://cep.awesomeapi.com.br/json/{digitos}"
    d4 = _get_json_seguro(url_awesome)
    if isinstance(d4, dict) and d4.get("city"):
        end = f"{d4.get('address', '')}, {d4.get('district', '')} - {d4.get('city', '')}/{d4.get('state', '')}".strip(", -")
        return {"endereco_completo": end, "fonte": "AwesomeAPI"}

    return None

def buscar_cep_por_endereco(uf: str, cidade: str, logradouro: str) -> list[dict]:
    """Consulta o ViaCEP por UF, Cidade e Rua (limpando números, vírgulas e prefixos)."""
    uf_limpa = (uf or "").strip().upper()
    cid_limpa = (cidade or "").strip()
    rua_sem_num = re.split(r"[,0-9]", (logradouro or "").strip())[0]
    rua_limpa = re.sub(
        r"^(rua|r\.|av\.|avenida|alameda|travessa|praça|praca)\s+",
        "",
        rua_sem_num,
        flags=re.IGNORECASE
    ).strip()

    if len(uf_limpa) != 2 or len(cid_limpa) < 3 or len(rua_limpa) < 3:
        return []

    url_busca = f"https://viacep.com.br/ws/{quote(uf_limpa)}/{quote(cid_limpa)}/{quote(rua_limpa)}/json/"
    dados = _get_json_seguro(url_busca, timeout=8)
    if not isinstance(dados, list):
        return []

    resultados = []
    for item in dados[:15]:
        cep_fmt = item.get("cep", "")
        comp = f" ({item.get('complemento')})" if item.get("complemento") else ""
        end_txt = f"{item.get('logradouro', '')}{comp}, {item.get('bairro', '')} - {item.get('localidade', '')}/{item.get('uf', '')}".strip(", -")
        resultados.append({"cep": cep_fmt, "endereco": end_txt})
    return resultados
