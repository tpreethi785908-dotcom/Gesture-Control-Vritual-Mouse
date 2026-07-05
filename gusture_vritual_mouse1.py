import tkinter as tk
import cv2
import mediapipe as mp
import pyautogui
import numpy as np
import math
import time
import threading

# -------------------------------
# GLOBAL CONTROL
# -------------------------------
running = False

# Screen size
screen_width, screen_height = pyautogui.size()

# MediaPipe setup
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

# Prevent pyautogui fail-safe issues
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0


# -------------------------------
# FUNCTION TO CHECK FINGER STATE
# -------------------------------
def finger_up(landmarks, tip, pip):
    """
    Check whether finger is up
    """
    return landmarks[tip].y < landmarks[pip].y


# -------------------------------
# START BUTTON FUNCTION
# -------------------------------
def start_mouse():
    global running

    if not running:
        running = True
        threading.Thread(target=run_virtual_mouse, daemon=True).start()


# -------------------------------
# STOP BUTTON FUNCTION
# -------------------------------
def stop_mouse():
    global running
    running = False


# -------------------------------
# MAIN VIRTUAL MOUSE FUNCTION
# -------------------------------
def run_virtual_mouse():
    global running

    # Webcam
    cap = cv2.VideoCapture(0)

    # Hand detector
    hands = mp_hands.Hands(
        max_num_hands=1,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.7
    )

    click_delay = 0.4
    last_click_time = 0

    while running:
        success, frame = cap.read()

        if not success:
            continue

        # Mirror effect
        frame = cv2.flip(frame, 1)

        # Convert to RGB
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = hands.process(rgb)

        if result.multi_hand_landmarks:
            for hand_landmarks in result.multi_hand_landmarks:

                # Draw hand landmarks
                mp_draw.draw_landmarks(
                    frame,
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS
                )

                landmarks = hand_landmarks.landmark
                h, w, _ = frame.shape

                # -------------------------------
                # INDEX FINGER POSITION
                # -------------------------------
                index_x = int(landmarks[8].x * w)
                index_y = int(landmarks[8].y * h)

                # Map webcam position to screen
                screen_x = np.interp(index_x, [0, w], [0, screen_width])
                screen_y = np.interp(index_y, [0, h], [0, screen_height])

                # -------------------------------
                # FINGER STATES
                # -------------------------------
                thumb_open = abs(landmarks[4].x - landmarks[3].x) > 0.04

                index_up = finger_up(landmarks, 8, 6)
                middle_up = finger_up(landmarks, 12, 10)
                ring_up = finger_up(landmarks, 16, 14)
                pinky_up = finger_up(landmarks, 20, 18)

                # Thumb + Index distance
                thumb_index_dist = math.hypot(
                    landmarks[4].x - landmarks[8].x,
                    landmarks[4].y - landmarks[8].y
                )

                current_time = time.time()

                # =================================================
                # SCROLL DOWN → Thumb + Index Finger Close
                # =================================================
                if thumb_index_dist < 0.05 and not middle_up and not ring_up:
                    pyautogui.scroll(-80)
                    time.sleep(0.15)
                    continue

                # =================================================
                # SCROLL UP → Pinky Up Only
                # =================================================
                if pinky_up and not index_up:
                    pyautogui.scroll(80)
                    time.sleep(0.15)
                    continue

                # =================================================
                # CURSOR MOVE → Only Index Finger Up
                # =================================================
                if index_up and not middle_up:
                    pyautogui.moveTo(screen_x, screen_y)

                # =================================================
                # RIGHT CLICK → Index + Middle
                # =================================================
                if index_up and middle_up and not ring_up:
                    if current_time - last_click_time > click_delay:
                        pyautogui.rightClick()
                        last_click_time = current_time

                # =================================================
                # LEFT CLICK → Index + Middle + Thumb Close
                # =================================================
                if index_up and middle_up and thumb_index_dist < 0.05:
                    if current_time - last_click_time > click_delay:
                        pyautogui.click()
                        last_click_time = current_time

                # =================================================
                # DOUBLE CLICK → Index + Middle + Ring
                # =================================================
                if index_up and middle_up and ring_up:
                    if current_time - last_click_time > click_delay:
                        pyautogui.doubleClick()
                        last_click_time = current_time

                # =================================================
                # CLOSE TAB → Fist
                # =================================================
                fist = (
                    not index_up and
                    not middle_up and
                    not ring_up and
                    not pinky_up
                )

                if fist and current_time - last_click_time > 1.5:
                    pyautogui.hotkey("ctrl", "w")
                    last_click_time = current_time

        # Show webcam window
        cv2.imshow("Gesture Control Virtual Mouse", frame)

        # Press Q to quit
        if cv2.waitKey(1) & 0xFF == ord("q"):
            running = False
            break

    cap.release()
    cv2.destroyAllWindows()


# -------------------------------
# GUI PART
# -------------------------------
root = tk.Tk()
root.title("AI Virtual Mouse")

# Full screen
root.state("zoomed")  # For Windows

root.configure(bg="#f0f0f0")

# Title
title = tk.Label(
    root,
    text="AI Virtual Mouse",
    font=("Arial", 28, "bold"),
    bg="#f0f0f0"
)
title.pack(pady=50)

# Start Button
start_btn = tk.Button(
    root,
    text="Start",
    command=start_mouse,
    width=20,
    height=2,
    font=("Arial", 14)
)
start_btn.pack(pady=20)

# Stop Button
stop_btn = tk.Button(
    root,
    text="Stop",
    command=stop_mouse,
    width=20,
    height=2,
    font=("Arial", 14)
)
stop_btn.pack(pady=20)

# Exit Button
exit_btn = tk.Button(
    root,
    text="Exit",
    command=root.quit,
    width=20,
    height=2,
    font=("Arial", 14)
)
exit_btn.pack(pady=20)

root.mainloop()
