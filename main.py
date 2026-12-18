import asyncio
import logging
import aiogram
import aiogram.filters
import aiogram.fsm.context
import aiogram.fsm.state
import aiogram.utils.keyboard

BOT_TOKEN = "9096361109:AAF7UEmQb0F-XNb1j2WjkZoTZm3VRFfoI5U"

bot = aiogram.Bot(token=BOT_TOKEN)
dp = aiogram.Dispatcher()

# Твой список имён
NAMES = [
    "Вадим", "Сарвар", "Лера Ц", "Софья", "Олеся",
    "Лера К", "Кирилл", "Николай", "Алексей", "Арсалан",
    "Арина", "Иван", "Вячеслав", "Андрей", "Александр",
]

# Сюда будут сохраняться готовые тройки: [(имя, число_1, число_2), ...]
SAVED_RECORDS = []

class AddSteps(aiogram.fsm.state.StatesGroup):
    choose_name = aiogram.fsm.state.State()
    enter_num1 = aiogram.fsm.state.State()
    enter_num2 = aiogram.fsm.state.State()
    enter_admin_pass = aiogram.fsm.state.State()

def names_keyboard():
    kb = aiogram.utils.keyboard.InlineKeyboardBuilder()
    for index, name in enumerate(NAMES):
        kb.button(text=name, callback_data=f"name:{index}")
    kb.adjust(1)  # Кнопки вертикально по 1 в ряд
    return kb.as_markup()

def parse_number(text: str):
    cleaned = text.strip().replace(",", ".")
    try:
        return int(cleaned) if cleaned.isdigit() or (cleaned.startswith("-") and cleaned[1:].isdigit()) else float(cleaned)
    except ValueError:
        return None

async def show_main_menu(target: aiogram.types.Message, edit: bool = False):
    kb = aiogram.utils.keyboard.InlineKeyboardBuilder()
    kb.button(text="Добавиться", callback_data="menu:add")
    kb.button(text="Список", callback_data="menu:list")
    kb.button(text="Админка", callback_data="menu:admin")
    kb.adjust(1)

    send = target.edit_text if edit else target.answer
    await send("Ну шо ты, месы сдаешь?", reply_markup=kb.as_markup())

@dp.message(aiogram.filters.CommandStart())
async def cmd_start(message: aiogram.types.Message, state: aiogram.fsm.context.FSMContext):
    await state.clear()
    await show_main_menu(message)

@dp.callback_query(aiogram.F.data.startswith("menu:"))
async def handle_main_menu(call: aiogram.types.CallbackQuery, state: aiogram.fsm.context.FSMContext):

    @dp.message(AddSteps.enter_admin_pass, aiogram.F.text)
    async def check_admin_password(
        message: aiogram.types.Message,
        state: aiogram.fsm.context.FSMContext
    ):
        if message.text.strip() == "wintersun":
            await state.clear()
            kb = aiogram.utils.keyboard.InlineKeyboardBuilder()
            kb.button(text="🗑 Очистить список", callback_data="admin:clear")
            kb.button(text="⬅️ В главное меню", callback_data="menu:back")
            kb.adjust(1)
            await message.answer(
                "✅ Доступ разрешён. Панель администратора:",
                reply_markup=kb.as_markup()
            )
        else:
            kb = aiogram.utils.keyboard.InlineKeyboardBuilder()
            kb.button(text="⬅️ В главное меню", callback_data="menu:back")
            await message.answer(
                "❌ Неверный пароль. Попробуйте ещё раз или вернитесь в меню:",
                reply_markup=kb.as_markup()
            )

    @dp.callback_query(aiogram.F.data == "admin:clear")
    async def admin_clear_list(call: aiogram.types.CallbackQuery):
        SAVED_RECORDS.clear()
        kb = aiogram.utils.keyboard.InlineKeyboardBuilder()
        kb.button(text="🏠 В главное меню", callback_data="menu:back")
        await call.message.edit_text(
            "🗑 Список полностью очищен.",
            reply_markup=kb.as_markup()
        )
        await call.answer()
    action = call.data.split(":")[1]

    if action == "add":
        await state.clear()
        await state.set_state(AddSteps.choose_name)
        await call.message.edit_text("Хто ты?", reply_markup=names_keyboard())


    elif action == "list":
        kb = aiogram.utils.keyboard.InlineKeyboardBuilder()
        kb.button(text="⬅️ В меню", callback_data="menu:back")
        if SAVED_RECORDS:
            # Сортировка:
            # 1) -item[1][1] -> 2-е значение по убыванию (у кого больше — тот первее)
            # 2) -item[1][2] -> 3-е значение по убыванию (у кого больше — тот первее)
            # 3) item[0]     -> индекс добавления по возрастанию (кто записался позже — тот ниже)
            sorted_records = [
                r for idx, r in sorted(
                    enumerate(SAVED_RECORDS),
                    key=lambda item: (-item[1][1], -item[1][2], item[0]),
                )
            ]
            lines = "\n".join(
                f"{i}. {r[0]} — {r[1]} / {r[2]}" for i, r in
                enumerate(sorted_records, 1)
            )

            text = f"Ваша очередь:\n\n{lines}"

        else:

            text = "Никого нет!."

        await call.message.edit_text(text, reply_markup=kb.as_markup())


    elif action == "admin":

        await state.clear()

        await state.set_state(AddSteps.enter_admin_pass)

        kb = aiogram.utils.keyboard.InlineKeyboardBuilder()

        kb.button(text="⬅️ Отмена", callback_data="menu:back")

        await call.message.edit_text(
            "🔐 Введите пароль администратора:",
            reply_markup=kb.as_markup()
        )

    elif action == "back":
        await show_main_menu(call.message, edit=True)

    await call.answer()

# --- ДОБАВЛЕНИЕ ЗАПИСИ (3 ШАГА) ---
@dp.callback_query(AddSteps.choose_name, aiogram.F.data.startswith("name:"))
async def process_name(call: aiogram.types.CallbackQuery, state: aiogram.fsm.context.FSMContext):
    idx = int(call.data.split(":")[1])
    await state.update_data(name=NAMES[idx])
    await state.set_state(AddSteps.enter_num1)

    await call.message.edit_text(f"Выбрано: {NAMES[idx]}\n\nСколько актуальных?")
    await call.answer()

@dp.message(AddSteps.enter_num1, aiogram.F.text)
async def process_num1(message: aiogram.types.Message, state: aiogram.fsm.context.FSMContext):
    num1 = parse_number(message.text)
    if num1 is None:
        await message.answer("Число бл")
        return

    await state.update_data(num1=num1)
    await state.set_state(AddSteps.enter_num2)
    await message.answer("Сколько неактуальных?")

@dp.message(AddSteps.enter_num2, aiogram.F.text)
async def process_num2(message: aiogram.types.Message, state: aiogram.fsm.context.FSMContext):
    num2 = parse_number(message.text)
    if num2 is None:
        await message.answer("Число бл")
        return


    data = await state.get_data()
    name = data["name"]

    # Выкидываем старую запись с этим именем, если она уже была
    SAVED_RECORDS[:] = [r for r in SAVED_RECORDS if r[0] != name]

    # Добавляем новую запись в конец списка
    SAVED_RECORDS.append((name, data["num1"], num2))
    await state.clear()

    kb = aiogram.utils.keyboard.InlineKeyboardBuilder()
    kb.button(text="В меню газ", callback_data="menu:back")
    await message.answer(
        f"Запомнен {SAVED_RECORDS[-1]}",
        reply_markup=kb.as_markup(),
    )


   
async def main():
    logging.basicConfig(level=logging.INFO)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())