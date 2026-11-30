from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

def contact_keyboard():
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text='Поделиться контактом', request_contact=True)]], resize_keyboard=True, one_time_keyboard=True)
def remove_keyboard():
    from aiogram.types import ReplyKeyboardRemove
    return ReplyKeyboardRemove()
def choice_keyboard(options):
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=x)] for x in options], resize_keyboard=True, one_time_keyboard=True)
def confirm_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text='Отправить',callback_data='submit'),InlineKeyboardButton(text='Исправить',callback_data='edit')]])
def dispatcher_keyboard(request_id, status):
    rows=[]
    if status == 'new':
        rows=[[InlineKeyboardButton(text='Принял',callback_data=f'status:{request_id}:accepted')]]
    if status in ('new','accepted'):
        rows.append([InlineKeyboardButton(text='Помощь выехала',callback_data=f'status:{request_id}:help_dispatched')])
    return InlineKeyboardMarkup(inline_keyboard=rows)
