from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, FSInputFile

from .config import Settings
from .db import Database
from .keyboards import main_menu, categories, ticket_actions, user_ticket_menu
from .states import SupportForm, AdminReply

router = Router()

WELCOME = (
    "Вас приветствует поддержка <b>GOOD MOBILE</b>! 💚\n\n"
    "Пожалуйста, выберите нужный вам пункт по кнопкам ниже:"
)

async def remember(message: Message, db: Database):
    u = message.from_user
    await db.upsert_user(u.id, u.username, u.full_name)

def is_admin(user, settings: Settings) -> bool:
    return bool(user.username and user.username.lower().lstrip("@") in settings.admin_usernames)

async def notify_admins(bot, db, settings, text, reply_markup=None):
    for chat_id in await db.admin_chat_ids(settings.admin_usernames):
        try:
            await bot.send_message(chat_id, text, reply_markup=reply_markup)
        except Exception:
            pass

@router.message(CommandStart())
async def start(message: Message, state: FSMContext, db: Database):
    await state.clear()
    await remember(message, db)
    banner = FSInputFile("assets/banner.png")
    await message.answer_photo(banner, caption=WELCOME, reply_markup=main_menu())

@router.callback_query(F.data == "home")
async def home(call: CallbackQuery, state: FSMContext, db: Database):
    await state.clear()
    await call.message.answer(WELCOME, reply_markup=main_menu())
    await call.answer()

