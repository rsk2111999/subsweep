import os
from flask import Flask, redirect, url_for, session, request, render_template, jsonify
from dotenv import load_dotenv
from auth import get_auth_url, exchange_code, refresh_credentials
from scanner import scan_subscriptions, perform_unsubscribe

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-in-prod")


@app.route("/")
def index():
    if "credentials" in session:
        return redirect(url_for("dashboard"))
    return render_template("index.html")


@app.route("/auth/login")
def login():
    auth_url, state = get_auth_url()
    session["oauth_state"] = state
    return redirect(auth_url)


@app.route("/auth/callback")
def callback():
    error = request.args.get("error")
    if error:
        return render_template("index.html", error=f"Authorization failed: {error}")

    code = request.args.get("code")
    state = request.args.get("state")

    if state != session.get("oauth_state"):
        return render_template("index.html", error="Invalid state. Please try again.")

    credentials = exchange_code(code)
    session["credentials"] = credentials
    return redirect(url_for("dashboard"))


@app.route("/dashboard")
def dashboard():
    if "credentials" not in session:
        return redirect(url_for("index"))
    return render_template("dashboard.html")


@app.route("/api/scan")
def scan():
    if "credentials" not in session:
        return jsonify({"error": "Not authenticated"}), 401

    credentials, updated = refresh_credentials(session["credentials"])
    if updated:
        session["credentials"] = credentials

    subscriptions = scan_subscriptions(credentials)
    session["subscriptions"] = subscriptions
    return jsonify({"subscriptions": subscriptions, "total": len(subscriptions)})


@app.route("/api/unsubscribe/<sub_id>", methods=["POST"])
def unsubscribe(sub_id):
    if "credentials" not in session:
        return jsonify({"error": "Not authenticated"}), 401

    subscriptions = session.get("subscriptions", [])
    sub = next((s for s in subscriptions if s["id"] == sub_id), None)
    if not sub:
        return jsonify({"error": "Subscription not found"}), 404

    credentials, updated = refresh_credentials(session["credentials"])
    if updated:
        session["credentials"] = credentials

    result = perform_unsubscribe(credentials, sub)
    return jsonify(result)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
