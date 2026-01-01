
# Create student_dashboard.html (Student Dashboard with Face Recognition Attendance)
student_dashboard_html = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Student Dashboard</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: Arial, sans-serif;
            background: #f4f4f4;
        }
        .header {
            background: #667eea;
            color: white;
            padding: 20px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .header h1 {
            font-size: 24px;
        }
        .logout-btn {
            background: white;
            color: #667eea;
            padding: 10px 20px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            text-decoration: none;
        }
        .container {
            padding: 40px;
            max-width: 1200px;
            margin: 0 auto;
        }
        .card {
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            margin-bottom: 30px;
        }
        h2 {
            color: #333;
            margin-bottom: 20px;
        }
        .camera-section {
            text-align: center;
            margin: 20px 0;
        }
        #video {
            width: 100%;
            max-width: 400px;
            border: 2px solid #667eea;
            border-radius: 10px;
            margin-bottom: 10px;
        }
        #canvas {
            display: none;
        }
        .btn {
            padding: 12px 30px;
            background: #667eea;
            color: white;
            border: none;
            border-radius: 5px;
            font-size: 16px;
            cursor: pointer;
            transition: background 0.3s;
            margin: 5px;
        }
        .btn:hover {
            background: #5568d3;
        }
        .btn-success {
            background: #28a745;
        }
        .btn-success:hover {
            background: #218838;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        th {
            background: #667eea;
            color: white;
        }
        tr:hover {
            background: #f5f5f5;
        }
        .popup {
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background: rgba(0,0,0,0.5);
        }
        .popup-content {
            background: white;
            margin: 15% auto;
            padding: 30px;
            border-radius: 10px;
            width: 90%;
            max-width: 400px;
            text-align: center;
        }
        .popup-content h3 {
            margin-bottom: 20px;
            color: #28a745;
        }
        .popup-content.error h3 {
            color: #dc3545;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>Student Dashboard - Welcome {{ full_name }}!</h1>
        <a href="/logout" class="logout-btn">Logout</a>
    </div>
    
    <div class="container">
        <div class="card">
            <h2>Mark Attendance</h2>
            <div class="camera-section">
                <video id="video" autoplay></video>
                <canvas id="canvas"></canvas>
                <div>
                    <button class="btn" onclick="startCamera()">Start Camera</button>
                    <button class="btn btn-success" onclick="markAttendance()">Mark Attendance</button>
                </div>
            </div>
        </div>
        
        <div class="card">
            <h2>Attendance History</h2>
            <table>
                <thead>
                    <tr>
                        <th>Date & Time</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>
                    {% for record in attendance_records %}
                    <tr>
                        <td>{{ record.timestamp }}</td>
                        <td style="color: #28a745; font-weight: bold;">Present</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
    
    <!-- Success/Error Popup -->
    <div id="popup" class="popup">
        <div class="popup-content" id="popupContent">
            <h3 id="popupMessage"></h3>
            <button class="btn" onclick="closePopup()">Close</button>
        </div>
    </div>
    
    <script>
        let stream;

        async function startCamera() {
            try {
                stream = await navigator.mediaDevices.getUserMedia({ video: true });
                document.getElementById('video').srcObject = stream;
            } catch (err) {
                alert('Error accessing camera: ' + err.message);
            }
        }

        async function markAttendance() {
            const video = document.getElementById('video');
            const canvas = document.getElementById('canvas');
            const context = canvas.getContext('2d');
            
            if (!video.srcObject) {
                alert('Please start the camera first!');
                return;
            }
            
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;
            context.drawImage(video, 0, 0, canvas.width, canvas.height);
            
            const liveImageData = canvas.toDataURL('image/jpeg');
            
            // Send to server
            const response = await fetch('/mark_attendance', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    live_image: liveImageData
                })
            });
            
            const result = await response.json();
            
            // Show popup
            const popup = document.getElementById('popup');
            const popupContent = document.getElementById('popupContent');
            const popupMessage = document.getElementById('popupMessage');
            
            popupMessage.textContent = result.message;
            
            if (result.status === 'success') {
                popupContent.classList.remove('error');
                popupMessage.style.color = '#28a745';
            } else {
                popupContent.classList.add('error');
                popupMessage.style.color = '#dc3545';
            }
            
            popup.style.display = 'block';
            
            // Stop camera
            if (stream) {
                stream.getTracks().forEach(track => track.stop());
            }
            
            // Reload page after 2 seconds if successful
            if (result.status === 'success') {
                setTimeout(() => {
                    location.reload();
                }, 2000);
            }
        }

        function closePopup() {
            document.getElementById('popup').style.display = 'none';
        }
    </script>
</body>
</html>'''

with open('student_dashboard.html', 'w') as f:
    f.write(student_dashboard_html)

print("✓ student_dashboard.html created")
