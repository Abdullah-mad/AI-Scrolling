# AI Scrolling — Haath Ke Gesture Se Scroll

Webcam tumhare haath ko dekhta hai aur mouse chhuye baghair computer
scroll hota hai. Ye ek Computer Vision project hai jo
**Python + OpenCV + MediaPipe + PyAutoGUI** se bana hai.

## Gestures

| Gesture | Kaam |
| --- | --- |
| 1 finger upar ki taraf | Scroll up |
| 1 finger neeche ki taraf | Scroll down |
| 2 fingers upar | Agla tab (Ctrl + Tab) |
| 3 fingers upar | Pichla tab (Ctrl + Shift + Tab) |
| 4 fingers upar | Naya tab (Ctrl + T) |
| Mutthi band (fist) | Pause — scroll ruk jayega |
| Pinch (angootha + index finger milao) | Click |
| Angootha upar (thumbs up) | Cursor Mode on/off |
| Khula haath (5 fingers) neeche dhakelo | Window minimize |
| Khula haath (5 fingers) upar uthao | Window maximize / wapas bara |
| Cursor Mode mein index finger hilao | Cursor hilega |
| Cursor Mode mein chhota pinch karke foran chhodo | Click |
| Cursor Mode mein pinch pakad kar hilao | Drag (pinch pakde rakho, chhodne par drop) |
| Cursor Mode mein `+` / `-` | Cursor speed 1-10 set karo (finger tez hilane se cursor bhi tez jump leta hai) |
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
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

> Agar `Activate.ps1` par "running scripts is disabled" ka error aaye to
> system ki setting change karne ki zaroorat nahi. Venv wala Python
> seedha is tarah use karo:
>
> ```powershell
> .\venv\Scripts\python.exe -m pip install -r requirements.txt
> .\venv\Scripts\python.exe main.py
> ```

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

## PC mein camera nahi hai? Phone ko camera banao

Haan, phone ko PC ka webcam bana sakte ho:

1. Phone par **DroidCam** ya **Iriun Webcam** app install karo
   (Android aur iPhone dono par milta hai).
2. PC par usi app ka Windows client install karo.
3. Phone aur PC ko **ek hi Wi-Fi** par rakho, dono apps kholo aur
   connect karo. Phone ki camera wali tasveer PC par nazar aani chahiye.
4. Phone ko screen ke saamne kisi stand ya kitaabon par is tarah rakho
   ke tumhara haath camera mein saaf nazar aaye.
5. Ab `python main.py` chalao. Program camera khud dhoond lega
   (0, 1, 2 number try karta hai).

Agar phir bhi camera na khule to number de kar try karo:

```powershell
.\venv\Scripts\python.exe main.py --camera 1
```

Android par **IP Webcam** app se stream URL bhi chal sakta hai
(app mein jo address mile, wahi likho):

```powershell
.\venv\Scripts\python.exe main.py --camera http://192.168.1.10:8080/video
```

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
- **Detection slow / delay hai:** Sab se bara farak phone ki setting
  se padta hai. IP Webcam mein **Video preferences** mein ja kar
  resolution **640×480** ya **320×240** kar do aur quality bhi kam
  kar do, is se video halki ho jayegi aur delay bohut kam ho jayega.
  Phone aur PC ko router ke qareeb rakho aur ek hi Wi-Fi par rakho.
  Code khud bhi sirf sab se naya frame leta hai, purane frames phenk
  deta hai, aur detection chhote frame par har frame mein karta hai
  taake command foran pakde. Phone aur PC ek hi Wi-Fi par, router ke
  qareeb rakho. Sab se tez aur stable tareeqa phone ko USB cable se
  PC se jod kar USB tethering on karna hai, phir IP Webcam ka naya
  address istemal karo, video cable se aayegi aur delay sab se kam
  hoga. Scroll speed kam lage to camera window mein `+` daba kar
  barha lo, zyada lage to `-` se kam kar lo.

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
