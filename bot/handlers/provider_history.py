"""
handlers/provider_history.py
============================
Обработчик истории клиентов мастера за месяц
Показывает сводку по клиентам + просмотр фотографий
"""

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
import logging
from database import (
    get_provider_client_history_for_month,
    get_service_photos_by_client,
    get_user_name
)
from keyboards import (
    provider_menu_keyboard,
    cancel_menu_keyboard
)
from handlers.logout import return_to_role_menu

# Настройка логгера
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = Router()


def get_client_list_keyboard(clients: list) -> InlineKeyboardMarkup:
    """Создаёт инлайн-клавиатуру со списком клиентов для выбора"""
    buttons = []
    for i, client in enumerate(clients[:10], 1):  # Ограничиваем 10 клиентами
        btn_text = f"{i}. {client['full_name']} ({client['total_records']} записей)"
        buttons.append([
            InlineKeyboardButton(
                text=btn_text,
                callback_data=f"view_client_{client['client_id']}"
            )
        ])
    
    buttons.append([
        InlineKeyboardButton(text="🏠 В меню", callback_data="back_to_menu")
    ])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_client_actions_keyboard(client_id: int, has_photos: bool) -> InlineKeyboardMarkup:
    """Создаёт инлайн-клавиатуру действий с клиентом"""
    buttons = []
    
    if has_photos:
        buttons.append([
            InlineKeyboardButton(
                text="📸 Посмотреть фото",
                callback_data=f"show_photos_{client_id}"
            )
        ])
    
    buttons.append([
        InlineKeyboardButton(
            text="📄 История записей",
            callback_data=f"show_history_{client_id}"
        )
    ])
    buttons.append([
        InlineKeyboardButton(
            text="⬅️ Назад к списку",
            callback_data="back_to_clients"
        )
    ])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(F.text == "История клиентов")
async def show_provider_client_history(message: Message, state: FSMContext):
    """
    Показывает историю клиентов мастера за последний месяц
    """
    # Получаем историю клиентов
    history = await get_provider_client_history_for_month(message.from_user.id)
    
    # Формируем сообщение
    if not history:
        await message.answer(
            "У вас нет клиентов за последний месяц.",
            reply_markup=provider_menu_keyboard()  # ← ReplyKeyboardMarkup для НОВОГО сообщения
        )
        return
    
    # Сохраняем историю в состоянии
    await state.update_data(clients_history=history)
    
    # Показываем пронумерованный список через инлайн-клавиатуру
    await message.answer(
        "📋 История ваших клиентов за месяц:\nВыберите клиента для детального просмотра:",
        reply_markup=get_client_list_keyboard(history)  # ← InlineKeyboardMarkup для НОВОГО сообщения
    )


@router.callback_query(F.data.startswith("view_client_"))
async def view_client_details(callback: CallbackQuery, state: FSMContext, bot):
    """Показывает детали выбранного клиента"""
    await callback.answer()
    
    # Извлекаем ID клиента
    client_id = int(callback.data.split("_")[-1])
    
    # Получаем данные клиента из сохранённой истории
    data = await state.get_data()
    clients = data.get('clients_history', [])
    
    client = next((c for c in clients if c['client_id'] == client_id), None)
    if not client:
        await callback.message.edit_text(
            "❌ Клиент не найден.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🏠 В меню", callback_data="back_to_menu")]
            ])
        )
        return
    
    # Проверяем наличие фотографий
    photos = await get_service_photos_by_client(client_id, callback.from_user.id)
    has_photos = len(photos) > 0
    
    # Формируем сообщение с деталями клиента
    response = (
        f"👤 <b>{client['full_name']}</b> (ID: {client['user_code']})\n\n"
        f"📊 <b>Статистика за месяц:</b>\n"
        f"Всего записей: {client['total_records']}\n\n"
        f"🔧 <b>Услуги:</b>\n"
    )
    
    for service, count in client['services'].items():
        response += f"• {service}: {count} запись(ей)\n"
    
    if has_photos:
        response += f"\n📸 <b>Фотографий:</b> {len(photos)}"
    
    # Редактируем сообщение с инлайн-клавиатурой (безопасно!)
    await callback.message.edit_text(
        response,
        reply_markup=get_client_actions_keyboard(client_id, has_photos),
        parse_mode="HTML"
    )


