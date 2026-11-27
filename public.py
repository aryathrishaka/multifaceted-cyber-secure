import hashlib
import hmac
import os
import secrets
import smtplib
import ssl
from email.message import EmailMessage

from flask import Blueprint, abort, current_app, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database import create_account, insert, select, update

public = Blueprint("public", __name__)


@public.route("/")
def home():
    return render_template("home.html")


@public.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        rows = select("SELECT * FROM login WHERE username=%s", (request.form["uname"],))
        if rows and check_password_hash(rows[0]["password"], request.form["password"]):
            account = rows[0]
            role = account["usertype"]
            session.clear()
            if role == "staff":
                profile = select("SELECT cyberteam_id FROM cyber_team WHERE login_id=%s", (account["login_id"],))
                if not profile:
                    abort(403)
                session.update(profile[0])
            elif role == "user":
                profile = select("SELECT user_id FROM user WHERE login_id=%s", (account["login_id"],))
                if not profile:
                    abort(403)
                session.update(profile[0])
            elif role != "admin":
                abort(403)
            session.update(login_id=account["login_id"], role=role)
            return redirect(url_for(f"{role}.{role}_home"))
    return render_template("login.html")


@public.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("public.login"))


@public.route("/user_registration", methods=["GET", "POST"])
def user_registration():
    if request.method == "POST":
        form = request.form
        account_id = create_account(form["uname"], form["password"], "user")
        insert("INSERT INTO user VALUES (NULL,%s,%s,%s,%s,%s,%s)",
               (account_id, form["fname"], form["lname"], form["place"], form["phone"], form["email"]))
        return redirect(url_for("public.login"))
    return render_template("user_registration.html")


def otp_digest(nonce, code):
    return hmac.new(current_app.secret_key.encode(), (nonce + code).encode(), hashlib.sha256).hexdigest()


@public.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        if not all(os.environ.get(key) for key in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD")):
            return "Password recovery is unavailable.", 503
        email = request.form["email"]
        rows = select("SELECT login_id FROM user WHERE email=%s", (email,))
        session.pop("reset_nonce", None)
        nonce = secrets.token_hex(32)
        if rows:
            account = rows[0]["login_id"]
            code = f"{secrets.randbelow(1000000):06d}"
            update("DELETE FROM password_reset WHERE expires <= UTC_TIMESTAMP() OR login_id=%s", (account,))
            insert("INSERT INTO password_reset VALUES (%s,%s,%s,UTC_TIMESTAMP()+INTERVAL 10 MINUTE,0,0)",
                   (nonce, account, otp_digest(nonce, code)))
            message = EmailMessage()
            message["From"] = os.environ["SMTP_USER"]
            message["To"] = email
            message["Subject"] = "Password reset verification"
            message.set_content(f"Your verification code is {code}. It expires in ten minutes.")
            try:
                with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.getenv("SMTP_PORT", "587")), timeout=10) as server:
                    server.starttls(context=ssl.create_default_context())
                    server.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
                    server.send_message(message)
            except (OSError, smtplib.SMTPException):
                return "Password recovery is unavailable.", 503
        session["reset_nonce"] = nonce
        return redirect(url_for("public.verify_otp"))
    return render_template("forgot_password.html")


@public.route("/verify_otp", methods=["GET", "POST"])
def verify_otp():
    if request.method == "POST":
        nonce = session.get("reset_nonce", "")
        rows = select("SELECT digest FROM password_reset WHERE nonce=%s AND expires>UTC_TIMESTAMP() "
                      "AND attempts<5 AND verified=0 FOR UPDATE", (nonce,))
        if rows:
            valid = hmac.compare_digest(rows[0]["digest"], otp_digest(nonce, request.form["otp"]))
            update("UPDATE password_reset SET attempts=attempts+1, verified=%s WHERE nonce=%s", (valid, nonce))
            if valid:
                return redirect(url_for("public.reset_password"))
        return render_template("verify_otp.html", invalid=True)
    return render_template("verify_otp.html")


@public.route("/reset_password", methods=["GET", "POST"])
def reset_password():
    nonce = session.get("reset_nonce", "")
    rows = select("SELECT login_id FROM password_reset WHERE nonce=%s AND verified=1 "
                  "AND expires>UTC_TIMESTAMP() FOR UPDATE", (nonce,))
    if not rows:
        abort(403)
    if request.method == "POST":
        update("UPDATE login SET password=%s WHERE login_id=%s",
               (generate_password_hash(request.form["new_password"]), rows[0]["login_id"]))
        update("DELETE FROM password_reset WHERE nonce=%s", (nonce,))
        session.clear()
        return redirect(url_for("public.login"))
    return render_template("reset_password.html")
