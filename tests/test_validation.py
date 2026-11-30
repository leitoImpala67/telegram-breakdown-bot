from bot.utils.validation import valid_phone, valid_vehicle, valid_photo_count

def test_phone_validation():
    assert valid_phone('+79991234567')
    assert not valid_phone('abc')

def test_vehicle_validation():
    assert valid_vehicle('А123ВС77')
    assert not valid_vehicle('!')

def test_photo_count_limits():
    assert valid_photo_count(1) and valid_photo_count(5)
    assert not valid_photo_count(0) and not valid_photo_count(6)

