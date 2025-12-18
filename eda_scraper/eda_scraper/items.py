# items.py
import scrapy

class EdaRecipeItem(scrapy.Item):
    # Основные данные рецепта
    title = scrapy.Field()
    ingredients = scrapy.Field()
    steps = scrapy.Field()
    cooking_time = scrapy.Field()
    portions = scrapy.Field()
    dish_type = scrapy.Field() 
    cuisine = scrapy.Field()
    # Мета-информация
    author = scrapy.Field()
    url = scrapy.Field()