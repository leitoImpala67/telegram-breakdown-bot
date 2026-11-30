import logging
from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InputMediaPhoto
from bot.states.flows import Registration, Breakdown
from bot.keyboards.common import contact_keyboard, remove_keyboard, confirm_keyboard, choice_keyboard
from bot.utils.validation import valid_phone, valid_vehicle, valid_photo_count
log=logging.getLogger(__name__); reqlog=logging.getLogger('requests')
router=Router()

@router.message(CommandStart())
async def start(message:Message,state:FSMContext,repo):
    driver=await repo.get_driver(message.from_user.id)
    if driver:
        await state.clear(); await state.set_state(Breakdown.description)
        await message.answer(f"С возвращением, {driver['name']}! Опишите поломку одним сообщением.",reply_markup=remove_keyboard()); return
    await state.clear(); await state.set_state(Registration.name)
    await message.answer('Здравствуйте! Для регистрации напишите ваше имя.')

@router.message(Registration.name)
async def reg_name(message:Message,state:FSMContext):
    name=(message.text or '').strip()
    if len(name)<2 or len(name)>100: return await message.answer('Введите имя длиной от 2 до 100 символов.')
    await state.update_data(name=name); await state.set_state(Registration.phone)
    await message.answer('Поделитесь номером телефона кнопкой ниже.',reply_markup=contact_keyboard())

@router.message(Registration.phone)
async def reg_phone(message:Message,state:FSMContext):
    phone=message.contact.phone_number if message.contact and message.contact.user_id==message.from_user.id else (message.text or '').strip()
    if not valid_phone(phone): return await message.answer('Номер не распознан. Нажмите «Поделиться контактом» или введите номер в международном формате.',reply_markup=contact_keyboard())
    await state.update_data(phone=phone); await state.set_state(Registration.vehicle)
    await message.answer('Введите государственный номер транспортного средства.',reply_markup=remove_keyboard())

@router.message(Registration.vehicle)
async def reg_vehicle(message:Message,state:FSMContext,repo):
    vehicle=(message.text or '').strip().upper()
    if not valid_vehicle(vehicle): return await message.answer('Проверьте госномер и введите его ещё раз (4–15 символов).')
    d=await state.get_data(); await repo.save_driver(message.from_user.id,d['name'],d['phone'],vehicle)
    await state.clear(); await state.set_state(Breakdown.description)
    log.info('Driver registered; telegram_user_id=%s',message.from_user.id)
    await message.answer('Регистрация завершена. Опишите поломку, что произошло и где вы находитесь.')

async def ask_next(message,state,data):
    # Exactly one missing field/question per turn, deterministic and user-friendly.
    if not data.get('urgency'):
        log.info('Clarification requested; field=urgency')
        await state.set_state(Breakdown.clarification); await state.update_data(waiting_for='urgency')
        await message.answer('Какова ситуация с автомобилем?',reply_markup=choice_keyboard(['Могу ехать','Нужна помощь','Стою на трассе'])); return
    if not data.get('location'):
        log.info('Clarification requested; field=location')
        await state.set_state(Breakdown.clarification); await state.update_data(waiting_for='location')
        await message.answer('Укажите местоположение: трасса, направление, населённый пункт или километр.',reply_markup=remove_keyboard()); return
    if not data.get('cargo'):
        log.info('Clarification requested; field=cargo')
        await state.set_state(Breakdown.clarification); await state.update_data(waiting_for='cargo')
        await message.answer('Какое состояние груза?',reply_markup=choice_keyboard(['Гружёный','Пустой'])); return
    await state.set_state(Breakdown.photos); await message.answer('Пришлите от 1 до 5 фотографий поломки. Можно отправлять по одной или альбомом. Когда закончите, нажмите «Готово».',reply_markup=choice_keyboard(['Готово']))

@router.message(Breakdown.description)
async def description(message:Message,state:FSMContext,analyzer,telegram_update_id):
    if not message.text: return await message.answer('Пожалуйста, опишите поломку текстом.')
    result=await analyzer.analyze(message.text)
    await state.update_data(description=message.text,analysis=result,photos=[],last_update_id=telegram_update_id)
    log.info('Driver message received; user_id=%s',message.from_user.id)
    await ask_next(message,state,result)

