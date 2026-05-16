import cv2, mediapipe as mp, time, pyttsx3, threading, os
from pathlib import Path
import numpy as np

# --- Setup Paths ---
workout_dir = Path("workouts/pushups")
workout_dir.mkdir(parents=True, exist_ok=True)
demo_video_path = "demo_video.mp4" # Apni video file ka naam yahan likhein

# --- Voice ---
def speak(text):
    def talk():
        try:
            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
        except: pass
    threading.Thread(target=talk, daemon=True).start()

def calculate_angle(a, b, c):
    a, b, c = np.array(a), np.array(b), np.array(c)
    radians = np.arctan2(c[1]-b[1], c[0]-b[0]) - np.arctan2(a[1]-b[1], a[0]-b[0])
    angle = np.abs(radians*180.0/np.pi)
    if angle > 180.0: angle = 360-angle
    return angle

# --- Mediapipe Init ---
mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils
pose = mp_pose.Pose(min_detection_confidence=0.8, min_tracking_confidence=0.8)

state = {
    "reps": 0, "stage": "up", "alert_time": 0, 
    "msg": "READY", "clr": (255, 255, 255),
    "recording": False, "demo_mode": False
}

# --- Strict Logic ---
def exercise_logic(lm, state):
    try:
        sh = [lm[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].x, lm[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].y]
        el = [lm[mp_pose.PoseLandmark.RIGHT_ELBOW.value].x, lm[mp_pose.PoseLandmark.RIGHT_ELBOW.value].y]
        wr = [lm[mp_pose.PoseLandmark.RIGHT_WRIST.value].x, lm[mp_pose.PoseLandmark.RIGHT_WRIST.value].y]
        hip = [lm[mp_pose.PoseLandmark.RIGHT_HIP.value].x, lm[mp_pose.PoseLandmark.RIGHT_HIP.value].y]
        ankle = [lm[mp_pose.PoseLandmark.RIGHT_ANKLE.value].x, lm[mp_pose.PoseLandmark.RIGHT_ANKLE.value].y]

        elbow_angle = calculate_angle(sh, el, wr)
        body_angle = calculate_angle(sh, hip, ankle)
        
        t = time.time()
        if t < state["alert_time"]: return

        if body_angle < 160:
            state["msg"], state["clr"] = "KEEP BODY STRAIGHT", (0, 0, 255)
            return

        if elbow_angle > 155:
            if state["stage"] == "down":
                state["reps"] += 1
                speak(str(state["reps"]))
                state["alert_time"] = t + 1.0
            state["stage"] = "up"
            state["msg"], state["clr"] = "GO DOWN", (0, 255, 0)
        elif elbow_angle < 110:
            state["stage"] = "down"
            state["msg"], state["clr"] = "PERFECT FORM", (255, 255, 0)
    except: pass

# --- UI Drawing ---
def draw_ui(frame, state, demo_cap=None):
    h, w, _ = frame.shape
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (260, h), (20, 20, 20), -1)
    cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)

    cv2.putText(frame, "PUSHUPS", (30, 60), cv2.FONT_HERSHEY_TRIPLEX, 0.8, (255, 255, 255), 2)
    cv2.putText(frame, "REPS", (30, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)
    cv2.putText(frame, f"{state['reps']:02d}", (30, 210), cv2.FONT_HERSHEY_TRIPLEX, 2.5, (255, 255, 255), 4)
    
    # Status Message
    cv2.putText(frame, "STATUS", (30, 280), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)
    cv2.putText(frame, state["msg"], (30, 320), cv2.FONT_HERSHEY_SIMPLEX, 0.6, state["clr"], 2)

    # Demo Video Rendering
    if state["demo_mode"] and demo_cap:
        ret_d, d_frame = demo_cap.read()
        if not ret_d: demo_cap.set(cv2.CAP_PROP_POS_FRAMES, 0); ret_d, d_frame = demo_cap.read()
        if ret_d:
            d_frame = cv2.resize(d_frame, (200, 150))
            frame[350:500, 30:230] = d_frame
            cv2.putText(frame, "DEMO VIDEO", (30, 345), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)

    # Buttons (Static Colors)
    r_btn_clr = (0, 0, 255) if state["recording"] else (0, 0, 150)
    cv2.rectangle(frame, (30, h-90), (120, h-50), r_btn_clr, -1)
    cv2.putText(frame, "REC (R)", (45, h-65), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
    
    d_btn_clr = (0, 150, 0) if state["demo_mode"] else (0, 80, 0)
    cv2.rectangle(frame, (140, h-90), (230, h-50), d_btn_clr, -1)
    cv2.putText(frame, "DEMO (D)", (155, h-65), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)


# --- Main Setup ---
cap = cv2.VideoCapture(0)
demo_cap = cv2.VideoCapture(demo_video_path) if os.path.exists(demo_video_path) else None

win_name = "Pushup AI Coach"
cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
cv2.setWindowProperty(win_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN) # Laptop Full Screen Fix

out = None

while cap.isOpened():
    ret, frame = cap.read()
    if not ret: break
    frame = cv2.flip(frame, 1)
    results = pose.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    
    if results.pose_landmarks:
        exercise_logic(results.pose_landmarks.landmark, state)
        mp_drawing.draw_landmarks(frame, results.pose_landmarks, mp_pose.POSE_CONNECTIONS,
                                  mp_drawing.DrawingSpec(color=(255,255,255), thickness=1, circle_radius=1),
                                  mp_drawing.DrawingSpec(color=state["clr"], thickness=3))
                                  
    draw_ui(frame, state, demo_cap)
    
    if state["recording"] and out: out.write(frame)
    
    cv2.imshow(win_name, frame)
    
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'): break
    
    # Record Logic
    elif key == ord('r'):
        state["recording"] = not state["recording"]
        if state["recording"]:
            fourcc = cv2.VideoWriter_fourcc(*'XVID')
            out = cv2.VideoWriter(str(workout_dir/f"pushup_{int(time.time())}.avi"), fourcc, 20.0, (640, 480))
            speak("Recording started")
        else:
            if out: out.release(); out = None
            speak("Recording saved")
            
    # Demo Logic
    elif key == ord('d'):
        state["demo_mode"] = not state["demo_mode"]
        speak("Demo mode" if state["demo_mode"] else "Workout mode")

cap.release()
if demo_cap: demo_cap.release()
cv2.destroyAllWindows()