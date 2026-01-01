from flask import Flask, render_template, request, redirect, session, jsonify, flash, send_file, url_for
import mysql.connector
import cv2
import numpy as np
import base64
from datetime import datetime, date, timedelta
import face_recognition
from PIL import Image
import io
import openpyxl
from openpyxl.styles import Font
from io import BytesIO

app = Flask(__name__)
app.secret_key = "secret123"

# ---------------- Database Connection ----------------
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="kishore@mandapati",
        database="attendance_db"
    )

# ---------------- Setup Database ----------------
def setup_database():
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="kishore@mandapati"
    )
    cursor = db.cursor()
    cursor.execute("CREATE DATABASE IF NOT EXISTS attendance_db")
    db.commit()
    db.close()

    db = get_connection()
    cursor = db.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INT AUTO_INCREMENT PRIMARY KEY,
        full_name VARCHAR(100),
        register_number VARCHAR(50) UNIQUE,
        username VARCHAR(50) UNIQUE,
        password VARCHAR(100),
        role ENUM('admin','student') NOT NULL,
        face_image LONGBLOB
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT,
        timestamp DATETIME,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)

    # create a default admin if not exist
    try:
        cursor.execute("SELECT id FROM users WHERE username=%s", ("admin",))
        if cursor.fetchone() is None:
            cursor.execute("""INSERT INTO users (full_name, username, password, role)
                              VALUES (%s, %s, %s, %s)""",
                           ("Admin User", "admin", "admin123", "admin"))
            db.commit()
    except Exception:
        pass

    db.close()

setup_database()

# ---------------- Image helpers ----------------
def decode_base64_to_rgb(base64_string):
    """Convert base64 data URL or plain base64 string to RGB numpy array"""
    try:
        if not base64_string:
            return None
        if 'base64,' in base64_string:
            base64_string = base64_string.split('base64,')[1]
        image_bytes = base64.b64decode(base64_string)
        pil_image = Image.open(io.BytesIO(image_bytes))
        if pil_image.mode != 'RGB':
            pil_image = pil_image.convert('RGB')
        rgb_array = np.array(pil_image, dtype=np.uint8)
        return rgb_array
    except Exception as e:
        print("Decode Error:", e)
        return None

def detect_and_encode_face(rgb_image):
    """
    Detect and return a single face encoding from an RGB numpy image.
    Returns (True, encoding) on success, (False, error_msg) on failure.
    """
    try:
        if rgb_image is None:
            return False, "Image is None"

        # Ensure correct shape and dtype
        if len(rgb_image.shape) != 3 or rgb_image.shape[2] != 3:
            return False, f"Invalid shape: {rgb_image.shape}"
        if rgb_image.dtype != np.uint8:
            # convert
            rgb_image = rgb_image.astype(np.uint8)

        face_locations = face_recognition.face_locations(rgb_image, model="hog")
        if len(face_locations) == 0:
            return False, "No face detected"
        if len(face_locations) > 1:
            # If stored image has multiple faces, try pick the largest face, but return error to be safe
            return False, "Multiple faces detected in reference image"

        encodings = face_recognition.face_encodings(rgb_image, face_locations)
        if len(encodings) == 0:
            return False, "Encoding failed"

        return True, encodings[0]
    except Exception as e:
        print("Face detect error:", e)
        return False, str(e)

def detect_and_encode_multiple_faces(rgb_image):
    """Detect all faces and return their encodings."""
    try:
        if rgb_image is None:
            return False, "Image is None"

        face_locations = face_recognition.face_locations(rgb_image, model="hog")

        if len(face_locations) == 0:
            return False, "No faces detected"

        encodings = face_recognition.face_encodings(rgb_image, face_locations)

        results = []
        for loc, enc in zip(face_locations, encodings):
            results.append({"location": loc, "encoding": enc})

        return True, results

    except Exception as e:
        print("Multi-face detect error:", e)
        return False, str(e)

