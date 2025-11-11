import os
import asyncio
import time
import pandas as pd
from datetime import datetime, timedelta
from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError, FloodWaitError
from collections import deque
import random

class TelegramKeywordMonitor:
    def __init__(self):
        # 🔒 ВАШИ РЕАЛЬНЫЕ ДАННЫЕ
        self.api_id = 21725084
        self.api_hash = '08f630cd0e979c07b93527ea554fe7bc'
        self.target_user_id = 995290094
        self.phone = '+79160002004'
        
        self.session_name = "render_session"
        self.client = None
        self.running = True
        
        # Настройки
        self.api_calls = deque()
        self.max_requests_per_second = 1
        self.groups_per_batch = 3
        self.seconds_per_group = 15
        self.break_minutes = 5
        self.messages_per_group = 10
        
        # Статистика
        self.total_checks = 0
        self.keywords_found = 0
        self.messages_analyzed = 0
        self.cycles_completed = 0
        self.results = []
        self.processed_messages = set()

    async def safe_rate_limited_api_call(self, coroutine):
        """Безопасный API вызов"""
        async with asyncio.Lock():
            current_time = time.time()
            
            while self.api_calls and current_time - self.api_calls[0] > 1.0:
                self.api_calls.popleft()
            
            safety_delay = random.uniform(1, 2)
            await asyncio.sleep(safety_delay)
            
            if len(self.api_calls) >= self.max_requests_per_second:
                wait_time = 1.0 - (current_time - self.api_calls[0])
                if wait_time > 0:
                    wait_time += random.uniform(2, 4)
                    print(f"⏳ Лимит API, ждем {wait_time:.2f} сек")
                    await asyncio.sleep(wait_time)
            
            self.api_calls.append(current_time)
            return await coroutine

    async def start_client(self):
        """Запуск клиента Telegram"""
        try:
            print("🛡️ Запускаем монитор на Render...")
            print(f"📱 Номер: {self.phone}")
            print(f"🎯 Целевой пользователь: {self.target_user_id}")
            
            self.client = TelegramClient(self.session_name, self.api_id, self.api_hash)
            await self.client.connect()
            
            if not await self.client.is_user_authorized():
                await self.client.send_code_request(self.phone)
                print("📱 Код отправлен на телефон")
                # На Render нужно использовать другие методы авторизации
                return False
            
            me = await self.client.get_me()
            print(f"✅ Авторизован как: {me.first_name}")
            return True
            
        except Exception as e:
            print(f"❌ Ошибка авторизации: {e}")
            return False

    def read_groups_from_excel(self):
        """Читает группы из Excel"""
        try:
            df = pd.read_excel('bot1.xlsx')
            
            # Ищем колонку с группами
            possible_columns = ['group_id', 'group_link', 'link', 'url', 'username']
            found_column = None
            
            for col in possible_columns:
                if col in df.columns:
                    found_column = col
                    break
            
            if not found_column:
                print("❌ Не найдена колонка с группами")
                return []
            
            groups = df[found_column].dropna().astype(str).tolist()
            print(f"✅ Загружено {len(groups)} групп")
            return groups
            
        except Exception as e:
            print(f"❌ Ошибка чтения Excel: {e}")
            return []

    async def monitor_cycle(self):
        """Один цикл мониторинга"""
        keywords = [
            "Сантехник", "Электрик", "Мебельщик", "Кухня", "Кондиционер",
            "Сборка мебели", "Диван", "Мастер", "Окна", "Плиточник",
            "строитель", "ремонт", "муж на час", "установка"
        ]
        
        groups = self.read_groups_from_excel()
        if not groups:
            print("❌ Нет групп для мониторинга")
            return
        
        print(f"🎯 Начинаем цикл мониторинга {len(groups)} групп...")
        
        for i, group_id in enumerate(groups[:self.groups_per_batch]):
            if not self.running:
                break
                
            print(f"🔍 Проверяем группу {i+1}: {group_id}")
            
            try:
                group = await self.safe_rate_limited_api_call(
                    self.client.get_entity(group_id)
                )
                
                if group:
                    group_name = getattr(group, 'title', group_id)
                    print(f"✅ Группа: {group_name}")
                    
                    # Получаем сообщения
                    messages = []
                    async for message in self.client.iter_messages(group, limit=self.messages_per_group):
                        messages.append(message)
                    
                    print(f"📨 Найдено {len(messages)} сообщений")
                    
                    # Проверяем ключевые слова
                    for message in messages:
                        message_text = message.text or ""
                        if any(keyword.lower() in message_text.lower() for keyword in keywords):
                            print(f"🎯 НАЙДЕНО КЛЮЧЕВОЕ СЛОВО в {group_name}")
                            self.keywords_found += 1
                
                # Пауза между группами
                await asyncio.sleep(self.seconds_per_group)
                
            except Exception as e:
                print(f"❌ Ошибка в группе {group_id}: {e}")
                continue
        
        self.cycles_completed += 1
        print(f"✅ Цикл #{self.cycles_completed} завершен")

    async def run(self):
        """Основной цикл работы"""
        if not await self.start_client():
            print("❌ Не удалось авторизоваться")
            return
        
        print("🚀 Монитор запущен! Бесконечный цикл...")
        
        while self.running:
            try:
                await self.monitor_cycle()
                print(f"💤 Перерыв {self.break_minutes} минут...")
                await asyncio.sleep(self.break_minutes * 60)
                
            except Exception as e:
                print(f"💥 Ошибка в основном цикле: {e}")
                await asyncio.sleep(60)

async def main():
    monitor = TelegramKeywordMonitor()
    await monitor.run()

if __name__ == "__main__":
    print("🤖 Telegram Monitor запускается на Render...")
    asyncio.run(main())