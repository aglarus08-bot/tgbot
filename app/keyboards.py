from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✏️ Создать обращение", callback_data="new_ticket")],
        [InlineKeyboardButton(text="📚 Связаться с поддержкой", callback_data="contact_support")],
        [InlineKeyboardButton(text="🛑 Отмена", callback_data="cancel")],
    ])

def categories():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛠 Техническая проблема", callback_data="cat:Техническая проблема")],
        [InlineKeyboardButton(text="🚨 Жалоба", callback_data="cat:Жалоба")],
        [InlineKeyboardButton(text="🎮 Игровой вопрос", callback_data="cat:Игровой вопрос")],
        [InlineKeyboardButton(text="📦 Другое", callback_data="cat:Другое")],
        [InlineKeyboardButton(text="🛑 Отмена", callback_data="cancel")],
    ])

def ticket_actions(ticket_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="👤 Взять", callback_data=f"take:{ticket_id}"),
            InlineKeyboardButton(text="💬 Ответить", callback_data=f"reply:{ticket_id}"),
        ],
        [InlineKeyboardButton(text="🔒 Закрыть", callback_data=f"close:{ticket_id}")],
    ])

def user_ticket_menu(ticket_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛑 Закрыть обращение", callback_data=f"userclose:{ticket_id}")],
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="home")],
    ])
