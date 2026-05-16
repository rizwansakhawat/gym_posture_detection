import cv2, mediapipe as mp, time, pyttsx3, threading, os
from pathlib import Path
import openpyxl
import numpy as np

exercise_name = "Squats"

# --- Voice ---
def speak(text):
    def talk():
        try:
            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
        except: pass
    threading.Thread(target=talk, daemon=True).start()

# --- Directories ---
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

# --- Mediapipe ---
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

# --- Exercise Logic (Squats) ---
def exercise_logic(lm, state):
    try:
        # Landmarks
        r_sh = [lm[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].x, lm[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].y]
        l_sh = [lm[mp_pose.PoseLandmark.LEFT_SHOULDER.value].x, lm[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y]
        r_hip = [lm[mp_pose.PoseLandmark.RIGHT_HIP.value].x, lm[mp_pose.PoseLandmark.RIGHT_HIP.value].y]
        r_kn = [lm[mp_pose.PoseLandmark.RIGHT_KNEE.value].x, lm[mp_pose.PoseLandmark.RIGHT_KNEE.value].y]
        r_ank = [lm[mp_pose.PoseLandmark.RIGHT_ANKLE.value].x, lm[mp_pose.PoseLandmark.RIGHT_ANKLE.value].y]
        
        # Wrists for Hands Check
        rw = [lm[mp_pose.PoseLandmark.RIGHT_WRIST.value].x, lm[mp_pose.PoseLandmark.RIGHT_WRIST.value].y]
        lw = [lm[mp_pose.PoseLandmark.LEFT_WRIST.value].x, lm[mp_pose.PoseLandmark.LEFT_WRIST.value].y]

        knee_angle = calculate_angle(r_hip, r_kn, r_ank)
        t = time.time()
        
        if t < state["alert_time"]: return

        # STRICT HANDS CHECK
        hand_dist = np.sqrt((rw[0] - lw[0])**2 + (rw[1] - lw[1])**2)
        is_at_chest_height = rw[1] < r_hip[1] and rw[1] > r_sh[1]
        
        if hand_dist > 0.12 or not is_at_chest_height:
            state["msg"], state["clr"] = "STRAIGHT HANDS", (0, 0, 255) # RED
            return 

        # Movement Logic
        if knee_angle > 165: 
            if state["stage"] == "down":
                state["reps"] += 1
                speak(str(state["reps"]))
                state["alert_time"] = t + 1.0
            state["stage"] = "up"
            state["msg"], state["clr"] = "BEND YOUR KNEES", (0, 255, 0) # GREEN

        elif 135 < knee_angle <= 165: 
            state["msg"], state["clr"] = "GO DOWN", (0, 255, 255) # YELLOW
            
        elif knee_angle <= 135: 
            state["stage"] = "down"
            state["msg"], state["clr"] = "EXCELLENT DEPTH", (255, 255, 0) # BLUE
            
    except: pass

# --- Sidebar (Jumping Jacks Style) ---
def draw_sidebar(frame, state):
    h, w, _ = frame.shape
    overlay = frame.copy()
    cv2.rectangle(overlay, (0,0), (270, h), (20,20,20), -1)
    cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
    
    cv2.putText(frame, "SQUATS", (15, 60), cv2.FONT_HERSHEY_TRIPLEX, 0.8, (255,255,255), 2)
    cv2.line(frame, (5, 80), (230, 80), (100, 100, 100), 1)
    
    cv2.putText(frame, "REPS", (30, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)
    cv2.putText(frame, f"{state['reps']:02d}", (30, 210), cv2.FONT_HERSHEY_TRIPLEX, 2.5, (255, 255, 255), 4)
    
    cv2.putText(frame, "FEEDBACK", (30, 280), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)
    cv2.putText(frame, state["msg"], (20, 330), cv2.FONT_HERSHEY_SIMPLEX, 0.8, state["clr"], 2)

    # Buttons (Exact JJ Style)
    rec_color = (0,0,255) if state["recording"] else (100,100,100)
    cv2.rectangle(frame, (15, h-90), (120, h-50), rec_color, -1)
    cv2.putText(frame, "RECORD", (30, h-65), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)
    
    demo_color = (50, 150, 50)
    cv2.rectangle(frame, (120, h-90), (230, h-50), demo_color, -1)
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
win_name = "Squats - AI Coach"
cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
cv2.setWindowProperty(win_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
out = None
demo_video_path = f"demo_videos/squats_demo.mp4"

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
    
    if state["recording"] and out is not None:
        out.write(frame)
        
    cv2.imshow(win_name, frame)
    key = cv2.waitKey(1) & 0xFF
    
    if key == ord('q'): break
    elif key == ord('r'):
        if not state["recording"]:
            state["recording"] = True
            filename = workout_dir/f"squat_{int(time.time())}.avi"
            fourcc = cv2.VideoWriter_fourcc(*'XVID')
            out = cv2.VideoWriter(str(filename), fourcc, 20.0, (int(cap.get(3)), int(cap.get(4))))
            speak("Recording started")
        else:
            state["recording"] = False
            if out: out.release(); out = None
            speak("Recording saved")
            log_workout(exercise_name, state["reps"])
            state["reps"] = 0
    elif key == ord('s'):
        ss_filename = screenshot_dir/f"screenshot_{int(time.time())}.png"
        cv2.imwrite(str(ss_filename), frame)
        state["screenshot_count"] += 1
        speak("Screenshot taken")
    elif key == ord('d'):
        if os.path.exists(demo_video_path):
            cap_demo = cv2.VideoCapture(demo_video_path)
            while cap_demo.isOpened():
                ret2, frame2 = cap_demo.read()
                if not ret2: break
                cv2.imshow(f"Demo - {exercise_name}", frame2)
                if cv2.waitKey(30) & 0xFF == ord('q'): break
            cap_demo.release()
            cv2.destroyWindow(f"Demo - {exercise_name}")

cap.release()
if out: out.release()
cv2.destroyAllWindows()