@router.callback_query(F.data.startswith("show_photos_"))
async def show_client_photos(callback: CallbackQuery, bot):
    """Показывает все фотографии клиента"""
    await callback.answer()
    
    client_id = int(callback.data.split("_")[-1])
    
    # Получаем фотографии
    photos = await get_service_photos_by_client(client_id, callback.from_user.id)
    
    if not photos:
        await callback.message.answer(  # ← ИСПРАВЛЕНО: используем answer вместо edit_text
            "❌ У этого клиента нет фотографий.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="⬅️ Назад", callback_data=f"view_client_{client_id}")]
            ])
        )
        return
    
    # Отправляем все фото как новые сообщения
    await callback.message.answer(f"📸 Найдено {len(photos)} фотографий:")
    
    for i, photo in enumerate(photos, 1):
        try:
            caption = (
                f"{i}. {photo['service_name']}\n"
                f"Дата: {photo['service_date'].strftime('%d.%m.%Y')} "
                f"{photo['service_time'].strftime('%H:%M')}\n"
                f"{photo['caption']}"
            )
            await bot.send_photo(
                callback.from_user.id,
                photo=photo['photo_file_id'],
                caption=caption[:1024]
            )
        except Exception as e:
            logger.error(f"Ошибка отправки фото {i}: {e}")
            await callback.message.answer(f"⚠️ Фото {i}: ошибка отправки")
    
    # Кнопка возврата как новое сообщение
    await callback.message.answer(
        "Выберите действие:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад к клиенту", callback_data=f"view_client_{client_id}")],
            [InlineKeyboardButton(text="🏠 В меню", callback_data="back_to_menu")]
        ])
    )


@router.callback_query(F.data.startswith("show_history_"))
async def show_client_history_details(callback: CallbackQuery, state: FSMContext):
    """Показывает детальную историю записей клиента"""
    await callback.answer()
    
    client_id = int(callback.data.split("_")[-1])
    
    # Получаем данные клиента
    data = await state.get_data()
    clients = data.get('clients_history', [])
    client = next((c for c in clients if c['client_id'] == client_id), None)
    
    if not client:
        await callback.message.edit_text("❌ Клиент не найден.")
        return
    
    # Формируем детальную историю
    response = f"📄 История записей клиента {client['full_name']}:\n\n"
    for service, count in client['services'].items():
        response += f"• {service}: {count} раз\n"
    response += f"\nВсего записей: {client['total_records']}"
    
    # Редактируем сообщение с инлайн-клавиатурой
    await callback.message.edit_text(
        response,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад к клиенту", callback_data=f"view_client_{client_id}")],
            [InlineKeyboardButton(text="🏠 В меню", callback_data="back_to_menu")]
        ])
    )


@router.callback_query(F.data == "back_to_clients")
async def back_to_clients_list(callback: CallbackQuery, state: FSMContext):
    """Возврат к списку клиентов"""
    await callback.answer()
    
    data = await state.get_data()
    clients = data.get('clients_history', [])
    
    if not clients:
        await callback.message.edit_text(
            "❌ История пуста.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🏠 В меню", callback_data="back_to_menu")]
            ])
        )
        return
    
    # Редактируем сообщение с инлайн-клавиатурой списка
    await callback.message.edit_text(
        "📋 Выберите клиента:",
        reply_markup=get_client_list_keyboard(clients)
    )


@router.callback_query(F.data == "back_to_menu")
async def back_to_main_menu(callback: CallbackQuery, state: FSMContext):
    """Возврат в главное меню мастера БЕЗ редактирования с ReplyKeyboardMarkup"""
    await callback.answer()
    
    # ИСПРАВЛЕНО: отправляем НОВОЕ сообщение с ReplyKeyboardMarkup вместо редактирования
    await callback.message.answer(
        "Вы вернулись в меню мастера.",
        reply_markup=provider_menu_keyboard()  # ← ReplyKeyboardMarkup для НОВОГО сообщения
    )
    
    # Удаляем предыдущее сообщение с инлайн-клавиатурой (опционально)
    try:
        await callback.message.delete()
    except Exception as e:
        logger.warning(f"Не удалось удалить сообщение: {e}")
    
    await state.clear()