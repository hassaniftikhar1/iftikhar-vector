"""Optional outbound paper messages. No incoming commands or article text."""
import os, ssl, smtplib, json
from email.message import EmailMessage
from .feeds import request

def deliver(text):
    errors=[]
    if os.getenv('QUANTH_TELEGRAM')=='1':
        try:
            token=os.environ['TELEGRAM_BOT_TOKEN']
            body=json.dumps(dict(chat_id=os.environ['TELEGRAM_CHAT_ID'],text=text)).encode()
            if not json.loads(request('https://api.telegram.org/bot'+token+'/sendMessage',
                                      {'Content-Type':'application/json'},body))['ok']:
                errors.append('Telegram')
        except Exception:
            errors.append('Telegram')
    if os.getenv('QUANTH_EMAIL')=='1':
        try:
            msg=EmailMessage()
            msg['Subject']='QUANTH • paper monitor'
            msg['From']=os.environ['SMTP_FROM']
            msg['To']=os.environ['SMTP_TO']
            msg.set_content(text)
            with smtplib.SMTP_SSL(os.environ['SMTP_HOST'],465,context=ssl.create_default_context(),timeout=15) as mail:
                mail.login(os.environ['SMTP_USER'],os.environ['SMTP_PASSWORD'])
                mail.send_message(msg)
        except Exception:
            errors.append('Email')
    return errors
