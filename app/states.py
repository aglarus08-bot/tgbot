from aiogram.fsm.state import State, StatesGroup

class SupportForm(StatesGroup):
    waiting_text = State()

class AdminReply(StatesGroup):
    waiting_text = State()
