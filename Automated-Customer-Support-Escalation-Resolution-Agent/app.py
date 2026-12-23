import csv
import io
import os
from functools import wraps
from flask import Flask, Response, flash, redirect, render_template, request, session, url_for
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from werkzeug.security import check_password_hash, generate_password_hash

from ai_engine import analyze_sentiment, detect_intent, generate_auto_response, predict_priority, suggest_solution, ai_chat_reply
from database import init_db, execute
from escalation import should_escalate
from models import (
    add_chat,
    add_escalation,
    agents,
    all_complaints,
    analytics,
    create_complaint,
    create_user,
    get_admin,
    get_chats,
    get_complaint,
    get_user_by_email,
    get_user_complaints,
    update_complaint_status,
)

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-change-in-production")
init_db(seed=True)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login first.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "admin_id" not in session:
            flash("Admin login required.", "warning")
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        flash("Thanks. The demo contact message was received.", "success")
        return redirect(url_for("contact"))
    return render_template("contact.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 6:
            flash("Enter a name, valid email, and password with at least 6 characters.", "danger")
        elif get_user_by_email(email):
            flash("Email already registered.", "danger")
        else:
            create_user(name, email, generate_password_hash(password))
            flash("Registration successful. Please login.", "success")
            return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = get_user_by_email(request.form.get("email", "").strip().lower())
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("dashboard"))
        flash("Invalid customer credentials.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("home"))


@app.route("/dashboard")
@login_required
def dashboard():
    complaints = get_user_complaints(session["user_id"])
    return render_template("dashboard.html", complaints=complaints)


@app.route("/complaint/new", methods=["GET", "POST"])
@login_required
def complaint_form():
    if request.method == "POST":
        category = request.form.get("category", "General")
        priority = request.form.get("priority", "Medium")
        subject = request.form.get("subject", "").strip()
        description = request.form.get("description", "").strip()
        if len(subject) < 5 or len(description) < 15:
            flash("Subject and description are too short for useful support analysis.", "danger")
            return render_template("complaint_form.html")

        intent = detect_intent(description, category)
        sentiment = analyze_sentiment(description)
        ai_priority = predict_priority(description, priority)
        auto_response = generate_auto_response(subject, description, intent, ai_priority)
        solution = suggest_solution(intent, category)
        escalate, reason = should_escalate(description, sentiment, ai_priority, 0)
        complaint = create_complaint(
            {
                "user_id": session["user_id"],
                "category": category,
                "subject": subject,
                "description": description,
                "intent": intent,
                "sentiment": sentiment,
                "priority": priority,
                "ai_priority": ai_priority,
                "status": "Escalated" if escalate else "Open",
                "auto_response": auto_response,
                "suggested_solution": solution,
            }
        )
        add_chat(complaint["id"], "customer", description)
        add_chat(complaint["id"], "ai", auto_response)
        if escalate:
            add_escalation(complaint["id"], reason)
        flash(f"Complaint {complaint['complaint_id']} submitted successfully.", "success")
        return redirect(url_for("ai_chat", complaint_id=complaint["id"]))
    return render_template("complaint_form.html")


@app.route("/chat/<int:complaint_id>", methods=["GET", "POST"])
@login_required
def ai_chat(complaint_id):
    complaint = get_complaint(complaint_id)
    if not complaint or complaint["user_id"] != session["user_id"]:
        flash("Complaint not found.", "danger")
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        message = request.form.get("message", "").strip()
        if message:
            add_chat(complaint_id, "customer", message)
            result = ai_chat_reply(message, complaint)
            add_chat(complaint_id, "ai", result["response"])
            new_count = complaint["ai_reply_count"] + 1
            escalated, reason = should_escalate(message, result["sentiment"], result["priority"], new_count)
            status = "Escalated" if escalated else complaint["status"]
            execute(
                """
                UPDATE complaints
                SET ai_reply_count=?, sentiment=?, ai_priority=?, intent=?, suggested_solution=?, status=?, updated_at=datetime('now')
                WHERE id=?
                """,
                (new_count, result["sentiment"], result["priority"], result["intent"], result["solution"], status, complaint_id),
            )
            if escalated:
                add_escalation(complaint_id, reason)
            return redirect(url_for("ai_chat", complaint_id=complaint_id))
    return render_template("ai_chat.html", complaint=get_complaint(complaint_id), chats=get_chats(complaint_id))


@app.route("/history")
@login_required
def history():
    return render_template("history.html", complaints=get_user_complaints(session["user_id"]))


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        admin = get_admin(request.form.get("username", "").strip())
        if admin and check_password_hash(admin["password_hash"], request.form.get("password", "")):
            session.clear()
            session["admin_id"] = admin["id"]
            session["admin_name"] = admin["username"]
            return redirect(url_for("admin_dashboard"))
        flash("Invalid admin credentials.", "danger")
    return render_template("admin_login.html")


@app.route("/admin")
@admin_required
def admin_dashboard():
    return render_template(
        "admin_dashboard.html",
        complaints=all_complaints(request.args.get("status"), request.args.get("search")),
        agents=agents(),
        selected_status=request.args.get("status", ""),
        search=request.args.get("search", ""),
    )


@app.route("/admin/complaint/<int:complaint_id>/update", methods=["POST"])
@admin_required
def admin_update_complaint(complaint_id):
    status = request.form.get("status", "In Progress")
    agent_id = request.form.get("agent_id") or None
    update_complaint_status(complaint_id, status, agent_id)
    flash("Complaint updated.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/analytics")
@admin_required
def analytics_page():
    return render_template("analytics.html", data=analytics())


@app.route("/admin/reports.csv")
@admin_required
def export_csv():
    rows = all_complaints()
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["Complaint ID", "Customer", "Email", "Category", "Priority", "Status", "Sentiment", "Agent"])
    for row in rows:
        writer.writerow([row["complaint_id"], row["customer_name"], row["customer_email"], row["category"], row["ai_priority"], row["status"], row["sentiment"], row["agent_name"] or "Unassigned"])
    return Response(buffer.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=complaints_report.csv"})


@app.route("/admin/reports.pdf")
@admin_required
def export_pdf():
    rows = all_complaints()
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    pdf.setTitle("Complaint Report")
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(40, 750, "Automated Support Complaint Report")
    y = 720
    pdf.setFont("Helvetica", 9)
    for row in rows:
        line = f"{row['complaint_id']} | {row['customer_name']} | {row['category']} | {row['ai_priority']} | {row['status']}"
        pdf.drawString(40, y, line[:110])
        y -= 18
        if y < 50:
            pdf.showPage()
            y = 750
            pdf.setFont("Helvetica", 9)
    pdf.save()
    buffer.seek(0)
    return Response(buffer.read(), mimetype="application/pdf", headers={"Content-Disposition": "attachment; filename=complaints_report.pdf"})


if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
