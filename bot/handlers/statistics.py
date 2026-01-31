"""
handlers/statistics.py
======================
Обработчик финансовой статистики для мастера.
Показывает доходы, расходы, налоги и чистый доход за выбранный период.
"""

from aiogram import Router, F
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
import logging
from FSMstates import StatisticsStates
from database import get_statistics
from config import TAX_NPD_INDIVIDUAL
from keyboards import statistics_period_keyboard, cancel_menu_keyboard
from handlers.logout import logout

# Настройка логгера
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Создаём роутер для обработки статистики
router = Router()


@router.message(F.text == "Статистика")
async def start_statistics(message: Message, state: FSMContext):
    """
    Начало просмотра статистики.
    
    Показывает выбор периода (день/неделя/месяц).
    """
    # Показываем клавиатуру выбора периода
    await message.answer(
        "Выберите период для статистики:", 
        reply_markup=statistics_period_keyboard()
    )
    
    # Устанавливаем состояние ожидания выбора периода
    await state.set_state(StatisticsStates.waiting_for_period)


@router.message(StatisticsStates.waiting_for_period)
async def show_statistics(message: Message, state: FSMContext):
    """
    Показ статистики за выбранный период.
    
    Рассчитывает доходы, расходы, налоги и чистый доход.
    """
    # Проверка отмены действия
    if message.text == "В меню":
        await state.clear()
        await logout(message, state)
        return
    
    # Сопоставляем текст кнопки с кодом периода
    period_map = {
        "📊 За день": "day",
        "📅 За неделю": "week",
        "📆 За месяц": "month"
    }
    
    # Получаем код периода
    period = period_map.get(message.text)
    if not period:
        # Некорректный выбор — просим выбрать снова
        await message.answer(
            "Выберите период из меню:", 
            reply_markup=statistics_period_keyboard()
        )
        return
    
    # Получаем статистику за выбранный период
    stats = await get_statistics(
        provider_id=message.from_user.id,
        period=period,
        tax_rate=TAX_NPD_INDIVIDUAL
    )
    
    # ============================================================================
    # ФОРМИРОВАНИЕ ОТЧЁТА
    # ============================================================================
    
    # Сопоставляем код периода с названием для отображения
    period_names = {
        "day": "день",
        "week": "неделю",
        "month": "месяц"
    }
    
    # Формируем заголовок отчёта
    report = f"📈 Статистика за {period_names[period]}:\n\n"
    
    # Добавляем доход
    report += f"💰 Доход: {stats['income']} руб.\n"
    
    # Добавляем расходы
    report += f"💸 Расходы: {stats['expenses']} руб.\n"
    
    # Добавляем налог с указанием ставки
    report += f"🧾 Налог ({TAX_NPD_INDIVIDUAL}%): {stats['tax']} руб.\n"
    
    # Добавляем чистый доход
    report += f"✅ Чистый доход: {stats['net']} руб.\n"
    
    # ============================================================================
    # ДОБАВЛЯЕМ РЕКОМЕНДАЦИИ В ЗАВИСИМОСТИ ОТ ФИНАНСОВОГО РЕЗУЛЬТАТА
    # ============================================================================
    
    if stats['net'] < 0:
        # Расходы превышают доход
        report += "\n⚠️ Расходы превышают доход. Рекомендуем оптимизировать затраты."
    elif stats['net'] < stats['income'] * 0.3:
        # Чистый доход меньше 30% от валового
        report += "\n💡 Чистый доход меньше 30% от валового. Проверьте расходы."
    else:
        # Хороший финансовый результат
        report += "\n✅ Хороший финансовый результат!"
    
    # Отправляем отчёт мастеру
    await message.answer(
        report, 
        reply_markup=cancel_menu_keyboard()
    )
    
    # Очищаем состояние
    await state.clear()