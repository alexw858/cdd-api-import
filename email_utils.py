import smtplib
import os
from email.message import EmailMessage
# from config import logger, SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD #TESTING
# from config import logger, SMTP_HOST, SMTP_PORT, SMTP_FROM
from config import logger, RELAY_HOST, RELAY_PORT, RELAY_FROM, FALLBACK_SMTP_HOST, FALLBACK_SMTP_PORT, FALLBACK_SMTP_USER, FALLBACK_SMTP_PASSWORD, FALLBACK_SMTP_FROM

# #replace any existing "From" header so the message never ends up with duplicates
# #(the same message object is reused if the relay fails and the fallback is tried)
# def _set_from(msg, address):
#     del msg["From"]
#     msg["From"] = address

"""
Builds a fresh message for one send attempt.  The log file is read here, 
at attempt time, so the attachment includes everything logged so far 
(including any earlier failed attempts).
"""
def _build_message(to_address, subject, body, attachment_path, from_address):

    msg = EmailMessage()
    msg["From"] = from_address
    msg["To"] = to_address
    msg["Subject"] = subject
    msg.set_content(body)

    if attachment_path and os.path.exists(attachment_path):
        with open(attachment_path, "rb") as f:
            msg.add_attachment(
                f.read(), 
                maintype="text", 
                subtype="plain", 
                filename=os.path.basename(attachment_path), 
            )
    return msg

#Internal SMTP relay; trusted by network location, no login or TLS
def _send_via_relay(msg):
    # _set_from(msg=msg, address=RELAY_FROM)
    with smtplib.SMTP(RELAY_HOST, RELAY_PORT, timeout=30) as server:
        server.send_message(msg=msg)

#Fallback SMTP account (any provider): requires login
def _send_via_fallback(msg):
    # _set_from(msg=msg, address=FALLBACK_SMTP_FROM)
    if FALLBACK_SMTP_FROM != 465:
        #standard connect, then upgrade to TLS
        with smtplib.SMTP(FALLBACK_SMTP_HOST, FALLBACK_SMTP_PORT, timeout=30) as server:
            server.starttls()
            server.login(FALLBACK_SMTP_USER, FALLBACK_SMTP_PASSWORD)
            server.send_message(msg=msg)
    else:
        # port 465: encrypted from the first byte
        with smtplib.SMTP_SSL(FALLBACK_SMTP_HOST, FALLBACK_SMTP_PORT, timeout=30) as server:
            server.login(FALLBACK_SMTP_USER, FALLBACK_SMTP_PASSWORD)
            server.send_message(msg=msg)

#Returns configured send methods in priority order: relay first, fallback second
def _available_methods():
    methods = []
    if RELAY_HOST and RELAY_FROM:
        # methods.append(("internal relay", _send_via_relay))
        methods.append(("internal relay", RELAY_FROM, _send_via_relay))
    if FALLBACK_SMTP_HOST and FALLBACK_SMTP_USER and FALLBACK_SMTP_PASSWORD:
        # methods.append(("fallback SMTP", _send_via_fallback))
        methods.append(("fallback SMTP", FALLBACK_SMTP_FROM, _send_via_fallback))
    return methods


def send_status_email(to_address, subject, body, attachment_path=None):
    # msg = EmailMessage()
    # # msg["From"] = SMTP_USER #TESTING
    # # msg["From"] = SMTP_FROM
    # msg["To"] = to_address
    # msg["Subject"] = subject
    # msg.set_content(body)

    # if attachment_path and os.path.exists(attachment_path):
    #     with open(attachment_path, "rb") as f:
    #         file_data = f.read()
    #         file_name = os.path.basename(attachment_path)
    #     msg.add_attachment(
    #         file_data, 
    #         maintype="text", 
    #         subtype="plain", 
    #         filename = file_name
    #     )

    methods = _available_methods()
    if not methods:
        logger.error("No email method configured; status email not sent")
        return False
    
    
    # try:
    #     with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
    #         server.starttls() #TESTING
    #         server.login(SMTP_USER, SMTP_PASSWORD) #TESTING
    #         server.send_message(msg)
    #     logger.info(f"Status email sent to: {to_address}")
    # except Exception as e:
    #     logger.error(f"Failed to send status email: {e}")

    # for name, send in methods:
    for name, from_address, send in methods:
        try:
            logger.info(f"Attempting to send status email to {to_address} via {name}")
            msg = _build_message(to_address=to_address, subject=subject, body=body, attachment_path=attachment_path, from_address=from_address)
            send(msg)
            logger.info(f"Status email sent to {to_address} via {name}")
            return True
        except Exception as e:
            logger.warning(f"Sending via {name} failed: {e}")

    logger.error(f"All email methods failed for {to_address}")
    return False