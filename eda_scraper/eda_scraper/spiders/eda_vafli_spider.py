import scrapy
import json
import re
from scrapy_splash import SplashRequest
from urllib.parse import urljoin
from eda_scraper.items import EdaRecipeItem

class EdaRecipesSpider(scrapy.Spider):
    name = "eda_recipes"
    allowed_domains = ["eda.ru", "eda.rambler.ru","localhost"]
    
    # Стартовая страница - все рецепты
    START_URL = "https://eda.rambler.ru/recepty"
    
    custom_settings = {
        'FEEDS': {
            'eda_recipes_5000.json': {
                'format': 'json',
                'encoding': 'utf8',
                'store_empty': False,
                'indent': 4,
            }
        },
        'DOWNLOAD_DELAY': 2,
        'CLOSESPIDER_ITEMCOUNT': 5000,  # Остановка после 5000 рецептов
    }

    def start_requests(self):
        """Загрузка главной страницы рецептов через Splash."""
        yield SplashRequest(
            url=self.START_URL,
            callback=self.parse,
            args={'wait': 2.5, 'timeout': 90},
            endpoint='render.html',
        )

    def parse(self, response):
        """Парсит главную страницу и извлекает ссылки из JSON-LD"""
        json_ld_scripts = response.css('script[type="application/ld+json"]::text').getall()
        recipe_urls = []
        
        for script in json_ld_scripts:
            try:
                data = json.loads(script.strip())
                if isinstance(data, dict) and data.get('@type') == 'ItemList':
                    for item in data.get('itemListElement', []):
                        if isinstance(item, dict) and 'url' in item:
                            url = item['url']
                            if '/recepty/' in url:
                                recipe_urls.append(url)
                
                # Ищем вложенные структуры
                elif isinstance(data, dict) and '@graph' in data:
                    for item in data.get('@graph', []):
                        if isinstance(item, dict) and item.get('@type') == 'ItemList':
                            for list_item in item.get('itemListElement', []):
                                if isinstance(list_item, dict) and 'url' in list_item:
                                    url = list_item['url']
                                    if '/recepty/' in url:
                                        recipe_urls.append(url)
                
                #Ищем список рецептов напрямую
                elif isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict) and item.get('@type') == 'ItemList':
                            for list_item in item.get('itemListElement', []):
                                if isinstance(list_item, dict) and 'url' in list_item:
                                    url = list_item['url']
                                    if '/recepty/' in url:
                                        recipe_urls.append(url)
                                        
            except json.JSONDecodeError:
                continue
            except Exception as e:
                self.logger.debug(f"Ошибка при парсинге JSON-LD: {e}")
                continue
        
        #альтернативный метод
        if not recipe_urls:
            recipe_urls = self._extract_recipe_links_fallback(response)
        
        self.logger.info(f"Найдено {len(recipe_urls)} ссылок на рецепты")
        
        # Обрабатываем найденные ссылки
        for url in recipe_urls:
            if not url.startswith('http'):
                url = urljoin('https://eda.rambler.ru', url)
            
            yield SplashRequest(
                url=url,
                callback=self.parse_recipe,
                args={'wait': 2.5},
                endpoint='render.html',
                headers={'Referer': response.url}
            )
        
        # Пробуем найти следующую страницу
        next_page_url = self._extract_next_page(response)
        if next_page_url:
            yield SplashRequest(
                url=next_page_url,
                callback=self.parse,
                args={'wait': 2.5},
                endpoint='render.html',
            )

    def _extract_recipe_links_fallback(self, response):
        """Альтернативный метод извлечения ссылок на рецепты."""
        recipe_urls = []
        
        # Извлекаем ссылки из атрибутов данных
        links = response.css('a::attr(href)').getall()
        for link in links:
            if link and '/recepty/' in link and not link.startswith('/recepty?'):
                # Очищаем ссылку от якорей и параметров
                clean_link = link.split('#')[0].split('?')[0]
                if clean_link not in recipe_urls:
                    recipe_urls.append(clean_link)
        
        # Ищем в структуре данных
        data_links = response.css('[data-url]::attr(data-url)').getall()
        for link in data_links:
            if '/recepty/' in link:
                recipe_urls.append(link)
        
        return list(set(recipe_urls))[:100]  # Ограничиваем 100 ссылками для теста

    def _extract_next_page(self, response):
        """Извлекает ссылку на следующую страницу."""
        # Ищем в JSON-LD
        json_ld_scripts = response.css('script[type="application/ld+json"]::text').getall()
        for script in json_ld_scripts:
            try:
                data = json.loads(script.strip())
                if isinstance(data, dict) and data.get('@type') == 'ItemList':
                    next_url = data.get('next')
                    if next_url:
                        return next_url
            except:
                continue
        
        # Ищем в ссылках пагинации
        next_links = [
            'a[rel="next"]::attr(href)',
            '.pagination-next a::attr(href)',
            'a:contains("Следующая")::attr(href)',
            'a:contains("Далее")::attr(href)',
        ]
        
        for selector in next_links:
            next_url = response.css(selector).get()
            if next_url:
                if not next_url.startswith('http'):
                    next_url = urljoin('https://eda.rambler.ru', next_url)
                return next_url
        
        # Генерация URL следующей страницы по шаблону
        current_url = response.url
        if '?page=' in current_url:
            page_num = int(current_url.split('?page=')[1]) + 1
            next_url = current_url.split('?page=')[0] + f'?page={page_num}'
        else:
            next_url = current_url + '?page=2'
        
        return next_url

    def parse_recipe(self, response):
        """Парсит страницу рецепта."""
        item = EdaRecipeItem()
        item['url'] = response.url
        
        title_raw = response.css('title::text').get('Неизвестно') or response.css('h1::text').get('Неизвестно')
        
        #  делим только по длинному тире, а не по дефису
        title_parts = re.split(r'[–—]', title_raw)  # Только длинное тире и em-dash
        main_title = title_parts[0].strip() if title_parts else title_raw
        
        # 2. Удаляем ключевые слова, которые не являются частью названия
        stop_words = ['рецепт', 'пошаговый', 'с', 'фотографиями', 'фото', 'видео', 'видеорецепт', 'еда', 'eda', '|']
        words = main_title.split()
        
        # Ищем индекс первого "стоп-слова" в заголовке
        cut_index = None
        for i, word in enumerate(words):
            if word.lower() in stop_words:
                cut_index = i
                break
        
        # Если нашли стоп-слово, обрезаем заголовок до него
        if cut_index is not None:
            clean_title = ' '.join(words[:cut_index])
        else:
            clean_title = ' '.join(words)
        
        # Убираем лишние пробелы и знаки препинания
        item['title'] = clean_title.strip(' ,.-|')
        
        item['dish_type'] = self._extract_dish_type(response)
        
        item['cuisine'] = self._extract_cuisine(response)
        
        item['ingredients'] = self._extract_ingredients(response)
        
        item['steps'] = self._extract_and_filter_steps(response)
        
        item['author'] = self._extract_author(response)
        
        item['cooking_time'] = self._extract_cooking_time_improved(response)
        
        item['portions'] = self._extract_portions(response)
        
        yield item
        
    def _extract_dish_type(self, response):
        """Извлекает тип блюда (например, 'Выпечка и десерты')."""
        # Находим ВСЕ элементы с классом css-1gbt2vs
        all_dish_types = response.css('span.css-1gbt2vs::text').getall()
        
        # Фильтруем элементы
        for dish_type in all_dish_types:
            dish_type = dish_type.strip()
            dish_type_lower = dish_type.lower()
            
            # Пропускаем нежелательные элементы
            if (dish_type_lower in ['главная', 'main', 'home'] or 
                'кухня' in dish_type_lower or
                dish_type == ''):
                continue
            
            # Возвращаем первый подходящий элемент (скорее всего "Выпечка и десерты")
            return dish_type
        
        # Альтернативный поиск: ищем по структуре хлебных крошек
        breadcrumbs = response.css('.breadcrumb a::text, .breadcrumbs a::text').getall()
        if breadcrumbs and len(breadcrumbs) > 1:
            for i in range(len(breadcrumbs)-2, -1, -1):
                text = breadcrumbs[i].strip()
                text_lower = text.lower()
                if (text and 
                    text_lower not in ['главная', 'рецепты', 'еда'] and
                    'кухня' not in text_lower):
                    return text
        
        return ''
    
    def _extract_cuisine(self, response):
        """Точное извлечение кухни через XPath"""
        # Ищем span с классом css-1gbt2vs внутри ссылки с кухней
        cuisine = response.xpath('''
            //a[contains(@href, "kuhnya")]//span[contains(@class, "css-1gbt2vs")]/text()
        ''').get()
        
        if cuisine:
            return cuisine.strip()
        
        # Ищем среди всех элементов с классом css-1gbt2vs
        all_elements = response.css('span.css-1gbt2vs::text').getall()
        for elem in all_elements:
            elem = elem.strip()
            elem_lower = elem.lower()
            if 'кухня' in elem_lower:
                return elem
        
        return ''
    
    def _extract_ingredients(self, response):
        ingredients = []
        # Ищем в JSON-LD структурах
        scripts = response.css('script::text').getall()
        for script in scripts:
            if '"ingredients"' in script:
                try:
                    pattern = r'"ingredients"\s*:\s*{([^}]+)}'
                    match = re.search(pattern, script, re.DOTALL)
                    if match:
                        content = match.group(1)
                        list_pattern = r'\[([^\]]+)\]'
                        list_match = re.search(list_pattern, content)
                        if list_match:
                            items = list_match.group(1).split(',')
                            for item in items:
                                item = item.strip().strip('"')
                                if item and item not in ingredients:
                                    ingredients.append(item)
                except:
                    pass
        seen = set()
        unique_ingredients = []
        for ing in ingredients:
            if ing not in seen:
                seen.add(ing)
                unique_ingredients.append(ing)
        
        return unique_ingredients[:15]
    
    def _extract_and_filter_steps(self, response):
        """Извлекает и фильтрует шаги приготовления."""
        steps = []
        
        # Ищем в микроразметке
        steps_data = response.css('[itemprop="recipeInstructions"] ::text').getall()
        if steps_data:
            steps = [step.strip() for step in steps_data if step.strip()]
        
        # Фильтруем лишнее
        cleaned_steps = []
        skip_keywords = ['шпаргалка', 'инструмент', 'энергетическая', 'калорийность']
        
        for step in steps:
            if step.isdigit() or len(step) < 5:
                continue
                
            step_lower = step.lower()
            if any(keyword in step_lower for keyword in skip_keywords):
                continue
            
            cleaned_steps.append(step)
        
        return cleaned_steps
    
    def _extract_author(self, response):
        """Извлекает автора."""
        # Ищем span с классом css-1utpb33
        author = response.css('span.css-1utpb33::text').get()
        if author:
            # Убираем "Автор: " из строки
            author = author.strip()
            if author.startswith('Автор:'):
                author = author.replace('Автор:', '').strip()
            return author
        
        # Альтернативный поиск
        author_selectors = [
            '[itemprop="author"] ::text',
            '.author::text',
            '.recipe-author::text',
            'span:contains("Автор")::text',
        ]
        
        for selector in author_selectors:
            author = response.css(selector).get()
            if author:
                author = author.strip()
                if author.startswith('Автор:'):
                    author = author.replace('Автор:', '').strip()
                return author
        
        return ''
    
    def _extract_cooking_time_improved(self, response):
        """Улучшенное извлечение времени приготовления."""
        # Сначала ищем по микроразметке - самый надежный способ
        time = response.css('[itemprop="totalTime"] ::text, [itemprop="cookTime"] ::text').get()
        if time:
            time = time.strip()
            if 'мин' in time or 'час' in time:
                return time
        
        # Ищем по специальным классам для времени
        time_selectors = [
            '.cooking-time::text',
            '.time::text',
            '.recipe-time::text',
            'span:contains("мин")::text',
            'span:contains("час")::text',
        ]
        
        for selector in time_selectors:
            time_text = response.css(selector).get()
            if time_text:
                time_text = time_text.strip()
                # Проверяем, что это действительно время, а не автор
                if ('мин' in time_text or 'час' in time_text) and not time_text.startswith('Автор'):
                    return time_text
        
        # Ищем среди всех span, но фильтруем
        all_spans = response.css('span::text').getall()
        for span_text in all_spans:
            span_text = span_text.strip()
            if ('мин' in span_text or 'час' in span_text) and len(span_text) < 30:
                # Дополнительная проверка, что это не автор
                if not span_text.startswith('Автор') and 'Автор:' not in span_text:
                    return span_text
        
        return ''
    
    def _extract_portions(self, response):
        """Извлекает количество порций."""
        # Ищем в микроразметке
        portions = response.css('[itemprop="recipeYield"] ::text').get()
        if portions:
            # Извлекаем цифры из текста
            numbers = re.findall(r'\d+', portions)
            if numbers:
                return numbers[0]
        
        # Ищем специальные селекторы для порций
        portion_selectors = [
            '.portions::text',
            '.servings::text',
            '.recipe-portions::text',
            'span:contains("порц")::text',
        ]
        
        for selector in portion_selectors:
            portions_text = response.css(selector).get()
            if portions_text:
                numbers = re.findall(r'\d+', portions_text)
                if numbers:
                    return numbers[0]
        
        # Резервный поиск
        all_spans = response.css('span::text').getall()
        for span_text in all_spans:
            span_text = span_text.strip()
            if span_text.isdigit() and 1 <= int(span_text) <= 20:
                return span_text
        
        return ''