# ---------------- Routes ----------------
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        db = get_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username=%s AND password=%s", (username, password))
        user = cursor.fetchone()
        db.close()
        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            session["full_name"] = user.get("full_name") or user.get("username")
            if user["role"] == "admin":
                return redirect("/admin_dashboard")
            else:
                return redirect("/student_dashboard")
        else:
            flash("Invalid credentials!", "error")
            return redirect("/")
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    # This route can be used for student self-registration (if desired)
    if request.method == "POST":
        full_name = request.form.get("full_name")
        register_number = request.form.get("register_number")
        username = request.form.get("username")
        password = request.form.get("password")
        face_image_data = request.form.get("face_image")  # data URL

        if not all([full_name, register_number, username, password, face_image_data]):
            return jsonify({"status":"error","message":"All fields required!"})

        rgb = decode_base64_to_rgb(face_image_data)
        if rgb is None:
            return jsonify({"status":"error","message":"Invalid image"})

        img_bytes = io.BytesIO()
        Image.fromarray(rgb).save(img_bytes, format="JPEG", quality=90)
        img_bytes = img_bytes.getvalue()

        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT id FROM users WHERE username=%s OR register_number=%s", (username, register_number))
        if cur.fetchone():
            db.close()
            return jsonify({"status":"error","message":"User exists"})
        cur.execute("""INSERT INTO users (full_name, register_number, username, password, role, face_image)
                       VALUES (%s,%s,%s,%s,'student',%s)""",
                    (full_name, register_number, username, password, img_bytes))
        db.commit()
        db.close()
        return jsonify({"status":"success","message":"Registered"})
    return render_template("register.html")

@app.route("/create_user", methods=["POST"])
def create_user():
    # Admin creates a new student from admin dashboard
    if "role" not in session or session["role"] != "admin":
        return redirect("/")
    full_name = request.form.get("full_name")
    register_number = request.form.get("register_number")
    username = request.form.get("username")
    password = request.form.get("password")
    face_image_data = request.form.get("face_image")  # optional

    img_bytes = None
    if face_image_data:
        rgb = decode_base64_to_rgb(face_image_data)
        if rgb is not None:
            b = io.BytesIO()
            Image.fromarray(rgb).save(b, format="JPEG", quality=90)
            img_bytes = b.getvalue()

    db = get_connection()
    cur = db.cursor()
    cur.execute("SELECT id FROM users WHERE username=%s OR register_number=%s", (username, register_number))
    if cur.fetchone():
        db.close()
        flash("Username/Register number exists", "error")
        return redirect("/admin_dashboard")
    cur.execute("""INSERT INTO users (full_name, register_number, username, password, role, face_image)
                   VALUES (%s,%s,%s,%s,'student',%s)""",
                (full_name, register_number, username, password, img_bytes))
    db.commit()
    db.close()
    flash("User created", "success")
    return redirect("/admin_dashboard")

@app.route("/admin_dashboard")
def admin_dashboard():
    if "role" not in session or session["role"] != "admin":
        return redirect("/")
    db = get_connection()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT id, full_name, register_number, username FROM users WHERE role='student' ORDER BY full_name")
    users = cur.fetchall()

    # compute today's summary to populate the dashboard initial values
    today_str = date.today().strftime("%Y-%m-%d")
    cur.execute("SELECT COUNT(*) AS count FROM users WHERE role='student'")
    total_users = cur.fetchone()["count"]

    cur.execute("SELECT COUNT(*) AS count FROM attendance WHERE DATE(timestamp) = %s", (today_str,))
    present_today = cur.fetchone()["count"]
    absent_today = total_users - present_today

    db.close()
    return render_template("admin_dashboard.html",
                           username=session.get("username"),
                           users=users,
                           total_users=total_users,
                           present_today=present_today,
                           absent_today=absent_today,
                           current_date=today_str)

