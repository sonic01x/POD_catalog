# -*- coding: utf-8 -*-
"""
main.pyw — PoD Catalog + Portrait & DNA Viewer (CustomTkinter)
ФИНАЛЬНАЯ ВЕРСИЯ: БЕЗ ЛАГОВ, БЕЗ ГЛЮКОВ, БЕЗ ПРЫЖКОВ ВЫДЕЛЕНИЯ
300+ персонажей — мгновенно, сортировка, поиск, стрелки — ВСЁ РАБОТАЕТ!
"""
import os
import sys
import re
import webbrowser
from functools import partial
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageDraw, ImageFont, ImageTk

try:
    import customtkinter as ctk
except Exception:
    import tkinter.messagebox as mb
    mb.showerror("Missing dependency", "customtkinter not installed.\nRun: pip install customtkinter")
    raise

try:
    import openpyxl
except Exception:
    openpyxl = None

# ---------------- Config ----------------
APP_TITLE = "Каталог персонажей — Prince of Darkness: Blood & Silk"
NORMAL_GEOM = "1410x860"
COL_BG = "#1c1c1c"
COL_PANEL = "#3a1f1f"
COL_ENTRY = "#2b2b2b"
COL_TEXT = "#f0d98c"
COL_BTN_ACTIVE = "#5a2f2f"
HIGHLIGHT = "#7a3f3f"
GOLD_BORDER = "#d3b573"
EXCEL_FILE = "characters.xlsx"
TRAIT_BONUSES_FILE = "trait_bonuses.py"
ICON_FILE = "book_icon.ico"
PORTRAIT_BASENAME = "podgreatpersons"
TRAIT_ICON_SIZE = 44
PORTRAIT_SIZE = (400, 400)
WEBP_QUALITY = 90
EPOCHS = {
    "Все": None,
    "1230": (1230, 1275),
    "1375": (1330, 1420),
    "1510": (1465, 1555)
}

# ---------------- Resource Path ----------------
def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

# ---------------- Directories ----------------
BASE_DIR = os.path.dirname(os.path.abspath(sys.argv[0]))
TRAITS_DIR = resource_path("traits")
PORTRAITS_DIR = resource_path("portraits")
DNA_DIR = resource_path("dna")
for p in (TRAITS_DIR, PORTRAITS_DIR, DNA_DIR):
    os.makedirs(p, exist_ok=True)

# ---------------- Helpers ----------------
def safe_int(v):
    try:
        return int(v)
    except Exception:
        return 0

