"""
handlers/logout.py
==================
Обработчик выхода из аккаунта и возврата в меню роли.
СОДЕРЖИТ ЯВНУЮ ФУНКЦИЮ logout() для импорта в других файлах.
"""

from aiogram import Router, F
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from keyboards import main_menu_keyboard, client_menu_keyboard, provider_menu_keyboard
from database import is_user_registered, get_unread_count

# Создаём роутер для обработки команд
router = Router()


async def logout(message: Message, state: FSMContext):
    """
    УНИВЕРСАЛЬНАЯ ФУНКЦИЯ ВЫХОДА ИЗ АККАУНТА.
    
    Используется для:
    - Полного выхода из аккаунта (кнопка "Выйти из аккаунта")
    - Возврата в главное меню после завершения операций
    
    Args:
        message: Сообщение для ответа
        state: Контекст состояния пользователя
    """
    telegram_id = message.from_user.id
    registered = await is_user_registered(telegram_id)
    
    if registered:
        # Для зарегистрированных — показываем меню с кнопками входа
        client_count = await get_unread_count(telegram_id, "client")
        provider_count = await get_unread_count(telegram_id, "provider")
        await message.answer(
            "Вы вышли из аккаунта.",
            reply_markup=main_menu_keyboard(
                is_registered=True,
                client_count=client_count,
                provider_count=provider_count
            )
        )
    else:
        # Для незарегистрированных — только регистрация
        await message.answer(
            "Вы в главном меню.",
            reply_markup=main_menu_keyboard(is_registered=False)
        )
    
    # Очищаем состояние пользователя
    await state.clear()


async def return_to_role_menu(message: Message, state: FSMContext):
    """
    Возвращает пользователя в меню его текущей роли (без полного выхода).
    
    Args:
        message: Сообщение для ответа
        state: Контекст состояния пользователя
    """
    data = await state.get_data()
    role = data.get("user_role")
    
    if role == "provider":
        await message.answer("Вы в меню мастера.", reply_markup=provider_menu_keyboard())
    elif role == "client":
        await message.answer("Вы в меню клиента.", reply_markup=client_menu_keyboard())
    else:
        # Если роль неизвестна — возвращаем в главное меню
        await logout(message, state)


@router.message(F.text == "Выйти из аккаунта")
async def logout_account(message: Message, state: FSMContext):
    """Обработчик кнопки полного выхода из аккаунта."""
    await logout(message, state)


@router.message(F.text == "В меню")
async def back_to_menu(message: Message, state: FSMContext):
    """Обработчик кнопки возврата в меню роли."""
    await return_to_role_menu(message, state)