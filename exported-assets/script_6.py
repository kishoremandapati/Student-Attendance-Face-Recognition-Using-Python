
# Create README.txt with installation instructions
readme = '''==============================================
FACE RECOGNITION ATTENDANCE SYSTEM
==============================================

FEATURES:
---------
✓ Default Admin Login (username: admin, password: admin123)
✓ Admin Dashboard with User CRUD Operations (Create, Read, Update, Delete)
✓ Student Registration with Live Photo Capture
✓ Face Image Stored in MySQL Database (LONGBLOB)
✓ Student Login with Face Recognition Attendance
✓ Facial Comparison - Match = Attendance Marked Successfully
✓ Popup Alert for Attendance Status
✓ No Admin Registration (Removed as requested)

INSTALLATION INSTRUCTIONS:
---------------------------

1. INSTALL PYTHON REQUIREMENTS:
   Open Command Prompt/Terminal and run:
   
   pip install Flask==2.3.2
   pip install mysql-connector-python==8.0.33
   pip install opencv-python==4.8.0.74
   pip install numpy==1.24.3
   pip install face-recognition==1.3.0
   pip install Pillow==10.0.0
   
   OR simply run:
   pip install -r requirements.txt

2. INSTALL MySQL WORKBENCH:
   - Download MySQL Workbench from: https://dev.mysql.com/downloads/workbench/
   - Install MySQL Server and MySQL Workbench
   - Remember your root password

3. CONFIGURE DATABASE:
   - Open app.py
   - Update the MySQL password on line 15:
     password="YOUR_MYSQL_PASSWORD"  # Change this to your MySQL root password

4. CREATE FOLDER STRUCTURE:
   attendance_system/
   ├── app.py
   ├── requirements.txt
   ├── README.txt
   └── templates/
       ├── index.html
       ├── register.html
       ├── admin_dashboard.html
       └── student_dashboard.html

5. MOVE HTML FILES TO TEMPLATES FOLDER:
   - Create a folder named "templates" in the same directory as app.py
   - Move all HTML files into the templates folder

6. RUN THE APPLICATION:
   Open Command Prompt/Terminal in the project directory and run:
   
   python app.py
   
   The application will start at: http://127.0.0.1:5000/

7. DEFAULT ADMIN LOGIN:
   Username: admin
   Password: admin123

USAGE:
------

ADMIN:
1. Login with admin credentials
2. Create new users (students)
3. Edit existing users
4. Delete users
5. View all registered students

STUDENT REGISTRATION:
1. Click "New Student? Register Here" on login page
2. Fill in registration form
3. Click "Start Camera" to activate webcam
4. Click "Capture Photo" to take your photo
5. Click "Register" to complete registration
6. Your photo will be stored in MySQL database

STUDENT ATTENDANCE:
1. Login with student credentials
2. Click "Start Camera" on dashboard
3. Click "Mark Attendance"
4. System will capture live photo and compare with stored image
5. If faces match: "Attendance marked successfully!" popup appears
6. If faces don't match: Error message appears
7. View attendance history on dashboard

DATABASE TABLES:
----------------
1. users table:
   - id (Primary Key)
   - full_name
   - register_number
   - username
   - password
   - role (admin/student)
   - face_image (LONGBLOB - stores captured photo)

2. attendance table:
   - id (Primary Key)
   - user_id (Foreign Key)
   - timestamp

TROUBLESHOOTING:
----------------
- If camera doesn't work: Allow camera permissions in browser
- If face recognition fails: Ensure good lighting and face is clearly visible
- If MySQL connection fails: Check MySQL service is running and password is correct
- If modules not found: Reinstall requirements using pip

NOTES:
------
- Admin registration has been removed as requested
- Only default admin login is available
- Admin can manage all student users via CRUD operations
- Face images are stored as binary data in MySQL LONGBLOB column
- Face recognition uses face_recognition library (based on dlib)
- Attendance is marked only when face matches stored image

==============================================
'''

with open('README.txt', 'w') as f:
    f.write(readme)

print("✓ README.txt created")