@router.callback_query(F.data == "new_ticket")
async def new_ticket(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.answer(
        "Выберите категорию обращения:",
        reply_markup=categories(),
    )
    await call.answer()

@router.callback_query(F.data.startswith("cat:"))
async def choose_category(call: CallbackQuery, state: FSMContext):
    category = call.data.split(":", 1)[1]
    await state.update_data(category=category)
    await state.set_state(SupportForm.waiting_text)
    await call.message.answer(
        f"Вы выбрали: <b>{category}</b>!\n\n"
        "Отправьте одним сообщением вашу проблему или жалобу.\n"
        "Наша техническая поддержка ответит вам в ближайшее время.\n\n"
        "⏰ Среднее время ответа: от 5 минут до 12 часов.\n\n"
        "Чтобы отменить создание обращения, нажмите /cancel."
    )
    await call.answer()

@router.message(SupportForm.waiting_text, F.text)
async def create_ticket(message: Message, state: FSMContext, db: Database, settings: Settings):
    await remember(message, db)
    data = await state.get_data()
    category = data.get("category", "Другое")
    ticket_id = await db.create_ticket(message.from_user.id, category, message.text)
    await db.add_message(ticket_id, message.from_user.id, "user", message.text)
    await state.clear()

    user = message.from_user
    admin_text = (
        f"🆕 <b>Новое обращение #{ticket_id}</b>\n\n"
        f"👤 Пользователь: {user.full_name}\n"
        f"🆔 ID: <code>{user.id}</code>\n"
        f"🔗 Username: @{user.username or 'нет'}\n"
        f"📂 Категория: <b>{category}</b>\n\n"
        f"📝 Сообщение:\n{message.text}"
    )
    await notify_admins(
        message.bot, db, settings, admin_text, ticket_actions(ticket_id)
    )

    await message.answer(
        f"✅ Обращение <b>#{ticket_id}</b> создано.\n\n"
        "Мы передали его администрации. Ответ появится прямо здесь.",
        reply_markup=user_ticket_menu(ticket_id),
    )

@router.message(SupportForm.waiting_text)
async def non_text_ticket(message: Message):
    await message.answer("Пожалуйста, отправьте проблему обычным текстовым сообщением.")

@router.callback_query(F.data == "contact_support")
async def contact_support(call: CallbackQuery, db: Database, settings: Settings):
    ticket = await db.get_open_ticket(call.from_user.id)
    if ticket:
        await call.message.answer(
            f"💬 У вас уже есть открытое обращение <b>#{ticket['id']}</b>.\n"
            f"Статус: <b>{ticket['status']}</b>\n\n"
            "Просто отправьте сообщение — оно будет передано поддержке.",
            reply_markup=user_ticket_menu(ticket["id"]),
        )
        await call.answer()
        return

    ticket_id = await db.create_ticket(
        call.from_user.id, "Связаться с поддержкой", "Пользователь запросил связь с поддержкой."
    )
    await db.add_message(ticket_id, call.from_user.id, "user", "Запрос на связь с поддержкой.")
    await notify_admins(
        call.bot, db, settings,
        f"📞 <b>Запрос на связь #{ticket_id}</b>\n"
        f"👤 {call.from_user.full_name}\n"
        f"🆔 <code>{call.from_user.id}</code>\n"
        f"🔗 @{call.from_user.username or 'нет'}\n\n"
        "Пользователь ожидает поддержки.",
        ticket_actions(ticket_id),
    )
    await call.message.answer(
        f"📞 Запрос <b>#{ticket_id}</b> отправлен поддержке.\n\n"
        "Ожидайте ответа. Можете дополнительно отправить сообщение — оно будет прикреплено к обращению.",
        reply_markup=user_ticket_menu(ticket_id),
    )
    await call.answer()

@router.callback_query(F.data == "cancel")
async def cancel(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.answer("❌ Действие отменено.", reply_markup=main_menu())
    await call.answer()

@router.message(CommandStart(), F.from_user)
async def duplicate_start(message: Message):
    pass

@router.message(F.text.startswith("/cancel"))
async def command_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("❌ Действие отменено.", reply_markup=main_menu())

@router.callback_query(F.data.startswith("take:"))
async def take_ticket(call: CallbackQuery, db: Database, settings: Settings):
    if not is_admin(call.from_user, settings):
        await call.answer("Нет доступа.", show_alert=True)
        return
    ticket_id = int(call.data.split(":")[1])
    ticket = await db.get_ticket(ticket_id)
    if not ticket:
        await call.answer("Обращение не найдено.", show_alert=True)
        return
    await db.set_status(ticket_id, "in_progress", call.from_user.id)
    await call.message.edit_reply_markup(reply_markup=ticket_actions(ticket_id))
    await call.answer(f"Обращение #{ticket_id} взято в работу.")

@router.callback_query(F.data.startswith("reply:"))
async def start_admin_reply(call: CallbackQuery, state: FSMContext, db: Database, settings: Settings):
    if not is_admin(call.from_user, settings):
        await call.answer("Нет доступа.", show_alert=True)
        return
    ticket_id = int(call.data.split(":")[1])
    ticket = await db.get_ticket(ticket_id)
    if not ticket:
        await call.answer("Обращение не найдено.", show_alert=True)
        return
    await db.set_status(ticket_id, "in_progress", call.from_user.id)
    await state.set_state(AdminReply.waiting_text)
    await state.update_data(ticket_id=ticket_id)
    await call.message.answer(
        f"💬 Ответ на обращение <b>#{ticket_id}</b>.\n"
        "Отправьте следующим сообщением текст ответа."
    )
    await call.answer()

@router.message(AdminReply.waiting_text, F.text)
async def send_admin_reply(message: Message, state: FSMContext, db: Database, settings: Settings):
    if not is_admin(message.from_user, settings):
        await state.clear()
        return
    data = await state.get_data()
    ticket_id = data.get("ticket_id")
    ticket = await db.get_ticket(ticket_id)
    await state.clear()

    if not ticket:
        await message.answer("Обращение не найдено.")
        return

    await db.add_message(ticket_id, message.from_user.id, "admin", message.text)
    await db.set_status(ticket_id, "in_progress", message.from_user.id)

    try:
        await message.bot.send_message(
            ticket["user_tg_id"],
            f"💬 <b>Ответ поддержки по обращению #{ticket_id}</b>\n\n{message.text}",
            reply_markup=user_ticket_menu(ticket_id),
        )
        await message.answer(f"✅ Ответ по обращению #{ticket_id} отправлен.")
    except Exception:
        await message.answer("⚠️ Не удалось доставить сообщение пользователю. Возможно, бот заблокирован.")

@router.callback_query(F.data.startswith("close:"))
async def close_ticket_admin(call: CallbackQuery, db: Database, settings: Settings):
    if not is_admin(call.from_user, settings):
        await call.answer("Нет доступа.", show_alert=True)
        return
    ticket_id = int(call.data.split(":")[1])
    ticket = await db.get_ticket(ticket_id)
    if not ticket:
        await call.answer("Обращение не найдено.", show_alert=True)
        return
    await db.set_status(ticket_id, "closed", call.from_user.id)
    try:
        await call.bot.send_message(
            ticket["user_tg_id"],
            f"🔒 Обращение <b>#{ticket_id}</b> закрыто поддержкой.\n\n"
            "Если у вас остался вопрос, создайте новое обращение.",
            reply_markup=main_menu(),
        )
    except Exception:
        pass
    await call.message.edit_reply_markup(reply_markup=None)
    await call.message.answer(f"🔒 Обращение #{ticket_id} закрыто.")
    await call.answer()

@router.callback_query(F.data.startswith("userclose:"))
async def close_ticket_user(call: CallbackQuery, db: Database):
    ticket_id = int(call.data.split(":")[1])
    ticket = await db.get_ticket(ticket_id)
    if not ticket or ticket["user_tg_id"] != call.from_user.id:
        await call.answer("Обращение не найдено.", show_alert=True)
        return
    await db.set_status(ticket_id, "closed")
    await call.message.answer("🔒 Обращение закрыто. Если понадобится помощь — создайте новое.", reply_markup=main_menu())
    await call.answer()

@router.message(F.text)
async def append_to_ticket(message: Message, db: Database, settings: Settings):
    await remember(message, db)
    ticket = await db.get_open_ticket(message.from_user.id)
    if not ticket:
        return

    await db.add_message(ticket["id"], message.from_user.id, "user", message.text)
    user = message.from_user
    await notify_admins(
        message.bot, db, settings,
        f"📩 <b>Новое сообщение по обращению #{ticket['id']}</b>\n\n"
        f"👤 {user.full_name} | <code>{user.id}</code>\n"
        f"📂 {ticket['category']}\n\n"
        f"{message.text}",
        ticket_actions(ticket["id"]),
    )
    await message.answer(f"📨 Сообщение добавлено в обращение #{ticket['id']}.")
