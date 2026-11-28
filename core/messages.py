from html import escape

from core.config import CONFIRMATION_TTL, FRONTEND_BASE_URL, RESET_CODE_TTL

LOGO_URL = f"{FRONTEND_BASE_URL}/assets/img/synapseai-logo.png"


def reset_code_message(code: str) -> tuple[str, str]:
    """Build the e-mail that carries a password reset code.

    Parameters
    ----------
    code : str
        Numeric code the student must type in the client.

    Returns
    -------
    tuple[str, str]
        Subject and plain-text body of the message.

    Example
    -------
    >>> subject, body = reset_code_message("123456")
    """
    minutes = int(RESET_CODE_TTL.total_seconds() // 60)
    subject = "Código para redefinir sua senha - pgl_auth"
    text = (
        "Olá,\n\n"
        "Recebemos um pedido para redefinir a senha da sua conta de acesso "
        "ao proxy de modelos da disciplina.\n\n"
        f"Seu código é: {code}\n\n"
        f"Ele vale por {minutes} minutos. Digite-o no cliente pgl_auth "
        "para escolher a nova senha.\n\n"
        "Se você não fez esse pedido, ignore esta mensagem. Sua senha "
        "atual continua valendo.\n"
    )
    return subject, text


def invitation_message(code: str) -> tuple[str, str]:
    """Build the e-mail that invites a student to create a password.

    Parameters
    ----------
    code : str
        Numeric code the student must type in the client.

    Returns
    -------
    tuple[str, str]
        Subject and plain-text body of the message.

    Example
    -------
    >>> subject, body = invitation_message("123456")
    """
    minutes = int(RESET_CODE_TTL.total_seconds() // 60)
    subject = "Crie sua senha de acesso - pgl_auth"
    text = (
        "Olá,\n\n"
        "Sua matrícula está ativa na disciplina e agora você pode criar a "
        "senha de acesso ao proxy de modelos de IA.\n\n"
        f"Seu código é: {code}\n\n"
        f"Ele vale por {minutes} minutos. Digite-o no cliente pgl_auth "
        "para criar sua senha.\n\n"
        "Se você não esperava esta mensagem, ignore-a.\n"
    )
    return subject, text


def registration_confirmation_message(link: str) -> tuple[str, str]:
    """Build the e-mail that asks a new student to confirm the registration.

    Parameters
    ----------
    link : str
        Confirmation link. It is valid for ``CONFIRMATION_TTL``.

    Returns
    -------
    tuple[str, str]
        Subject and plain-text body of the message.

    Example
    -------
    >>> subject, body = registration_confirmation_message("https://x/confirmar")
    """
    minutes = int(CONFIRMATION_TTL.total_seconds() // 60)
    subject = "Confirme seu cadastro - pgl_auth"
    text = (
        "Olá,\n\n"
        "Recebemos um pedido de cadastro para a sua matrícula no proxy de "
        "modelos de IA da disciplina. Para concluir, abra o link abaixo:\n\n"
        f"{link}\n\n"
        f"O link vale por {minutes} minutos. Depois disso, será preciso fazer "
        "o cadastro novamente.\n\n"
        "Se você não fez esse pedido, ignore esta mensagem. Nenhuma conta será "
        "criada sem a confirmação.\n"
    )
    return subject, text


def registration_confirmation_html(link: str) -> str:
    """Build the HTML version of the registration confirmation e-mail.

    The layout uses inline styles only, because many mail clients drop
    ``<style>`` blocks. The logo is loaded from the public frontend.

    Parameters
    ----------
    link : str
        Confirmation link. It is valid for ``CONFIRMATION_TTL``.

    Returns
    -------
    str
        Complete HTML document.

    Example
    -------
    >>> html = registration_confirmation_html("https://x/confirmar?token=t")
    """
    minutes = int(CONFIRMATION_TTL.total_seconds() // 60)
    safe_link = escape(link, quote=True)
    return f"""<!doctype html>
<html lang="en">
<body style="margin:0;padding:0;background:#f1f5f9;font-family:Arial,Helvetica,sans-serif;color:#0f172a;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f1f5f9;padding:24px 0;">
    <tr>
      <td align="center">
        <table role="presentation" width="560" cellpadding="0" cellspacing="0" style="max-width:560px;width:100%;background:#ffffff;border-radius:12px;overflow:hidden;">
          <tr>
            <td align="center" style="background:#0f172a;padding:24px;">
              <img src="{LOGO_URL}" alt="Synapse AI" width="160" style="display:block;border:0;outline:none;text-decoration:none;" />
            </td>
          </tr>
          <tr>
            <td style="padding:32px 32px 8px 32px;">
              <h1 style="margin:0 0 16px 0;font-size:22px;line-height:1.3;color:#0f172a;">Confirm your sign-up</h1>
              <p style="margin:0 0 16px 0;font-size:16px;line-height:1.6;">Hello,</p>
              <p style="margin:0 0 16px 0;font-size:16px;line-height:1.6;">
                We received a sign-up request for your registration number in the AI model proxy of the course.
                To finish, confirm your institutional e-mail by clicking the button below.
              </p>
            </td>
          </tr>
          <tr>
            <td align="center" style="padding:8px 32px 24px 32px;">
              <a href="{safe_link}" style="display:inline-block;background:#4f46e5;color:#ffffff;text-decoration:none;font-weight:bold;font-size:16px;padding:14px 28px;border-radius:8px;">Confirm my sign-up</a>
            </td>
          </tr>
          <tr>
            <td style="padding:0 32px 24px 32px;">
              <p style="margin:0 0 12px 0;font-size:14px;line-height:1.6;color:#334155;">
                <strong>This link expires in {minutes} minutes.</strong> After that, you will need to sign up again.
              </p>
              <p style="margin:0 0 12px 0;font-size:13px;line-height:1.6;color:#64748b;">
                If the button does not work, copy and paste this address into your browser:<br />
                <span style="word-break:break-all;color:#4f46e5;">{safe_link}</span>
              </p>
            </td>
          </tr>
          <tr>
            <td style="padding:16px 32px 28px 32px;border-top:1px solid #e2e8f0;">
              <p style="margin:0;font-size:12px;line-height:1.6;color:#64748b;">
                Did not request this? Ignore this e-mail. No account will be created without the confirmation.
              </p>
            </td>
          </tr>
        </table>
        <p style="font-size:12px;color:#94a3b8;margin:16px 0 0 0;">Synapse AI</p>
      </td>
    </tr>
  </table>
</body>
</html>
"""