@app.route("/edit_user/<int:user_id>", methods=["GET", "POST"])
def edit_user(user_id):
    # Admin: show edit form (GET) or save changes (POST)
    if "role" not in session or session["role"] != "admin":
        return redirect("/")
    db = get_connection()
    cur = db.cursor(dictionary=True)

    if request.method == "GET":
        cur.execute("SELECT id, full_name, register_number, username FROM users WHERE id=%s AND role='student'", (user_id,))
        user = cur.fetchone()
        db.close()
        if not user:
            flash("User not found", "error")
            return redirect("/admin_dashboard")
        return render_template("edit_user.html", user=user)

    # POST -> update
    full_name = request.form.get("full_name")
    register_number = request.form.get("register_number")
    username = request.form.get("username")
    password = request.form.get("password")  # optional: update only if provided
    face_image_data = request.form.get("face_image")  # optional base64

    # Check duplicates (other users)
    cur.execute("SELECT id FROM users WHERE (username=%s OR register_number=%s) AND id != %s", (username, register_number, user_id))
    if cur.fetchone():
        db.close()
        flash("Username or Register number already used by another user", "error")
        return redirect(f"/edit_user/{user_id}")

    # Prepare update query
    if face_image_data:
        rgb = decode_base64_to_rgb(face_image_data)
        if rgb is not None:
            b = io.BytesIO()
            Image.fromarray(rgb).save(b, format="JPEG", quality=90)
            img_bytes = b.getvalue()
        else:
            img_bytes = None
    else:
        img_bytes = None

    if password:
        if img_bytes is not None:
            cur.execute("""UPDATE users SET full_name=%s, register_number=%s, username=%s, password=%s, face_image=%s WHERE id=%s""",
                        (full_name, register_number, username, password, img_bytes, user_id))
        else:
            cur.execute("""UPDATE users SET full_name=%s, register_number=%s, username=%s, password=%s WHERE id=%s""",
                        (full_name, register_number, username, password, user_id))
    else:
        if img_bytes is not None:
            cur.execute("""UPDATE users SET full_name=%s, register_number=%s, username=%s, face_image=%s WHERE id=%s""",
                        (full_name, register_number, username, img_bytes, user_id))
        else:
            cur.execute("""UPDATE users SET full_name=%s, register_number=%s, username=%s WHERE id=%s""",
                        (full_name, register_number, username, user_id))

    db.commit()
    db.close()
    flash("User updated", "success")
    return redirect("/admin_dashboard")

@app.route("/delete_user/<int:user_id>", methods=["POST"])
def delete_user(user_id):
    if "role" not in session or session["role"] != "admin":
        return jsonify({"status":"error","message":"Unauthorized"}), 403
    try:
        db = get_connection()
        cur = db.cursor()
        cur.execute("DELETE FROM attendance WHERE user_id=%s", (user_id,))
        cur.execute("DELETE FROM users WHERE id=%s AND role='student'", (user_id,))
        db.commit()
        db.close()
        return jsonify({"status":"success","message":"User deleted"}), 200
    except Exception as e:
        return jsonify({"status":"error","message":str(e)}), 500

@app.route("/student_dashboard")
def student_dashboard():
    if "role" not in session or session["role"] != "student":
        return redirect("/")
    db = get_connection()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT * FROM attendance WHERE user_id=%s ORDER BY timestamp DESC", (session["user_id"],))
    attendance_records = cur.fetchall()
    db.close()
    return render_template("student_dashboard.html", full_name=session.get("full_name"), attendance_records=attendance_records)

