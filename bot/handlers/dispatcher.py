import logging
from aiogram import Router,F
from aiogram.types import CallbackQuery
from bot.keyboards.common import dispatcher_keyboard
router=Router(); log=logging.getLogger(__name__); reqlog=logging.getLogger('requests')
STATUS_LABELS={'accepted':'Принял','help_dispatched':'Помощь выехала'}
@router.callback_query(F.data.startswith('status:'))
async def change_status(callback:CallbackQuery,repo,settings,bot):
    if callback.from_user.id not in settings.authorized_dispatchers:
        await callback.answer('У вас нет прав диспетчера.',show_alert=True); return
    try:
        _,rid,status=callback.data.split(':',2)
        if status not in STATUS_LABELS: raise ValueError('invalid status')
        row=await repo.get_request(rid)
        if not row: return await callback.answer('Заявка не найдена.',show_alert=True)
        if row['status']=='help_dispatched' or (row['status']=='accepted' and status=='accepted'):
            return await callback.answer('Этот статус уже установлен.')
        updated=await repo.update_status(rid,status,callback.from_user.id)
        label=STATUS_LABELS[status]
        await callback.message.edit_reply_markup(reply_markup=dispatcher_keyboard(rid,status))
        await callback.message.answer(f'Заявка #{rid}: статус изменён — {label}.')
        driver=row.get('drivers') or {}
        await bot.send_message(driver['telegram_id'],f'Обновление по вашей заявке #{rid}: {label}.')
        reqlog.info('Request status changed; request_id=%s; status=%s; dispatcher_id=%s',rid,status,callback.from_user.id)
        await callback.answer('Статус обновлён.')
    except Exception as exc:
        log.exception('Status update failed: %s',type(exc).__name__)
        await callback.answer('Не удалось изменить статус. Попробуйте позже.',show_alert=True)
