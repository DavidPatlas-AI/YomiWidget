# YomiWidget — ויג'ט שולחן עבודה יהודי ליומיום

> **Desktop widget for Windows with Hebrew date, Jewish prayer times, weekly Torah portion, projects & notes**

![Platform](https://img.shields.io/badge/Platform-Windows%2011-blue)
![Python](https://img.shields.io/badge/Python-3.10%2B-yellow)
![License](https://img.shields.io/badge/License-MIT-green)

---

## ✨ תכונות | Features

| עברית | English |
|-------|---------|
| 📅 תאריך עברי מלא | Full Hebrew date |
| 📖 פרשת השבוע | Weekly Torah portion (Parasha) |
| 🕍 זמני היום (הנץ, שקיעה, ק"ש ועוד) | Daily Zmanim (sunrise, sunset, Shma...) |
| 📌 מעקב פרויקטים אישיים | Personal project tracker |
| 📝 הערות מהירות | Quick notes |
| 🎨 מסגרת זהב יוקרתית | Luxury gold gradient border |
| 🖥️ יושב על שולחן העבודה | Stays on desktop (behind windows) |
| ↕️ ניתן לשינוי גודל | Resizable |
| 🔧 עריכה ישירה בתוך הויג'ט | In-widget editing panel |

---

## 🚀 התקנה מהירה | Quick Install

### אפשרות א׳ — הורדה ישירה (מומלץ)
1. הורד את `YomiWidget.exe` מ-[Releases](../../releases)
2. הורד גם את `yomi_data.json` לאותה תיקייה
3. לחץ פעמיים על `YomiWidget.exe`

### אפשרות ב׳ — מקוד מקור
```bash
pip install pillow
python yomi_widget.pyw
```

---

## 🎮 שימוש | Usage

| פעולה | תוצאה |
|-------|-------|
| **גרור** את הסרגל העליון | הזזת הויג'ט |
| **◢** בפינה | שינוי גודל |
| **—** | מזעור לשורה אחת |
| **✎** | פתיחת מצב עריכה |
| **✕** | סגירה |

### עריכת פרויקטים והערות
לחץ **✎** בסרגל → ערוך ישירות → לחץ **✓ שמור**

אפשרות נוספת: ערוך את `yomi_data.json` בכל עורך טקסט:
```json
{
  "projects": [
    {
      "title": "שם הפרויקט",
      "desc": "תיאור קצר",
      "color": "green"
    }
  ],
  "notes": [
    "הערה ראשונה"
  ]
}
```

**צבעים זמינים:** `green` · `yellow` · `blue` · `red` · `purple` · `orange`

---

## 🚀 הפעלה אוטומטית עם Windows

כדי שהויג'ט יפתח עם כל הפעלת המחשב:

הכנס את הקובץ `YomiWidget.exe` לתיקייה:
```
C:\Users\<שמך>\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup
```

---

## 📍 מיקום ברירת המחדל של הנתונים

```
C:\Users\<שמך>\Desktop\yomi_data.json
```

---

## 🛠️ דרישות מערכת | Requirements

- Windows 10 / 11
- חיבור לאינטרנט (לשליפת זמנים ותאריך)
- Python 3.10+ + Pillow (אם מריצים מקוד מקור)

---

## 📡 מקורות נתונים | Data Sources

- [HebCal API](https://www.hebcal.com) — תאריך עברי, פרשת שבוע, זמני היום

---

## 👨‍💻 יוצר | Created by

**דוד פטלס | David Patlas**

---

## 📄 רישיון | License

MIT — חינמי לשימוש אישי ומסחרי
