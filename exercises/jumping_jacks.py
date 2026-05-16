import cv2, mediapipe as mp, time, pyttsx3, threading, os
from pathlib import Path
import openpyxl

exercise_name = "Jumping Jacks"

# --- Voice ---
def speak(text):
    def talk():
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()
    threading.Thread(target=talk, daemon=True).start()

# --- Directories ---
workout_dir = Path(f"workouts/{exercise_name.lower().replace(' ','_')}")
screenshot_dir = Path(f"screenshots/{exercise_name.lower().replace(' ','_')}")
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

state = {"reps":0,"stage":"down","alert_time":0,"msg":"READY TO START","clr":(255,255,255),
         "recording":False,"rec_start_time":0,"screenshot_count":0}

# --- Exercise Logic ---
def exercise_logic(lm, state):
    try:
        l_sh,r_sh = lm[mp_pose.PoseLandmark.LEFT_SHOULDER.value], lm[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
        l_w,r_w = lm[mp_pose.PoseLandmark.LEFT_WRIST.value], lm[mp_pose.PoseLandmark.RIGHT_WRIST.value]
        l_a,r_a = lm[mp_pose.PoseLandmark.LEFT_ANKLE.value], lm[mp_pose.PoseLandmark.RIGHT_ANKLE.value]
        leg_dist = abs(l_a.x - r_a.x)
        sh_width = abs(l_sh.x - r_sh.x)
        hands_up = l_w.y < l_sh.y and r_w.y < r_sh.y
        legs_out = leg_dist > (sh_width*1.15)
        t = time.time()
        if t < state["alert_time"]: return
        msg,clr = "KEEP PUSHING",(0,255,0)
        if state["stage"]=="down":
            if hands_up and legs_out: state["stage"]="up"; msg="PERFECT"
            elif not hands_up and legs_out: msg,clr="ARMS UP!",(0,0,255); state["alert_time"]=t+1.2; speak("Arms up")
            elif hands_up and not legs_out: msg,clr="WIDER!",(0,165,255); state["alert_time"]=t+1.2; speak("Wider legs")
        elif state["stage"]=="up":
            if l_w.y>l_sh.y and leg_dist<(sh_width*1.1):
                state["stage"]="down"; state["reps"]+=1; msg,clr="GOOD JOB!",(255,255,0)
                state["alert_time"]=t+0.8; speak(str(state["reps"]))
        state["msg"],state["clr"]=msg,clr
    except: pass

# --- Sidebar ---
def draw_sidebar(frame,state):
    h,w,_=frame.shape
    overlay=frame.copy()
    cv2.rectangle(overlay,(0,0),(230,h),(20,20,20),-1)
    cv2.addWeighted(overlay,0.7,frame,0.3,0,frame)
    cv2.putText(frame,"JUMPING JACKS",(15,60),cv2.FONT_HERSHEY_TRIPLEX,0.8,(255,255,255),2)
    cv2.line(frame,(5,80),(230,80),(100,100,100),1)
    cv2.putText(frame,"REPS",(30,140),cv2.FONT_HERSHEY_SIMPLEX,0.5,(150,150,150),1)
    cv2.putText(frame,f"{state['reps']:02d}",(30,210),cv2.FONT_HERSHEY_TRIPLEX,2.5,(255,255,255),4)
    cv2.putText(frame,"FEEDBACK",(30,280),cv2.FONT_HERSHEY_SIMPLEX,0.5,(150,150,150),1)
    cv2.putText(frame,state["msg"],(20,330),cv2.FONT_HERSHEY_SIMPLEX,0.8,state["clr"],2)
    # Buttons
    rec_color = (0,0,255) if state["recording"] else (100,100,100)
    cv2.rectangle(frame,(15,h-90),(120,h-50),rec_color,-1)
    cv2.putText(frame,"RECORD",(30,h-65),cv2.FONT_HERSHEY_SIMPLEX,0.5,(255,255,255),1)
    demo_color=(50,150,50)
    cv2.rectangle(frame,(120,h-90),(230,h-50),demo_color,-1)
    cv2.putText(frame,"DEMO",(145,h-65),cv2.FONT_HERSHEY_SIMPLEX,0.5,(255,255,255),1)
    cv2.putText(frame,f"Press (S) for ScreenShot",(15,h-100),cv2.FONT_HERSHEY_SIMPLEX,0.5,(255,255,0),1)

def log_workout(exercise,reps):
    from datetime import datetime
    wb=openpyxl.load_workbook(excel_file)
    ws=wb.active
    now=datetime.now()
    ws.append([now.strftime("%Y-%m-%d"),now.strftime("%H:%M:%S"),exercise,reps])
    wb.save(excel_file)

# --- Main ---
cap=cv2.VideoCapture(0)
win_name=f"{exercise_name} - AI Coach"
cv2.namedWindow(win_name,cv2.WINDOW_NORMAL)
cv2.setWindowProperty(win_name,cv2.WND_PROP_FULLSCREEN,cv2.WINDOW_FULLSCREEN)
out=None
demo_video_path=f"demo_videos/{exercise_name.lower().replace(' ','_')}_demo.mp4"

while cap.isOpened():
    ret,frame=cap.read()
    if not ret: break
    frame=cv2.flip(frame,1)
    results=pose.process(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
    if results.pose_landmarks:
        exercise_logic(results.pose_landmarks.landmark,state)
        mp_drawing.draw_landmarks(frame,results.pose_landmarks,mp_pose.POSE_CONNECTIONS,
                                  mp_drawing.DrawingSpec(color=(255,255,255),thickness=1,circle_radius=1),
                                  mp_drawing.DrawingSpec(color=(state["clr"]),thickness=2))
    draw_sidebar(frame,state)
    if state["recording"] and out is not None: out.write(frame)
    cv2.imshow(win_name,frame)
    key=cv2.waitKey(1)&0xFF
    if key==ord('q'): break
    elif key==ord('r'):
        if not state["recording"]:
            state["recording"]=True
            state["rec_start_time"]=time.time()
            filename=workout_dir/f"{exercise_name.lower().replace(' ','_')}_{int(time.time())}.avi"
            fourcc=cv2.VideoWriter_fourcc(*'XVID')
            out=cv2.VideoWriter(str(filename),fourcc,20.0,(int(cap.get(3)),int(cap.get(4))))
            speak("Recording started")
        else:
            state["recording"]=False
            out.release(); out=None
            speak("Recording saved")
            log_workout(exercise_name,state["reps"])
            state["reps"]=0; state["screenshot_count"]=0
    elif key==ord('s'):
        ss_filename=screenshot_dir/f"screenshot_{int(time.time())}.png"
        cv2.imwrite(str(ss_filename),frame)
        state["screenshot_count"]+=1
        speak("Screenshot taken")
    elif key==ord('d'):
        if os.path.exists(demo_video_path):
            cap_demo=cv2.VideoCapture(demo_video_path)
            while cap_demo.isOpened():
                ret2,frame2=cap_demo.read()
                if not ret2: break
                cv2.imshow(f"Demo - {exercise_name}",frame2)
                if cv2.waitKey(30)&0xFF==ord('q'): break
            cap_demo.release()

cap.release()
if out is not None: out.release()
cv2.destroyAllWindows()