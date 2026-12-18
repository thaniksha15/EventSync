import os
from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, send_file, jsonify
)
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from io import BytesIO, StringIO
import qrcode
import csv


app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "eventsync-local-dev-key"
)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///eventsync.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

QR_EXPIRY_SECONDS = 300

serializer = URLSafeTimedSerializer(app.config["SECRET_KEY"])


# =========================
# DATABASE MODELS
# =========================

class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    venue = db.Column(db.String(150))
    event_date = db.Column(db.DateTime)
    capacity = db.Column(db.Integer, default=100)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    participants = db.relationship(
        "Participant",
        backref="event",
        lazy=True
    )


class Participant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)

    event_id = db.Column(
        db.Integer,
        db.ForeignKey("event.id"),
        nullable=False
    )


class CheckIn(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    participant_id = db.Column(
        db.Integer,
        db.ForeignKey("participant.id"),
        nullable=False
    )

    checked_in_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    method = db.Column(
        db.String(20),
        nullable=False,
        default="Unknown"
    )

    participant = db.relationship(
        "Participant",
        backref="checkins"
    )


# =========================
# CREATE EVENT
# =========================

@app.route("/create-event", methods=["POST"])
def create_event():

    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    venue = request.form.get("venue", "").strip()
    event_date = request.form.get("event_date", "")
    capacity = request.form.get("capacity", "100")

    try:
        if not title or not event_date:
            raise ValueError

        capacity = int(capacity)

        if capacity < 1:
            raise ValueError

        event = Event(
            title=title,
            description=description,
            venue=venue,
            event_date=datetime.strptime(
                event_date, "%Y-%m-%dT%H:%M"
            ),
            capacity=capacity
        )

        db.session.add(event)
        db.session.commit()

        flash("Event created successfully!", "success")

    except (ValueError, TypeError):
        db.session.rollback()
        flash("Please enter valid event details.", "error")

    return redirect(url_for("home"))


# =========================
# REGISTER PARTICIPANT
# =========================

@app.route("/register-participant", methods=["POST"])
def register_participant():

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    event_id = request.form.get("event_id", "")

    if not name or not email or not event_id:
        flash("Please fill all participant details.", "error")
        return redirect(url_for("home"))

    try:
        event_id = int(event_id)
    except ValueError:
        flash("Please select a valid event.", "error")
        return redirect(url_for("home"))

    event = db.session.get(Event, event_id)

    if event is None:
        flash("Selected event does not exist.", "error")
        return redirect(url_for("home"))

    existing = Participant.query.filter(
        db.func.lower(Participant.email) == email,
        Participant.event_id == event_id
    ).first()

    if existing:
        flash("This email is already registered for this event.", "error")
        return redirect(url_for("home"))

    registered_count = Participant.query.filter_by(
        event_id=event_id
    ).count()

    if registered_count >= event.capacity:
        flash("Sorry! This event is fully booked.", "error")
        return redirect(url_for("home"))

    participant = Participant(
        name=name,
        email=email,
        event_id=event_id
    )

    db.session.add(participant)
    db.session.commit()

    flash("Participant registered successfully!", "success")

    return redirect(url_for("home"))


# =========================
# MANUAL CHECK-IN
# =========================

@app.route("/check-in/<int:participant_id>", methods=["POST"])
def check_in(participant_id):

    participant = db.session.get(Participant, participant_id)

    if participant is None:
        flash("Participant not found.", "error")
        return redirect(url_for("home"))

    existing_checkin = CheckIn.query.filter_by(
        participant_id=participant_id
    ).first()

    if existing_checkin:
        flash("This participant is already checked in!", "error")
        return redirect(url_for("home"))

    new_checkin = CheckIn(
        participant_id=participant_id,
        method="Manual"
    )

    db.session.add(new_checkin)
    db.session.commit()

    flash(
        participant.name + " checked in successfully!",
        "success"
    )

    return redirect(url_for("home"))


# =========================
# GENERATE QR CODE
# =========================

@app.route("/participant-qr/<int:participant_id>")
def participant_qr(participant_id):

    participant = db.session.get(Participant, participant_id)

    if participant is None:
        return "Participant not found.", 404

    existing_checkin = CheckIn.query.filter_by(
        participant_id=participant_id
    ).first()

    if existing_checkin:
        return "This participant is already checked in.", 400

    token = serializer.dumps({
        "participant_id": participant_id
    })

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4
    )

    qr.add_data(token)
    qr.make(fit=True)

    image = qr.make_image(
        fill_color="#30204F",
        back_color="white"
    )

    image_buffer = BytesIO()
    image.save(image_buffer, format="PNG")
    image_buffer.seek(0)

    return send_file(
        image_buffer,
        mimetype="image/png",
        download_name="EventSync_QR.png"
    )


# =========================
# QR SCANNER PAGE
# =========================

@app.route("/scan")
def scan_qr():
    return render_template("scanner.html")


# =========================
# VERIFY QR AND CHECK IN
# =========================

