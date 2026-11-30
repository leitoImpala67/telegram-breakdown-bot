import re

def valid_phone(phone):
    return bool(re.fullmatch(r"\+?[0-9 ()-]{7,20}", phone or ""))

def valid_vehicle(value):
    return bool(re.fullmatch(r"[A-Za-zА-Яа-яЁё0-9 -]{4,15}", value or ""))

def valid_photo_count(count, minimum=1, maximum=5):
    return minimum <= count <= maximum

