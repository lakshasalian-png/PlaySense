PLAYSENSE - BEGINNER SETUP (WINDOWS)
====================================

WHAT THIS STARTER PROJECT DOES
- User registration and login
- Activity selection: squat, lunge, vertical jump
- Upload a recorded video
- OpenCV reads the video frames
- MediaPipe Pose detects body landmarks
- NumPy calculates knee angles
- Basic rule-based repetition estimates
- Feedback summary
- SQLite saves session history

IMPORTANT LIMITATIONS
This is a working educational prototype, not a medical product.
The thresholds are demonstration values and must be calibrated and tested.
It does not diagnose injuries or reliably measure injury risk.
This starter version analyses uploaded videos. Live webcam capture is a later enhancement.

RECOMMENDED SOFTWARE
- Windows 10 or 11, 64-bit
- Python 3.11 (64-bit)
- Visual Studio Code (optional, recommended)

STEP 1: EXTRACT THE ZIP
Right-click the downloaded ZIP file and choose "Extract All".
Open the extracted folder named playsense_project in VS Code.

STEP 2: INSTALL PYTHON
Install Python 3.11 (64-bit) from https://www.python.org/downloads/
During installation, tick "Add Python to PATH".
Open Command Prompt and check:
    py --version
It should show Python 3.11.x.

STEP 3: OPEN TERMINAL IN THE PROJECT FOLDER
In VS Code, choose File > Open Folder and select playsense_project.
Choose Terminal > New Terminal.
The terminal should show the playsense_project folder.

STEP 4: CREATE A VIRTUAL ENVIRONMENT
Run:
    py -3.11 -m venv venv

Activate it in PowerShell:
    .\venv\Scripts\Activate.ps1

If PowerShell blocks activation, run this once in that terminal:
    Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
Then activate again:
    .\venv\Scripts\Activate.ps1

If you use Command Prompt instead:
    venv\Scripts\activate.bat

When activated, (venv) appears at the beginning of the terminal line.

STEP 5: INSTALL LIBRARIES
Run:
    python -m pip install --upgrade pip
Then:
    pip install -r requirements.txt

Installation may take a few minutes.

STEP 6: START PLAYSENSE
Run:
    python app.py

You should see a local address similar to:
    http://127.0.0.1:5000

Hold Ctrl and click the address, or copy it into Chrome/Edge.

STEP 7: USE THE APPLICATION
1. Click Create an account.
2. Register a username and password.
3. Log in.
4. Choose Analyze.
5. Select Squats, Lunges or Vertical Jumps.
6. Upload a short MP4 video with the full body visible.
7. Click Upload and analyze.
8. Review the results and open History.

STEP 8: STOP THE SERVER
Return to the terminal and press Ctrl+C.

NEXT TIME YOU OPEN THE PROJECT
1. Open the playsense_project folder.
2. Open a terminal in that folder.
3. Activate the environment:
       .\venv\Scripts\Activate.ps1
4. Start the app:
       python app.py
5. Open http://127.0.0.1:5000

TROUBLESHOOTING
- "py is not recognized": Python may not be installed or PATH is not set. Reinstall Python and tick Add Python to PATH.
- "No module named flask": activate venv, then run pip install -r requirements.txt.
- MediaPipe installation fails: confirm Python is 3.11 64-bit, then retry pip install -r requirements.txt.
- Video cannot be opened: convert it to MP4 (H.264) and try again.
- No landmarks detected: use good lighting, keep the entire body visible and try a shorter video.
- Port 5000 is in use: close the other Flask application or change the port in app.py.

PROJECT STRUCTURE
app.py                 Flask application and routes
analyzer.py            Video processing and pose analysis
requirements.txt       Python libraries
playsense.db           Created automatically when the app starts
uploads/               Uploaded videos
templates/             HTML pages
static/css/style.css   Website styling
outputs/               Reserved for future annotated video output

ACADEMIC PRESENTATION NOTE
Describe this as a prototype using pretrained MediaPipe Pose for landmark detection
and your own rule-based analysis for exercise feedback. Do not describe the angle
thresholds as medically validated.
