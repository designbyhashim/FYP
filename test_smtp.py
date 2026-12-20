
import os
import smtplib
import ssl

sender_email = os.getenv("GRADUPREDICT_EMAIL")
app_password = os.getenv("GRADUPREDICT_EMAIL_PASSWORD")

if not sender_email or not app_password:
    print("ERROR: Gmail environment variables are missing.")
    raise SystemExit

app_password = app_password.replace(" ", "")


def test_gmail(port):

    server = None

    try:

        print(f"\n========== TESTING PORT {port} ==========")

        if port == 465:

            server = smtplib.SMTP_SSL(
                "smtp.gmail.com",
                port,
                timeout=30,
                context=ssl.create_default_context()
            )

        else:

            server = smtplib.SMTP(
                "smtp.gmail.com",
                port,
                timeout=30
            )

            server.starttls(
                context=ssl.create_default_context()
            )

        print("Secure connection established.")

        # Explicitly request server capabilities
        response = server.ehlo()

        print("EHLO response:", response[0])
        print("Server capabilities:", server.esmtp_features)

        auth_methods = server.esmtp_features.get("auth")

        print("Available authentication methods:", auth_methods)

        if not auth_methods:

            print("ERROR: Gmail did not advertise SMTP authentication.")
            return

        print("Attempting Gmail authentication...")

        server.login(
            sender_email,
            app_password
        )

        print("SUCCESS: Gmail authentication completed!")

    except Exception as error:

        print("ERROR TYPE:", type(error).__name__)
        print("ERROR DETAILS:", repr(error))

    finally:

        if server is not None:

            try:
                server.quit()
            except Exception:
                pass


test_gmail(465)
test_gmail(587)
