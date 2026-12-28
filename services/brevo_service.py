import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import streamlit as st

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"

def _criar_sessao_brevo() -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["POST"],
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    return session

def _enviar_email_brevo(destinatario_email: str, destinatario_nome: str, assunto: str, html_conteudo: str):
    api_key = st.secrets["brevo"]["api_key"].strip()
    sender = {
        "name": st.secrets["brevo"]["sender_name"].strip(),
        "email": st.secrets["brevo"]["sender_email"].strip(),
    }
    payload = {
        "sender": sender,
        "to": [{"email": destinatario_email, "name": destinatario_nome}],
        "subject": assunto,
        "htmlContent": html_conteudo,
    }
    headers = {
        "accept": "application/json",
        "api-key": api_key,
        "content-type": "application/json",
    }
    session = _criar_sessao_brevo()
    resp = session.post(BREVO_API_URL, json=payload, headers=headers, timeout=15)
    if resp.status_code not in (200, 201, 202):
        raise RuntimeError(f"Erro Brevo ({resp.status_code}): {resp.text}")
    return resp.json()

def enviar_link_cliente(email_cliente: str, nome_cliente: str, link_portal: str, token_puro: str, cursos: list, condicoes: str):
    itens_cursos_html = "".join(
        f"""
        <tr>
            <td style="padding: 10px 12px; border-bottom: 1px solid #e2e8f0; color: #0f172a; font-size: 14px;">
                <span style="display: inline-block; background: #e0f2fe; color: #0369a1; font-weight: 700; padding: 2px 8px; border-radius: 6px; font-size: 12px; margin-right: 6px;">{c['curso']}</span>
                <strong>{c['nome']}</strong><br>
                <span style="color: #475569; font-size: 13px;">🗓️ {c.get('dia_completo', c['dia'])}</span>
            </td>
        </tr>
        """
        for c in cursos
    )

    linhas_cond = [ln.strip() for ln in (condicoes or "").splitlines() if ln.strip()]
    condicoes_html = "".join(
        f"<div style='margin-bottom: 6px; color: #78350f; font-size: 13px; line-height: 1.45;'>{ln}</div>"
        for ln in linhas_cond
    ) if linhas_cond else "<div style='color: #78350f; font-size: 13px;'>Condições padrão do plano selecionado.</div>"
    html = f"""
    <div style="background-color: #f1f5f9; padding: 28px 14px; font-family: 'Segoe UI', Arial, sans-serif;">
      <div style="max-width: 600px; margin: 0 auto; background-color: #ffffff; border-radius: 16px; overflow: hidden; box-shadow: 0 10px 25px rgba(15, 23, 42, 0.08); border: 1px solid #e2e8f0;">
        <div style="background: linear-gradient(135deg, #0284c7 0%, #0369a1 55%, #1e3a8a 100%); padding: 28px 24px; text-align: center;">
          <div style="display: inline-block; background: rgba(255, 255, 255, 0.16); color: #fef08a; font-size: 12px; font-weight: 700; letter-spacing: 1px; text-transform: uppercase; padding: 4px 12px; border-radius: 999px; margin-bottom: 10px;">
            ✨ Uma Nova Jornada Começa Agora
          </div>
          <h1 style="margin: 0; color: #ffffff; font-size: 24px; font-weight: 800; letter-spacing: -0.3px;">
            🎓 Instituto Refletir
          </h1>
          <p style="margin: 6px 0 0; color: #bae6fd; font-size: 14px;">
            Confirmação da sua Pré-Matrícula
          </p>
        </div>

        <div style="padding: 28px 26px; color: #1e293b;">
          <h2 style="margin: 0 0 10px; color: #0f172a; font-size: 19px; font-weight: 700;">
            Olá, {nome_cliente}! 👋
          </h2>
          <p style="margin: 0 0 20px; color: #475569; font-size: 15px; line-height: 1.6;">
            Que alegria ter você com a gente! Sua pré-matrícula foi iniciada com sucesso. Confira abaixo os cursos e horários reservados para você:
          </p>

          <div style="background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 12px; overflow: hidden; margin-bottom: 18px;">
            <div style="background: #eff6ff; padding: 10px 14px; border-bottom: 1px solid #bfdbfe; color: #1d4ed8; font-weight: 700; font-size: 14px;">
              📚 Cursos e Horários Pré-Selecionados
            </div>
            <table style="width: 100%; border-collapse: collapse;">
              {itens_cursos_html}
            </table>
          </div>

          <div style="background: #fffbeb; border: 1px solid #fcd34d; border-left: 4px solid #f59e0b; border-radius: 10px; padding: 14px 16px; margin-bottom: 22px;">
            <div style="color: #92400e; font-weight: 700; font-size: 13px; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 6px;">
              💳 Condições Comerciais Acordadas
            </div>
            {condicoes_html}
          </div>

          <p style="margin: 0 0 18px; color: #334155; font-size: 14px; line-height: 1.55; text-align: center;">
            Para concluir sua matrícula (você poderá revisar os cursos na tela), clique no botão abaixo. Por segurança, este link é de uso único e válido por <strong style="color: #ea580c;">60 minutos</strong>:
          </p>

          <div style="text-align: center; margin: 24px 0;">
            <a href="{link_portal}" style="display: inline-block; background: linear-gradient(90deg, #f97316 0%, #ea580c 100%); color: #ffffff; padding: 14px 32px; text-decoration: none; border-radius: 999px; font-weight: 800; font-size: 15px; letter-spacing: 0.3px; box-shadow: 0 6px 16px rgba(234, 88, 12, 0.32);">
              🚀 Completar Minha Matrícula Agora
            </a>
          </div>

          <div style="background: #f8fafc; border: 1px dashed #94a3b8; border-radius: 8px; padding: 10px 12px; text-align: center; margin-top: 20px;">
            <span style="color: #64748b; font-size: 12px; display: block; margin-bottom: 4px;">
              Caso precise informar o código manualmente, seu token de acesso é:
            </span>
            <code style="background: #e2e8f0; color: #0f172a; padding: 4px 10px; border-radius: 6px; font-size: 12px; font-weight: 700; word-break: break-all;">{token_puro}</code>
          </div>
        </div>

        <div style="background: #f8fafc; border-top: 1px solid #e2e8f0; padding: 14px 20px; text-align: center; color: #64748b; font-size: 12px;">
          <strong>Instituto Refletir</strong> • Educação que transforma o seu futuro 🌟<br>
          Em caso de dúvidas, responda a este e-mail ou fale com nosso atendimento.
        </div>
      </div>
    </div>
    """
    return _enviar_email_brevo(email_cliente, nome_cliente, "🎓 Bem-vindo(a) ao Instituto Refletir! Complete sua Matrícula", html)

