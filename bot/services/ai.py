import json, logging
from openai import AsyncOpenAI
from bot.services.retry import retry_async
log=logging.getLogger(__name__)
from bot.utils.domain import CATEGORIES, URGENCY

class BreakdownAnalyzer:
    def __init__(self, api_key, model): self.client=AsyncOpenAI(api_key=api_key, timeout=25, max_retries=0); self.model=model
    async def analyze(self, text):
        async def call():
            response=await self.client.chat.completions.create(
                model=self.model, temperature=0,
                response_format={'type':'json_object'},
                messages=[{'role':'system','content':"""Ты извлекаешь данные из сообщения водителя грузового транспорта. Верни только JSON: category (одно из колесо, двигатель, тормоза, электрика, ДТП, другое), urgency (одно из могу ехать, нужна помощь, стою на трассе), location (строка или пусто), cargo (гружёный, пустой или пусто), clarification (пусто либо ОДИН краткий вопрос на русском, который уточняет наиболее важное отсутствующее поле). Не выдумывай данные. Если водитель сообщает что стоит на трассе, urgency=стою на трассе. Если неясно, оставь поле пустым; category по умолчанию другое.""".strip()},
                 {'role':'user','content':text}])
            data=json.loads(response.choices[0].message.content)
            if data.get('category') not in CATEGORIES: data['category']='другое'
            if data.get('urgency') not in URGENCY: data['urgency']=''
            if data.get('cargo') not in ('гружёный','пустой'): data['cargo']=''
            data['location']=str(data.get('location') or '').strip()[:300]
            data['clarification']=str(data.get('clarification') or '').strip()[:500]
            return data
        try:
            result=await retry_async(call)
            log.info('OpenAI analysis completed; category=%s; fields_present=%s',result['category'],sum(bool(result.get(k)) for k in ('urgency','location','cargo')))
            return result
        except Exception as e:
            log.exception('OpenAI analysis failed: %s',type(e).__name__)
            return {'category':'другое','urgency':'','location':'','cargo':'','clarification':'Уточните, пожалуйста: какая сейчас ситуация с автомобилем — можете ехать, нужна помощь или стоите на трассе?'}
