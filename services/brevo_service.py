import streamlit as st
import sib_api_v3_sdk

def _get_brevo_client():
    configuration = sib_api_v3_sdk.Configuration()
    configuration.api_key['api-key'] = st.secrets["brevo"]["api_key"]
    return sib_api_v3_sdk.TransactionalEmailsApi(sib_api_v3_sdk.ApiClient(configuration))

def enviar_link_cliente(email_destino: str, nome_destino: str, link_portal: str, token_puro: str, cursos: list[dict] = None, condicoes: str = ""):
    api_instance = _get_brevo_client()
    sender = {"name": st.secrets["brevo"]["sender_name"], "email": st.secrets["brevo"]["sender_email"]}
    to = [{"email": email_destino, "name": nome_destino}]
    
    itens_cursos_html = ""
    if cursos:
        for c in cursos:
            dia_txt = c.get("dia_completo", c["dia"])
            itens_cursos_html += f"<li style='margin-bottom:6px;'><strong>{c['nome']} ({c['curso']})</strong> — {dia_txt} das {c['inicio']} às {c['fim']}</li>"
    
    bloco_cursos = f"""
    <div style="background:#f8fafc;border-left:4px solid #0056B3;padding:12px 16px;margin:16px 0;border-radius:4px;">
        <p style="margin:0 0 8px 0;font-weight:bold;color:#1e293b;">📚 Cursos e Horários Pré-Selecionados:</p>
        <ul style="margin:0;padding-left:20px;color:#334155;">{itens_cursos_html}</ul>
        {f'<p style="margin:10px 0 0 0;font-size:13px;color:#475569;"><strong>Condições:</strong> {condicoes}</p>' if condicoes else ''}
    </div>
    """ if itens_cursos_html else ""

    html_content = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;border:1px solid #e2e8f0;border-radius:8px;overflow:hidden;">
        <div style="background:#0056B3;color:#ffffff;padding:20px;text-align:center;">
            <h2 style="margin:0;">🎓 Instituto Refletir</h2>
            <p style="margin:4px 0 0 0;font-size:14px;opacity:0.9;">Confirmação de Pré-Matrícula</p>
        </div>
        <div style="padding:24px;color:#1e293b;line-height:1.5;">
            <p>Olá, <strong>{nome_destino}</strong>!</p>
            <p>Sua pré-matrícula foi iniciada com sucesso. Confira abaixo os detalhes selecionados:</p>
            {bloco_cursos}
            <p>Para concluir seu cadastro (você poderá confirmar ou ajustar os cursos desejados na tela), acesse o portal seguro abaixo. <strong>Este link é de uso único e expira em 3 horas:</strong></p>
            <div style="text-align:center;margin:24px 0;">
                <a href="{link_portal}" style="background:#0056B3;color:#ffffff;padding:12px 24px;text-decoration:none;border-radius:6px;font-weight:bold;display:inline-block;">Completar Minha Matrícula</a>
            </div>
            <p style="font-size:12px;color:#64748b;">Caso precise informar o código manualmente, seu token de acesso é: <code style="background:#f1f5f9;padding:2px 6px;border-radius:4px;">{token_puro}</code></p>
        </div>
    </div>
    """
    
    send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
        to=to,
        sender=sender,
        subject="Complete sua Matrícula - Instituto Refletir (Link válido por 3h)",
        html_content=html_content
    )
    return api_instance.send_transac_email(send_smtp_email)

def notificar_staff_cadastro_concluido(pre_matricula_id: int, nome_aluno: str):
    api_instance = _get_brevo_client()
    sender = {"name": st.secrets["brevo"]["sender_name"], "email": st.secrets["brevo"]["sender_email"]}
    to = [{"email": st.secrets["brevo"]["staff_email"], "name": "Secretaria / Staff"}]
    
    html_content = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;border:1px solid #e2e8f0;border-radius:8px;padding:20px;">
        <h3 style="color:#0056B3;margin-top:0;">✅ Nova Pré-Matrícula Preenchida pelo Cliente!</h3>
        <p>O cliente <strong>{nome_aluno}</strong> (Pré-Matrícula #{pre_matricula_id}) finalizou o preenchimento dos dados no portal.</p>
        <p>Acesse o painel administrativo na aba <strong>Validação RA</strong> para atribuir professor, turma e gerar o RA.</p>
    </div>
    """
    
    send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
        to=to,
        sender=sender,
        subject=f"[Ação Necessária] Validar Matrícula #{pre_matricula_id} - {nome_aluno}",
        html_content=html_content
    )
    return api_instance.send_transac_email(send_smtp_email)
