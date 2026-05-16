git import cv2, mediapipe as mp, time, pyttsx3, threading, os
from pathlib import Path
import numpy as np
import openpyxl

exercise_name = "Lunges"

# --- Voice ---
def speak(text):
    def talk():
        try:
            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
        except: pass
    threading.Thread(target=talk, daemon=True).start()

# --- Setup Directories & Excel ---
workout_dir = Path(f"workouts/{exercise_name.lower()}")
screenshot_dir = Path(f"screenshots/{exercise_name.lower()}")
workout_dir.mkdir(parents=True, exist_ok=True)
screenshot_dir.mkdir(parents=True, exist_ok=True)
excel_file = Path("workout_log.xlsx")

if not excel_file.exists():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Date", "Time", "Exercise", "Reps"])
    wb.save(excel_file)

mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils
pose = mp_pose.Pose(min_detection_confidence=0.8, min_tracking_confidence=0.8)

state = {"reps":0, "stage":"up", "alert_time":0, "msg":"READY TO START", "clr":(255,255,255),
         "recording":False, "screenshot_count":0}

def calculate_angle(a, b, c):
    a, b, c = np.array(a), np.array(b), np.array(c)
    radians = np.arctan2(c[1]-b[1], c[0]-b[0]) - np.arctan2(a[1]-b[1], a[0]-b[0])
    angle = np.abs(radians*180.0/np.pi)
    if angle > 180.0: angle = 360-angle
    return angle

# --- Exercise Logic (Lunges) ---
def exercise_logic(lm, state):
    try:
        # Landmarks (Right Side Profile works best)
        hip = [lm[mp_pose.PoseLandmark.RIGHT_HIP.value].x, lm[mp_pose.PoseLandmark.RIGHT_HIP.value].y]
        knee = [lm[mp_pose.PoseLandmark.RIGHT_KNEE.value].x, lm[mp_pose.PoseLandmark.RIGHT_KNEE.value].y]
        ankle = [lm[mp_pose.PoseLandmark.RIGHT_ANKLE.value].x, lm[mp_pose.PoseLandmark.RIGHT_ANKLE.value].y]
        shoulder = [lm[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].x, lm[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].y]
        toe = [lm[mp_pose.PoseLandmark.RIGHT_FOOT_INDEX.value].x, lm[mp_pose.PoseLandmark.RIGHT_FOOT_INDEX.value].y]

        knee_angle = calculate_angle(hip, knee, ankle)
        back_tilt = abs(shoulder[0] - hip[0]) # Vertical alignment check
        
        t = time.time()
        if t < state["alert_time"]: return

        msg, clr = "KEEP GOING", (0, 255, 0) # Green default

        # 1. Back Posture Check
        if back_tilt > 0.15:
            msg, clr = "STRAIGHT BACK", (0, 165, 255) # Orange
            state["alert_time"] = t + 1.0
            speak("Straighten your back")

        # 2. Knee over Toe Check (Safety)
        elif knee[0] > toe[0] + 0.05:
            msg, clr = "KNEE OVER TOE", (0, 0, 255) # Red
            state["alert_time"] = t + 1.2
            speak("Watch your knee position")

        # 3. Movement Logic
        if knee_angle > 160: # Standing
            if state["stage"] == "down":
                state["reps"] += 1
                speak(str(state["reps"]))
                state["alert_time"] = t + 0.8
            state["stage"] = "up"
            msg = "STEP & DROP"

        elif 110 < knee_angle <= 160: # Going down
            msg = "GO DEEPER"
            clr = (0, 255, 255) # Yellow

        elif knee_angle <= 110: # Target Depth
            state["stage"] = "down"
            msg, clr = "PERFECT LUNGE", (255, 255, 0) # Cyan/Blueish
            
        state["msg"], state["clr"] = msg, clr
    except: pass

