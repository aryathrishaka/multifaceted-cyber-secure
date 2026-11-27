import os
import secrets

import click
from pathlib import Path
from flask import Flask, abort, redirect, request, send_from_directory, session, url_for
from mysql.connector import IntegrityError

from admin import admin
from database import close_connection, create_account, finish_request, select
from public import public
from staff import staff
from user import user

app = Flask(__name__)
app.config.update(SECRET_KEY=os.environ["SECRET_KEY"], MAX_CONTENT_LENGTH=8 * 1024 * 1024,
                  SESSION_COOKIE_SAMESITE="Lax")
if len(app.secret_key) < 32:
    raise RuntimeError("Set SECRET_KEY to a random value of at least 32 characters.")

for blueprint in (public, admin, staff, user):
    app.register_blueprint(blueprint)

app.after_request(finish_request)
app.teardown_appcontext(close_connection)


@app.before_request
def protect_routes():
    if request.blueprint in {"admin", "staff", "user"}:
        if "login_id" not in session:
            return redirect(url_for("public.login"))
        if not select("SELECT login_id FROM login WHERE login_id=%s AND usertype=%s",
                      (session["login_id"], session.get("role"))):
            session.clear()
            return redirect(url_for("public.login"))
        if session.get("role") != request.blueprint:
            abort(403)
    if request.method == "POST":
        expected = session.get("csrf")
        if not expected or not secrets.compare_digest(expected.encode(), request.form.get("csrf", "").encode()):
            abort(400)


@app.context_processor
def form_context():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(32)
    return {"csrf": session["csrf"]}


@app.errorhandler(IntegrityError)
def conflict(error):
    return "The record could not be saved. Check for an existing account.", 409


@app.get("/assessment-image/<int:image_id>")
def assessment_image(image_id):
    if "login_id" not in session or not select("SELECT login_id FROM login WHERE login_id=%s AND usertype=%s",
                                               (session["login_id"], session.get("role"))):
        abort(403)
    rows = select("SELECT user_id, images, outs FROM image WHERE images_id=%s", (image_id,))
    if not rows:
        abort(404)
    row = rows[0]
    role = session.get("role")
    allowed = (role == "admin" or (role == "staff" and row["outs"] == "Fake")
               or (role == "user" and row["user_id"] == session.get("user_id")))
    if not allowed:
        abort(404)
    response = send_from_directory(Path(app.instance_path) / "uploads", row["images"])
    response.headers["Cache-Control"] = "private, no-store"
    return response


@app.cli.command("create-admin")
@click.argument("username")
@click.password_option()
def create_admin(username, password):
    """Create the first administrator in the configured database."""
    from flask import g
    create_account(username, password, "admin")
    g.db.commit()


if __name__ == "__main__":
    app.run(port=5096)
