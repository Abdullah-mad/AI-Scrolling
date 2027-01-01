"""
AI Scrolling - Haath ke gesture se computer scroll karo
========================================================

Gestures:
    1 finger upar            -> Scroll UP
    1 finger neeche          -> Scroll DOWN
    2 fingers upar           -> Agla tab (Ctrl + Tab)
    3 fingers upar           -> Pichla tab (Ctrl + Shift + Tab)
    4 fingers upar           -> Naya tab (Ctrl + T)
    Mutthi (fist)            -> Pause (koi scroll nahi)
    Pinch (angootha + index) -> Click
    Angootha upar (thumbs up)-> Cursor Mode on/off
    Cursor Mode mein index finger hilao -> cursor hilega
    Cursor Mode mein pinch pakad kar hilao -> drag
    Q dabao                  -> Program band
    + / - dabao              -> Scroll speed kam / zyada

Chalane se pehle:
    pip install -r requirements.txt
    python main.py

Phone ko camera banana ho to DroidCam ya Iriun se phone ko PC se
connect karo, phir yehi command chalao. Agar camera na khule to
doosra camera number try karo:
    python main.py --camera 1
IP Webcam app ka stream bhi chal sakta hai:
    python main.py --camera http://192.168.1.10:8080/video

Tip: Browser ya PDF khol kar mouse pointer us page par rakho.
Camera wali window ko side par rakho, taake scroll page par ho.
"""

import argparse
import math
import threading
import time

# ---------------------------------------------------------------------------
# Settings (in values ko apni marzi se change kar sakte ho)
# ---------------------------------------------------------------------------
CAMERA_INDEX = 0          # Agar external camera hai to 1 kar ke dekho
SCROLL_AMOUNT = 100       # Ek dafa mein kitna scroll ho
SCROLL_DELAY = 0.05       # Do scrolls ke darmiyan waqfa (seconds)
CLICK_COOLDOWN = 0.9      # Do clicks ke darmiyan kam se kam waqfa
TAB_COOLDOWN = 0.7        # Do tab actions ke darmiyan kam se kam waqfa
STABLE_FRAMES = 2         # Gesture kitni frames stable rahe tab action ho
PINCH_DISTANCE = 0.05     # Angootha aur index kitne qareeb hon to pinch
PINCH_RELEASE_DISTANCE = 0.11  # Itna khul jaye tab pinch khatam samjho
DRAG_RELEASE_FRAMES = 8   # Pinch itni frames khula rahe tab drag chhodo
HAND_LOST_GRACE_FRAMES = 10  # Haath itni frames ghayab ho tab drag chhodo
CLICK_MAX_TIME = 0.7      # Itni dair ke andar pinch chhodo to click
DRAG_HOLD_TIME = 0.8      # Pinch itni dair pakdo to drag shuru
DRAG_MOVE_PIXELS = 140    # Pinch pakad kar itna hilao to drag shuru
CURSOR_SMOOTHING = 0.4    # Cursor kitna smooth chale (0-1, zyada = tez)
CURSOR_SPEED = 5          # Cursor speed level (1-10, + / - se badlo)
CURSOR_MARGIN = 0.16      # Camera ke kinaron ka hissa jo screen se bahar hai
CURSOR_TOP_MARGIN = 0.18  # Finger itna upar aaye to cursor screen ke upar
PROCESS_WIDTH = 400       # Detection ke liye frame ki chorai (chhota = tez)
DETECT_EVERY_N_FRAMES = 1  # Har frame par detection (command foran pakde)

# MediaPipe hand landmarks ke numbers
WRIST = 0
THUMB_IP, THUMB_TIP = 3, 4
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


def is_open_palm(points):
    """Paanchon fingers khuli hon to khula haath (open palm)."""
    fingers_open = (
        is_finger_extended(points, INDEX_TIP, INDEX_PIP)
        and is_finger_extended(points, MIDDLE_TIP, MIDDLE_PIP)
        and is_finger_extended(points, RING_TIP, RING_PIP)
        and is_finger_extended(points, PINKY_TIP, PINKY_PIP)
    )
    thumb_out = distance(points[THUMB_TIP], points[INDEX_MCP]) > 0.09
    return fingers_open and thumb_out


