import tkinter as tk
from tkinter import messagebox
import subprocess
from pathlib import Path

# --- Path setup ---
exercise_scripts = {
    "Jumping Jacks": "exercises/jumping_jacks.py",
    "Push-ups": "exercises/pushups.py",
    "Lunges": "exercises/lunges.py",
    "Squats": "exercises/squats.py"   # Added Squats
}

demo_videos = {
    "Jumping Jacks": "demo_videos/jumping_jacks_demo.mp4",
    "Push-ups": "demo_videos/pushups_demo.mp4",
    "Lunges": "demo_videos/lunges_demo.mp4",
    "Squats": "demo_videos/squats_demo.mp4"   # Added Squats demo
}

# --- Launch exercise script ---
def launch_exercise(ex_name):
    script_path = exercise_scripts.get(ex_name)
    if not Path(script_path).exists():
        messagebox.showerror("Error", f"{script_path} not found!")
        return
    # Run in separate process
    subprocess.Popen(["python", script_path], shell=True)

# --- Launch demo video ---
def launch_demo(ex_name):
    demo_path = demo_videos.get(ex_name)
    if not Path(demo_path).exists():
        messagebox.showerror("Error", f"Demo video not found: {demo_path}")
        return
    # Play video using OpenCV window
    import cv2
    cap = cv2.VideoCapture(demo_path)
    if not cap.isOpened():
        messagebox.showerror("Error", "Cannot open demo video!")
        return
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret: 
            break
        cv2.imshow(f"Demo - {ex_name}", frame)
        if cv2.waitKey(30) & 0xFF == ord('q'): 
            break
    cap.release()
    cv2.destroyAllWindows()

# --- GUI ---
root = tk.Tk()
root.title("GYM POSTURE DETECTION")
root.geometry("500x550")
root.configure(bg="#1e1e1e")

title = tk.Label(root, text="GYM POSTURE DETECTION", font=("Arial", 24, "bold"), bg="#1e1e1e", fg="#00ffcc")
title.pack(pady=20)

btn_frame = tk.Frame(root, bg="#1e1e1e")
btn_frame.pack(pady=20)

# --- Create buttons dynamically ---
for ex_name in exercise_scripts.keys():
    ex_label = tk.Label(btn_frame, text=ex_name, font=("Arial", 16), bg="#1e1e1e", fg="#ffffff")
    ex_label.pack(pady=10)

    button_frame = tk.Frame(btn_frame, bg="#1e1e1e")
    button_frame.pack(pady=5)

    start_btn = tk.Button(button_frame, text="Start", font=("Arial", 12), bg="#00ccff", fg="#000000",
                          width=10, command=lambda n=ex_name: launch_exercise(n))
    start_btn.pack(side="left", padx=5)

    demo_btn = tk.Button(button_frame, text="Demo", font=("Arial", 12), bg="#00ff99", fg="#000000",
                         width=10, command=lambda n=ex_name: launch_demo(n))
    demo_btn.pack(side="left", padx=5)

# --- Exit button ---
exit_btn = tk.Button(root, text="Exit", font=("Arial", 14), bg="#ff4d4d", fg="#000000", width=15, command=root.destroy)
exit_btn.pack(pady=40)

root.mainloop()