def notificar_staff_cadastro_concluido(pre_matricula_id: int, aluno_nome: str):
    staff_email = st.secrets["brevo"]["staff_email"].strip()
    html = f"""
    <div style="background-color: #f1f5f9; padding: 24px 14px; font-family: 'Segoe UI', Arial, sans-serif;">
      <div style="max-width: 540px; margin: 0 auto; background: #ffffff; border-radius: 14px; overflow: hidden; border: 1px solid #e2e8f0; box-shadow: 0 6px 18px rgba(15, 23, 42, 0.06);">
        <div style="background: linear-gradient(90deg, #10b981 0%, #059669 100%); padding: 18px 22px; color: #ffffff;">
          <h2 style="margin: 0; font-size: 18px; font-weight: 800;">✅ Nova Ficha Pronta para Validação de RA</h2>
        </div>
        <div style="padding: 22px; color: #1e293b; font-size: 14px; line-height: 1.6;">
          <p style="margin-top: 0;">O cliente concluiu o preenchimento cadastral no Portal de Autoatendimento:</p>
          <div style="background: #ecfdf5; border: 1px solid #6ee7b7; border-radius: 10px; padding: 12px 16px; margin: 14px 0;">
            <div><strong>Protocolo Pré-Matrícula:</strong> #{pre_matricula_id}</div>
            <div><strong>Aluno(a):</strong> {aluno_nome}</div>
          </div>
          <p style="margin-bottom: 0; color: #475569;">Acesse o sistema na aba <strong>✅ Fila Validação RA</strong> para conferir os dados, vincular o professor e emitir o RA oficial.</p>
        </div>
      </div>
    </div>
    """
    return _enviar_email_brevo(staff_email, "Secretaria Instituto Refletir", f"✅ Ficha Concluída: {aluno_nome} (#{pre_matricula_id})", html)
