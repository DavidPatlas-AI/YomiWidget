import tkinter as tk
import urllib.request, json, threading, time, sys, os, ctypes, math, subprocess
from datetime import date
from PIL import Image, ImageDraw, ImageFilter, ImageTk

RLE = "\u202b"  # Right-to-Left Embedding
PDF = "\u202c"  # Pop Directional Formatting

try:
    from bidi.algorithm import get_display as _bidi_display
except ImportError:
    _bidi_display = None

# Windows Tk 8.6+ renders logical-order Hebrew via Uniscribe.
# python-bidi reorders chars for dumb LTR renderers — using both reverses text.
_USE_BIDI = sys.platform != "win32" and _bidi_display is not None

def rtl(text):
    if not text:
        return text
    s = str(text)
    if _USE_BIDI:
        return _bidi_display(s)
    if sys.platform == "win32":
        return f"{RLE}{s}{PDF}"
    return s

__version__ = "1.0.0"
__author__  = "David Patlas"

DATA_FILE = os.path.join(os.path.expanduser("~"), "Desktop", "yomi_data.json")
COLORS_MAP = {"green": "#3DD68C", "yellow": "#FCD34D", "blue": "#4F8EF7",
              "red": "#F87171", "purple": "#A78BFA", "orange": "#FB923C"}

def load_data():
    try:
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    except:
        return {"projects": [], "notes": []}

# ── מניעת כפל עותקים ──────────────────────────────────────────
lock_file = os.path.join(os.environ["TEMP"], "yomi_widget.lock")
if os.path.exists(lock_file):
    try:
        with open(lock_file) as f:
            pid = int(f.read().strip())
        os.kill(pid, 0)
        sys.exit(0)
    except (ProcessLookupError, ValueError, OSError):
        pass
with open(lock_file, "w") as f:
    f.write(str(os.getpid()))

# ── צבעים ─────────────────────────────────────────────────────
BG       = "#0D1117"
CARD     = "#13192A"
BORDER   = "#1E2D45"
ACCENT   = "#4F8EF7"
PURPLE   = "#A78BFA"
GOLD     = "#F0C060"
GREEN    = "#3DD68C"
ORANGE   = "#FB923C"
RED      = "#F87171"
YELLOW   = "#FCD34D"
DIM      = "#4B6280"
TEXT     = "#E2EAF4"
SUBTEXT  = "#7D8FA6"
FONT     = "Segoe UI"

