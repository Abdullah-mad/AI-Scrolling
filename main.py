"""
AI Scrolling - Haath ke gesture se computer scroll karo
========================================================

Gestures:
    Sirf index finger upar   -> Scroll UP
    Sirf index finger neeche -> Scroll DOWN
    Mutthi (fist)            -> Pause (koi scroll nahi)
    Pinch (angootha + index) -> Click
    Q dabao                  -> Program band
    + / - dabao              -> Scroll speed kam / zyada

Chalane se pehle:
    pip install -r requirements.txt
    python main.py

Tip: Browser ya PDF khol kar mouse pointer us page par rakho.
Camera wali window ko side par rakho, taake scroll page par ho.
"""

import math
import time

# ---------------------------------------------------------------------------
# Settings (in values ko apni marzi se change kar sakte ho)
# ---------------------------------------------------------------------------
CAMERA_INDEX = 0          # Agar external camera hai to 1 kar ke dekho
SCROLL_AMOUNT = 4         # Ek dafa mein kitna scroll ho
SCROLL_DELAY = 0.09       # Do scrolls ke darmiyan waqfa (seconds)
CLICK_COOLDOWN = 0.9      # Do clicks ke darmiyan kam se kam waqfa
STABLE_FRAMES = 3         # Gesture kitni frames stable rahe tab action ho
PINCH_DISTANCE = 0.05     # Angootha aur index kitne qareeb hon to pinch

# MediaPipe hand landmarks ke numbers
WRIST = 0
THUMB_TIP = 4
INDEX_MCP, INDEX_PIP, INDEX_TIP = 5, 6, 8
MIDDLE_PIP, MIDDLE_TIP = 10, 12
RING_PIP, RING_TIP = 14, 16
PINKY_PIP, PINKY_TIP = 18, 20


# ---------------------------------------------------------------------------
# Gesture pehchanne wala hissa (ye pure Python hai, camera ke baghair bhi
# test ho sakta hai)
# ---------------------------------------------------------------------------
def distance(point_a, point_b):
    """Do points ke darmiyan faasla nikalo."""
    return math.hypot(point_a[0] - point_b[0], point_a[1] - point_b[1])


def is_finger_extended(points, tip, pip):
    """
    Finger khuli hai ya band?

    Agar finger ki nok (tip) kalai (wrist) se zyada door hai to finger
    khuli hai. Agar nok kalai ke qareeb aa gayi hai to finger band hai.
    Ye tareeqa haath ghumaane par bhi kaam karta hai.
    """
    wrist = points[WRIST]
    return distance(points[tip], wrist) > distance(points[pip], wrist) * 1.08


def detect_gesture(points):
    """
    21 hand landmarks (x, y) le kar gesture ka naam wapas karo.

    Wapas milne wale naam:
        SCROLL_UP, SCROLL_DOWN, PAUSE, CLICK, READY, NONE
    """
    index_open = is_finger_extended(points, INDEX_TIP, INDEX_PIP)
    middle_open = is_finger_extended(points, MIDDLE_TIP, MIDDLE_PIP)
    ring_open = is_finger_extended(points, RING_TIP, RING_PIP)
    pinky_open = is_finger_extended(points, PINKY_TIP, PINKY_PIP)

    # 1) Pinch: angootha aur index finger ki nokain qareeb hon.
    #    Middle finger khuli ho to ye mutthi se alag pehchana jata hai.
    pinch_gap = distance(points[THUMB_TIP], points[INDEX_TIP])
    if pinch_gap < PINCH_DISTANCE and middle_open:
        return "CLICK"

    # 2) Mutthi: chaaron fingers band -> pause
    if not (index_open or middle_open or ring_open or pinky_open):
        return "PAUSE"

    # 3) Sirf index finger khuli ho to us ki direction dekho.
    #    Camera image mein y upar jaane se chhota hota hai.
    if index_open and not (middle_open or ring_open or pinky_open):
        tip_y = points[INDEX_TIP][1]
        base_y = points[INDEX_MCP][1]
        if tip_y < base_y - 0.08:
            return "SCROLL_UP"
        if tip_y > base_y + 0.08:
            return "SCROLL_DOWN"
        return "NONE"

    # 4) Poora haath khula -> ready, lekin koi action nahi
    if index_open and middle_open and ring_open and pinky_open:
        return "READY"

    return "NONE"