# ---------------- Updated: mark_attendance (multiple faces allowed, but mark only for logged-in user) ----------------
@app.route("/mark_attendance", methods=["POST"])
def mark_attendance():
    if "user_id" not in session:
        return jsonify({"status":"error","message":"Not logged in"}), 403
    try:
        data = request.get_json()
        live_image_data = data.get("live_image")
        live_rgb = decode_base64_to_rgb(live_image_data)
        if live_rgb is None:
            return jsonify({"status":"error","message":"Invalid live image"})

        # Detect all faces in the live frame
        ok, detected = detect_and_encode_multiple_faces(live_rgb)
        if not ok:
            return jsonify({"status":"error","message":detected})

        live_encodings = [f["encoding"] for f in detected]

        # Load stored face of logged-in student
        db = get_connection()
        cur = db.cursor(dictionary=True)
        cur.execute("SELECT face_image FROM users WHERE id=%s", (session["user_id"],))
        user = cur.fetchone()

        if not user or not user["face_image"]:
            db.close()
            return jsonify({"status":"error","message":"No registered face"})

        pil_stored = Image.open(io.BytesIO(user["face_image"]))
        stored_rgb = np.array(pil_stored.convert('RGB'), dtype=np.uint8)

        success, stored_encoding = detect_and_encode_face(stored_rgb)
        if not success:
            db.close()
            return jsonify({"status":"error","message":stored_encoding})

        # Compare the logged-in user's stored encoding against each detected face
        match_found = False
        best_conf = 0.0

        for enc in live_encodings:
            face_distance = face_recognition.face_distance([stored_encoding], enc)[0]
            confidence = max(0.0, min(100.0, (1 - face_distance) * 100))
            if confidence > best_conf:
                best_conf = confidence
            # strict threshold to avoid false positives
            if face_distance <= 0.45:
                match_found = True
                break

        if not match_found:
            db.close()
            return jsonify({"status":"error","message":f"Face can't match ({best_conf:.1f}%)"})

        # Check duplicate for today
        cur.execute("SELECT id FROM attendance WHERE user_id=%s AND DATE(timestamp)=CURDATE()", (session["user_id"],))
        if cur.fetchone():
            db.close()
            return jsonify({"status":"info","message":"Already marked today"})

        # Mark attendance
        cur.execute("INSERT INTO attendance (user_id, timestamp) VALUES (%s, %s)", (session["user_id"], datetime.now()))
        db.commit()
        db.close()

        return jsonify({"status":"success","message":f"Attendance marked! ({best_conf:.1f}%)"})

    except Exception as e:
        print("Error:", e)
        if 'db' in locals():
            db.close()
        return jsonify({"status":"error","message":str(e)})

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------------- Excel download routes ----------------