# ── API ───────────────────────────────────────────────────────
def fetch(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            return json.loads(r.read().decode())
    except:
        return None

def get_hebrew_date():
    t = date.today()
    d = fetch(f"https://www.hebcal.com/converter?cfg=json&gy={t.year}&gm={t.month}&gd={t.day}&g2h=1")
    return d.get("hebrew", "") if d else ""

def get_parasha():
    d = fetch("https://www.hebcal.com/shabbat/?cfg=json&geonameid=293397")
    if d:
        for item in d.get("items", []):
            if item.get("category") == "parashat":
                return item.get("hebrew", "")
    return ""

def get_zmanim():
    t = date.today()
    d = fetch(f"https://www.hebcal.com/zmanim?cfg=json&geonameid=293397&date={t}")
    if not d:
        return {}
    times = d.get("times", {})
    def hm(k):
        v = times.get(k, "")
        return v[11:16] if len(v) >= 16 else "─"
    return {
        "עלות השחר":   (hm("alotHaShachar"), DIM),
        "הנץ החמה":    (hm("sunrise"),        YELLOW),
        'סוף ק"ש':     (hm("sofZmanShma"),    TEXT),
        "סוף תפילה":   (hm("sofZmanTfilla"),  TEXT),
        "חצות":        (hm("chatzot"),         TEXT),
        "פלג המנחה":   (hm("plagHaMincha"),   TEXT),
        "שקיעה":       (hm("sunset"),          ORANGE),
        "צאת כוכבים":  (hm("tzeit72min"),      PURPLE),
    }

# ── שמירה ב-desktop (מאחורי חלונות) ──────────────────────────
HWND_BOTTOM   = 1
SWP_NOMOVE    = 0x0002
SWP_NOSIZE    = 0x0001
SWP_NOACTIVATE= 0x0010

def push_to_desktop(hwnd):
    ctypes.windll.user32.SetWindowPos(
        hwnd, HWND_BOTTOM, 0, 0, 0, 0,
        SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE
    )

# ── Widget ────────────────────────────────────────────────────
class Widget(tk.Tk):
    def __init__(self):
        super().__init__()
        self.overrideredirect(True)
        self.attributes("-alpha", 0.92)
        self.configure(bg=BG)
        self.geometry("360x590+30+60")
        self.minsize(240, 200)

        self._minimized  = False
        self._full_h     = 590
        self._drag_x = self._drag_y = 0
        self._rz_x   = self._rz_y   = 0
        self._hwnd   = None
        self._border_img = None

        self._build()
        self._refresh_data()
        self._tick()
        self.after(300, self._setup_desktop)
        self.bind("<Configure>", self._redraw_border)

    # ── שמירה מאחורי חלונות ──────────────────────────────────
    def _setup_desktop(self):
        self._hwnd = ctypes.windll.user32.GetParent(self.winfo_id()) or self.winfo_id()
        push_to_desktop(self._hwnd)
        self.bind("<FocusIn>", lambda e: push_to_desktop(self._hwnd))
        self._keep_behind()

    def _keep_behind(self):
        if self._hwnd:
            push_to_desktop(self._hwnd)
        self.after(2000, self._keep_behind)

    # ── מסגרת זהב ─────────────────────────────────────────────
    def _make_gold_border(self, w, h):
        r, bw = 18, 3
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d   = ImageDraw.Draw(img)

        # גרדיאנט זהב: חום-זהב → זהב בהיר → חום-אדמדם → זהב בהיר
        stops = [
            (0.00, (120, 80,  10)),
            (0.25, (255, 215,  0)),
            (0.50, (218, 165, 32)),
            (0.75, (255, 228, 90)),
            (1.00, (180, 110,  0)),
        ]
        def gold(t):
            for i in range(len(stops)-1):
                t0, c0 = stops[i]
                t1, c1 = stops[i+1]
                if t0 <= t <= t1:
                    f = (t - t0) / (t1 - t0)
                    return tuple(int(c0[j] + (c1[j]-c0[j])*f) for j in range(3))
            return stops[-1][1]

        # שכבות זוהר
        for glow in range(6, 0, -1):
            alpha = int(30 * (1 - glow/7))
            gc = gold(0.5)
            d.rounded_rectangle(
                [glow, glow, w-glow, h-glow],
                radius=r+glow, outline=(*gc, alpha), width=1)

        # שכבות גרדיאנט של הגבול עצמו
        perimeter = 2*(w+h)
        steps = 360
        points = []
        for s in range(steps+1):
            t = s / steps
            p = t * perimeter
            if   p < w:          x,y = p, 0
            elif p < w+h:        x,y = w, p-w
            elif p < 2*w+h:      x,y = w-(p-w-h), h
            else:                x,y = 0, h-(p-2*w-h)
            points.append((x, y))

        for i in range(steps):
            t   = i / steps
            rgb = gold((math.sin(t * math.pi * 2) * 0.5 + 0.5))
            x0,y0 = points[i]
            x1,y1 = points[i+1]
            d.line([(x0,y0),(x1,y1)], fill=(*rgb, 255), width=bw)

        # פינות מעוגלות נקיות מעל
        for layer in range(bw):
            lf = layer / bw
            rgb = gold(lf * 0.6 + 0.2)
            d.rounded_rectangle(
                [layer, layer, w-layer-1, h-layer-1],
                radius=r-layer, outline=(*rgb, 200), width=1)

        return ImageTk.PhotoImage(img)

    def _redraw_border(self, event=None):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 10 or h < 10:
            return
        self._border_img = self._make_gold_border(w, h)
        self._border_canvas.config(width=w, height=h)
        self._border_canvas.delete("all")
        self._border_canvas.create_image(0, 0, anchor="nw", image=self._border_img)

    # ── בניית UI ─────────────────────────────────────────────
    def _build(self):
        # ─ Canvas למסגרת זהב (מעל הכל)
        self._border_canvas = tk.Canvas(self, bg=BG, highlightthickness=0)
        self._border_canvas.place(x=0, y=0, relwidth=1, relheight=1)

        # ─ תוכן ראשי (מתחת ל-canvas)
        outer = tk.Frame(self, bg=BG, padx=4, pady=4)
        outer.place(x=0, y=0, relwidth=1, relheight=1)

        inner = tk.Frame(outer, bg=BG)
        inner.pack(fill="both", expand=True)

        # ─ topbar
        bar = tk.Frame(inner, bg=CARD, height=32)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        bar.bind("<ButtonPress-1>", self._drag_start)
        bar.bind("<B1-Motion>",     self._drag_move)

        tk.Label(bar, text=rtl("  ◈ יומי"), bg=CARD, fg=ACCENT,
                 font=(FONT, 9, "bold")).pack(side="left", padx=4)

        for txt, fg, cmd in [
            ("✕", RED,     self._close),
            ("—", SUBTEXT, self._toggle_min),
            ("✎", GOLD,    self._open_editor),
            ("📂", GREEN,   self._open_recent_files),
        ]:
            btn = tk.Label(bar, text=f" {txt} ", bg=CARD, fg=fg,
                           font=(FONT, 11), cursor="hand2")
            btn.pack(side="right", padx=2)
            btn.bind("<Button-1>", lambda e, c=cmd: c())

        # ─ תוכן גלילה
        self._content = tk.Frame(inner, bg=BG)
        self._content.pack(fill="both", expand=True, padx=14, pady=8)
        c = self._content

        # תאריך עברי
        self.lbl_hdate = tk.Label(c, text=rtl("טוען..."), bg=BG, fg=GOLD,
                                   font=(FONT, 22, "bold"), anchor="e", justify="right")
        self.lbl_hdate.pack(fill="x")

        # פרשה
        row = tk.Frame(c, bg=BG)
        row.pack(fill="x", pady=(2, 0))
        tk.Label(row, text=rtl("פרשת השבוע  "), bg=BG, fg=DIM,
                 font=(FONT, 9), anchor="e").pack(side="right")
        self.lbl_parasha = tk.Label(row, text="", bg=BG, fg=PURPLE,
                                     font=(FONT, 13, "bold"), anchor="e")
        self.lbl_parasha.pack(side="right")

        self._sep(c)

        # זמני היום
        tk.Label(c, text=rtl("זמני היום"), bg=BG, fg=SUBTEXT,
                 font=(FONT, 8, "bold"), anchor="e").pack(fill="x", pady=(0, 4))

        self.zmanim_vals = {}
        for name, (_, color) in get_zmanim().items() or {}.items():
            pass  # placeholder — filled in _update_ui

        # Build zmanim rows placeholder
        zf = tk.Frame(c, bg=BG)
        zf.pack(fill="x")
        self.zmanim_vals = {}
        ZMANIM_NAMES = [
            ("עלות השחר", DIM), ("הנץ החמה", YELLOW), ('סוף ק"ש', TEXT),
            ("סוף תפילה", TEXT), ("חצות", TEXT), ("פלג המנחה", TEXT),
            ("שקיעה", ORANGE), ("צאת כוכבים", PURPLE),
        ]
        for name, color in ZMANIM_NAMES:
            row = tk.Frame(zf, bg=BG)
            row.pack(fill="x", pady=1)
            val = tk.Label(row, text="─", bg=BG, fg=color,
                           font=(FONT, 11, "bold"), width=5, anchor="w")
            val.pack(side="left")
            tk.Label(row, text=rtl(name), bg=BG, fg=color,
                     font=(FONT, 10), anchor="e").pack(side="right")
            self.zmanim_vals[name] = val

        self._sep(c)

        # פרויקטים
        tk.Label(c, text=rtl("פרויקטים"), bg=BG, fg=SUBTEXT,
                 font=(FONT, 8, "bold"), anchor="e").pack(fill="x", pady=(0, 4))

        self._projects_frame = tk.Frame(c, bg=BG)
        self._projects_frame.pack(fill="x")

        self._sep(c)

        # הערות
        tk.Label(c, text=rtl("הערות"), bg=BG, fg=SUBTEXT,
                 font=(FONT, 8, "bold"), anchor="e").pack(fill="x", pady=(0, 4))

        self._notes_frame = tk.Frame(c, bg=BG)
        self._notes_frame.pack(fill="x")

        self._reload_data()

        self._sep(c)

        rf_hdr = tk.Frame(c, bg=BG)
        rf_hdr.pack(fill="x", pady=(0, 4))
        tk.Label(rf_hdr, text=rtl("קבצים אחרונים"), bg=BG, fg=SUBTEXT,
                 font=(FONT, 8, "bold"), anchor="e").pack(side="right", fill="x", expand=True)
        rf_btn = tk.Label(rf_hdr, text=" ↻ ", bg=CARD, fg=ACCENT,
                           font=(FONT, 9), cursor="hand2")
        rf_btn.pack(side="left")
        rf_btn.bind("<Button-1>", lambda e: self._refresh_recent_files())

        self._recent_frame = tk.Frame(c, bg=BG)
        self._recent_frame.pack(fill="x")
        self.after(1500, self._refresh_recent_files)
        self.after(120_000, self._schedule_recent_refresh)

        self._sep(c)

        # שעון
        self.lbl_clock = tk.Label(c, text="00:00:00", bg=BG, fg=TEXT,
                                   font=(FONT, 24, "bold"), anchor="e")
        self.lbl_clock.pack(fill="x")
        self.lbl_gdate = tk.Label(c, text="", bg=BG, fg=DIM,
                                   font=(FONT, 9), anchor="e")
        self.lbl_gdate.pack(fill="x")

        tk.Label(c, text=rtl("נוצר על ידי דוד פטלס"), bg=BG, fg=DIM,
                 font=(FONT, 7), anchor="e").pack(fill="x", pady=(6, 0))

        # ידית גודל
        grip = tk.Label(c, text="◢", bg=BG, fg=BORDER,
                        font=(FONT, 11), cursor="sizing", anchor="se")
        grip.pack(anchor="se", pady=(4, 0))
        grip.bind("<ButtonPress-1>", self._rz_start)
        grip.bind("<B1-Motion>",     self._rz_move)

    def _sep(self, parent):
        tk.Frame(parent, bg=BORDER, height=1).pack(fill="x", pady=6)

    # ── פאנל עריכה מובנה ─────────────────────────────────────
    def _open_editor(self):
        self._content.pack_forget()
        self._edit_panel = tk.Frame(self, bg=BG, padx=10, pady=8)
        self._edit_panel.place(x=0, y=36, relwidth=1, relheight=1)
        self._build_edit_panel()

    def _build_edit_panel(self):
        p = self._edit_panel
        data = load_data()

        # כותרת
        hdr = tk.Frame(p, bg=BG)
        hdr.pack(fill="x", pady=(0, 8))
        tk.Label(hdr, text=rtl("✎  עריכה"), bg=BG, fg=GOLD,
                 font=(FONT, 11, "bold")).pack(side="right")
        tk.Button(hdr, text=rtl("✓ שמור"), bg=GREEN, fg=BG, relief="flat",
                  font=(FONT, 9, "bold"), cursor="hand2",
                  command=self._save_and_close).pack(side="left", padx=(0, 6))
        tk.Button(hdr, text=rtl("✕ ביטול"), bg=CARD, fg=SUBTEXT, relief="flat",
                  font=(FONT, 9), cursor="hand2",
                  command=self._cancel_edit).pack(side="left")

        # גלילה
        canvas = tk.Canvas(p, bg=BG, highlightthickness=0)
        scroll = tk.Scrollbar(p, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="left", fill="y")
        canvas.pack(side="right", fill="both", expand=True)
        scroll_frame = tk.Frame(canvas, bg=BG)
        win = canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(win, width=e.width))
        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<MouseWheel>", lambda e: canvas.yview_scroll(-1*(e.delta//120), "units"))

        sf = scroll_frame

        # ── פרויקטים ──
        tk.Label(sf, text=rtl("פרויקטים"), bg=BG, fg=SUBTEXT,
                 font=(FONT, 8, "bold"), anchor="e").pack(fill="x", pady=(0, 4))

        self._proj_rows = []
        self._proj_container = tk.Frame(sf, bg=BG)
        self._proj_container.pack(fill="x")
        for p_data in data.get("projects", []):
            self._add_project_row(p_data)

        tk.Button(sf, text=rtl("＋ פרויקט חדש"), bg=CARD, fg=ACCENT, relief="flat",
                  font=(FONT, 9), cursor="hand2", anchor="e",
                  command=lambda: self._add_project_row()).pack(fill="x", pady=(4, 0))

        tk.Frame(sf, bg=BORDER, height=1).pack(fill="x", pady=8)

        # ── הערות ──
        tk.Label(sf, text=rtl("הערות"), bg=BG, fg=SUBTEXT,
                 font=(FONT, 8, "bold"), anchor="e").pack(fill="x", pady=(0, 4))

        self._note_rows = []
        self._note_container = tk.Frame(sf, bg=BG)
        self._note_container.pack(fill="x")
        for note in data.get("notes", []):
            self._add_note_row(note)

        tk.Button(sf, text=rtl("＋ הערה חדשה"), bg=CARD, fg=ACCENT, relief="flat",
                  font=(FONT, 9), cursor="hand2", anchor="e",
                  command=lambda: self._add_note_row()).pack(fill="x", pady=(4, 0))

    def _entry(self, parent, value="", placeholder=""):
        e = tk.Entry(parent, bg=CARD, fg=TEXT, insertbackground=TEXT,
                     relief="flat", font=(FONT, 10), justify="right",
                     highlightthickness=1, highlightbackground=BORDER,
                     highlightcolor=GOLD)
        e.insert(0, value or placeholder)
        if not value and placeholder:
            e.config(fg=DIM)
            def on_focus_in(ev, ph=placeholder):
                if e.get() == ph:
                    e.delete(0, "end")
                    e.config(fg=TEXT)
            def on_focus_out(ev, ph=placeholder):
                if not e.get():
                    e.insert(0, ph)
                    e.config(fg=DIM)
            e.bind("<FocusIn>",  on_focus_in)
            e.bind("<FocusOut>", on_focus_out)
        return e

    def _add_project_row(self, data=None):
        row = tk.Frame(self._proj_container, bg=CARD, pady=6, padx=8)
        row.pack(fill="x", pady=2)

        # כפתור מחיקה
        del_btn = tk.Label(row, text="✕", bg=CARD, fg=RED,
                           font=(FONT, 10), cursor="hand2")
        del_btn.pack(side="left", padx=(0, 6))

        fields = tk.Frame(row, bg=CARD)
        fields.pack(side="right", fill="x", expand=True)

        title_e = self._entry(fields, data.get("title","") if data else "", "שם פרויקט")
        title_e.pack(fill="x", pady=(0, 3))

        desc_e = self._entry(fields, data.get("desc","") if data else "", "תיאור קצר")
        desc_e.pack(fill="x", pady=(0, 3))

        # בחירת צבע
        color_var = tk.StringVar(value=data.get("color","green") if data else "green")
        cf = tk.Frame(fields, bg=CARD)
        cf.pack(anchor="e")
        for cname, chex in COLORS_MAP.items():
            rb = tk.Radiobutton(cf, text="●", variable=color_var, value=cname,
                                bg=CARD, fg=chex, selectcolor=CARD,
                                activebackground=CARD, font=(FONT, 10),
                                indicatoron=False, relief="flat", cursor="hand2",
                                bd=0, pady=0, padx=2)
            rb.pack(side="right")

        entry_refs = (title_e, desc_e, color_var)
        self._proj_rows.append(entry_refs)

        def delete_row(r=row, refs=entry_refs):
            self._proj_rows.remove(refs)
            r.destroy()

        del_btn.bind("<Button-1>", lambda e: delete_row())

    def _add_note_row(self, text=""):
        row = tk.Frame(self._note_container, bg=BG, pady=2)
        row.pack(fill="x")

        del_btn = tk.Label(row, text="✕", bg=BG, fg=RED,
                           font=(FONT, 9), cursor="hand2")
        del_btn.pack(side="left", padx=(0, 6))

        note_e = self._entry(row, text, "הערה חדשה...")
        note_e.pack(side="right", fill="x", expand=True)

        refs = (note_e,)
        self._note_rows.append(refs)

        def delete_row(r=row, ref=refs):
            self._note_rows.remove(ref)
            r.destroy()

        del_btn.bind("<Button-1>", lambda e: delete_row())

    def _save_and_close(self):
        projects = []
        for (title_e, desc_e, color_var) in self._proj_rows:
            title = title_e.get().strip()
            if title and title != "שם פרויקט":
                desc = desc_e.get().strip()
                projects.append({
                    "title": title,
                    "desc":  "" if desc == "תיאור קצר" else desc,
                    "color": color_var.get()
                })

        notes = []
        for (note_e,) in self._note_rows:
            txt = note_e.get().strip()
            if txt and txt != "הערה חדשה...":
                notes.append(txt)

        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump({"projects": projects, "notes": notes}, f,
                      ensure_ascii=False, indent=2)

        self._edit_panel.destroy()
        self._content.pack(fill="both", expand=True, padx=14, pady=8)
        self._reload_data()

    def _cancel_edit(self):
        self._edit_panel.destroy()
        self._content.pack(fill="both", expand=True, padx=14, pady=8)

    def _reload_data(self):
        data = load_data()

        for w in self._projects_frame.winfo_children():
            w.destroy()
        for p in data.get("projects", []):
            color = COLORS_MAP.get(p.get("color", "blue"), ACCENT)
            pf = tk.Frame(self._projects_frame, bg=CARD, pady=5, padx=10)
            pf.pack(fill="x", pady=2)
            tk.Label(pf, text="●", bg=CARD, fg=color,
                     font=(FONT, 7)).pack(side="right", padx=(4, 0))
            tf = tk.Frame(pf, bg=CARD)
            tf.pack(side="right", fill="x", expand=True)
            tk.Label(tf, text=rtl(p.get("title", "")), bg=CARD, fg=TEXT,
                     font=(FONT, 10, "bold"), anchor="e",
                     justify="right").pack(fill="x")
            if p.get("desc"):
                tk.Label(tf, text=rtl(p["desc"]), bg=CARD, fg=DIM,
                         font=(FONT, 8), anchor="e",
                         justify="right").pack(fill="x")

        for w in self._notes_frame.winfo_children():
            w.destroy()
        for note in data.get("notes", []):
            row = tk.Frame(self._notes_frame, bg=BG)
            row.pack(fill="x", pady=1)
            tk.Label(row, text="›", bg=BG, fg=ACCENT,
                     font=(FONT, 11, "bold")).pack(side="right", padx=(4, 0))
            tk.Label(row, text=rtl(note), bg=BG, fg=TEXT,
                     font=(FONT, 10), anchor="e",
                     justify="right").pack(side="right", fill="x", expand=True)

    # ── נתונים ───────────────────────────────────────────────
    def _refresh_data(self):
        def load():
            hdate   = get_hebrew_date()
            parasha = get_parasha()
            zmanim  = get_zmanim()
            self.after(0, lambda: self._update_ui(hdate, parasha, zmanim))
        threading.Thread(target=load, daemon=True).start()
        self.after(3_600_000, self._refresh_data)

    def _update_ui(self, hdate, parasha, zmanim):
        if hdate:   self.lbl_hdate.config(text=rtl(hdate))
        if parasha: self.lbl_parasha.config(text=rtl(parasha))
        for name, (val, _) in zmanim.items():
            if name in self.zmanim_vals:
                self.zmanim_vals[name].config(text=val)

    def _open_recent_files(self):
        import webbrowser
        webbrowser.open("http://localhost:8082/recent-files.html")

    def _schedule_recent_refresh(self):
        self._refresh_recent_files()
        self.after(120_000, self._schedule_recent_refresh)

    def _refresh_recent_files(self):
        def load():
            data = fetch("http://127.0.0.1:8082/api/files?days=3&limit=5&refresh=0")
            files = (data or {}).get("files", []) if data else []
            self.after(0, lambda: self._render_recent_files(files))
        threading.Thread(target=load, daemon=True).start()

    def _render_recent_files(self, files):
        for w in self._recent_frame.winfo_children():
            w.destroy()
        if not files:
            tk.Label(self._recent_frame, text=rtl("שרת קבצים לא פעיל"),
                     bg=BG, fg=DIM, font=(FONT, 8), anchor="e",
                     cursor="hand2").pack(fill="x")
            return
        for f in files[:4]:
            row = tk.Frame(self._recent_frame, bg=CARD, pady=3, padx=6)
            row.pack(fill="x", pady=1)
            row.bind("<Button-1>", lambda e, p=f.get("path", ""): self._open_recent_path(p))
            tk.Label(row, text=f.get("project_icon", "📄"), bg=CARD, fg=TEXT,
                     font=(FONT, 9)).pack(side="right", padx=(4, 0))
            info = tk.Frame(row, bg=CARD)
            info.pack(side="right", fill="x", expand=True)
            tk.Label(info, text=rtl(f.get("name", "")), bg=CARD, fg=TEXT,
                     font=(FONT, 9, "bold"), anchor="e").pack(fill="x")
            tk.Label(info, text=rtl(f.get("project", "")), bg=CARD, fg=DIM,
                     font=(FONT, 7), anchor="e").pack(fill="x")

    def _open_recent_path(self, path):
        if not path:
            return
        try:
            os.startfile(path)
        except OSError:
            self._open_recent_files()

    def _tick(self):
        DAYS = {"Sunday":"ראשון","Monday":"שני","Tuesday":"שלישי",
                "Wednesday":"רביעי","Thursday":"חמישי","Friday":"שישי","Saturday":"שבת"}
        now = time.strftime("%H:%M:%S")
        day = DAYS.get(time.strftime("%A"), "")
        self.lbl_clock.config(text=now)
        self.lbl_gdate.config(text=rtl(f"יום {day}  {time.strftime('%d/%m/%Y')}"))
        self.after(1000, self._tick)

    # ── מזעור / פתיחה ────────────────────────────────────────
    def _toggle_min(self):
        if self._minimized:
            self._content.pack(fill="both", expand=True, padx=14, pady=8)
            self.geometry(f"{self.winfo_width()}x{self._full_h}")
            self._minimized = False
        else:
            self._full_h = self.winfo_height()
            self._content.pack_forget()
            self.geometry(f"{self.winfo_width()}x32")
            self._minimized = True

    # ── סגירה ────────────────────────────────────────────────
    def _close(self):
        try: os.remove(lock_file)
        except: pass
        self.destroy()

    # ── גרירה ────────────────────────────────────────────────
    def _drag_start(self, e):
        self._drag_x = e.x
        self._drag_y = e.y

    def _drag_move(self, e):
        x = self.winfo_x() + e.x - self._drag_x
        y = self.winfo_y() + e.y - self._drag_y
        self.geometry(f"+{x}+{y}")

    # ── שינוי גודל ───────────────────────────────────────────
    def _rz_start(self, e):
        self._rz_x = e.x_root
        self._rz_y = e.y_root

    def _rz_move(self, e):
        w = max(240, self.winfo_width()  + e.x_root - self._rz_x)
        h = max(200, self.winfo_height() + e.y_root - self._rz_y)
        self.geometry(f"{w}x{h}")
        self._rz_x = e.x_root
        self._rz_y = e.y_root

Widget().mainloop()
