import re
import pandas as pd

# Пути к файлам
events_file = "POD_great_persons_events.txt"
output_excel = "characters.xlsx"

# --- 1. Чтение и очистка текста ---
with open(events_file, "r", encoding="utf-8") as f:
    text = f.read()

# Очистка от невидимых символов
text = re.sub(r"[^\S\r\n]+", " ", text)
text = text.replace("\ufeff", "").strip()

# --- 2. Парсим блок с годами и регионами ---
spawn_pattern = re.compile(
    r"current_year\s*=\s*(\d+).*?REGION\s*=\s*([^\s]+).*?EVENT\s*=\s*(podgreatpersons\.\d+)",
    re.DOTALL
)
spawn_data = spawn_pattern.findall(text)
spawns = {event: {"year": int(year), "region": region} for year, region, event in spawn_data}

print(f"📜 Найдено {len(spawns)} записей появления (год/регион)")

# --- 3. Парсим блоки персонажей ---
character_pattern = re.compile(
    r"(podgreatpersons\.\d+)\s*=\s*\{(.*?)\n\}",
    re.DOTALL
)

characters = []
for event_code, body in character_pattern.findall(text):
    # Пропускаем служебные блоки
    if event_code in ("podgreatpersons.1000", "podgreatpersons.1001"):
        continue

    # Основные параметры
    name = re.search(r'name\s*=\s*"(.*?)"', body)
    gender = re.search(r'gender\s*=\s*(\w+)', body)
    culture = re.search(r'culture\s*=\s*([\w:]+)', body)
    age = re.search(r'age\s*=\s*(\d+)', body)
    dna = re.search(r'dna\s*=\s*"(.*?)"', body)
    nickname = re.search(r'give_nickname\s*=\s*(\w+)', body)

    # Характеристики
    martial = re.search(r'martial\s*=\s*(\d+)', body)
    learning = re.search(r'learning\s*=\s*(\d+)', body)
    intrigue = re.search(r'intrigue\s*=\s*(\d+)', body)
    stewardship = re.search(r'stewardship\s*=\s*(\d+)', body)
    diplomacy = re.search(r'diplomacy\s*=\s*(\d+)', body)
    prowess = re.search(r'prowess\s*=\s*(\d+)', body)

    # Трейты (все trait = ...)
    traits = re.findall(r'trait\s*=\s*([\w_]+)', body)
    traits_str = ", ".join(traits)

    # Год и регион по коду ивента
    year = spawns.get(event_code, {}).get("year", "")
    region = spawns.get(event_code, {}).get("region", "")

    characters.append({
        "Имя": name.group(1) if name else "",
        "Возраст": int(age.group(1)) if age else "",
        "Пол": gender.group(1) if gender else "",
        "Культура": culture.group(1) if culture else "",
        "Martial": int(martial.group(1)) if martial else "",
        "Learning": int(learning.group(1)) if learning else "",
        "Intrigue": int(intrigue.group(1)) if intrigue else "",
        "Stewardship": int(stewardship.group(1)) if stewardship else "",
        "Diplomacy": int(diplomacy.group(1)) if diplomacy else "",
        "Prowess": int(prowess.group(1)) if prowess else "",
        "Трейты": traits_str,
        "Ник": nickname.group(1) if nickname else "",
        "Регион": region,
        "Год": year,
        "Примечание": "",  # ← теперь всегда пустое
        "Код ивента": event_code,
        "DNA": dna.group(1) if dna else ""
    })

print(f"🧙 Найдено {len(characters)} персонажей (без служебных блоков)")

# --- 4. Проверка соответствий ---
matched = sum(1 for c in characters if c["Регион"] or c["Год"])
unmatched = [c["Код ивента"] for c in characters if not (c["Регион"] or c["Год"])]

print(f"🔗 Совпадений персонажей с блоком появления: {matched}/{len(characters)}")
if unmatched:
    print("⚠️ Не найден год/регион для ивентов:", ", ".join(unmatched[:10]), "..." if len(unmatched) > 10 else "")

# --- 5. Формирование таблицы ---
df = pd.DataFrame(characters)
df = df.applymap(lambda x: x.strip() if isinstance(x, str) else x)

columns_order = [
    "Имя", "Возраст", "Пол", "Культура",
    "Martial", "Learning", "Intrigue", "Stewardship",
    "Diplomacy", "Prowess", "Трейты", "Ник",
    "Регион", "Год", "Примечание", "Код ивента", "DNA"
]
df = df.reindex(columns=columns_order)

# --- 6. Сохраняем Excel ---
df.to_excel(output_excel, index=False)
print(f"✅ Успешно создан файл: {output_excel}")