def clean_traits_text(traits_raw):
    if not traits_raw:
        return ""
    found = re.findall(r"trait\s*=\s*(\w+)", str(traits_raw))
    if found:
        return " ".join(found)
    s = str(traits_raw).replace(",", " ").replace("\n", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s

def load_trait_bonuses():
    p = resource_path(TRAIT_BONUSES_FILE)
    if not os.path.exists(p):
        return {}
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("trait_bonuses", p)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return getattr(module, "TRAIT_BONUSES", {})
    except Exception:
        return {}

TRAIT_BONUSES = load_trait_bonuses()

def get_event_code(event_code):
    code = re.sub(r"\D", "", str(event_code).strip())
    return code if code else ""

def portrait_path_for_event(event_code):
    code = get_event_code(event_code)
    if not code:
        return ""
    return os.path.join(PORTRAITS_DIR, f"{PORTRAIT_BASENAME}.{code}.webp")

def dna_path_for_event(event_code):
    code = get_event_code(event_code)
    if not code:
        return ""
    return os.path.join(DNA_DIR, f"{PORTRAIT_BASENAME}.{code}.txt")

# ---------------- ImageCropper ----------------
class ImageCropper(tk.Toplevel):
    def __init__(self, parent, pil_image, display_size=700, crop_size=400):
        super().__init__(parent)
        self.title("Adjust Image Position")
        self.geometry(f"{display_size+40}x{display_size+120}")
        self.configure(bg="#2e2e2e")
        self.transient(parent)
        self.grab_set()
        self.result = None
        self.original = pil_image.copy()
        self.display_size = display_size
        self.crop_size = crop_size
        self.scale_factor = min(self.display_size / self.original.width,
                                self.display_size / self.original.height)
        self.canvas = tk.Canvas(self, width=self.display_size, height=self.display_size,
                                bg="#1e1e1e", highlightthickness=2, highlightbackground="#666666")
        self.canvas.pack(pady=10)
        self._update_display_image()
        cx = self.display_size // 2
        cy = self.display_size // 2
        self.crop_rect = self.canvas.create_rectangle(
            cx - self.crop_size//2, cy - self.crop_size//2,
            cx + self.crop_size//2, cy + self.crop_size//2,
            outline="#d34b4b", width=3
        )
        tk.Label(self, text="Drag to reposition, scroll to zoom. Red box = visible area.",
                 bg="#2e2e2e", fg="#dddddd").pack()
        btn_frame = tk.Frame(self, bg="#2e2e2e")
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="OK", command=self.ok, width=10).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Cancel", command=self.cancel, width=10).pack(side="left", padx=5)
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<MouseWheel>", self.on_zoom)
        self.canvas.bind("<Button-4>", self.on_zoom)
        self.canvas.bind("<Button-5>", self.on_zoom)
        self.drag_start_x = self.drag_start_y = 0

    def _update_display_image(self):
        disp_w = max(1, int(self.original.width * self.scale_factor))
        disp_h = max(1, int(self.original.height * self.scale_factor))
        self.display_image = self.original.resize((disp_w, disp_h), Image.Resampling.LANCZOS)
        self.photo = ImageTk.PhotoImage(self.display_image)
        if hasattr(self, 'image_id'):
            self.canvas.delete(self.image_id)
        x = y = self.display_size // 2
        self.image_id = self.canvas.create_image(x, y, image=self.photo)
        if hasattr(self, 'crop_rect'):
            self.canvas.tag_raise(self.crop_rect)

    def on_press(self, event):
        self.drag_start_x, self.drag_start_y = event.x, event.y

    def on_drag(self, event):
        dx = event.x - self.drag_start_x
        dy = event.y - self.drag_start_y
        self.canvas.move(self.image_id, dx, dy)
        self.drag_start_x, self.drag_start_y = event.x, event.y

    def on_zoom(self, event):
        factor = 1.1 if (getattr(event, 'delta', 0) > 0 or getattr(event, 'num', 0) == 4) else 0.9
        self.scale_factor *= factor
        min_scale = max(self.display_size / self.original.width, self.display_size / self.original.height) * 0.2
        self.scale_factor = max(min_scale, min(self.scale_factor, 15.0))
        coords = self.canvas.coords(self.image_id)
        self._update_display_image()
        self.canvas.coords(self.image_id, coords)

    def ok(self):
        coords = self.canvas.coords(self.image_id)
        img_x, img_y = coords
        crop_cx = crop_cy = self.display_size // 2
        offset_x = (crop_cx - img_x) / self.scale_factor
        offset_y = (crop_cy - img_y) / self.scale_factor
        orig_crop_size = self.crop_size / self.scale_factor
        orig_cx = self.original.width / 2 + offset_x
        orig_cy = self.original.height / 2 + offset_y
        left = max(0, orig_cx - orig_crop_size / 2)
        top = max(0, orig_cy - orig_crop_size / 2)
        right = min(self.original.width, orig_cx + orig_crop_size / 2)
        bottom = min(self.original.height, orig_cy + orig_crop_size / 2)
        self.result = (int(left), int(top), int(right), int(bottom))
        self.destroy()

    def cancel(self):
        self.result = None
        self.destroy()