# --- Sidebar (Jumping Jacks Style) ---
def draw_sidebar(frame, state):
    h, w, _ = frame.shape
    overlay = frame.copy()
    cv2.rectangle(overlay, (0,0), (230, h), (20,20,20), -1)
    cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
    
    cv2.putText(frame, "LUNGES AI", (15, 60), cv2.FONT_HERSHEY_TRIPLEX, 0.8, (255,255,255), 2)
    cv2.line(frame, (5, 80), (230, 80), (100, 100, 100), 1)
    
    cv2.putText(frame, "REPS", (30, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)
    cv2.putText(frame, f"{state['reps']:02d}", (30, 210), cv2.FONT_HERSHEY_TRIPLEX, 2.5, (255, 255, 255), 4)
    
    cv2.putText(frame, "FEEDBACK", (30, 280), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)
    cv2.putText(frame, state["msg"], (15, 330), cv2.FONT_HERSHEY_SIMPLEX, 0.7, state["clr"], 2)

    # Buttons
    rec_color = (0,0,255) if state["recording"] else (100,100,100)
    cv2.rectangle(frame, (15, h-90), (120, h-50), rec_color, -1)
    cv2.putText(frame, "RECORD", (30, h-65), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)
    
    cv2.rectangle(frame, (120, h-90), (230, h-50), (50, 150, 50), -1)
    cv2.putText(frame, "DEMO", (145, h-65), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)
    
    cv2.putText(frame, f"Press (S) for ScreenShot", (15, h-100), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)

def log_workout(exercise, reps):
    from datetime import datetime
    try:
        wb = openpyxl.load_workbook(excel_file)
        ws = wb.active
        now = datetime.now()
        ws.append([now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S"), exercise, reps])
        wb.save(excel_file)
    except: pass

# --- Main ---
cap = cv2.VideoCapture(0)
win_name = "Lunges - AI Coach"
cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
cv2.setWindowProperty(win_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
out = None
demo_video_path = "demo_videos/lunges_demo.mp4"

while cap.isOpened():
    ret, frame = cap.read()
    if not ret: break
    frame = cv2.flip(frame, 1)
    results = pose.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    
    if results.pose_landmarks:
        exercise_logic(results.pose_landmarks.landmark, state)
        mp_drawing.draw_landmarks(frame, results.pose_landmarks, mp_pose.POSE_CONNECTIONS,
                                  mp_drawing.DrawingSpec(color=(255,255,255), thickness=1, circle_radius=1),
                                  mp_drawing.DrawingSpec(color=state["clr"], thickness=2))
                                  
    draw_sidebar(frame, state)
    if state["recording"] and out: out.write(frame)
    
    cv2.imshow(win_name, frame)
    key = cv2.waitKey(1) & 0xFF
    
    if key == ord('q'): break
    elif key == ord('r'):
        state["recording"] = not state["recording"]
        if state["recording"]:
            filename = workout_dir/f"lunge_{int(time.time())}.avi"
            out = cv2.VideoWriter(str(filename), cv2.VideoWriter_fourcc(*'XVID'), 20.0, (int(cap.get(3)), int(cap.get(4))))
            speak("Recording started")
        else:
            if out: out.release(); out = None
            speak("Recording saved")
            log_workout(exercise_name, state["reps"])
    elif key == ord('s'):
        ss_filename = screenshot_dir/f"ss_{int(time.time())}.png"
        cv2.imwrite(str(ss_filename), frame)
        speak("Screenshot taken")
    elif key == ord('d'):
        if os.path.exists(demo_video_path):
            cap_d = cv2.VideoCapture(demo_video_path)
            while cap_d.isOpened():
                r, f = cap_d.read()
                if not r: break
                cv2.imshow(f"Demo - {exercise_name}", f)
                if cv2.waitKey(25) & 0xFF == ord('q'): break
            cap_d.release()
            cv2.destroyWindow(f"Demo - {exercise_name}")

cap.release()
cv2.destroyAllWindows()