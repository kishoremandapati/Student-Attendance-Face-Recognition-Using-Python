
# Create the modified attendance system with facial recognition and user CRUD operations

# I'll create all the necessary files for the complete Flask application

# First, let's create the main app.py file
app_py_content = '''from flask import Flask, render_template, request, redirect, session, jsonify, url_for, flash
import mysql.connector
import cv2
import numpy as np
import base64
from datetime import datetime
import os
import face_recognition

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

# ---------------- Create Database & Tables ----------------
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
    
    # Reconnect to the created database
    db = get_connection()
    cursor = db.cursor()
    
    # Create admin user (default login)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INT AUTO_INCREMENT PRIMARY KEY,
        full_name VARCHAR(100),
        register_number VARCHAR(50),
        username VARCHAR(50) UNIQUE,
        password VARCHAR(100),
        role ENUM('admin','student') NOT NULL,
        face_image LONGBLOB
    )
    """)
    
    # Insert default admin user
    try:
        cursor.execute("""
        INSERT INTO users (full_name, username, password, role) 
        VALUES (%s, %s, %s, %s)
        """, ("Admin User", "admin", "admin123", "admin"))
        db.commit()
    except:
        pass  # Admin already exists
    
    # Create attendance table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT,
        timestamp DATETIME,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)
    
    db.commit()
    db.close()

# Run setup once when app starts
setup_database()

# ---------------- Login ----------------
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        
        db = get_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username=%s AND password=%s", (username, password))
        user = cursor.fetchone()
        db.close()
        
        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            session["full_name"] = user.get("full_name", "User")
            
            if user["role"] == "admin":
                return redirect("/admin_dashboard")
            else:
                return redirect("/student_dashboard")
        else:
            flash("Invalid credentials!", "error")
            return redirect("/")
    
    return render_template("index.html")

# ---------------- Admin Dashboard (User CRUD) ----------------
@app.route("/admin_dashboard")
def admin_dashboard():
    if "role" in session and session["role"] == "admin":
        db = get_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT id, full_name, register_number, username, role FROM users WHERE role='student'")
        users = cursor.fetchall()
        db.close()
        return render_template("admin_dashboard.html", username=session["username"], users=users)
    else:
        return redirect("/")

# ---------------- Create User ----------------
@app.route("/create_user", methods=["POST"])
def create_user():
    if "role" in session and session["role"] == "admin":
        full_name = request.form["full_name"]
        register_number = request.form["register_number"]
        username = request.form["username"]
        password = request.form["password"]
        
        db = get_connection()
        cursor = db.cursor()
        try:
            cursor.execute(
                "INSERT INTO users (full_name, register_number, username, password, role) VALUES (%s,%s,%s,%s,'student')",
                (full_name, register_number, username, password)
            )
            db.commit()
            flash("User created successfully!", "success")
        except:
            flash("Username or Register Number already exists!", "error")
        db.close()
    return redirect("/admin_dashboard")

# ---------------- Update User ----------------
@app.route("/update_user", methods=["POST"])
def update_user():
    if "role" in session and session["role"] == "admin":
        user_id = request.form["user_id"]
        full_name = request.form["full_name"]
        register_number = request.form["register_number"]
        username = request.form["username"]
        password = request.form["password"]
        
        db = get_connection()
        cursor = db.cursor()
        cursor.execute(
            "UPDATE users SET full_name=%s, register_number=%s, username=%s, password=%s WHERE id=%s",
            (full_name, register_number, username, password, user_id)
        )
        db.commit()
        db.close()
        flash("User updated successfully!", "success")
    return redirect("/admin_dashboard")

# ---------------- Delete User ----------------
@app.route("/delete_user/<int:user_id>")
def delete_user(user_id):
    if "role" in session and session["role"] == "admin":
        db = get_connection()
        cursor = db.cursor()
        cursor.execute("DELETE FROM users WHERE id=%s", (user_id,))
        db.commit()
        db.close()
        flash("User deleted successfully!", "success")
    return redirect("/admin_dashboard")

# ---------------- Student Registration with Face Capture ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form["full_name"]
        register_number = request.form["register_number"]
        username = request.form["username"]
        password = request.form["password"]
        face_image_data = request.form["face_image"]
        
        # Decode base64 image
        face_image_binary = base64.b64decode(face_image_data.split(",")[1])
        
        db = get_connection()
        cursor = db.cursor()
        try:
            cursor.execute(
                "INSERT INTO users (full_name, register_number, username, password, role, face_image) VALUES (%s,%s,%s,%s,'student',%s)",
                (full_name, register_number, username, password, face_image_binary)
            )
            db.commit()
            flash("Registration successful! Please login.", "success")
            db.close()
            return jsonify({"status": "success", "message": "Registration successful!"})
        except Exception as e:
            db.close()
            return jsonify({"status": "error", "message": "Username or Register Number already exists!"})
    
    return render_template("register.html")

# ---------------- Student Dashboard ----------------
@app.route("/student_dashboard")
def student_dashboard():
    if "role" in session and session["role"] == "student":
        full_name = session.get("full_name", session.get("username", "Student"))
        
        # Get attendance history
        db = get_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM attendance WHERE user_id=%s ORDER BY timestamp DESC", (session["user_id"],))
        attendance_records = cursor.fetchall()
        db.close()
        
        return render_template("student_dashboard.html", full_name=full_name, attendance_records=attendance_records)
    return redirect("/")

# ---------------- Mark Attendance with Face Recognition ----------------
@app.route("/mark_attendance", methods=["POST"])
def mark_attendance():
    if "user_id" not in session:
        return jsonify({"status": "error", "message": "Not logged in"}), 403
    
    data = request.get_json()
    live_image_data = data.get("live_image")
    
    # Decode base64 image
    live_image_binary = base64.b64decode(live_image_data.split(",")[1])
    nparr = np.frombuffer(live_image_binary, np.uint8)
    live_image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    # Get stored face image from database
    db = get_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT face_image FROM users WHERE id=%s", (session["user_id"],))
    user = cursor.fetchone()
    
    if user and user["face_image"]:
        stored_image_binary = user["face_image"]
        nparr_stored = np.frombuffer(stored_image_binary, np.uint8)
        stored_image = cv2.imdecode(nparr_stored, cv2.IMREAD_COLOR)
        
        # Face recognition comparison
        try:
            stored_face_encoding = face_recognition.face_encodings(stored_image)[0]
            live_face_encoding = face_recognition.face_encodings(live_image)[0]
            
            # Compare faces
            match = face_recognition.compare_faces([stored_face_encoding], live_face_encoding, tolerance=0.6)
            
            if match[0]:
                # Mark attendance
                cursor.execute(
                    "INSERT INTO attendance (user_id, timestamp) VALUES (%s,%s)",
                    (session["user_id"], datetime.now())
                )
                db.commit()
                db.close()
                return jsonify({"status": "success", "message": "Attendance marked successfully!"})
            else:
                db.close()
                return jsonify({"status": "error", "message": "Face does not match!"})
        except Exception as e:
            db.close()
            return jsonify({"status": "error", "message": "Face detection failed! Please try again."})
    else:
        db.close()
        return jsonify({"status": "error", "message": "No face image found in database!"})

# ---------------- Logout ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)
'''

with open('app.py', 'w') as f:
    f.write(app_py_content)

print("✓ app.py created")