@router.message(Breakdown.clarification)
async def clarification(message:Message,state:FSMContext):
    d=await state.get_data(); key=d.get('waiting_for'); answer=(message.text or '').strip()
    if key=='urgency':
        v=answer.lower()
        if 'могу' in v: value='могу ехать'
        elif 'трассе' in v: value='стою на трассе'
        elif 'помощ' in v: value='нужна помощь'
        else: return await message.answer('Выберите один из вариантов.',reply_markup=choice_keyboard(['Могу ехать','Нужна помощь','Стою на трассе']))
    elif key=='cargo':
        if answer.lower() not in ('гружёный','груженый','пустой'): return await message.answer('Выберите «Гружёный» или «Пустой».',reply_markup=choice_keyboard(['Гружёный','Пустой']))
        value='гружёный' if answer.lower().startswith('груж') else 'пустой'
    else:
        if len(answer)<3: return await message.answer('Укажите более точное местоположение.')
        value=answer[:300]
    analysis=d['analysis']; analysis[key]=value; await state.update_data(analysis=analysis,waiting_for=None)
    await ask_next(message,state,analysis)

@router.message(Breakdown.photos, F.photo)
async def photo(message:Message,state:FSMContext,settings):
    d=await state.get_data(); photos=d.get('photos',[])
    if len(photos)>=settings.max_photos: return await message.answer('Можно приложить не более 5 фотографий. Нажмите «Готово».')
    photos.append(message.photo[-1].file_id); await state.update_data(photos=photos)
    log.info('Photo received; user_id=%s; photo_count=%s',message.from_user.id,len(photos))
    await message.answer(f'Фото принято: {len(photos)}/{settings.max_photos}.')

@router.message(Breakdown.photos, F.text == 'Готово')
async def photos_done(message:Message,state:FSMContext,repo,settings):
    d=await state.get_data(); photos=d.get('photos',[])
    if not valid_photo_count(len(photos),settings.min_photos,settings.max_photos): return await message.answer('Необходимо отправить хотя бы одну фотографию.')
    driver=await repo.get_driver(message.from_user.id); a=d['analysis']
    summary=(f"Заявка от: {driver['name']}\nТелефон: {driver['phone']}\nТС: {driver['vehicle_number']}\n"
             f"Поломка: {a.get('category')}\nОписание: {d['description']}\nСрочность: {a.get('urgency')}\n"
             f"Место: {a.get('location')}\nГруз: {a.get('cargo')}\nФотографий: {len(photos)}")
    await state.update_data(summary=summary); await state.set_state(Breakdown.confirmation)
    await message.answer(summary+'\n\nОтправить заявку?',reply_markup=confirm_keyboard())

@router.callback_query(Breakdown.confirmation,F.data=='edit')
async def edit(callback:CallbackQuery,state:FSMContext):
    await state.set_state(Breakdown.description); await callback.message.answer('Опишите поломку заново.'); await callback.answer()

@router.callback_query(Breakdown.confirmation,F.data=='submit')
async def submit(callback:CallbackQuery,state:FSMContext,repo,bot,settings):
    d=await state.get_data(); driver=await repo.get_driver(callback.from_user.id)
    try:
        uploaded=[]
        for file_id in d['photos']:
            file=await bot.get_file(file_id); stream=await bot.download_file(file.file_path)
            uploaded.append(await repo.upload_photo(f"tg-{callback.from_user.id}-{d['last_update_id']}",file_id,stream.read()))
        a=d['analysis']
        payload={'driver_id':driver['id'],'description':d['description'],'category':a['category'],'urgency':a['urgency'],'location':a['location'],'cargo_status':a['cargo'],'status':'new'}
        row=await repo.create_request(payload,uploaded,d['last_update_id'])
        # Persist before dispatch. If dispatch fails, request remains safely in DB.
        text=f"ЗАЯВКА #{row['id']}\n{d['summary']}\nСтатус: Новая"
        from bot.keyboards.common import dispatcher_keyboard
        media=[InputMediaPhoto(media=x['telegram_file_id']) for x in uploaded]
        if len(media)==1: await bot.send_photo(settings.dispatcher_chat_id,media[0].media,caption=text,reply_markup=dispatcher_keyboard(row['id'],'new'))
        else:
            media[0].caption=text
            await bot.send_media_group(settings.dispatcher_chat_id,media)
            await bot.send_message(settings.dispatcher_chat_id,f'Управление заявкой #{row["id"]}',reply_markup=dispatcher_keyboard(row['id'],'new'))
        reqlog.info('Request created and dispatched; request_id=%s; photo_count=%s',row['id'],len(uploaded))
        await callback.message.answer(f'Заявка #{row["id"]} отправлена диспетчеру. Спасибо!')
        await state.clear(); await state.set_state(Breakdown.description)
    except Exception as e:
        log.exception('Request submission failed: %s',type(e).__name__)
        await callback.message.answer('Не удалось завершить отправку из-за временной ошибки. Данные диалога сохранены; нажмите «Отправить» ещё раз или повторите позже.')
    await callback.answer()
