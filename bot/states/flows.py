from aiogram.fsm.state import State, StatesGroup
class Registration(StatesGroup):
    name = State(); phone = State(); vehicle = State()
class Breakdown(StatesGroup):
    description = State(); clarification = State(); photos = State(); confirmation = State()
