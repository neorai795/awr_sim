# Positrons MetalFinger V4 - סימולציה ב-AWR: מצב הפרויקט

עודכן: 23/12/2026, 15:43

## הנחיות למודל שממשיך
- לענות בעברית.
- קרא את הקובץ ואת הסקריפטים שצורפו לפני שמציעים שינוי. הקוד שבתיקייה של המשתמש הוא הקובע.
- למשתמש: להריץ פקודות ב-WSL, אלא אם צוין PowerShell. לתת צעד אחד בכל פעם ולבקש פלט או צילום מסך.
- אין למודל גישה ל-AWR. לא לנחש שמות API: יש רשימה ב-`out/awr_api.txt`.

## סביבה
- AWR Design Environment 25.1, רישיון MWO-228 + AXIEM (XEM-100)
- WSL + Python 3.12 של Windows עם pywin32
- תיקייה: `/mnt/c/Users/owner/PCB_simulate/awr_wrapper`
- בכל חלון WSL חדש:
  `export WIN_PYTHON=/mnt/c/Users/owner/AppData/Local/Programs/Python/Python312/python.exe`
- הרצת סקריפט Windows: `"$WIN_PYTHON" "$(wslpath -w scripts/<name>.py)"`

## המצב כרגע
- [x] שלב א: סימולציית מעגל (ללא גאומטריה)
- [x] EM: שרטוט נחושת, stackup, פורטים, ביטול Auto, Mesh
- [ ] EM: הרצה (`Simulate`) - **לא אושר שהסתיימה**
- [ ] חיבור תוצאת ה-EM לרכיבים והשוואה לשלב א

**הצעד הבא:** לבדוק ב-Status Window שאין שגיאות ואת מספר ה-unknowns (ה-mesh נראה צפוף מאוד),
ואז קליק ימני על `EM_RF` -> `Simulate`. תוצאות בגרף `EM_S`.

## קבצים
| קובץ | תפקיד |
|---|---|
| `inputs/` | BOM, DXF, PCB JSON |
| `config/netlist.csv`, `config/settings.json` | רכיבים, תדרים, מתחים, ערכים משוערים |
| `run.sh` (`ref` / `build` / ללא ארגומנט) | שלב א. **`build` וללא ארגומנט פותחים פרויקט AWR חדש - לשמור קודם** |
| `scripts/circuit.py, ref_sim.py, check_bom.py, build_awr.py` | שלב א |
| `scripts/em_geometry.py` | נחושת RF מה-JSON + לשוניות לפורטים -> `out/em_rf.json` |
| `scripts/em_draw.py` | יוצר מבנה AXIEM חדש ומשרטט בשכבה `Thick Metal` |
| `scripts/em_stackup.py` | אוויר 5mm / FR4 1.6mm / אוויר 5mm, נחושת 35um, גבולות Approx Open |
| `scripts/em_check.py` | בדיקת מיקום הפורטים |
| `scripts/em_ports.py` | מבטל Auto ו-de-embedding בפורטים |
| `scripts/em_run.py` | 31 תדרים (10MHz, 0.1-3GHz), גרף `EM_S`, Analyze |
| `scripts/dump_api.py` | מייצא את רשימת ה-API |

## בנייה מחדש של ה-EM
1. `python3 scripts/em_geometry.py`
2. למחוק ב-AWR מבנים ישנים, ואז `em_draw.py`
3. `em_stackup.py` (כל מבנה חדש נוצר עם stackup של שבב MMIC)
4. פורטים ידנית (Draw -> Add Edge Port), זוגות +/-, אותו Excitation בכל זוג
5. `em_ports.py`, אחר כך Mesh, ואז `em_run.py` או Simulate

## פורטים (מ"מ ב-AWR)
| זוג | מקום | + | - |
|---|---|---|---|
| 1 | מחבר PORT4 (כניסה) | (16.21, 36.11) | (16.21, 36.62) |
| 2 | מחבר S_D2 (יציאה) | (9.69, 34.27) | (9.30, 34.59) |
| 3 | סליל L3 | (16.21, 32.76) | (16.21, 32.16) |
| 4 | ווראקטור D3 | (14.97, 29.54) | (15.29, 29.54) |

בפרויקט הנוכחי זוגות 1 ו-4 הפוכים בסימן. לא משפיע על |S11|, |S21| עם רכיבים דו-הדקיים.

## תוצאות שלב א (L3=22nH)
| מתח על D3 | 0V | 1V | 2V | 3V | 4V |
|---|---|---|---|---|---|
| שיא S21 (MHz) | 481 | 571 | 640 | 691 | 731 |

- קיבול: C(V) = 4.12pF/(1+V/1.7)^0.9 + 0.7pF (פרמטרי SPICE של SMV1233-079LF)
- תהודה: f = 1/(2*pi*sqrt(LC)), כאשר L = 22nH + 0.7nH
- מסנני RC (100k, 0.1uF): קיטעון 15.9Hz

## תקלות שנפתרו
- NCONN: שם החיבור בפרמטר `Name` (לא `ID`)
- סוג גרף מלבני: לקרוא `mwGT_Rectangular` מה-type library (ערכו 3)
- AddPolygon: להעביר רשימה רגילה במטרים, ולציין שכבה, אחרת נופל לשכבת `Error`
- EM לא רץ בלי גרף או Simulate ידני
- "Finite-gap ports are ineligible for Auto setting": להריץ `em_ports.py`

## פתוח / לבדוק
- L3: ב-BOM ‏22nH, ב-JSON ‏39nH
- כיוון D3 הונח לפי סימון פין 1
- FR4 (er=4.4, tand=0.02, 1.6mm) והפרזיטיים של הרכיבים הם הנחות
- אין משטח אדמה תחתון במודל (לא נמצא כזה ב-JSON)
- במודל ה-EM המרווח ב-L3 כ-0.5mm (בלוח כ-0.15mm); קצות מוליכים יושרו ונוספו לשוניות
- "Failed to simplify shapes" הופיע יחד עם שגיאות הפורטים; ה-Mesh עבר אחר כך. אם יחזור, לבדוק את
  החתכים בעובי אפס ב-`em_geometry.py` (cut_hole)
- ה-Skill `awr-pcb-wrapper` מכסה רק את שלב א