def palm_swipe_action(start_y, current_y, elapsed):
    """Khula haath neeche dhakelo to minimize, upar uthao to maximize."""
    if elapsed > 0.7:
        return None
    if current_y - start_y > 0.18:
        return "minimize"
    if start_y - current_y > 0.18:
        return "maximize"
    return None


def is_valid_hand(points):
    """Asli haath hai ya kandha/kapra ghalti se pakda gaya hai?

    Asli haath frame mein munasib bara hota hai aur kalai se beech
    wali finger ki jar tak ka faasla bhi theek hota hai. Chhota sa
    nuqton ka guchha kandhe par bane to use haath na samjho.
    """
    xs = [point[0] for point in points]
    ys = [point[1] for point in points]
    width = max(xs) - min(xs)
    height = max(ys) - min(ys)
    palm_length = distance(points[WRIST], points[9])
    return (
        width >= 0.10
        and height >= 0.14
        and 0.07 <= palm_length <= 0.45
    )


def detect_gesture(points):
    """
    21 hand landmarks (x, y) le kar gesture ka naam wapas karo.

    Wapas milne wale naam:
        SCROLL_UP, SCROLL_DOWN, NEXT_TAB, PREV_TAB, NEW_TAB,
        THUMBS_UP, THUMBS_DOWN, PAUSE, CLICK, NONE
    """
    index_open = is_finger_extended(points, INDEX_TIP, INDEX_PIP)
    middle_open = is_finger_extended(points, MIDDLE_TIP, MIDDLE_PIP)
    ring_open = is_finger_extended(points, RING_TIP, RING_PIP)
    pinky_open = is_finger_extended(points, PINKY_TIP, PINKY_PIP)

    # 1) Pinch: angootha aur index finger ki nokain qareeb hon aur
    #    nokain mutthi ki tarah andar dabi hui na hon.
    pinch_gap = distance(points[THUMB_TIP], points[INDEX_TIP])
    if pinch_gap < PINCH_DISTANCE and (
        middle_open or points[INDEX_TIP][1] < points[INDEX_MCP][1] + 0.02
    ):
        return "CLICK"

    # 2) Angootha upar, baaki fingers band -> Cursor Mode on/off
    thumb_up = (
        points[THUMB_TIP][1] < points[THUMB_IP][1] - 0.04
        and points[THUMB_TIP][1] < points[WRIST][1] - 0.08
        and pinch_gap > 0.12  # Pinch ko thumbs up na samjho
    )
    if thumb_up and not (index_open or middle_open or ring_open or pinky_open):
        return "THUMBS_UP"

    # Angootha neeche, baaki fingers band -> window minimize/maximize
    thumb_down = (
        points[THUMB_TIP][1] > points[THUMB_IP][1] + 0.03
        and points[THUMB_TIP][1] > points[9][1] + 0.05
        and pinch_gap > 0.12
    )
    if thumb_down and not (index_open or middle_open or ring_open or pinky_open):
        return "THUMBS_DOWN"

    # 3) Mutthi: chaaron fingers band -> pause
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

    # 4) Tab wale gestures: fingers upar ki taraf hon tab hi.
    #    2 fingers = agla tab, 3 fingers = pichla tab, 4 fingers = naya tab.
    fingers_up = points[INDEX_TIP][1] < points[INDEX_MCP][1] - 0.05
    if fingers_up and index_open and middle_open and not (ring_open or pinky_open):
        return "NEXT_TAB"
    if fingers_up and index_open and middle_open and ring_open and not pinky_open:
        return "PREV_TAB"
    if fingers_up and index_open and middle_open and ring_open and pinky_open:
        return "NEW_TAB"

    return "NONE"


