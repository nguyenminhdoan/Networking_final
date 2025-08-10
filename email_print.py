import smtplib
import time


SMTP_SERVER = 'smtp.gmail.com'  #Identify SMTP Server
PORT = 587  #SMTP TLS Port
EMAIL_ACC = 'youremail@gmail.com'  # Your Gmail
PASSWORD = 'orrn ataq xbce ....'  # Your Gmail App Password


RECPT_EMAIL = 'youremail@gmail.com'    # Your email to receive alerts 

def create_timeout_message():
    return f"""\
From: {EMAIL_ACC}
To: {RECPT_EMAIL}
Subject: DATA TIMEOUT ALERT - Subscriber Error

DATA TIMEOUT ALERT

A timeout error has occurred on the current MQTT topic subscription.

Details:
- Issue: No data received for 5+ seconds
- Status: Data transmission interrupted
- Action: Waiting for data to resume
- Time: {time.strftime('%Y-%m-%d %H:%M:%S')}

Please check:
1. Publisher connection status
2. MQTT broker availability
3. Network connectivity
4. Sensor hardware status

This is an automated alert from the Environmental Data Monitor.
"""

def create_connection_error_message(error_details):
    return f"""\
From: {EMAIL_ACC}
To: {RECPT_EMAIL}
Subject: CONNECTION ERROR - Subscriber Alert

CONNECTION ERROR ALERT

A connection error has occurred with the MQTT subscriber.

Error Details:
{error_details}

Time: {time.strftime('%Y-%m-%d %H:%M:%S')}

Please investigate the connection issue immediately.

This is an automated alert from the Environmental Data Monitor.
"""

def error_check_email():
    """Send timeout alert email"""
    message = create_timeout_message()
    try:
        with smtplib.SMTP(SMTP_SERVER, PORT) as smtp:
            smtp.starttls()
            smtp.login(EMAIL_ACC, PASSWORD)
            smtp.sendmail(EMAIL_ACC, RECPT_EMAIL, message)
        print('Timeout alert email sent successfully')
    except Exception as e:
        print(f'Error sending timeout email: {e}')

def send_connection_error_email(error_details):
    """Send connection error alert email"""
    message = create_connection_error_message(error_details)
    try:
        with smtplib.SMTP(SMTP_SERVER, PORT) as smtp:
            smtp.starttls()
            smtp.login(EMAIL_ACC, PASSWORD)
            smtp.sendmail(EMAIL_ACC, RECPT_EMAIL, message)
        print('Connection error email sent successfully')
    except Exception as e:
        print(f'Error sending connection error email: {e}')

def send_recovery_email(recovery_time):
    """Send recovery notification email"""
    message = f"""\
From: {EMAIL_ACC}
To: {RECPT_EMAIL}
Subject: RECOVERY NOTIFICATION - Data Stream Restored

DATA STREAM RECOVERY

Good news! The data stream has been restored.

Recovery Details:
- Recovery Time: {recovery_time}
- Status: Data transmission resumed
- Duration of Outage: Approximately {recovery_time}

The Environmental Data Monitor is now receiving data normally.

This is an automated notification from the Environmental Data Monitor.
"""
    try:
        with smtplib.SMTP(SMTP_SERVER, PORT) as smtp:
            smtp.starttls()
            smtp.login(EMAIL_ACC, PASSWORD)
            smtp.sendmail(EMAIL_ACC, RECPT_EMAIL, message)
        print('Recovery notification email sent successfully')
    except Exception as e:
        print(f'Error sending recovery email: {e}')

