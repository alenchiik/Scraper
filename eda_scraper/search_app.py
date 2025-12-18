import json
import re
import os
import difflib
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass
from collections import defaultdict, Counter
import math
import csv
from datetime import datetime

@dataclass
class Recipe:
    id: int
    title: str
    dish_type: str
    cuisine: str
    ingredients: List[str]
    steps: List[str]
    author: str
    cooking_time: str
    cooking_time_minutes: int
    portions: int
    url: str

class SpellChecker:
    """Умный опечаточник с поддержкой кулинарных терминов"""
    
    def __init__(self):
        self.vocabulary = set()
        self.common_mistakes = {
            'кортофель': 'картофель',
            'картофаль': 'картофель',
            'картошка': 'картофель',
            'маринованые': 'маринованные',
            'маринованных': 'маринованные',
            'огурци': 'огурцы',
            'агурец': 'огурец',
            'помидоры': 'помидоры',
            'помидор': 'помидор',
            'томаты': 'помидоры',
            'лук': 'лук',
            'лука': 'лук',
            'морковка': 'морковь',
            'морков': 'морковь',
            'моркови': 'морковь',
            'курица': 'курица',
            'курицу': 'курица',
            'курицей': 'курица',
            'курка': 'курица',
            'курки': 'курица',
            'окрошка': 'окрошка',
            'окрошку': 'окрошка',
            'окрошки': 'окрошка',
            'борщ': 'борщ',
            'борща': 'борщ',
            'суп': 'суп',
            'супа': 'суп',
            'супы': 'суп',
            'салат': 'салат',
            'салата': 'салат',
            'салаты': 'салат',
            'котлеты': 'котлеты',
            'котлет': 'котлеты',
            'котлета': 'котлеты',
            'шашлык': 'шашлык',
            'шашлыка': 'шашлык',
            'шашлыки': 'шашлык',
            'пельмени': 'пельмени',
            'пельменей': 'пельмени',
            'пельмень': 'пельмени',
            'блины': 'блины',
            'блин': 'блины',
            'блинов': 'блины',
            'пирог': 'пирог',
            'пирога': 'пирог',
            'пироги': 'пирог',
            'пирожки': 'пирожки',
            'пирожков': 'пирожки',
            'пирожок': 'пирожки',
            'шаурма': 'шаурма',
            'шаурмы': 'шаурма',
            'шаверма': 'шаурма',
            'кефир': 'кефир',
            'кефира': 'кефир',
            'сметана': 'сметана',
            'сметаны': 'сметана',
            'майонез': 'майонез',
            'майонеза': 'майонез',
            'соль': 'соль',
            'соли': 'соль',
            'перец': 'перец',
            'перца': 'перец',
            'сахар': 'сахар',
            'сахара': 'сахар',
            'мука': 'мука',
            'муки': 'мука',
            'масло': 'масло',
            'масла': 'масло',
            'яйца': 'яйца',
            'яиц': 'яйца',
            'яйцо': 'яйца',
            'молоко': 'молоко',
            'молока': 'молоко',
            'творог': 'творог',
            'творога': 'творог',
            'сыр': 'сыр',
            'сыра': 'сыр',
            'колбаса': 'колбаса',
            'колбасы': 'колбаса',
            'сосиски': 'сосиски',
            'сосисок': 'сосиски',
            'сосиска': 'сосиски'
        }
        
        self.russian_letters = 'абвгдеёжзийклмнопрстуфхцчшщъыьэюя'
        
    def add_vocabulary(self, words: List[str]):
        for word in words:
            if len(word) > 2:
                self.vocabulary.add(word.lower())
    
    def _levenshtein_distance(self, s1: str, s2: str) -> int:
        if len(s1) < len(s2):
            return self._levenshtein_distance(s2, s1)
        
        if len(s2) == 0:
            return len(s1)
        
        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        
        return previous_row[-1]
    
    def _jaro_winkler_similarity(self, s1: str, s2: str) -> float:
        if s1 == s2:
            return 1.0
        
        len_s1 = len(s1)
        len_s2 = len(s2)
        
        match_distance = max(len_s1, len_s2) // 2 - 1
        
        s1_matches = [False] * len_s1
        s2_matches = [False] * len_s2
        
        matches = 0
        for i in range(len_s1):
            start = max(0, i - match_distance)
            end = min(i + match_distance + 1, len_s2)
            
            for j in range(start, end):
                if not s2_matches[j] and s1[i] == s2[j]:
                    s1_matches[i] = True
                    s2_matches[j] = True
                    matches += 1
                    break
        
        if matches == 0:
            return 0.0
        
        k = 0
        transpositions = 0
        for i in range(len_s1):
            if s1_matches[i]:
                while not s2_matches[k]:
                    k += 1
                if s1[i] != s2[k]:
                    transpositions += 1
                k += 1
        
        transpositions //= 2
        
        jaro = ((matches / len_s1) + 
                (matches / len_s2) + 
                ((matches - transpositions) / matches)) / 3.0
        
        prefix = 0
        for i in range(min(4, min(len_s1, len_s2))):
            if s1[i] == s2[i]:
                prefix += 1
            else:
                break
        
        winkler = jaro + (prefix * 0.1 * (1 - jaro))
        
        return winkler
    
    def _soundex_ru(self, word: str) -> str:
        if not word:
            return ""
        
        word = word.upper()
        
        first_letter = word[0]
        
        codes = {
            'А': '0', 'Б': '1', 'В': '1', 'Г': '1', 'Д': '2',
            'Е': '0', 'Ё': '0', 'Ж': '3', 'З': '3', 'И': '0',
            'Й': '0', 'К': '1', 'Л': '4', 'М': '5', 'Н': '5',
            'О': '0', 'П': '1', 'Р': '6', 'С': '3', 'Т': '2',
            'У': '0', 'Ф': '1', 'Х': '1', 'Ц': '3', 'Ч': '3',
            'Ш': '3', 'Щ': '3', 'Ъ': '0', 'Ы': '0', 'Ь': '0',
            'Э': '0', 'Ю': '0', 'Я': '0'
        }
        
        encoded = first_letter
        for char in word[1:]:
            code = codes.get(char, '0')
            if code != '0' and (not encoded[-1].isdigit() or encoded[-1] != code):
                encoded += code
        
        encoded = (encoded + '0000')[:4]
        
        return encoded
    
    def _generate_typos(self, word: str) -> List[str]:
        typos = []
        word_len = len(word)
        
        for i in range(word_len):
            if word_len > 3:
                typos.append(word[:i] + word[i+1:])
        
        for i in range(word_len + 1):
            for letter in self.russian_letters:
                typos.append(word[:i] + letter + word[i:])
        
        for i in range(word_len):
            for letter in self.russian_letters:
                if letter != word[i]:
                    typos.append(word[:i] + letter + word[i+1:])
        
        for i in range(word_len - 1):
            typos.append(word[:i] + word[i+1] + word[i] + word[i+2:])
        
        return list(set(typos))
    
    def correct_word(self, word: str, max_suggestions: int = 3) -> Tuple[str, List[str]]:
        word_lower = word.lower()
        
        if word_lower in self.vocabulary:
            return word, []
        
        if word_lower in self.common_mistakes:
            return self.common_mistakes[word_lower], [self.common_mistakes[word_lower]]
        
        candidates = []
        
        for vocab_word in self.vocabulary:
            if abs(len(vocab_word) - len(word_lower)) > 2:
                continue
            
            levenshtein_dist = self._levenshtein_distance(word_lower, vocab_word)
            jaro_winkler_sim = self._jaro_winkler_similarity(word_lower, vocab_word)
            
            if levenshtein_dist <= 2 or jaro_winkler_sim > 0.8:
                score = jaro_winkler_sim - (levenshtein_dist * 0.1)
                candidates.append((vocab_word, score))
        
        candidates.sort(key=lambda x: x[1], reverse=True)
        
        suggestions = [c[0] for c in candidates[:max_suggestions]]
        
        if suggestions:
            return suggestions[0], suggestions
        else:
            return word, []
    
    def correct_query(self, query: str) -> Tuple[str, Dict[str, List[str]]]:
        words = re.findall(r'[а-яА-ЯёЁ]+', query.lower())
        corrections = {}
        corrected_words = []
        
        for word in words:
            if len(word) < 3:
                corrected_words.append(word)
                continue
            
            corrected_word, suggestions = self.correct_word(word)
            corrected_words.append(corrected_word)
            
            if suggestions and corrected_word != word:
                corrections[word] = suggestions
        
        corrected_query = ' '.join(corrected_words)
        
        return corrected_query, corrections