def map_to_screen(x, y, screen_width, screen_height, margin=CURSOR_MARGIN):
    """
    Camera wali position (0-1) ko screen ke pixel mein badlo.

    Camera ke kinaron wala hissa chhor dete hain, taake haath ko
    bohut zyada na hilana pade aur screen ke kone bhi mil jayen.
    """
    usable_x = 1 - 2 * margin
    usable_y = 1 - CURSOR_TOP_MARGIN - margin
    ratio_x = min(1.0, max(0.0, (x - margin) / usable_x))
    ratio_y = min(1.0, max(0.0, (y - CURSOR_TOP_MARGIN) / usable_y))
    # Kinaron se 5 pixel andar rakho, warna PyAutoGUI ka failsafe ruk jata hai
    screen_x = 5 + ratio_x * (screen_width - 10)
    screen_y = 5 + ratio_y * (screen_height - 10)
    return screen_x, screen_y


def overlay_layout(frame_width):
    """Upar wali green patti ka size frame ke hisaab se rakho."""
    bar_height = max(38, int(frame_width * 0.11))
    title_scale = max(0.45, frame_width / 850)
    subtitle_scale = max(0.35, frame_width / 1150)
    return bar_height, title_scale, subtitle_scale


def cursor_smoothing(speed_level, move_distance=0):
    """Speed level aur finger ki raftaar se cursor ki tezzi rakho.

    Finger tez hilao to cursor bara jump leta hai, ahista hilao to
    precise rehta hai.
    """
    base = 0.15 + 0.05 * max(1, min(10, speed_level))
    boost = min(0.1, move_distance / 8000)
    return min(0.65, base + boost)


def decide_pinch_action(elapsed, movement, released):
    """Pinch click hai ya drag, waqt aur harkat se faisla karo."""
    if released:
        if elapsed <= CLICK_MAX_TIME and movement < DRAG_MOVE_PIXELS:
            return "click"
        return "cancel"
    if elapsed >= DRAG_HOLD_TIME or movement >= DRAG_MOVE_PIXELS:
        return "drag"
    return "wait"


def smooth_point(previous, target, factor=CURSOR_SMOOTHING):
    """Cursor ko jhatke se nahi, narmi se nayi jagah le jao."""
    if previous is None:
        return target
    if distance(previous, target) < 4:
        return previous  # Chhoti kaanp par cursor na hile
    return (
        previous[0] + (target[0] - previous[0]) * factor,
        previous[1] + (target[1] - previous[1]) * factor,
    )


# ---------------------------------------------------------------------------
# Camera wala hissa
# ---------------------------------------------------------------------------
class LatestFrameReader:
    """
    Camera ko alag thread mein parhta rehta hai aur sirf sab se naya
    frame rakhta hai. Purane frames phenk diye jate hain, is liye
    phone wale camera ka delay jama nahi hota.
    """

    def __init__(self, capture):
        self.capture = capture
        self.frame = None
        self.frame_id = 0
        self.failed = False
        self.stopped = False
        self.lock = threading.Lock()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self.thread.start()
        return self

    def _run(self):
        while not self.stopped:
            success, frame = self.capture.read()
            if not success:
                self.failed = True
                break
            with self.lock:
                self.frame = frame
                self.frame_id += 1

    def read(self):
        with self.lock:
            return self.frame_id, self.frame

    def stop(self):
        self.stopped = True
        self.capture.release()
        self.thread.join(timeout=1)


def parse_args():
    parser = argparse.ArgumentParser(description="AI Scrolling - hand gesture scrolling")
    parser.add_argument(
        "--camera",
        default=str(CAMERA_INDEX),
        help="Camera number (0, 1, 2) ya IP Webcam ka URL",
    )
    return parser.parse_args()


def open_camera(cv2, source):
    """
    Camera kholo. Number diya ho to woh camera pehle try karo,
    na khule to 0, 1, 2 bhi try karo (phone wala virtual camera
    aksar 1 number par hota hai). URL diya ho to seedha wahi kholo.
    """
    if not source.isdigit():
        camera = cv2.VideoCapture(source)
        # Sirf sab se naya frame rakho, purane frames delay barhate hain
        camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return camera, source

    tried = []
    for index in [int(source), 0, 1, 2]:
        if index in tried:
            continue
        tried.append(index)
        camera = cv2.VideoCapture(index)
        if camera.isOpened():
            success, _frame = camera.read()
            if success:
                return camera, index
        camera.release()
    return None, None


