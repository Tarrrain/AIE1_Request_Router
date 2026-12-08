import json
import csv
import sys
import argparse


def normalize(text):
    return text.lower().replace('ё', 'е')


# -------------------------- data reading --------------------------

def read_json(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def read_csv(path):
    with open(path, 'r', encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def read_data(path):
    if path.endswith('.csv'):
        return read_csv(path)
    elif path.endswith('.json'):
        return read_json(path)
    else:
        raise ValueError("Поддерживаются только JSON и CSV файлы")


# -------------------------- data parsing --------------------------

def get_category(text):
    if 'войти' in text or 'пароль' in text or 'нет доступа' in text:
        return 'access'
    elif 'оплата' in text or 'счет' in text or 'тариф' in text or 'спис' in text:
        return 'billing'
    elif 'ошибка' in text or 'не работает' in text or 'падает' in text or 'недоступен' in text:
        return 'bug'
    else:
        return 'other'


def get_priority(text, category):
    if 'срочно' in text or 'критично' in text or 'недоступен всем' in text:
        return 'high'
    elif category == 'access' or category == 'bug':
        return 'medium'
    else:
        return 'low'


def route_record(record):
    norm = normalize(record['text'])
    category = get_category(norm)

    return {
        'id': record['id'],
        'category': category,
        'priority': get_priority(norm, category)
    }


# -------------------------- validation --------------------------

def validate_data(data):
    if not isinstance(data, list):
        raise ValueError("Входные данные должны содержать список записей")

    for index, record in enumerate(data):
        if not isinstance(record, dict):
            raise ValueError(f"Запись {index + 1} должна быть объектом")

        if not str(record.get('id', '')).strip():
            raise ValueError(f"Запись {index + 1}: отсутствует или пусто поле id")

        if not str(record.get('text', '')).strip():
            raise ValueError(f"Запись {index + 1}: отсутствует или пусто поле text")


# -------------------------- CLI --------------------------

def parse_args():
    parser = argparse.ArgumentParser(
        description="Программа маршрутизации обращений пользователей"
    )

    parser.add_argument(
        '--input',
        required=True,
        help="Путь к входному JSON или CSV файлу"
    )

    parser.add_argument(
        '--output',
        required=True,
        help="Путь для сохранения результата в JSON"
    )

    return parser.parse_args()


# -------------------------- main --------------------------

def main():
    args = parse_args()

    try:
        data = read_data(args.input)
        validate_data(data)

        results = [route_record(record) for record in data]

        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        print(f"Результат успешно сохранён: {args.output}")

    except FileNotFoundError:
        print("Ошибка: входной файл не найден")
        sys.exit(1)

    except json.JSONDecodeError:
        print("Ошибка: поврежденный JSON")
        sys.exit(1)

    except (ValueError, KeyError) as e:
        print(f"Ошибка данных: {e}")
        sys.exit(1)

    except UnicodeDecodeError:
        print("Ошибка: невозможно прочитать файл в кодировке UTF-8")
        sys.exit(1)


if __name__ == '__main__':
    main()