@app.route("/download_attendance")
def download_attendance():
    # student download their own attendance
    if "user_id" not in session:
        return redirect("/")
    db = get_connection()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT timestamp FROM attendance WHERE user_id=%s ORDER BY timestamp ASC", (session["user_id"],))
    rows = cur.fetchall()
    db.close()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Attendance"
    ws["A1"] = f"Attendance Report - {session.get('full_name')}"
    ws["A1"].font = Font(size=14, bold=True)
    ws.append([])
    ws.append(["Date & Time", "Status"])
    for r in rows:
        ts = r["timestamp"]
        if isinstance(ts, datetime):
            ws.append([ts.strftime("%Y-%m-%d %H:%M:%S"), "Present"])
        else:
            ws.append([str(ts), "Present"])

    stream = BytesIO()
    wb.save(stream)
    stream.seek(0)
    filename = f"attendance_user_{session['user_id']}.xlsx"
    return send_file(stream, as_attachment=True, download_name=filename,
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

@app.route("/download_student_attendance/<int:user_id>")
def download_student_attendance(user_id):
    # Admin downloads specific student's attendance
    if "role" not in session or session["role"] != "admin":
        return redirect("/admin_dashboard")
    db = get_connection()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT id, full_name, register_number FROM users WHERE id=%s", (user_id,))
    user = cur.fetchone()
    if not user:
        db.close()
        flash("User not found", "error")
        return redirect("/admin_dashboard")
    cur.execute("SELECT timestamp FROM attendance WHERE user_id=%s ORDER BY timestamp ASC", (user_id,))
    rows = cur.fetchall()
    db.close()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Attendance"
    ws["A1"] = f"Attendance Report - {user['full_name']} ({user['register_number']})"
    ws["A1"].font = Font(size=14, bold=True)
    ws.append([])
    ws.append(["Date & Time", "Status"])
    for r in rows:
        ts = r["timestamp"]
        ws.append([ts.strftime("%Y-%m-%d %H:%M:%S") if isinstance(ts, datetime) else str(ts), "Present"])

    stream = BytesIO()
    wb.save(stream)
    stream.seek(0)
    filename = f"attendance_user_{user_id}.xlsx"
    return send_file(stream, as_attachment=True, download_name=filename,
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

@app.route("/admin_download_attendance")
def admin_download_attendance():
    # Admin downloads attendance summary for date range (default last 30 days)
    if "role" not in session or session["role"] != "admin":
        return redirect("/admin_dashboard")
    start_str = request.args.get("start_date")
    end_str = request.args.get("end_date")
    try:
        if start_str and end_str:
            start_date = datetime.strptime(start_str, "%Y-%m-%d").date()
            end_date = datetime.strptime(end_str, "%Y-%m-%d").date()
        else:
            end_date = date.today()
            start_date = end_date - timedelta(days=29)
    except Exception:
        end_date = date.today()
        start_date = end_date - timedelta(days=29)

    # create date list
    total_days = (end_date - start_date).days + 1
    date_list = [start_date + timedelta(days=i) for i in range(total_days)]

    db = get_connection()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT id, full_name, register_number FROM users WHERE role='student' ORDER BY full_name")
    students = cur.fetchall()

    cur.execute("""
        SELECT user_id, timestamp FROM attendance
        WHERE DATE(timestamp) BETWEEN %s AND %s
        ORDER BY timestamp ASC
    """, (start_date, end_date))
    attendance_rows = cur.fetchall()
    db.close()

    # Map earliest timestamp per user per day
    attendance_map = {}
    for ar in attendance_rows:
        uid = ar["user_id"]
        ts = ar["timestamp"]
        if not isinstance(ts, datetime):
            continue
        day = ts.date()
        key = (uid, day)
        if key not in attendance_map or ts < attendance_map[key]:
            attendance_map[key] = ts

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Summary"

    headers = ["Student ID", "Full Name", "Register Number"] + [d.strftime("%Y-%m-%d") for d in date_list]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)

    for s in students:
        row = [s["id"], s["full_name"], s["register_number"]]
        for d in date_list:
            key = (s["id"], d)
            if key in attendance_map:
                row.append(attendance_map[key].strftime("%H:%M:%S"))
            else:
                row.append("Absent")
        ws.append(row)

    # Raw sheet
    ws_raw = wb.create_sheet(title="Raw Records")
    ws_raw.append(["Student ID", "Full Name", "Register Number", "Timestamp"])
    for cell in ws_raw[1]:
        cell.font = Font(bold=True)
    student_info = {s["id"]:(s["full_name"], s["register_number"]) for s in students}
    for ar in attendance_rows:
        uid = ar["user_id"]
        ts = ar["timestamp"]
        full, reg = student_info.get(uid, ("Unknown",""))
        ws_raw.append([uid, full, reg, ts.strftime("%Y-%m-%d %H:%M:%S") if isinstance(ts, datetime) else str(ts)])

    stream = BytesIO()
    wb.save(stream)
    stream.seek(0)
    filename = f"attendance_all_{start_date.strftime('%Y%m%d')}_to_{end_date.strftime('%Y%m%d')}.xlsx"
    return send_file(stream, as_attachment=True, download_name=filename,
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# ---------------- Forgot Password ----------------
@app.route("/forgot_password", methods=["POST"])
def forgot_password():
    username = request.form.get("username", "").strip()
    new_password = request.form.get("new_password", "")

    if not username or not new_password:
        return jsonify({"status": "error", "message": "Both fields are required!"})

    db = get_connection()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT id FROM users WHERE username=%s", (username,))
    user = cur.fetchone()
    if not user:
        db.close()
        return jsonify({"status": "error", "message": "Username not found!"})

    # Update password
    cur.execute("UPDATE users SET password=%s WHERE id=%s", (new_password, user["id"]))
    db.commit()
    db.close()

    return jsonify({"status": "success", "message": "Password successfully updated!"})

# --------------------------- New Dashboard APIs (Option C) ---------------------------

@app.route("/get_attendance_summary/<string:selected_date>")
def get_attendance_summary(selected_date):
    """
    Returns JSON:
    {
      "total_users": int,
      "present": int,
      "absent": int
    }
    """
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        # Total students only
        cursor.execute("SELECT COUNT(*) AS count FROM users WHERE role='student'")
        total = cursor.fetchone()["count"] or 0

        # Present count for the selected date (use DATE(timestamp))
        cursor.execute("""
            SELECT COUNT(DISTINCT user_id) AS count
            FROM attendance
            WHERE DATE(timestamp) = %s
        """, (selected_date,))
        present = cursor.fetchone()["count"] or 0

        absent = total - present
        if absent < 0:
            absent = 0

        return jsonify({
            "total_users": total,
            "present": present,
            "absent": absent
        })
    finally:
        conn.close()

@app.route("/get_today_summary")
def get_today_summary():
    """
    Shortcut to get today's attendance summary.
    """
    today_str = date.today().strftime("%Y-%m-%d")
    return get_attendance_summary(today_str)

@app.route("/get_attendance_chart")
def get_attendance_chart():
    """
    Returns JSON for charting daily present counts.
    Query param:
      ?range=7  -> last 7 days (default)
      ?range=30 -> last 30 days
    Response:
    {
      "dates": ["2025-11-17", ...],
      "present_counts": [12, 15, ...]
    }
    """
    range_days = request.args.get("range", default=7, type=int)
    if range_days < 1:
        range_days = 7
    today_date = date.today()
    start_date = today_date - timedelta(days=range_days - 1)

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        # Get list of dates
        dates = [(start_date + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(range_days)]

        # Fetch present counts grouped by date in the window
        cursor.execute("""
            SELECT DATE(timestamp) AS day, COUNT(DISTINCT user_id) AS present
            FROM attendance
            WHERE DATE(timestamp) BETWEEN %s AND %s
            GROUP BY DATE(timestamp)
            ORDER BY DATE(timestamp) ASC
        """, (start_date, today_date))
        rows = cursor.fetchall()
        counts_map = {r["day"].strftime("%Y-%m-%d") if isinstance(r["day"], (datetime, date)) else str(r["day"]): r["present"] for r in rows}

        present_counts = [counts_map.get(d, 0) for d in dates]

        return jsonify({
            "dates": dates,
            "present_counts": present_counts
        })
    finally:
        conn.close()

@app.route("/get_student_list")
def get_student_list():
    """
    Returns list of students and their attendance status for a given date.
    Query param:
      ?date=YYYY-MM-DD  (defaults to today)
    Response:
    [
      { "id": 1, "full_name": "...", "register_number": "...", "username": "...", "status": "Present", "timestamp": "2025-11-21 08:12:00" },
      ...
    ]
    """
    selected_date = request.args.get("date", default=date.today().strftime("%Y-%m-%d"))
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        # Get all students
        cursor.execute("SELECT id, full_name, register_number, username FROM users WHERE role='student' ORDER BY full_name")
        students = cursor.fetchall()

        # Get earliest attendance timestamp per student for that date
        cursor.execute("""
            SELECT user_id, MIN(timestamp) AS first_ts
            FROM attendance
            WHERE DATE(timestamp) = %s
            GROUP BY user_id
        """, (selected_date,))
        att_rows = cursor.fetchall()
        att_map = {}
        for r in att_rows:
            uid = r["user_id"]
            ts = r["first_ts"]
            att_map[uid] = ts.strftime("%Y-%m-%d %H:%M:%S") if isinstance(ts, datetime) else str(ts)

        result = []
        for s in students:
            uid = s["id"]
            status = "Present" if uid in att_map else "Absent"
            ts = att_map.get(uid)
            result.append({
                "id": uid,
                "full_name": s.get("full_name"),
                "register_number": s.get("register_number"),
                "username": s.get("username"),
                "status": status,
                "timestamp": ts
            })

        return jsonify(result)
    finally:
        conn.close()

# ---------------- New: Download routes ----------------
@app.route("/download_all_attendance")
def download_all_attendance():
    if "role" not in session or session["role"] != "admin":
        return redirect("/")

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    try:
        # Fetch all students
        cur.execute("SELECT id, full_name, register_number FROM users WHERE role='student' ORDER BY full_name")
        students = cur.fetchall()

        # Fetch all attendance records
        cur.execute("""
            SELECT user_id, timestamp
            FROM attendance
            ORDER BY timestamp ASC
        """)
        records = cur.fetchall()

        # Organize per student per date
        attendance_map = {}
        for r in records:
            dt = r["timestamp"].date().strftime("%Y-%m-%d")
            if r["user_id"] not in attendance_map:
                attendance_map[r["user_id"]] = {}
            # store first timestamp of that date
            if dt not in attendance_map[r["user_id"]]:
                attendance_map[r["user_id"]][dt] = r["timestamp"]

        # Create Excel
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Attendance Report"

        # Headers
        headers = ["Student Name", "Register Number", "Date", "Time", "Attendance"]
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True)

        # Unique sorted dates from attendance table
        cur.execute("SELECT DISTINCT DATE(timestamp) AS d FROM attendance ORDER BY d ASC")
        all_dates = [row["d"].strftime("%Y-%m-%d") for row in cur.fetchall()]

        for s in students:
            uid = s["id"]
            for dt in all_dates:
                if uid in attendance_map and dt in attendance_map[uid]:
                    ts = attendance_map[uid][dt].strftime("%H:%M:%S")
                    status = "Present"
                else:
                    ts = ""
                    status = "Absent"

                ws.append([
                    s["full_name"],
                    s["register_number"],
                    dt,
                    ts,
                    status
                ])

        stream = BytesIO()
        wb.save(stream)
        stream.seek(0)

        filename = f"attendance_all_{date.today().strftime('%Y%m%d')}.xlsx"

        return send_file(
            stream,
            as_attachment=True,
            download_name=filename,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    finally:
        conn.close()

@app.route("/download_attendance_by_date/<string:selected_date>")
def download_attendance_by_date(selected_date):
    if "role" not in session or session["role"] != "admin":
        return redirect("/")

    # Validate date
    try:
        datetime.strptime(selected_date, "%Y-%m-%d")
    except:
        flash("Invalid date format", "error")
        return redirect("/admin_dashboard")

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    try:
        # All students
        cur.execute("SELECT id, full_name, register_number FROM users WHERE role='student' ORDER BY full_name")
        students = cur.fetchall()
        student_info = {s["id"]: s for s in students}

        # Present students (earliest timestamp per student)
        cur.execute("""
            SELECT user_id, MIN(timestamp) AS first_ts
            FROM attendance
            WHERE DATE(timestamp) = %s
            GROUP BY user_id
        """, (selected_date,))
        present_records = cur.fetchall()

        present_map = {r["user_id"]: r["first_ts"] for r in present_records}

        # Excel file
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = f"Attendance {selected_date}"

        headers = ["Student Name", "Register Number", "Date", "Time", "Attendance"]
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True)

        for s in students:
            uid = s["id"]

            if uid in present_map:
                ts = present_map[uid].strftime("%H:%M:%S")
                status = "Present"
            else:
                ts = ""
                status = "Absent"

            ws.append([
                s["full_name"],
                s["register_number"],
                selected_date,
                ts,
                status
            ])

        stream = BytesIO()
        wb.save(stream)
        stream.seek(0)

        filename = f"attendance_report_{selected_date}.xlsx"

        return send_file(
            stream,
            as_attachment=True,
            download_name=filename,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    finally:
        conn.close()

# ---------------- End New Dashboard APIs ----------------

if __name__ == "__main__":
    print("Starting Face Attendance System on http://localhost:5000")
    app.run(host="0.0.0.0", port=5000, debug=True)