class SimpleSearchEngine:
    def __init__(self, data_file: str = 'eda_recipes_5000.json'):
        self.data_file = data_file
        self.recipes: List[Recipe] = []
        self.spell_checker = SpellChecker()
        self.ingredient_index = defaultdict(set)
        self.load_data()
        self.build_search_index()
    
    def load_data(self):
        try:
            if not os.path.exists(self.data_file):
                print(f"Файл {self.data_file} не найден!")
                print(f"Текущая папка: {os.getcwd()}")
                return
            
            with open(self.data_file, 'r', encoding='utf-8') as f:
                raw_recipes = json.load(f)
            
            print(f"Загружено {len(raw_recipes)} рецептов")
            
            for i, raw in enumerate(raw_recipes):
                try:
                    recipe = Recipe(
                        id=i,
                        title=raw.get('title', 'Без названия'),
                        dish_type=raw.get('dish_type', 'Не указано'),
                        cuisine=raw.get('cuisine', 'Не указано'),
                        ingredients=self._transform_ingredients(raw.get('ingredients', [])),
                        steps=raw.get('steps', []),
                        author=raw.get('author', 'Неизвестен'),
                        cooking_time=raw.get('cooking_time', ''),
                        cooking_time_minutes=self._parse_cooking_time(raw.get('cooking_time', '')),
                        portions=int(raw.get('portions', 1)),
                        url=raw.get('url', '')
                    )
                    self.recipes.append(recipe)
                    
                except Exception as e:
                    continue
            
            print(f"Обработано {len(self.recipes)} рецептов")
            
        except Exception as e:
            print(f"Ошибка загрузки данных: {e}")
    
    def build_search_index(self):
        print("Строим поисковый индекс...")
        
        all_words = []
        
        for recipe in self.recipes:
            title_words = re.findall(r'[а-яА-ЯёЁ]+', recipe.title.lower())
            all_words.extend(title_words)
            
            for ingredient in recipe.ingredients:
                ingredient_lower = ingredient.lower()
                self.ingredient_index[ingredient_lower].add(recipe.id)
                
                ingredient_words = re.findall(r'[а-яА-ЯёЁ]+', ingredient_lower)
                all_words.extend(ingredient_words)
            
            all_words.append(recipe.dish_type.lower())
            all_words.append(recipe.cuisine.lower())
        
        self.spell_checker.add_vocabulary(all_words)
        
        word_freq = Counter(all_words)
        common_words = word_freq.most_common(100)
        
        print(f"Словарь опечаточника: {len(set(all_words))} уникальных слов")
        print(f"Индекс ингредиентов: {len(self.ingredient_index)} уникальных ингредиентов")
        print(f"Самые частые слова: {', '.join([w[0] for w in common_words[:10]])}")
    
    def _transform_ingredients(self, ingredients: List[str]) -> List[str]:
        ingredient_map = {
            'file-semgi': 'филе семги',
            'kartofel': 'картофель',
            'marinovannye-ogurcy': 'маринованные огурцы',
            'ukrop': 'укроп',
            'limoni': 'лимоны',
            'kefir': 'кефир',
            'sol': 'соль',
            'molotyy-belyy-perec': 'молотый белый перец',
            'govyadina': 'говядина',
            'svinina': 'свинина',
            'kurica': 'курица',
            'luk': 'лук',
            'morkov': 'морковь',
            'pomidory': 'помидоры',
            'chesnok': 'чеснок',
            'smetana': 'сметана',
            'mayonez': 'майонез',
            'maslo': 'масло',
            'voda': 'вода',
            'sahar': 'сахар',
            'yaica': 'яйца',
            'muka': 'мука',
            'slivki': 'сливки',
            'tvorog': 'творог',
            'syr': 'сыр',
            'myaso': 'мясо',
            'ryba': 'рыба',
            'ovoshchi': 'овощи',
            'frukti': 'фрукты',
            'zelen': 'зелень'
        }
        
        result = []
        for slug in ingredients:
            if slug in ingredient_map:
                result.append(ingredient_map[slug])
            else:
                name = slug.replace('-', ' ').title()
                result.append(name)
        
        return result
    
    def _parse_cooking_time(self, time_str: str) -> int:
        if not time_str:
            return 30
        
        minutes = 0
        
        hour_match = re.search(r'(\d+)\s*час', time_str, re.IGNORECASE)
        if hour_match:
            minutes += int(hour_match.group(1)) * 60
        
        min_match = re.search(r'(\d+)\s*минут', time_str, re.IGNORECASE)
        if min_match:
            minutes += int(min_match.group(1))
        
        if minutes == 0:
            num_match = re.search(r'(\d+)', time_str)
            if num_match:
                minutes = int(num_match.group(1))
        
        return minutes if minutes > 0 else 30
    
    def search_with_spellcheck(self, query: str, max_results: int = 20) -> Tuple[List[Recipe], str, Dict[str, List[str]]]:
        original_query = query
        
        corrected_query, corrections = self.spell_checker.correct_query(query)
        
        if corrections:
            print(f"Исправляем опечатки:")
            for wrong_word, suggestions in corrections.items():
                print(f"   '{wrong_word}' → '{suggestions[0]}' (варианты: {', '.join(suggestions)})")
        
        if corrected_query != query.lower():
            print(f"Ищем по запросу: '{corrected_query}' (вместо '{query}')")
            query = corrected_query
        else:
            print(f"Ищем по запросу: '{query}'")
        
        results = self._search(query, max_results)
        
        return results, query, corrections
    
    def _search(self, query: str, max_results: int = 20) -> List[Recipe]:
        query = query.lower().strip()
        
        if not query:
            return []
        
        scored_recipes = []
        
        for recipe in self.recipes:
            score = 0
            
            title_lower = recipe.title.lower()
            if query in title_lower:
                score += 10
            elif any(word in title_lower for word in query.split()):
                score += 5
            
            ingredients_text = ' '.join(recipe.ingredients).lower()
            if query in ingredients_text:
                score += 5
            else:
                for word in query.split():
                    if word in ingredients_text:
                        score += 2
            
            if query in recipe.dish_type.lower():
                score += 3
            
            if query in recipe.cuisine.lower():
                score += 2
            
            if score > 0:
                scored_recipes.append((recipe, score))
        
        scored_recipes.sort(key=lambda x: x[1], reverse=True)
        
        return [recipe for recipe, score in scored_recipes[:max_results]]
    
    def search_by_ingredients_combined(self, ingredients_list: List[str], mode: str = "all") -> List[Recipe]:
        if not ingredients_list:
            return []
        
        corrected_ingredients = []
        corrections = {}
        
        print("Проверяем ингредиенты на опечатки...")
        for ingredient in ingredients_list:
            ingredient_lower = ingredient.lower()
            
            words = re.findall(r'[а-яА-ЯёЁ]+', ingredient_lower)
            corrected_words = []
            
            for word in words:
                corrected_word, suggestions = self.spell_checker.correct_word(word)
                corrected_words.append(corrected_word)
                
                if suggestions and corrected_word != word:
                    if ingredient not in corrections:
                        corrections[ingredient] = []
                    corrections[ingredient].append((word, corrected_word, suggestions))
            
            corrected_ingredient = ' '.join(corrected_words)
            corrected_ingredients.append(corrected_ingredient)
            
            if ingredient in corrections:
                print(f"   '{ingredient}' → '{corrected_ingredient}'")
        
        if corrections:
            print(f"Исправленные ингредиенты:")
            for orig_ing, fixes in corrections.items():
                for wrong, right, _ in fixes:
                    print(f"   '{wrong}' → '{right}'")
        
        results = []
        
        if mode == "all":
            print(f"Ищем рецепты, содержащие ВСЕ ингредиенты: {', '.join(corrected_ingredients)}")
            results = self._search_by_all_ingredients(corrected_ingredients)
        elif mode == "any":
            print(f"Ищем рецепты, содержащие ХОТЯ БЫ ОДИН ингредиент: {', '.join(corrected_ingredients)}")
            results = self._search_by_any_ingredients(corrected_ingredients)
        elif mode == "exact":
            print(f"Ищем рецепты, содержащие ТОЛЬКО указанные ингредиенты: {', '.join(corrected_ingredients)}")
            results = self._search_by_exact_ingredients(corrected_ingredients)
        
        return results
    
    def _search_by_all_ingredients(self, ingredients: List[str]) -> List[Recipe]:
        results = []
        
        for recipe in self.recipes:
            recipe_ingredients = [ing.lower() for ing in recipe.ingredients]
            
            all_found = True
            
            for search_ing in ingredients:
                search_ing_lower = search_ing.lower()
                found = False
                
                for recipe_ing in recipe_ingredients:
                    if search_ing_lower in recipe_ing or recipe_ing in search_ing_lower:
                        found = True
                        break
                
                if not found:
                    all_found = False
                    break
            
            if all_found:
                results.append(recipe)
        
        return results
    
    def _search_by_any_ingredients(self, ingredients: List[str]) -> List[Recipe]:
        results = []
        
        for recipe in self.recipes:
            recipe_ingredients = [ing.lower() for ing in recipe.ingredients]
            
            found_any = False
            
            for search_ing in ingredients:
                search_ing_lower = search_ing.lower()
                
                for recipe_ing in recipe_ingredients:
                    if search_ing_lower in recipe_ing or recipe_ing in search_ing_lower:
                        found_any = True
                        break
                
                if found_any:
                    break
            
            if found_any:
                results.append(recipe)
        
        return results
    
    def _search_by_exact_ingredients(self, ingredients: List[str]) -> List[Recipe]:
        results = []
        
        for recipe in self.recipes:
            recipe_ingredients = [ing.lower() for ing in recipe.ingredients]
            
            all_found = True
            
            for search_ing in ingredients:
                search_ing_lower = search_ing.lower()
                found = False
                
                for recipe_ing in recipe_ingredients:
                    if search_ing_lower in recipe_ing or recipe_ing in search_ing_lower:
                        found = True
                        break
                
                if not found:
                    all_found = False
                    break
            
            if all_found:
                results.append(recipe)
        
        return results
    
    def get_statistics(self) -> Dict[str, Any]:
        dish_types = defaultdict(int)
        cuisines = defaultdict(int)
        total_ingredients = 0
        total_time = 0
        
        for recipe in self.recipes:
            dish_types[recipe.dish_type] += 1
            cuisines[recipe.cuisine] += 1
            total_ingredients += len(recipe.ingredients)
            total_time += recipe.cooking_time_minutes
        
        avg_time = total_time / len(self.recipes) if self.recipes else 0
        
        top_dishes = sorted(dish_types.items(), key=lambda x: x[1], reverse=True)[:10]
        top_cuisines = sorted(cuisines.items(), key=lambda x: x[1], reverse=True)[:10]
        
        ingredient_counter = Counter()
        for recipe in self.recipes:
            for ingredient in recipe.ingredients:
                ingredient_counter[ingredient.lower()] += 1
        
        top_ingredients = ingredient_counter.most_common(15)
        
        return {
            'total_recipes': len(self.recipes),
            'total_ingredients': total_ingredients,
            'avg_cooking_time': round(avg_time, 1),
            'dish_types_count': len(dish_types),
            'cuisines_count': len(cuisines),
            'ingredients_count': len(ingredient_counter),
            'top_dishes': top_dishes,
            'top_cuisines': top_cuisines,
            'top_ingredients': top_ingredients
        }

