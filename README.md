# AI Scrolling — Haath Ke Gesture Se Scroll

Webcam tumhare haath ko dekhta hai aur mouse chhuye baghair computer
scroll hota hai. Ye ek Computer Vision project hai jo
**Python + OpenCV + MediaPipe + PyAutoGUI** se bana hai.

## Gestures

| Gesture | Kaam |
| --- | --- |
| Sirf index finger upar ki taraf | Scroll up |
| Sirf index finger neeche ki taraf | Scroll down |
| Mutthi band (fist) | Pause — scroll ruk jayega |
| Pinch (angootha + index finger milao) | Click |
| Poora haath khula | Ready — koi action nahi |
| `Q` ya `Esc` | Program band |
| `+` / `-` | Scroll speed zyada / kam |

## Chalane se pehle

- Laptop/PC mein webcam ho
- **Python 3.11** install ho (3.10–3.12 bhi chalega).
  Python 3.13 par MediaPipe install nahi hota, is liye 3.11 best hai.
  Download: https://www.python.org/downloads/
  Install karte waqt **"Add Python to PATH"** par tick zaroor lagana.

## Windows par chalana

Zip extract karo, phir us folder mein terminal (PowerShell/CMD) kholo:

```powershell
py -3.11 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Mac / Linux par chalana

```bash
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

> Mac par pehli dafa camera aur Accessibility ki permission maangega.
> System Settings mein ja kar Terminal ko dono permissions de do,
> warna scroll/click kaam nahi karega.

## Use kaise karna hai

1. `python main.py` chalao, camera wali window khul jayegi.
2. Browser, PDF ya koi bhi page kholo aur **mouse pointer us page par rakho**.
3. Camera window ko screen ke side par rakho.
4. Ab index finger upar/neeche karo — page scroll hoga.
5. Rukna ho to mutthi band kar lo. Click ke liye pinch karo
   (click wahi hoga jahan mouse pointer hai).

## Agar masla aaye

- **Camera black hai / nahi khul raha:** Koi aur app (Zoom, Teams) camera
  use kar rahi hogi, use band karo. Windows mein
  Settings → Privacy & security → Camera → permission on karo.
- **`pip install` par error:** Aksar Python version ki wajah se hota hai.
  `python --version` se check karo, 3.11 hona chahiye.
- **Scroll bohot tez / slow hai:** Camera window mein `+` ya `-` dabao,
  ya `main.py` ke upar `SCROLL_AMOUNT` ki value change karo.
- **Gesture pehchana nahi ja raha:** Haath camera se takreeban
  40–70 cm door rakho aur roshni achi rakho. Sirf index finger khuli
  rakho, baaki fingers band.

## Code kaise kaam karta hai

1. **OpenCV** webcam se har frame leta hai.
2. **MediaPipe** haath ke 21 points (landmarks) dhoondta hai —
   har finger ki nok aur jor.
3. `detect_gesture()` un points se faisla karta hai ke gesture
   konsa hai (index upar hai ya neeche, mutthi hai ya pinch).
4. **PyAutoGUI** asal scroll/click computer ko bhejta hai.
5. Gesture 3 frames stable rahe tab hi action hota hai,
   taake ghalti se scroll na ho.

## Agle features jo add kar sakte hain

- Do fingers se volume control
- Haath ghuma kar presentation ki slides change karna
- Screenshot gesture
- Cursor ko finger se hilaana (virtual mouse)
