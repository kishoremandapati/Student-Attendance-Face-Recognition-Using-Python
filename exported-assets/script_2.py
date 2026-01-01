
# Create register.html (Student Registration with Face Capture)
register_html = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Student Registration</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }
        .container {
            background: white;
            padding: 40px;
            border-radius: 10px;
            box-shadow: 0 10px 25px rgba(0,0,0,0.2);
            width: 100%;
            max-width: 600px;
        }
        h1 {
            text-align: center;
            color: #333;
            margin-bottom: 30px;
        }
        .form-group {
            margin-bottom: 20px;
        }
        label {
            display: block;
            margin-bottom: 5px;
            color: #555;
            font-weight: bold;
        }
        input[type="text"], input[type="password"] {
            width: 100%;
            padding: 12px;
            border: 1px solid #ddd;
            border-radius: 5px;
            font-size: 14px;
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
        .btn-secondary {
            background: #6c757d;
        }
        .btn-secondary:hover {
            background: #5a6268;
        }
        .link {
            text-align: center;
            margin-top: 20px;
        }
        .link a {
            color: #667eea;
            text-decoration: none;
        }
        .captured-image {
            margin-top: 20px;
            text-align: center;
        }
        .captured-image img {
            max-width: 200px;
            border: 2px solid #28a745;
            border-radius: 10px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Student Registration</h1>
        <form id="registerForm">
            <div class="form-group">
                <label>Full Name</label>
                <input type="text" name="full_name" id="full_name" required>
            </div>
            <div class="form-group">
                <label>Register Number</label>
                <input type="text" name="register_number" id="register_number" required>
            </div>
            <div class="form-group">
                <label>Username</label>
                <input type="text" name="username" id="username" required>
            </div>
            <div class="form-group">
                <label>Password</label>
                <input type="password" name="password" id="password" required>
            </div>
            
            <div class="camera-section">
                <h3>Capture Your Face</h3>
                <video id="video" autoplay></video>
                <canvas id="canvas"></canvas>
                <div>
                    <button type="button" class="btn" onclick="startCamera()">Start Camera</button>
                    <button type="button" class="btn btn-success" onclick="capturePhoto()">Capture Photo</button>
                </div>
                <div class="captured-image" id="capturedImageDiv" style="display:none;">
                    <h4>Captured Photo:</h4>
                    <img id="capturedImage" src="" alt="Captured">
                </div>
            </div>
            
            <button type="submit" class="btn btn-success" style="width:100%; margin-top:20px;">Register</button>
        </form>
        <div class="link">
            <a href="/">Already have an account? Login here</a>
        </div>
    </div>

    <script>
        let stream;
        let capturedImageData;

        async function startCamera() {
            try {
                stream = await navigator.mediaDevices.getUserMedia({ video: true });
                document.getElementById('video').srcObject = stream;
            } catch (err) {
                alert('Error accessing camera: ' + err.message);
            }
        }

        function capturePhoto() {
            const video = document.getElementById('video');
            const canvas = document.getElementById('canvas');
            const context = canvas.getContext('2d');
            
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;
            context.drawImage(video, 0, 0, canvas.width, canvas.height);
            
            capturedImageData = canvas.toDataURL('image/jpeg');
            document.getElementById('capturedImage').src = capturedImageData;
            document.getElementById('capturedImageDiv').style.display = 'block';
            
            // Stop camera
            if (stream) {
                stream.getTracks().forEach(track => track.stop());
            }
        }

        document.getElementById('registerForm').addEventListener('submit', async function(e) {
            e.preventDefault();
            
            if (!capturedImageData) {
                alert('Please capture your photo before registering!');
                return;
            }
            
            const formData = new FormData();
            formData.append('full_name', document.getElementById('full_name').value);
            formData.append('register_number', document.getElementById('register_number').value);
            formData.append('username', document.getElementById('username').value);
            formData.append('password', document.getElementById('password').value);
            formData.append('face_image', capturedImageData);
            
            const response = await fetch('/register', {
                method: 'POST',
                body: formData
            });
            
            const result = await response.json();
            
            if (result.status === 'success') {
                alert(result.message);
                window.location.href = '/';
            } else {
                alert(result.message);
            }
        });
    </script>
</body>
</html>'''

with open('register.html', 'w') as f:
    f.write(register_html)

print("✓ register.html created")