@app.route("/api/qr-check-in", methods=["POST"])
def qr_check_in():

    data = request.get_json(silent=True) or {}
    token = data.get("token", "")

    if not token:
        return jsonify({
            "success": False,
            "message": "Invalid QR code."
        }), 400

    try:
        token_data = serializer.loads(
            token,
            max_age=QR_EXPIRY_SECONDS
        )

    except SignatureExpired:
        return jsonify({
            "success": False,
            "message": "QR code expired. Please generate a new QR code."
        }), 400

    except BadSignature:
        return jsonify({
            "success": False,
            "message": "Invalid QR code."
        }), 400

    participant_id = token_data.get("participant_id")

    if not isinstance(participant_id, int):
        return jsonify({
            "success": False,
            "message": "Invalid QR code."
        }), 400

    participant = db.session.get(
        Participant,
        participant_id
    )

    if participant is None:
        return jsonify({
            "success": False,
            "message": "Participant not found."
        }), 404

    existing_checkin = CheckIn.query.filter_by(
        participant_id=participant_id
    ).first()

    if existing_checkin:
        return jsonify({
            "success": False,
            "message": "Participant already checked in!"
        }), 409

    new_checkin = CheckIn(
        participant_id=participant_id,
        method="QR"
    )

    db.session.add(new_checkin)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": participant.name + " checked in successfully!"
    })


# =========================
# ATTENDANCE HISTORY
# =========================

@app.route("/attendance-history")
def attendance_history():

    records = (
        CheckIn.query
        .join(Participant)
        .order_by(CheckIn.checked_in_at.desc())
        .all()
    )

    return render_template(
        "attendance_history.html",
        records=records
    )


# =========================
# EXPORT ATTENDANCE CSV
# =========================

@app.route("/export-attendance")
def export_attendance():

    event_id = request.args.get("event_id", type=int)

    query = (
        CheckIn.query
        .join(Participant)
        .join(Event)
    )

    if event_id:
        event = db.session.get(Event, event_id)

        if event is None:
            return "Event not found.", 404

        query = query.filter(
            Participant.event_id == event_id
        )

        filename = "EventSync_Event_Attendance_Report.csv"

    else:
        filename = "EventSync_All_Attendance_Report.csv"

    records = query.order_by(
        CheckIn.checked_in_at.desc()
    ).all()

    csv_text = StringIO()
    writer = csv.writer(csv_text)

    writer.writerow([
        "S.No",
        "Participant",
        "Email",
        "Event",
        "Method",
        "Date & Time",
        "Status"
    ])

    for index, record in enumerate(records, start=1):

        writer.writerow([
            index,
            record.participant.name,
            record.participant.email,
            record.participant.event.title,
            record.method,
            record.checked_in_at.strftime("%d %b %Y, %I:%M %p"),
            "Checked In"
        ])

    output = BytesIO()
    output.write(csv_text.getvalue().encode("utf-8-sig"))
    output.seek(0)

    return send_file(
        output,
        mimetype="text/csv",
        as_attachment=True,
        download_name=filename
    )


# =========================
# CLEAR ATTENDANCE DATA
# =========================

@app.route("/clear-attendance", methods=["POST"])
def clear_attendance():

    try:
        deleted_count = CheckIn.query.delete(
            synchronize_session=False
        )

        db.session.commit()

        flash(
            str(deleted_count) + " attendance records cleared successfully!",
            "success"
        )

    except Exception:
        db.session.rollback()

        flash(
            "Unable to clear attendance records.",
            "error"
        )

    return redirect(url_for("home"))


# =========================
# DASHBOARD
# =========================

@app.route("/")
def home():

    total_events = Event.query.count()
    total_participants = Participant.query.count()
    total_checkins = CheckIn.query.count()

    # FEATURE 1: ATTENDANCE PERCENTAGE

    attendance_percentage = (
        round((total_checkins / total_participants) * 100, 1)
        if total_participants > 0 else 0
    )

    # FEATURE 2: PARTICIPANT SEARCH

    search_query = request.args.get("search", "").strip()

    participants_query = Participant.query

    if search_query:
        search_pattern = "%" + search_query + "%"

        participants_query = participants_query.filter(
            db.or_(
                Participant.name.ilike(search_pattern),
                Participant.email.ilike(search_pattern)
            )
        )

    participants = participants_query.order_by(
        Participant.id.desc()
    ).all()

    events = Event.query.order_by(
        Event.created_at.desc()
    ).all()

    checked_in_ids = {
        checkin.participant_id
        for checkin in CheckIn.query.all()
    }

    return render_template(
        "dashboard.html",
        total_events=total_events,
        total_participants=total_participants,
        total_checkins=total_checkins,
        attendance_percentage=attendance_percentage,
        search_query=search_query,
        events=events,
        participants=participants,
        checked_in_ids=checked_in_ids
    )


# =========================
# DATABASE CREATION + MIGRATION
# =========================

with app.app_context():

    db.create_all()

    with db.engine.begin() as connection:

        columns = [
            row[1]
            for row in connection.exec_driver_sql(
                "PRAGMA table_info(check_in)"
            ).fetchall()
        ]

        if "method" not in columns:

            connection.exec_driver_sql(
                "ALTER TABLE check_in "
                "ADD COLUMN method VARCHAR(20) "
                "NOT NULL DEFAULT 'Unknown'"
            )


# =========================
# RUN APPLICATION
# =========================

if __name__ == "__main__":
    app.run(debug=True)
if __name__ == "__main__":
    app.run(debug=False)