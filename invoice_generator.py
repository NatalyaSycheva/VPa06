import os
import sys
import json
import subprocess
import pandas as pd
from weasyprint import HTML

# Константы путей
DATA_DIR = "./data"
TEMPLATES_DIR = "./templates"
OUTPUT_DIR = "./output"

# Создаем директорию для вывода, если её нет
os.makedirs(OUTPUT_DIR, exist_ok=True)

def list_files(directory, extensions):
    """Возвращает список файлов с нужными расширениями в директории."""
    if not os.path.exists(directory):
        print(f"Ошибка: Директория '{directory}' не найдена.")
        return []
    return [f for f in os.listdir(directory) if os.path.splitext(f)[1].lower() in extensions]

def choose_item(items, item_type="файл"):
    """Выводит нумерованный список и возвращает выбранный элемент."""
    if not items:
        print(f"Нет доступных элементов типа: {item_type}.")
        return None
    
    print(f"\nДоступные {item_type}ы:")
    for idx, item in enumerate(items, 1):
        print(f"  [{idx}] {item}")
        
    while True:
        try:
            choice = int(input(f"Выберите {item_type} (введите номер): "))
            if 1 <= choice <= len(items):
                return items[choice - 1]
            print("Неверный номер. Попробуйте снова.")
        except ValueError:
            print("Пожалуйста, введите число.")

def load_data(file_path):
    """Читает данные из CSV или JSON и возвращает список словарей."""
    _, ext = os.path.splitext(file_path)
    ext = ext.lower()
    
    try:
        if ext == '.csv':
            df = pd.read_csv(file_path)
            # Заменяем NaN на пустые строки для корректного отображения в HTML
            df = df.fillna('')
            return df.to_dict(orient='records')
        elif ext == '.json':
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # Если в JSON один объект, оборачиваем в список
                return data if isinstance(data, list) else [data]
    except Exception as e:
        print(f"Ошибка при чтении файла {file_path}: {e}")
        return []

def open_pdf(file_path):
    """Автоматически открывает PDF-файл в системной программе."""
    try:
        if sys.platform == "win32":
            os.startfile(file_path)
        elif sys.platform == "darwin":  # macOS
            subprocess.run(["open", file_path], check=True)
        else:  # Linux
            subprocess.run(["xdg-open", file_path], check=True)
    except Exception as e:
        print(f"Не удалось автоматически открыть PDF: {e}")

def main():
    print("=== Генератор PDF Чеков из шаблонов ===")
    
    # 1. Поиск файлов данных и шаблонов
    data_files = list_files(DATA_DIR, ['.csv', '.json'])
    templates = list_files(TEMPLATES_DIR, ['.html', '.htm'])
    
    if not data_files or not templates:
        print("Ошибка: Убедитесь, что папки /data и /templates заполнены необходимыми файлами.")
        return

    # 2. Выбор файла данных и шаблона
    selected_data_file = choose_item(data_files, "файл данных")
    selected_template = choose_item(templates, "HTML-шаблон")
    
    # 3. Загрузка данных
    data_path = os.path.join(DATA_DIR, selected_data_file)
    records = load_data(data_path)
    
    if not records:
        print("Файл данных пуст или не содержит корректных записей.")
        return

    # Проверяем наличие ключа invoice_id
    id_key = 'invoice_id' if 'invoice_id' in records[0] else None
    if not id_key:
        # Пробуем найти похожий ключ, если точного совпадения нет
        for key in records[0].keys():
            if 'id' in key.lower():
                id_key = key
                break
                
    if not id_key:
        print("Ошибка: В данных не найден столбец/ключ для идентификатора инвойса (invoice_id).")
        return

    # 4. Выбор конкретного Invoice ID
    invoice_ids = [str(r[id_key]) for r in records]
    selected_invoice_id = choose_item(invoice_ids, "Invoice ID")
    
    # Поиск нужной записи
    invoice_data = next(r for r in records if str(r[id_key]) == selected_invoice_id)

    # 5. Чтение HTML шаблона
    template_path = os.path.join(TEMPLATES_DIR, selected_template)
    with open(template_path, 'r', encoding='utf-8') as f:
        html_content = f.read()

    # Простая шаблонизация: заменяем {{переменная}} на значения из файла
    # Для более сложных шаблонов (циклы, условия) лучше использовать Jinja2,
    # но в рамках ТЗ делаем стандартную замену строк.
    for key, value in invoice_data.items():
        html_content = html_content.replace(f"{{{{{key}}}}}", str(value))

    # 6. Генерация PDF
    output_pdf_name = f"invoice_{selected_invoice_id}.pdf"
    output_pdf_path = os.path.join(OUTPUT_DIR, output_pdf_name)
    
    print(f"\nГенерация PDF для Invoice ID: {selected_invoice_id}...")
    try:
        HTML(string=html_content).write_pdf(output_pdf_path)
        print(f"Успешно сохранено: {output_pdf_path}")
        
        # 7. Автоматическое открытие
        open_pdf(output_pdf_path)
    except Exception as e:
        print(f"Ошибка при генерации PDF: {e}")

if __name__ == "__main__":
    main()