class SearchQualityEvaluator:
    """Класс для оценки качества поиска"""
    
    def collect_feedback(self, search_engine):
        """Сбор оценок от пользователя"""
        print("\n" + "="*80)
        print("ОЦЕНКА КАЧЕСТВА ПОИСКА".center(80))
        print("="*80)
        
        print("\nИнструкция:")
        print("1. Вы будете вводить запросы один за другим")
        print("2. Для каждого запроса увидите результаты поиска")
        print("3. Оцените каждый рецепт по шкале:")
        print("   3 - Идеально соответствует запросу")
        print("   2 - Хорошо соответствует")
        print("   1 - Слабо соответствует")
        print("   0 - Не соответствует")
        
        results = []
        query_num = 1
        
        while True:
            print(f"\n{'='*50}")
            print(f"ЗАПРОС #{query_num}")
            print("="*50)
            
            query = input("\nВведите запрос для поиска (или 'стоп' для завершения): ").strip()
            
            if query.lower() in ['стоп', 'stop', '']:
                break
            
            # Выполняем поиск
            found_recipes, corrected_query, _ = search_engine.search_with_spellcheck(query, max_results=10)
            
            if not found_recipes:
                print("Ничего не найдено. Попробуйте другой запрос.")
                continue
            
            print(f"\nНайдено {len(found_recipes)} рецептов:")
            
            query_results = []
            for i, recipe in enumerate(found_recipes, 1):
                print(f"\n{i}. {recipe.title}")
                print(f"   Тип: {recipe.dish_type}")
                print(f"   Ингредиенты: {', '.join(recipe.ingredients[:3])}...")
                
                # Запрашиваем оценку
                while True:
                    try:
                        score = input("Оценка (0-3): ").strip()
                        if score not in ['0', '1', '2', '3']:
                            print("Введите число от 0 до 3")
                            continue
                        
                        score_int = int(score)
                        comment = input("Комментарий (опционально, Enter чтобы пропустить): ").strip()
                        
                        result = {
                            'query': query,
                            'query_num': query_num,
                            'position': i,
                            'recipe_id': recipe.id,
                            'recipe_title': recipe.title,
                            'score': score_int,
                            'comment': comment,
                            'date': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        }
                        
                        query_results.append(result)
                        break
                        
                    except ValueError:
                        print("Ошибка: введите целое число")
            
            results.extend(query_results)
            query_num += 1
        
        # Сохраняем результаты
        if results:
            filename = f"search_evaluation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Запрос', 'НомерЗапроса', 'Позиция', 'ID_Рецепта', 
                               'НазваниеРецепта', 'Оценка', 'Комментарий', 'ДатаОценки'])
                
                for r in results:
                    writer.writerow([
                        r['query'], r['query_num'], r['position'], r['recipe_id'],
                        r['recipe_title'], r['score'], r['comment'], r['date']
                    ])
            
            print(f"\n✓ Оценки сохранены в файл: {filename}")
            print(f"✓ Всего оценено: {len(results)} результатов по {query_num-1} запросам")
            
            # Считаем простые метрики
            total_queries = query_num - 1
            total_results = len(results)
            avg_score = sum(r['score'] for r in results) / total_results if total_results > 0 else 0
            
            print(f"\nПростые метрики:")
            print(f"• Средняя оценка релевантности: {avg_score:.2f}/3.0")
            print(f"• Количество запросов: {total_queries}")
            print(f"• Всего оцененных результатов: {total_results}")
        
        return results

