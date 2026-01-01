
# Create requirements.txt
requirements = '''Flask==2.3.2
mysql-connector-python==8.0.33
opencv-python==4.8.0.74
numpy==1.24.3
face-recognition==1.3.0
Pillow==10.0.0
'''

with open('requirements.txt', 'w') as f:
    f.write(requirements)

print("✓ requirements.txt created")
