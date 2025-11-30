import openpyxl
import os
import re
import shutil
from datetime import datetime


def safe_save_workbook(wb, path):
    """Безопасное сохранение с созданием резервной копии"""
    try:
        temp_path = path + ".temp"
        wb.save(temp_path)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = f"{path}_backup_{timestamp}.xlsx"
        if os.path.exists(path):
            shutil.copy2(path, backup_path)

        if os.path.exists(path):
            os.remove(path)
        os.rename(temp_path, path)

        return True
    except Exception as e:
        print(f"Ошибка при сохранении: {str(e)}")
        if os.path.exists(temp_path):
            os.remove(temp_path)
        return False


def load_localization(file_path, key_prefix=None):
    """Загружает ключи и переводы из yml"""
    data = {}
    if not os.path.exists(file_path):
        print(f"⚠️ Файл не найден: {file_path}")
        return data
    try:
        with open(file_path, "r", encoding="utf-8-sig") as f:
            content = f.read()
            pattern = r'^\s*([a-zA-Z0-9_:\-\.]+):\s*"([^"]+)"'
            matches = re.finditer(pattern, content, re.MULTILINE)
            for m in matches:
                key, value = m.group(1).strip(), m.group(2).strip()
                if key_prefix and not key.startswith(key_prefix):
                    continue
                data[key] = value
        print(f"✅ Загружено {len(data)} строк из {os.path.basename(file_path)}")
    except Exception as e:
        print(f"Ошибка чтения {file_path}: {e}")
    return data


def update_from_localization():
    print("=== Безопасное обновление локализаций ===")

    excel_path = "characters.xlsx"

    # --- 1. Загружаем все нужные локализации ---
    loc_files = {
        "nick": "nicknames_POD_l_english.yml",
        "name": "character_names_POD_l_english.yml",
        "culture": "cultures_l_russian.yml",
        "region": "regions_l_russian.yml",
    }

    localization = {
        "nick": load_localization(loc_files["nick"], key_prefix="nick_"),
        "name": load_localization(loc_files["name"]),
        "culture": load_localization(loc_files["culture"]),
        "region": load_localization(loc_files["region"]),
    }

    # --- 2. Работа с Excel ---
    if not os.path.exists(excel_path):
        print(f"❌ Не найден файл Excel: {excel_path}")
        return

    wb = openpyxl.load_workbook(excel_path)
    sheet = wb.active

    updated_counts = {"nick": 0, "name": 0, "region": 0, "culture": 0, "gender": 0}

    # Колонки (по твоему формату)
    COLS = {
        "Имя": 1,
        "Пол": 3,
        "Культура": 4,
        "Ник": 12,
        "Регион": 13,
    }

    for row in range(2, sheet.max_row + 1):
        # --- Имя ---
        name_val = sheet.cell(row=row, column=COLS["Имя"]).value
        if name_val and name_val in localization["name"]:
            sheet.cell(row=row, column=COLS["Имя"]).value = localization["name"][name_val]
            updated_counts["name"] += 1

        # --- Пол ---
        gender_val = sheet.cell(row=row, column=COLS["Пол"]).value
        if gender_val:
            if str(gender_val).lower() == "male":
                sheet.cell(row=row, column=COLS["Пол"]).value = "мужской"
                updated_counts["gender"] += 1
            elif str(gender_val).lower() == "female":
                sheet.cell(row=row, column=COLS["Пол"]).value = "женский"
                updated_counts["gender"] += 1

        # --- Культура ---
        culture_val = sheet.cell(row=row, column=COLS["Культура"]).value
        if culture_val and culture_val in localization["culture"]:
            sheet.cell(row=row, column=COLS["Культура"]).value = localization["culture"][culture_val]
            updated_counts["culture"] += 1

        # --- Ник ---
        nick_val = sheet.cell(row=row, column=COLS["Ник"]).value
        if nick_val:
            match = re.search(r'(nick_[a-zA-Z0-9_]+)', str(nick_val))
            if match and match.group(1) in localization["nick"]:
                new_nick = localization["nick"][match.group(1)]
                sheet.cell(row=row, column=COLS["Ник"]).value = new_nick
                updated_counts["nick"] += 1

        # --- Регион ---
        region_val = sheet.cell(row=row, column=COLS["Регион"]).value
        if region_val and region_val in localization["region"]:
            sheet.cell(row=row, column=COLS["Регион"]).value = localization["region"][region_val]
            updated_counts["region"] += 1

    print("\n=== Результаты обновления ===")
    for k, v in updated_counts.items():
        if v > 0:
            print(f"🟢 {k}: обновлено {v} строк")
        else:
            print(f"⚪ {k}: без изменений")

    if any(v > 0 for v in updated_counts.values()):
        print("\nСохраняю изменения...")
        if safe_save_workbook(wb, excel_path):
            print("✅ Файл успешно сохранён!")
        else:
            print("❌ Ошибка при сохранении файла!")
    else:
        print("\nИзменений нет — файл не перезаписан.")

    wb.close()
    input("\nНажмите Enter для выхода...")


if __name__ == "__main__":
    update_from_localization()