def print_recipe(recipe: Recipe, index: int):
    print(f"\n{index}. {recipe.title}")
    print(f"   Тип: {recipe.dish_type} | Кухня: {recipe.cuisine}")
    print(f"   Время: {recipe.cooking_time_minutes} мин ({recipe.cooking_time})")
    print(f"   Порций: {recipe.portions} | Автор: {recipe.author}")
    
    if recipe.ingredients:
        print(f"   Ингредиенты ({len(recipe.ingredients)}):")
        for i in range(0, len(recipe.ingredients), 3):
            chunk = recipe.ingredients[i:i+3]
            print(f"      {', '.join(chunk)}")
    
    print(f"   URL: {recipe.url}")
    print("-" * 70)

def main():
    print("\n" + "="*70)
    print("УМНЫЙ ПОИСКОВИК РЕЦЕПТОВ С ОПЕЧАТОЧНИКОМ".center(70))
    print("="*70)
    
    engine = SimpleSearchEngine()
    
    if not engine.recipes:
        print("Не удалось загрузить рецепты")
        return
    
    stats = engine.get_statistics()
    print(f"\nВ базе: {stats['total_recipes']} рецептов")
    print(f"   Среднее время приготовления: {stats['avg_cooking_time']} мин")
    print(f"   Уникальных ингредиентов: {stats['ingredients_count']}")
    print(f"   Словарь опечаточника: {len(engine.spell_checker.vocabulary)} слов")
    
    test_typos = ['кортофель', 'картофаль', 'маринованые', 'огурци', 'курка']
    print(f"\nПримеры исправления:")
    for typo in test_typos:
        corrected, suggestions = engine.spell_checker.correct_word(typo)
        if corrected != typo:
            print(f"   '{typo}' → '{corrected}'")
    
    # Создаем оценщик
    evaluator = SearchQualityEvaluator()
    
    while True:
        print("\n" + "="*70)
        print("МЕНЮ:")
        print("1. Поиск рецептов (с исправлением опечаток)")
        print("2. Поиск по ингредиентам (все вместе)")
        print("3. Подробная статистика базы")
        print("4. Показать случайные рецепты")
        print("5. Протестировать опечаточник")
        print("6. Качество поиска")
        print("7. Выход")
        
        choice = input("\nВыберите действие (1-7): ").strip()
        
        if choice == "1":
            query = input("\nВведите запрос для поиска: ").strip()
            
            if not query:
                print("Запрос не может быть пустым")
                continue
            
            results, corrected_query, corrections = engine.search_with_spellcheck(query)
            
            if results:
                print(f"\nНайдено {len(results)} рецептов:")
                for i, recipe in enumerate(results, 1):
                    print_recipe(recipe, i)
            else:
                print("\nНичего не найдено")
                
                if corrections:
                    print("\nПопробуйте:")
                    for wrong_word, suggestions in corrections.items():
                        for suggestion in suggestions:
                            alt_query = query.replace(wrong_word, suggestion)
                            print(f"  - {alt_query}")
                else:
                    print("\nПопробуйте:")
                    print("  - Более общий запрос (например, 'суп' вместо 'борщ с мясом')")
                    print("  - Другие ключевые слова")
                    print("  - Поиск по ингредиентам через пункт 2 меню")
        
        elif choice == "2":
            print("\nПОИСК ПО ИНГРЕДИЕНТАМ")
            print("="*50)
            
            ingredients_input = input("\nВведите ингредиенты через запятую: ").strip()
            
            if not ingredients_input:
                print("Не указаны ингредиенты")
                continue
            
            ingredients = [ing.strip() for ing in ingredients_input.split(',') if ing.strip()]
            
            print("\nВыберите режим поиска:")
            print("1. Должны быть ВСЕ указанные ингредиенты")
            print("2. Должен быть ХОТЯ БЫ ОДИН ингредиент")
            print("3. ТОЛЬКО указанные ингредиенты (строго)")
            
            mode_choice = input("\nВыберите режим (1-3): ").strip()
            
            if mode_choice == "1":
                mode = "all"
            elif mode_choice == "2":
                mode = "any"
            elif mode_choice == "3":
                mode = "exact"
            else:
                print("Неверный выбор, используем режим 'все ингредиенты'")
                mode = "all"
            
            results = engine.search_by_ingredients_combined(ingredients, mode)
            
            if results:
                print(f"\nНайдено {len(results)} рецептов:")
                for i, recipe in enumerate(results, 1):
                    print_recipe(recipe, i)
                
                print(f"\nСтатистика найденных рецептов:")
                print(f"   Среднее время приготовления: {sum(r.cooking_time_minutes for r in results) // len(results)} мин")
                print(f"   Среднее количество ингредиентов: {sum(len(r.ingredients) for r in results) // len(results)}")
            else:
                print("\nРецептов с такими ингредиентами не найдено")
                print("\nПопробуйте:")
                print("  - Указать меньше ингредиентов")
                print("  - Использовать более общие названия")
                print("  - Проверить орфографию")
        
        elif choice == "3":
            print("\nПОДРОБНАЯ СТАТИСТИКА БАЗЫ:")
            print("="*50)
            print(f"Всего рецептов: {stats['total_recipes']}")
            print(f"Общее количество ингредиентов: {stats['total_ingredients']}")
            print(f"Среднее время приготовления: {stats['avg_cooking_time']} мин")
            print(f"Уникальных типов блюд: {stats['dish_types_count']}")
            print(f"Уникальных кухонь: {stats['cuisines_count']}")
            print(f"Уникальных ингредиентов: {stats['ingredients_count']}")
            
            print("\nТОП-10 ТИПОВ БЛЮД:")
            for dish_type, count in stats['top_dishes']:
                print(f"  - {dish_type}: {count} рецептов")
            
            print("\nТОП-10 КУХОНЬ:")
            for cuisine, count in stats['top_cuisines']:
                print(f"  - {cuisine}: {count} рецептов")
            
            print("\nТОП-15 ИНГРЕДИЕНТОВ:")
            for ingredient, count in stats['top_ingredients']:
                print(f"  - {ingredient}: {count} рецептов")
        
        elif choice == "4":
            import random
            
            count_input = input("\nСколько случайных рецептов показать? (по умолчанию 5): ").strip()
            count = int(count_input) if count_input.isdigit() else 5
            
            if count > len(engine.recipes):
                count = len(engine.recipes)
            
            random_recipes = random.sample(engine.recipes, min(count, len(engine.recipes)))
            
            print(f"\nСлучайные рецепты ({count} из {len(engine.recipes)}):")
            for i, recipe in enumerate(random_recipes, 1):
                print_recipe(recipe, i)
        
        elif choice == "5":
            print("\nОпечаточник")
            print("="*50)
            
            test_words = input("\nСлова для проверки через пробел: ").strip()
            
            if test_words:
                words = test_words.split()
                for word in words:
                    corrected, suggestions = engine.spell_checker.correct_word(word)
                    if corrected != word.lower():
                        print(f"   '{word}' → '{corrected}' (варианты: {', '.join(suggestions)})")
                    else:
                        print(f"   '{word}' - опечаток не найдено")
            
            print("\nПримеры частых опечаток:")
            examples = [
                ('кортофель', 'картофель'),
                ('картофаль', 'картофель'),
                ('маринованые', 'маринованные'),
                ('огурци', 'огурцы'),
                ('курка', 'курица'),
                ('помедоры', 'помидоры'),
                ('моровка', 'морковь'),
                ('луг', 'лук'),
                ('сир', 'сыр'),
                ('яйцо', 'яйца')
            ]
            
            for wrong, right in examples:
                corrected, suggestions = engine.spell_checker.correct_word(wrong)
                if corrected == right:
                    print(f"   {wrong:15} → {right:15} ✓")
        
        elif choice == "6":
            # Оценка качества поиска
            evaluator.collect_feedback(engine)
            
            input("\nНажмите Enter для продолжения...")
        
        elif choice == "7":
            print("\nАдиос!")
            break
        
        else:
            print("Неверный выбор. Попробуйте снова.")
        
        if choice not in ['3', '5', '6', '7']:
            input("\nEnter...")

if __name__ == "__main__":
    main()