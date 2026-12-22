import re
from urllib.parse import quote
import requests

def limpar_numeros(valor: str) -> str:
    return re.sub(r"\D", "", valor or "")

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

def consultar_cep(cep_raw: str) -> dict | None:
    """Busca endereço completo a partir de um CEP de 8 dígitos."""
    digitos = limpar_numeros(cep_raw)
    if len(digitos) != 8:
        return None
    headers = {"User-Agent": "InstitutoRefletir/1.0"}
    try:
        r = requests.get(f"https://viacep.com.br{digitos}/json/", headers=headers, timeout=6)
        if r.status_code == 200:
            data = r.json()
            if not data.get("erro"):
                end = f"{data.get('logradouro', '')}, {data.get('bairro', '')} - {data.get('localidade', '')}/{data.get('uf', '')}".strip(", -")
                return {"endereco_completo": end, "fonte": "ViaCEP"}
    except Exception:
        pass
    try:
        r2 = requests.get(f"https://brasilapi.com.br{digitos}", headers=headers, timeout=6)
        if r2.status_code == 200:
            data2 = r2.json()
            end = f"{data2.get('street', '')}, {data2.get('neighborhood', '')} - {data2.get('city', '')}/{data2.get('state', '')}".strip(", -")
            return {"endereco_completo": end, "fonte": "BrasilAPI"}
    except Exception:
        pass
    return None

def formatar_e_validar_cep(cep_raw: str) -> tuple[bool, str]:
    """Valida se o CEP tem 8 dígitos e retorna no formato padrão 99999-999."""
    digitos = limpar_numeros(cep_raw)
    if len(digitos) != 8:
        return False, "Informe um CEP válido com 8 números no formato 99999-999."
    return True, f"{digitos[:5]}-{digitos[5:]}"

def consultar_cep(cep_raw: str) -> dict | None:
    """Busca endereço completo a partir de um CEP de 8 dígitos."""
    digitos = limpar_numeros(cep_raw)
    if len(digitos) != 8:
        return None
    headers = {"User-Agent": "InstitutoRefletir/1.0"}
    base_viacep = "https://viacep.com.br" + "/" + "ws"
    try:
        r = requests.get(f"{base_viacep}/{digitos}/json/", headers=headers, timeout=6)
        if r.status_code == 200:
            data = r.json()
            if not data.get("erro"):
                end = f"{data.get('logradouro', '')}, {data.get('bairro', '')} - {data.get('localidade', '')}/{data.get('uf', '')}".strip(", -")
                return {"endereco_completo": end, "fonte": "ViaCEP"}
    except Exception:
        pass
    base_brasilapi = "https://brasilapi.com.br" + "/" + "api/cep/v1"
    try:
        r2 = requests.get(f"{base_brasilapi}/{digitos}", headers=headers, timeout=6)
        if r2.status_code == 200:
            data2 = r2.json()
            end = f"{data2.get('street', '')}, {data2.get('neighborhood', '')} - {data2.get('city', '')}/{data2.get('state', '')}".strip(", -")
            return {"endereco_completo": end, "fonte": "BrasilAPI"}
    except Exception:
        pass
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

    base_viacep = "https://viacep.com.br" + "/" + "ws"
    url = f"{base_viacep}/{quote(uf_limpa)}/{quote(cid_limpa)}/{quote(rua_limpa)}/json/"
    resp = requests.get(url, headers={"User-Agent": "InstitutoRefletir/1.0"}, timeout=8)
    if resp.status_code != 200:
        return []
    dados = resp.json()
    if not isinstance(dados, list):
        return []

    resultados = []
    for item in dados[:15]:
        cep_fmt = item.get("cep", "")
        comp = f" ({item.get('complemento')})" if item.get("complemento") else ""
        end_txt = f"{item.get('logradouro', '')}{comp}, {item.get('bairro', '')} - {item.get('localidade', '')}/{item.get('uf', '')}".strip(", -")
        resultados.append({"cep": cep_fmt, "endereco": end_txt})
    return resultados