# ---------------------------------------------------------------------------
# Camera wala hissa
# ---------------------------------------------------------------------------
def main():
    # Ye imports yahan is liye hain taake upar wala gesture code
    # in libraries ke baghair bhi test ho sake.
    try:
        import cv2
        import mediapipe as mp
        import pyautogui
    except ImportError as error:
        print("Ek library missing hai:", error.name)
        print("Pehle ye command chalao:  pip install -r requirements.txt")
        return

    pyautogui.FAILSAFE = True  # Mouse ko screen ke corner par le jao to ruk jayega

    mp_hands = mp.solutions.hands
    mp_draw = mp.solutions.drawing_utils

    camera = cv2.VideoCapture(CAMERA_INDEX)
    if not camera.isOpened():
        print("Camera nahi khula. Check karo:")
        print("- Koi aur app to camera use nahi kar rahi?")
        print("- Windows Settings > Privacy > Camera mein permission on hai?")
        return

    scroll_amount = SCROLL_AMOUNT
    last_scroll_time = 0.0
    last_click_time = 0.0
    previous_gesture = "NONE"
    stable_count = 0

    print("AI Scrolling shuru ho gaya hai.")
    print("Browser/PDF par mouse rakho, phir index finger upar ya neeche karo.")
    print("Band karne ke liye camera window mein Q dabao.")

    with mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.7,
    ) as hands:
        while True:
            success, frame = camera.read()
            if not success:
                print("Camera se frame nahi mila, program band ho raha hai.")
                break

            # Mirror view, taake haath hilana natural lage
            frame = cv2.flip(frame, 1)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = hands.process(rgb_frame)

            gesture = "NONE"

            if result.multi_hand_landmarks:
                hand_landmarks = result.multi_hand_landmarks[0]
                mp_draw.draw_landmarks(
                    frame, hand_landmarks, mp_hands.HAND_CONNECTIONS
                )
                points = [(lm.x, lm.y) for lm in hand_landmarks.landmark]
                gesture = detect_gesture(points)

            # Gesture kuch frames stable rahe tab hi action lo,
            # is se ghalti se scroll/click nahi hota.
            if gesture == previous_gesture:
                stable_count += 1
            else:
                previous_gesture = gesture
                stable_count = 1

            now = time.time()
            if stable_count >= STABLE_FRAMES:
                if gesture == "SCROLL_UP" and now - last_scroll_time >= SCROLL_DELAY:
                    pyautogui.scroll(scroll_amount)
                    last_scroll_time = now
                elif gesture == "SCROLL_DOWN" and now - last_scroll_time >= SCROLL_DELAY:
                    pyautogui.scroll(-scroll_amount)
                    last_scroll_time = now
                elif gesture == "CLICK" and now - last_click_time >= CLICK_COOLDOWN:
                    pyautogui.click()
                    last_click_time = now
                    stable_count = 0  # Ek pinch = sirf ek click

            # Screen par maloomat dikhao
            cv2.rectangle(frame, (0, 0), (frame.shape[1], 70), (20, 60, 40), -1)
            cv2.putText(
                frame,
                f"Gesture: {gesture}   Speed: {scroll_amount}",
                (15, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (255, 255, 255),
                2,
            )
            cv2.putText(
                frame,
                "Index up/down = scroll | Fist = pause | Pinch = click | Q = quit",
                (15, 58),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (200, 240, 210),
                1,
            )

            cv2.imshow("AI Scrolling - Abdullah", frame)

            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), ord("Q"), 27):  # Q ya Esc
                break
            if key in (ord("+"), ord("=")):
                scroll_amount = min(12, scroll_amount + 1)
            elif key == ord("-"):
                scroll_amount = max(1, scroll_amount - 1)

    camera.release()
    cv2.destroyAllWindows()
    print("AI Scrolling band ho gaya. Allah Hafiz!")


if __name__ == "__main__":
    main()