def main():
    args = parse_args()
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

    camera, camera_source = open_camera(cv2, args.camera)
    if camera is None:
        print("Camera nahi khula. Check karo:")
        print("- Phone wala camera use kar rahe ho to DroidCam/Iriun app")
        print("  phone aur PC dono par khula aur connected hai?")
        print("- Koi aur app to camera use nahi kar rahi?")
        print("- Windows Settings > Privacy > Camera mein permission on hai?")
        return
    print(f"Camera khul gaya hai: {camera_source}")
    reader = LatestFrameReader(camera).start()

    scroll_amount = SCROLL_AMOUNT
    cursor_speed = CURSOR_SPEED
    last_scroll_time = 0.0
    last_click_time = 0.0
    last_tab_time = 0.0
    last_toggle_time = 0.0
    window_minimized = False
    last_window_time = 0.0
    previous_gesture = "NONE"
    stable_count = 0

    # Cursor Mode ki haalat
    cursor_mode = False
    cursor_position = None
    dragging = False
    pinch_pending = False
    pinch_start_time = 0.0
    pinch_start_position = None
    release_frames = 0
    hand_lost_frames = 0
    screen_width, screen_height = pyautogui.size()

    print("AI Scrolling shuru ho gaya hai.")
    print("Browser/PDF par mouse rakho, phir index finger upar ya neeche karo.")
    print("Band karne ke liye camera window mein Q dabao.")

    # Window ko chhota-bara karne ke qabil banao aur corner size se shuru karo
    cv2.namedWindow("AI Scrolling - Abdullah", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("AI Scrolling - Abdullah", 640, 480)

    with mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        model_complexity=1,  # Behtar model, haath ke peeche wala hissa bhi pakde
        min_detection_confidence=0.6,
        min_tracking_confidence=0.5,
    ) as hands:
        frame_count = 0
        last_frame_id = 0
        last_gesture = "NONE"
        last_points = None
        last_hand_landmarks = None
        window_sized = False

        while True:
            frame_id, frame = reader.read()
            if frame is None:
                if reader.failed:
                    print("Camera se frame nahi mila, program band ho raha hai.")
                    break
                time.sleep(0.01)
                continue
            if frame_id == last_frame_id:
                # Naya frame abhi nahi aaya, purana dobara process na karo
                time.sleep(0.003)
                continue
            last_frame_id = frame_id
            frame_count += 1

            # Mirror view, taake haath hilana natural lage
            frame = cv2.flip(frame, 1)

            # Bara frame chhota kar do, detection tez ho jayegi
            if frame.shape[1] > PROCESS_WIDTH:
                scale = PROCESS_WIDTH / frame.shape[1]
                frame = cv2.resize(
                    frame, (PROCESS_WIDTH, int(frame.shape[0] * scale))
                )

            # Har doosri frame par detection, beech mein pichla result
            if frame_count % DETECT_EVERY_N_FRAMES == 0:
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                result = hands.process(rgb_frame)
                valid_hands = []
                if result.multi_hand_landmarks:
                    for hand_landmarks in result.multi_hand_landmarks:
                        candidate = [
                            (lm.x, lm.y) for lm in hand_landmarks.landmark
                        ]
                        if is_valid_hand(candidate):
                            valid_hands.append((hand_landmarks, candidate))
                if valid_hands:
                    last_hand_landmarks, last_points = valid_hands[0]
                    last_gesture = detect_gesture(last_points)
                else:
                    last_hand_landmarks = None
                    last_points = None
                    last_gesture = "NONE"

            gesture = last_gesture
            points = last_points
            if last_hand_landmarks is not None:
                mp_draw.draw_landmarks(
                    frame, last_hand_landmarks, mp_hands.HAND_CONNECTIONS
                )

            # Gesture kuch frames stable rahe tab hi action lo,
            # is se ghalti se scroll/click nahi hota.
            if gesture == previous_gesture:
                stable_count += 1
            else:
                previous_gesture = gesture
                stable_count = 1

            now = time.time()

            # Angootha upar = Cursor Mode on/off (ek gesture = ek dafa)
            if (
                gesture == "THUMBS_UP"
                and stable_count >= STABLE_FRAMES
                and now - last_toggle_time >= TAB_COOLDOWN
            ):
                cursor_mode = not cursor_mode
                last_toggle_time = now
                stable_count = 0
                cursor_position = None
                pinch_pending = False
                if dragging:
                    pyautogui.mouseUp()
                    dragging = False
                print("Cursor Mode:", "ON" if cursor_mode else "OFF")

            # Cursor Mode: index finger se cursor, pinch se click/drag
            # Chhota pinch = click, pinch pakad kar hilana = drag
            if cursor_mode:
                if points is None:
                    pinch_pending = False
                    hand_lost_frames += 1
                    # Haath pal bhar ghayab ho to drag foran na chhodo
                    if dragging and hand_lost_frames >= HAND_LOST_GRACE_FRAMES:
                        pyautogui.mouseUp()
                        dragging = False
                        hand_lost_frames = 0
                elif gesture not in ("THUMBS_UP", "THUMBS_DOWN") and (
                    gesture != "PAUSE"
                    or dragging
                    or (
                        distance(points[THUMB_TIP], points[INDEX_TIP])
                        < PINCH_RELEASE_DISTANCE
                        and is_finger_extended(
                            points, MIDDLE_TIP, MIDDLE_PIP
                        )
                    )
                ):
                    # Tight pinch kabhi PAUSE jaisa lagta hai, use bhi
                    # pinch hi samjho taake drag ruk na jaye
                    hand_lost_frames = 0
                    pinch_gap = distance(
                        points[THUMB_TIP], points[INDEX_TIP]
                    )
                    if pinch_pending or dragging:
                        # Sirf pinch pakde hon tab darmiyan wala nuqta lo,
                        # warna hamesha index finger hi cursor chalaye
                        target_point = (
                            (points[THUMB_TIP][0] + points[INDEX_TIP][0]) / 2,
                            (points[THUMB_TIP][1] + points[INDEX_TIP][1]) / 2,
                        )
                    else:
                        target_point = points[INDEX_TIP]
                    target = map_to_screen(
                        target_point[0],
                        target_point[1],
                        screen_width,
                        screen_height,
                    )

                    if not dragging and not pinch_pending:
                        if pinch_gap < PINCH_DISTANCE:
                            # Pinch shuru: cursor yahin roko, click/drag ka
                            # faisla pinch chhodne ya pakde rakhne par hoga
                            pinch_pending = True
                            pinch_start_time = now
                            pinch_start_position = cursor_position or target
                            release_frames = 0
                        else:
                            move_distance = 0
                            if cursor_position is not None:
                                move_distance = (
                                    (target[0] - cursor_position[0]) ** 2
                                    + (target[1] - cursor_position[1]) ** 2
                                ) ** 0.5
                            cursor_position = smooth_point(
                                cursor_position,
                                target,
                                factor=cursor_smoothing(
                                    cursor_speed, move_distance
                                ),
                            )
                            pyautogui.moveTo(
                                cursor_position[0], cursor_position[1]
                            )
                    elif pinch_pending:
                        movement = (
                            (target[0] - pinch_start_position[0]) ** 2
                            + (target[1] - pinch_start_position[1]) ** 2
                        ) ** 0.5
                        action = decide_pinch_action(
                            now - pinch_start_time,
                            movement,
                            pinch_gap > PINCH_RELEASE_DISTANCE,
                        )
                        if action == "click":
                            if cursor_position is not None:
                                pyautogui.click(
                                    cursor_position[0], cursor_position[1]
                                )
                            pinch_pending = False
                        elif action == "drag":
                            pyautogui.mouseDown()
                            dragging = True
                            pinch_pending = False
                            release_frames = 0
                        elif action == "cancel":
                            pinch_pending = False
                        # "wait" mein cursor ruka rehta hai, drag nahi banta
                    elif dragging:
                        cursor_position = smooth_point(
                            cursor_position,
                            target,
                            factor=min(
                                0.5, cursor_smoothing(cursor_speed)
                            ),
                        )
                        pyautogui.moveTo(
                            cursor_position[0], cursor_position[1]
                        )
                        if pinch_gap > PINCH_RELEASE_DISTANCE:
                            release_frames += 1
                            if release_frames >= DRAG_RELEASE_FRAMES:
                                pyautogui.mouseUp()
                                dragging = False
                                release_frames = 0
                        else:
                            release_frames = 0

            # Angootha neeche = window minimize, dobara = wapas bara
            if (
                gesture == "THUMBS_DOWN"
                and stable_count >= STABLE_FRAMES
                and now - last_window_time >= 1.5
            ):
                if window_minimized:
                    pyautogui.hotkey("win", "up")
                    window_minimized = False
                    print("Window: maximize")
                else:
                    pyautogui.hotkey("win", "down")
                    pyautogui.hotkey("win", "down")
                    window_minimized = True
                    print("Window: minimize")
                last_window_time = now
                stable_count = 0

            # Tab wale gestures dono modes mein chalte hain
            if (
                gesture in ("NEXT_TAB", "PREV_TAB", "NEW_TAB")
                and not (
                    gesture == "NEW_TAB"
                    and points is not None
                    and is_open_palm(points)
                )
                and stable_count >= STABLE_FRAMES
                and now - last_tab_time >= TAB_COOLDOWN
            ):
                if gesture == "NEXT_TAB":
                    pyautogui.hotkey("ctrl", "tab")
                elif gesture == "PREV_TAB":
                    pyautogui.hotkey("ctrl", "shift", "tab")
                else:
                    pyautogui.hotkey("ctrl", "t")
                last_tab_time = now
                stable_count = 0  # Ek gesture = sirf ek tab action
            elif stable_count >= STABLE_FRAMES and not cursor_mode:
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

            # Screen par maloomat dikhao (chhoti, frame ke size ke hisaab se)
            bar_height, title_scale, subtitle_scale = overlay_layout(
                frame.shape[1]
            )
            overlay = frame.copy()
            cv2.rectangle(
                overlay, (0, 0), (frame.shape[1], bar_height), (20, 60, 40), -1
            )
            frame = cv2.addWeighted(overlay, 0.75, frame, 0.25, 0)
            cv2.putText(
                frame,
                f"{gesture} | "
                f"{'Cursor ' + str(cursor_speed) if cursor_mode else 'Speed ' + str(scroll_amount)} | "
                f"{'CURSOR' if cursor_mode else 'SCROLL'}",
                (10, int(bar_height * 0.45)),
                cv2.FONT_HERSHEY_SIMPLEX,
                title_scale,
                (255, 255, 255),
                1,
            )
            cv2.putText(
                frame,
                (
                    "Thumb = scroll | + / - = cursor speed"
                    if cursor_mode
                    else "1 scroll | 2/3/4 tabs | Thumb = cursor"
                ),
                (10, int(bar_height * 0.85)),
                cv2.FONT_HERSHEY_SIMPLEX,
                subtitle_scale,
                (200, 240, 210),
                1,
            )

            # Window ko frame ke size par fit karo, kaala hissa nahi aayega
            if not window_sized:
                cv2.resizeWindow(
                    "AI Scrolling - Abdullah", frame.shape[1], frame.shape[0]
                )
                window_sized = True

            cv2.imshow("AI Scrolling - Abdullah", frame)

            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), ord("Q"), 27):  # Q ya Esc
                break
            if key in (ord("+"), ord("=")):
                if cursor_mode:
                    cursor_speed = min(10, cursor_speed + 1)
                else:
                    scroll_amount = min(150, scroll_amount + 1)
            elif key == ord("-"):
                if cursor_mode:
                    cursor_speed = max(1, cursor_speed - 1)
                else:
                    scroll_amount = max(1, scroll_amount - 1)

    if dragging:
        pyautogui.mouseUp()
    reader.stop()
    cv2.destroyAllWindows()
    print("AI Scrolling band ho gaya. Allah Hafiz!")


if __name__ == "__main__":
    main()
