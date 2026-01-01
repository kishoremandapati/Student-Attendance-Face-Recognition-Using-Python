
import zipfile
import os

# Create a ZIP file with all the project files
zip_filename = 'attendance_system.zip'

# Create templates directory structure info
structure_info = '''FOLDER STRUCTURE:
attendance_system/
├── app.py
├── requirements.txt
├── README.txt
└── templates/
    ├── index.html
    ├── register.html
    ├── admin_dashboard.html
    └── student_dashboard.html

IMPORTANT: Create a "templates" folder and move all HTML files into it!
'''

with open('FOLDER_STRUCTURE.txt', 'w') as f:
    f.write(structure_info)

# Create ZIP file
with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
    # Add main files
    zipf.write('app.py', 'attendance_system/app.py')
    zipf.write('requirements.txt', 'attendance_system/requirements.txt')
    zipf.write('README.txt', 'attendance_system/README.txt')
    zipf.write('FOLDER_STRUCTURE.txt', 'attendance_system/FOLDER_STRUCTURE.txt')
    
    # Add HTML templates
    zipf.write('index.html', 'attendance_system/templates/index.html')
    zipf.write('register.html', 'attendance_system/templates/register.html')
    zipf.write('admin_dashboard.html', 'attendance_system/templates/admin_dashboard.html')
    zipf.write('student_dashboard.html', 'attendance_system/templates/student_dashboard.html')

print(f"✓ {zip_filename} created successfully!")
print("\nFiles included in ZIP:")
print("  ├── app.py (Main Flask application)")
print("  ├── requirements.txt (Python dependencies)")
print("  ├── README.txt (Installation & usage instructions)")
print("  ├── FOLDER_STRUCTURE.txt (Folder structure guide)")
print("  └── templates/")
print("      ├── index.html (Login page)")
print("      ├── register.html (Student registration with face capture)")
print("      ├── admin_dashboard.html (Admin dashboard with user CRUD)")
print("      └── student_dashboard.html (Student attendance with face recognition)")
print("\n✅ ZIP file is ready for download!")
