"""
handlers/client_history.py
==========================
Обработчик истории записей клиента за месяц
Показывает сводку по мастерам: имя/фамилия, услуги, количество записей
"""

from aiogram import Router, F
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from database import get_client_history_for_month
from keyboards import client_menu_keyboard, cancel_menu_keyboard

router = Router()


@router.message(F.text == "История записей")
async def show_client_history(message: Message, state: FSMContext):
    """
    Показывает историю записей клиента за последний месяц
    
    Формат:
    • Иван Петров (ID: 000123)
      Ремонт сантехники: 2 записи
      Укладка плитки: 1 запись
      Всего: 3 записи
    
    • Мария Сидорова (ID: 000456)
      Массаж: 1 запись
      Всего: 1 запись
    """
    # Получаем историю записей
    history = await get_client_history_for_month(message.from_user.id)
    
    # Формируем сообщение
    if not history:
        await message.answer(
            "У вас нет записей за последний месяц.",
            reply_markup=client_menu_keyboard()
        )
        return
    
    response = "📋 История ваших записей за месяц:\n\n"
    for item in history:
        response += f"• {item['full_name']} (ID: {item['user_code']})\n"
        
        # Добавляем услуги
        for service, count in item['services'].items():
            response += f"  {service}: {count} запись(ей)\n"
        
        # Добавляем итог
        response += f"  Всего: {item['total_records']} запись(ей)\n\n"
    
    # Отправляем результат
    await message.answer(
        response.strip(),
        reply_markup=cancel_menu_keyboard()
    )