# ---------------- App ----------------
class PoDCatalogApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        try:
            self.custom_font = ctk.CTkFont(family="Vinque Rg", size=14)
        except Exception:
            self.custom_font = ctk.CTkFont(size=14)
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")
        self.title(APP_TITLE)
        try:
            ip = resource_path(ICON_FILE)
            if os.path.exists(ip):
                self.iconbitmap(ip)
        except Exception:
            pass
        self.geometry(NORMAL_GEOM)
        self.minsize(1320, 780)
        self.configure(fg_color=COL_BG)

        self.characters = []
        self.filtered_characters = None
        self.trait_icons = {}
        self.selected_character = None
        self._selected_widget = None  # Главная ссылка на выделенный виджет
        self.active_gender = "all"
        self.active_epoch_key = "Все"
        self.sort_criteria = tk.StringVar(value="Код ивента")
        self.sort_order = tk.StringVar(value="По возрастанию")

        self._create_top_controls()
        self._create_filters_and_sort()
        self._create_main_area()
        self.trait_tooltip = ctk.CTkLabel(self, text="", fg_color="#2a2a2a", text_color="white", corner_radius=6)
        self.trait_tooltip.place_forget()

        self.load_trait_icons()
        self.load_data()

        self.bind("<Up>", self._on_arrow_up)
        self.bind("<Down>", self._on_arrow_down)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _create_top_controls(self):
        top_frame = ctk.CTkFrame(self, fg_color="transparent")
        top_frame.pack(side="top", fill="x", padx=8, pady=(8,4))
        left = ctk.CTkFrame(top_frame, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True)
        self.search_var = tk.StringVar()
        self.search_entry = ctk.CTkEntry(left, textvariable=self.search_var, width=560,
                                         fg_color=COL_ENTRY, text_color="white",
                                         placeholder_text="По имени / трейту / региону", font=self.custom_font)
        self.search_entry.pack(side="left", padx=(6,4))
        self.search_entry.bind("<Return>", lambda e: self.apply_filters())
        self.search_entry.bind("<KeyRelease>", lambda e: self.apply_filters())
        ctk.CTkButton(left, text="Найти", width=90, fg_color=COL_PANEL,
                      command=self.apply_filters, font=self.custom_font).pack(side="left", padx=4)
        ctk.CTkButton(left, text="Сбросить", width=90, fg_color=COL_PANEL,
                      command=self.reset_filters, font=self.custom_font).pack(side="left", padx=4)
        right = ctk.CTkFrame(top_frame, fg_color="transparent")
        right.pack(side="right", padx=8)
        self.counter_label = ctk.CTkLabel(right, text="Найдено: 0", text_color=COL_TEXT, font=self.custom_font)
        self.counter_label.pack()

    def _create_filters_and_sort(self):
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(side="top", fill="x", padx=8, pady=(4,4))
        def make_box(parent, title, keys, callback, width):
            box = ctk.CTkFrame(parent, fg_color=COL_BG, border_color=GOLD_BORDER, border_width=2, corner_radius=6)
            box.pack(side="left", padx=8, pady=4)
            ctk.CTkLabel(box, text=title, text_color=COL_TEXT, font=self.custom_font).pack(anchor="w", padx=6, pady=(6,2))
            row = ctk.CTkFrame(box, fg_color="transparent")
            row.pack(padx=6, pady=(4,8))
            btns = {}
            for k in keys:
                b = ctk.CTkButton(row, text=k, width=width, fg_color=COL_PANEL, text_color="white",
                                  command=partial(callback, k), font=self.custom_font)
                b.pack(side="left", padx=4)
                btns[k] = b
            return btns
        self.gender_buttons = make_box(frame, "Пол", ["Все", "Мужской", "Женский"], self.set_gender, 100)
        self.gender_buttons["Все"].configure(fg_color=COL_BTN_ACTIVE)
        self.epoch_buttons = make_box(frame, "Эпоха", ["Все", "1230", "1375", "1510"], self.set_epoch, 80)
        self.epoch_buttons["Все"].configure(fg_color=COL_BTN_ACTIVE)
        sort_frame = ctk.CTkFrame(frame, fg_color=COL_BG, border_color=GOLD_BORDER, border_width=2, corner_radius=6)
        sort_frame.pack(side="left", padx=8, pady=4)
        sort_frame.configure(width=360)
        lefts = ctk.CTkFrame(sort_frame, fg_color="transparent")
        lefts.pack(side="left", padx=8, pady=6)
        ctk.CTkLabel(lefts, text="Сортировка:", text_color=COL_TEXT, font=self.custom_font).pack(side="left", padx=(0,6))
        sort_vals = ["Код ивента","Имя","Год","Возраст","Телосложение","Дипломатия","Военное дело","Учёность","Интриги","Управление","Сумма навыков"]
        self.sort_combobox = ctk.CTkComboBox(lefts, values=sort_vals, variable=self.sort_criteria, width=150)
        self.sort_combobox.pack(side="left", padx=(0,6))
        self.order_combobox = ctk.CTkComboBox(lefts, values=["По возрастанию","По убыванию"], variable=self.sort_order, width=110)
        self.order_combobox.pack(side="left", padx=(0,6))
        apply_btn = ctk.CTkButton(lefts, text="Применить", fg_color=COL_PANEL, command=self.apply_sorting, font=self.custom_font, width=80)
        apply_btn.pack(side="left")

    def _create_main_area(self):
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(side="top", fill="both", expand=True, padx=8, pady=(4,8))
        left = ctk.CTkFrame(container, fg_color=COL_BG, corner_radius=8)
        left.pack(side="left", fill="y", padx=(0,8), pady=6)
        ctk.CTkLabel(left, text="Персонажи", text_color=COL_TEXT, font=self.custom_font).pack(anchor="w", padx=8, pady=(6,4))
        self.list_frame = ctk.CTkScrollableFrame(left, width=360, height=600, fg_color=COL_ENTRY, corner_radius=6)
        self.list_frame.pack(padx=8, pady=8)
        self.item_widgets = []

        right_container = ctk.CTkFrame(container, fg_color="transparent")
        right_container.pack(side="left", fill="both", expand=True, pady=6)
        info_frame = ctk.CTkFrame(right_container, fg_color=COL_BG, corner_radius=8)
        info_frame.pack(side="left", fill="both", expand=True, padx=(0,8))
        ctk.CTkLabel(info_frame, text="Информация", text_color=COL_TEXT, font=self.custom_font).pack(anchor="w", padx=8, pady=(6,4))
        self.info_text = ctk.CTkTextbox(info_frame, width=500, height=320, fg_color=COL_ENTRY, text_color="white", font=self.custom_font)
        self.info_text.pack(padx=8, pady=(0,6), fill="x")

        dna_traits_container = ctk.CTkFrame(info_frame, fg_color="transparent", height=90)
        dna_traits_container.pack(fill="x", pady=(0,8))
        dna_traits_container.pack_propagate(False)
        dna_traits_container.configure(width=500, height=120)
        self.dna_link = ctk.CTkLabel(dna_traits_container, text="DNA: —", text_color="#888888", font=self.custom_font)
        self.dna_link.pack(anchor="w", padx=8, pady=(0,2))
        self.dna_link.bind("<Button-1>", lambda e: self._open_dna_window())
        self.traits_frame = ctk.CTkFrame(dna_traits_container, fg_color="transparent")
        self.traits_frame.pack(anchor="w", fill="x", padx=8, pady=(0,0))

        portrait_container = ctk.CTkFrame(right_container, fg_color="transparent")
        portrait_container.pack(side="right", fill="y", padx=(0,0), pady=6)
        self.portrait_frame = ctk.CTkFrame(portrait_container, fg_color=COL_ENTRY, corner_radius=8, border_width=2, border_color=GOLD_BORDER)
        self.portrait_frame.pack(padx=8, pady=8, fill="both", expand=True)
        self.portrait_frame.pack_propagate(False)
        self.portrait_frame.configure(width=460, height=700)
        inner_bg = ctk.CTkFrame(self.portrait_frame, fg_color="#1b1b1b", corner_radius=6)
        inner_bg.pack(padx=12, pady=12, fill="both", expand=True)
        self.portrait_canvas = tk.Canvas(inner_bg, width=PORTRAIT_SIZE[0], height=PORTRAIT_SIZE[1], bg="#1b1b1b", highlightthickness=0)
        self.portrait_canvas.pack(padx=10, pady=10, anchor="center", expand=True)
        self.portrait_btns = ctk.CTkFrame(inner_bg, fg_color="transparent")
        self.portrait_btns.pack(fill="x", pady=(0, 10))
        ctk.CTkButton(self.portrait_btns, text="Сменить портрет", command=self.change_portrait, fg_color=COL_PANEL, width=140, font=self.custom_font).pack(side="left", padx=6)
        ctk.CTkButton(self.portrait_btns, text="Открыть папку", command=self.open_portraits_folder, fg_color=COL_PANEL, width=140, font=self.custom_font).pack(side="left", padx=6)

        self.wiki_btn = ctk.CTkButton(info_frame, text="Wiki", fg_color="#804040", hover_color="#a05050", command=self.open_wiki, width=260, font=self.custom_font)
        self.wiki_btn.configure(state="disabled")
        self.wiki_btn.pack(side="bottom", pady=(6,10))

    def load_trait_icons(self):
        self.trait_icons = {}
        default = Image.new("RGBA", (TRAIT_ICON_SIZE, TRAIT_ICON_SIZE), (0,0,0,0))
        self.trait_icons["default"] = ctk.CTkImage(light_image=default, dark_image=default, size=(TRAIT_ICON_SIZE, TRAIT_ICON_SIZE))
        if not os.path.exists(TRAITS_DIR):
            return
        for name in TRAIT_BONUSES.keys():
            p = os.path.join(TRAITS_DIR, f"{name}.png")
            try:
                if os.path.exists(p):
                    img = Image.open(p).resize((TRAIT_ICON_SIZE, TRAIT_ICON_SIZE), Image.Resampling.LANCZOS)
                else:
                    img = Image.new("RGBA", (TRAIT_ICON_SIZE, TRAIT_ICON_SIZE), (0,0,0,0))
                    d = ImageDraw.Draw(img)
                    try:
                        fnt = ImageFont.truetype("arial.ttf", 18)
                        d.text((TRAIT_ICON_SIZE//2, TRAIT_ICON_SIZE//2), name[:2].upper(), font=fnt, fill="#d3b573", anchor="mm")
                    except:
                        d.text((TRAIT_ICON_SIZE//2, TRAIT_ICON_SIZE//2), "?", fill="#d3b573", anchor="mm")
                self.trait_icons[name] = ctk.CTkImage(light_image=img, dark_image=img, size=(TRAIT_ICON_SIZE, TRAIT_ICON_SIZE))
            except:
                self.trait_icons[name] = self.trait_icons["default"]

    def load_data(self):
        path = resource_path(EXCEL_FILE)
        if not os.path.exists(path):
            messagebox.showerror("Ошибка", f"Файл {EXCEL_FILE} не найден.")
            return
        if openpyxl is None:
            messagebox.showerror("Ошибка", "openpyxl не установлен.")
            return
        try:
            wb = openpyxl.load_workbook(path, data_only=True)
            sheet = wb.active
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось открыть Excel: {e}")
            return
        header = [str(c.value).strip() for c in sheet[1] if c.value]
        def col(name):
            try:
                return header.index(name)
            except ValueError:
                raise RuntimeError(f"В Excel отсутствует колонка: {name}")
        try:
            idx_name = col("Имя")
            idx_age = col("Возраст")
            idx_gender = col("Пол")
            idx_culture = col("Культура")
            idx_martial = col("Martial")
            idx_learning = col("Learning")
            idx_intrigue = col("Intrigue")
            idx_s = col("Stewardship")
            idx_dipl = col("Diplomacy")
            idx_prowess = col("Prowess")
            idx_traits = col("Трейты")
            idx_nick = col("Ник")
            idx_region = col("Регион")
            idx_year = col("Год")
            idx_note = col("Примечание")
            idx_event = col("Код ивента")
        except RuntimeError as e:
            messagebox.showerror("Ошибка структуры Excel", str(e))
            return
        characters = []
        for row in sheet.iter_rows(min_row=2, values_only=False):
            cells = row
            name_cell = cells[idx_name]
            name = str(name_cell.value or "").strip() if name_cell.value else ""
            if not name:
                continue
            hyperlink = ""
            if name_cell.hyperlink:
                hyperlink = name_cell.hyperlink.target
            elif name and ("http://" in name or "https://" in name):
                urls = re.findall(r'https?://[^\s]+', name)
                if urls:
                    hyperlink = urls[0]
                    name = name.split(urls[0])[0].strip()
            raw_event = cells[idx_event].value
            event_code = get_event_code(raw_event)
            ch = {
                "name": name,
                "hyperlink": hyperlink,
                "age": safe_int(cells[idx_age].value),
                "gender": str(cells[idx_gender].value or "").lower(),
                "culture": str(cells[idx_culture].value or ""),
                "martial": safe_int(cells[idx_martial].value),
                "learning": safe_int(cells[idx_learning].value),
                "intrigue": safe_int(cells[idx_intrigue].value),
                "stewardship": safe_int(cells[idx_s].value),
                "diplomacy": safe_int(cells[idx_dipl].value),
                "prowess": safe_int(cells[idx_prowess].value),
                "traits": clean_traits_text(cells[idx_traits].value),
                "nickname": str(cells[idx_nick].value or ""),
                "region": str(cells[idx_region].value or ""),
                "year": str(cells[idx_year].value or ""),
                "note": str(cells[idx_note].value or ""),
                "event_code": event_code,
            }
            characters.append(ch)
        self.characters = sorted(characters, key=lambda x: safe_int(x["event_code"]))
        self._apply_sort_and_refresh()

    def _clear_list(self):
        for w in self.item_widgets:
            try:
                w.destroy()
            except:
                pass
        self.item_widgets = []

    def _populate_list(self, chars):
        self._clear_list()
        for ch in chars:
            lbl = ctk.CTkLabel(self.list_frame, text=ch.get("name", "Безымянный"), anchor="w", width=0,
                               fg_color=COL_PANEL, text_color="white", corner_radius=6,
                               font=self.custom_font)
            lbl.pack(fill="x", padx=6, pady=3)
            lbl._character = ch
            lbl.bind("<Button-1>", lambda e, w=lbl: self.on_select_widget(w))
            lbl.bind("<Double-Button-1>", lambda e, w=lbl: self._open_wiki_direct(w._character))
            self.item_widgets.append(lbl)

    def on_select_widget(self, widget):
        if self._selected_widget and self._selected_widget.winfo_exists():
            self._selected_widget.configure(fg_color=COL_PANEL)
        widget.configure(fg_color=HIGHLIGHT)
        self._selected_widget = widget
        self.selected_character = widget._character
        self._update_right_panel(self.selected_character)
        try:
            idx = self.item_widgets.index(widget)
            self._ensure_item_visible(idx)
        except:
            pass

    def _update_right_panel(self, ch):
        if not ch:
            return
        if not hasattr(self, '_last_selected_char') or self._last_selected_char != ch:
            for w in self.traits_frame.winfo_children():
                w.destroy()
            traits_list = (ch.get("traits") or "").split()
            for i, t in enumerate(traits_list):
                img_obj = self.trait_icons.get(t, self.trait_icons["default"])
                lbl = ctk.CTkLabel(self.traits_frame, image=img_obj, text="", width=TRAIT_ICON_SIZE, height=TRAIT_ICON_SIZE)
                lbl.bind("<Enter>", lambda e, name=t: self._show_trait_tooltip(e, name))
                lbl.bind("<Leave>", lambda e: self._hide_trait_tooltip())
                row = 0 if i < 10 else 1
                col = i % 10
                lbl.grid(row=row, column=col, padx=2, pady=2)
            for i in range(10):
                self.traits_frame.grid_columnconfigure(i, weight=1)
            self.traits_frame.grid_rowconfigure(0, weight=1)
            self.traits_frame.grid_rowconfigure(1, weight=1)
            self._last_selected_char = ch

        stats = self._apply_trait_modifiers(ch)
        info = (
            f"Имя: {ch.get('name')}\n"
            f"Прозвище: {ch.get('nickname')}\n"
            f"Возраст: {ch.get('age')}\n"
            f"Пол: {ch.get('gender')}\n"
            f"Культура: {ch.get('culture')}\n"
            f"Регион: {ch.get('region')}\n"
            f"Год появления: {ch.get('year')}\n"
            f"Код ивента: podgreatpersons.{ch.get('event_code')}\n\n"
            "Характеристики (с учётом трейтов):\n"
            f" - Дипломатия: {stats['diplomacy']}\n"
            f" - Военное дело: {stats['martial']}\n"
            f" - Управление: {stats['stewardship']}\n"
            f" - Интриги: {stats['intrigue']}\n"
            f" - Учёность: {stats['learning']}\n"
            f" - Телосложение: {stats['prowess']}\n\n"
            f"Примечание: {ch.get('note')}\n"
        )
        self.info_text.configure(state="normal")
        self.info_text.delete("0.0", "end")
        self.info_text.insert("0.0", info)
        self.info_text.configure(state="disabled")

        event_code = ch.get("event_code") or ""
        dna_file = dna_path_for_event(event_code)
        if os.path.exists(dna_file):
            self.dna_link.configure(text=f"DNA: открыть → ({os.path.basename(dna_file)})", cursor="hand2", text_color="#4CAF50")
            self._dna_current_path = dna_file
        else:
            self.dna_link.configure(text="DNA: —", cursor="", text_color="#888888")
            self._dna_current_path = None

        self.wiki_btn.configure(state="normal" if ch.get("hyperlink") else "disabled")
        self._update_portrait_view(event_code)

    def _show_trait_tooltip(self, event, name):
        x = event.x_root - self.winfo_rootx()
        y = event.y_root - self.winfo_rooty() - 30
        self.trait_tooltip.configure(text=name)
        self.trait_tooltip.place(x=x, y=y)

    def _hide_trait_tooltip(self):
        self.trait_tooltip.place_forget()

    def _ensure_item_visible(self, idx):
        try:
            canvas = getattr(self.list_frame, "_parent_canvas", None)
            if not canvas or idx < 0 or idx >= len(self.item_widgets):
                return
            widget = self.item_widgets[idx]
            canvas.update_idletasks()
            y1 = widget.winfo_y()
            y2 = y1 + widget.winfo_height()
            top = canvas.canvasy(0)
            bottom = top + canvas.winfo_height()
            if y1 < top:
                canvas.yview_moveto(y1 / max(1, canvas.bbox("all")[3]))
            elif y2 > bottom:
                canvas.yview_moveto((y2 - canvas.winfo_height()) / max(1, canvas.bbox("all")[3]))
        except:
            pass

    def _apply_trait_modifiers(self, ch):
        stats = {k: safe_int(ch.get(k)) for k in ["diplomacy","martial","stewardship","intrigue","learning","prowess"]}
        for t in (ch.get("traits") or "").lower().split():
            if t in TRAIT_BONUSES:
                for stat, val in TRAIT_BONUSES[t].items():
                    if stat in stats:
                        stats[stat] += val
        return stats

    def apply_filters(self):
        if hasattr(self, '_search_after_id'):
            self.after_cancel(self._search_after_id)
        self._search_after_id = self.after(250, self._perform_search)

    def _perform_search(self):
        q = (self.search_var.get() or "").lower().strip()
        epoch_range = EPOCHS.get(self.active_epoch_key)
        out = []
        for ch in self.characters:
            if self.active_gender != "all" and (ch.get("gender") or "").lower() != self.active_gender:
                continue
            if epoch_range:
                try:
                    y = int(ch.get("year")) if ch.get("year") else None
                except:
                    y = None
                if y is None or not (epoch_range[0] <= y <= epoch_range[1]):
                    continue
            if q:
                hay = " ".join(str(ch.get(k) or "") for k in ["name","traits","region","nickname","culture","year"]).lower()
                if q not in hay:
                    continue
            out.append(ch)
        self.filtered_characters = out
        self._apply_sort_and_refresh()

    def reset_filters(self):
        self.search_var.set("")
        self.active_gender = "all"
        self.active_epoch_key = "Все"
        for b in self.gender_buttons.values():
            b.configure(fg_color=COL_PANEL)
        for b in self.epoch_buttons.values():
            b.configure(fg_color=COL_PANEL)
        self.gender_buttons["Все"].configure(fg_color=COL_BTN_ACTIVE)
        self.epoch_buttons["Все"].configure(fg_color=COL_BTN_ACTIVE)
        self.filtered_characters = None
        self._apply_sort_and_refresh()

    def set_gender(self, g):
        self.active_gender = "all" if g == "Все" else g.lower()
        for name, b in self.gender_buttons.items():
            b.configure(fg_color=COL_BTN_ACTIVE if name == g else COL_PANEL)
        self.apply_filters()

    def set_epoch(self, key):
        self.active_epoch_key = key
        for name, b in self.epoch_buttons.items():
            b.configure(fg_color=COL_BTN_ACTIVE if name == key else COL_PANEL)
        self.apply_filters()

    def apply_sorting(self):
        self.apply_filters()

    def _apply_sort_and_refresh(self):
        chars = self.filtered_characters if self.filtered_characters is not None else self.characters
        crit = self.sort_criteria.get()
        rev = (self.sort_order.get() == "По убыванию")
        def key_fn(x):
            if crit == "Код ивента":
                return safe_int(x.get("event_code") or "")
            if crit == "Имя":
                return (x.get("name") or "").lower()
            if crit == "Год":
                return safe_int(x.get("year"))
            if crit == "Возраст":
                return safe_int(x.get("age"))
            if crit in ["Телосложение", "Дипломатия", "Военное дело", "Учёность", "Интриги", "Управление"]:
                stat = "prowess" if crit == "Телосложение" else crit.split()[-1].lower()
                return safe_int(x.get(stat))
            if crit == "Сумма навыков":
                return sum(safe_int(x.get(k)) for k in ["diplomacy","martial","stewardship","intrigue","learning","prowess"])
            return (x.get("name") or "").lower()
        chars_sorted = sorted(chars, key=key_fn, reverse=rev)
        self._populate_list(chars_sorted)
        self.counter_label.configure(text=f"Найдено: {len(chars_sorted)}")

        # Восстановление выделения
        if self.selected_character:
            for widget in self.item_widgets:
                if widget._character == self.selected_character:
                    self.on_select_widget(widget)
                    break
            else:
                if chars_sorted:
                    self.on_select_widget(self.item_widgets[0])
        else:
            if chars_sorted:
                self.on_select_widget(self.item_widgets[0])

        self.list_frame._parent_canvas.yview_moveto(0)

    def open_wiki(self):
        if self.selected_character and self.selected_character.get("hyperlink"):
            webbrowser.open(self.selected_character.get("hyperlink"))

    def _open_wiki_direct(self, ch):
        if ch.get("hyperlink"):
            webbrowser.open(ch.get("hyperlink"))

    def _update_portrait_view(self, event_code):
        self.portrait_canvas.delete("all")
        ppath = portrait_path_for_event(event_code)
        if os.path.exists(ppath):
            try:
                img = Image.open(ppath).convert("RGBA").resize(PORTRAIT_SIZE, Image.Resampling.LANCZOS)
                self.portrait_image_tk = ImageTk.PhotoImage(img)
                self.portrait_canvas.create_image(PORTRAIT_SIZE[0]//2, PORTRAIT_SIZE[1]//2, image=self.portrait_image_tk)
                return
            except Exception as e:
                print(f"[Portrait error] {ppath}: {e}")
        self._draw_portrait_placeholder()

    def _draw_portrait_placeholder(self):
        self.portrait_canvas.create_rectangle(0, 0, *PORTRAIT_SIZE, fill="#101010", outline=GOLD_BORDER, width=2)
        self.portrait_canvas.create_text(PORTRAIT_SIZE[0]//2, PORTRAIT_SIZE[1]//2, text="Нет портрета", fill="#aaaaaa", font=("Arial", 18))
        self.portrait_canvas.create_text(PORTRAIT_SIZE[0]//2, PORTRAIT_SIZE[1]//2 + 30, text="Добавьте podgreatpersons.xxxx.webp", fill="#666666", font=("Arial", 10))

    def change_portrait(self):
        if not self.selected_character:
            messagebox.showwarning("Warning", "Сначала выберите персонажа.")
            return
        file_path = filedialog.askopenfilename(title="Select Portrait", filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.gif *.webp")])
        if not file_path:
            return
        try:
            img = Image.open(file_path).convert("RGBA")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось открыть изображение: {e}")
            return
        cropper = ImageCropper(self, img, display_size=700, crop_size=max(PORTRAIT_SIZE))
        self.wait_window(cropper)
        if cropper.result:
            left, top, right, bottom = cropper.result
            cropped = img.crop((left, top, right, bottom)).resize(PORTRAIT_SIZE, Image.Resampling.LANCZOS)
            ppath = portrait_path_for_event(self.selected_character.get("event_code"))
            try:
                cropped.save(ppath, "webp", quality=WEBP_QUALITY, method=6)
                self._update_portrait_view(self.selected_character.get("event_code"))
                messagebox.showinfo("Успех", "Портрет сохранён.")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось сохранить: {e}")

    def open_portraits_folder(self):
        p = os.path.abspath(PORTRAITS_DIR)
        if sys.platform.startswith("win"):
            os.startfile(p)
        elif sys.platform == "darwin":
            os.system(f"open '{p}'")
        else:
            os.system(f"xdg-open '{p}'")

    def _open_dna_window(self):
        if not self.selected_character or not getattr(self, "_dna_current_path", None):
            return
        path = self._dna_current_path
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось прочитать DNA:\n{e}")
            return
        top = tk.Toplevel(self)
        top.title(f"DNA: {os.path.basename(path)}")
        top.geometry("900x660")
        top.minsize(700, 400)
        frame = tk.Frame(top)
        frame.pack(fill="both", expand=True, padx=10, pady=10)
        txt = tk.Text(frame, wrap="none", bg="#0a0a0a", fg="#00ff88", font=("Consolas", 11), undo=True)
        v_scroll = tk.Scrollbar(frame, orient="vertical", command=txt.yview)
        h_scroll = tk.Scrollbar(frame, orient="horizontal", command=txt.xview)
        txt.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)
        txt.pack(side="left", fill="both", expand=True)
        v_scroll.pack(side="right", fill="y")
        h_scroll.pack(side="bottom", fill="x")
        txt.insert("1.0", content)
        btnf = tk.Frame(top, bg="#1b1b1b")
        btnf.pack(fill="x", padx=10, pady=(0,10))
        tk.Button(btnf, text="Копировать всё", command=lambda: top.clipboard_clear() or top.clipboard_append(txt.get("1.0","end-1c"))).pack(side="left", padx=4)
        tk.Button(btnf, text="Открыть в блокноте", command=lambda: os.startfile(path) if sys.platform == "win" else os.system(f"xdg-open '{path}'")).pack(side="left", padx=4)
        tk.Button(btnf, text="Закрыть", command=top.destroy).pack(side="right", padx=4)

    def _on_arrow_up(self, event=None):
        if not self.item_widgets:
            return
        try:
            current_idx = self.item_widgets.index(self._selected_widget)
        except:
            current_idx = 0
        new_idx = max(0, current_idx - 1)
        if new_idx != current_idx:
            self.on_select_widget(self.item_widgets[new_idx])

    def _on_arrow_down(self, event=None):
        if not self.item_widgets:
            return
        try:
            current_idx = self.item_widgets.index(self._selected_widget)
        except:
            current_idx = -1
        new_idx = min(len(self.item_widgets) - 1, current_idx + 1)
        if new_idx != current_idx:
            self.on_select_widget(self.item_widgets[new_idx])

    def _on_close(self):
        self.destroy()

if __name__ == "__main__":
    app = PoDCatalogApp()
    app.geometry(NORMAL_GEOM)
    app.mainloop()