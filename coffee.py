import tkinter as tk
from tkinter import ttk, messagebox
import webbrowser
import requests


class Drink:


    def __init__(self, data, iced):
        self.name = (data.get("title") or data.get("name")
                     or data.get("strDrink") or "Coffee")
        self.description = (data.get("description")
                            or data.get("strInstructions") or "Опис відсутній")
        self.ingredients = data.get("ingredients")
        if self.ingredients is None and "strDrink" in data:
            self.ingredients = [
                data.get(f"strIngredient{i}") for i in range(1, 16)
                if data.get(f"strIngredient{i}")
            ]
        if not isinstance(self.ingredients, list):
            self.ingredients = [self.ingredients] if self.ingredients else []
        self.ingredients = [str(item) for item in self.ingredients]
        self.photo = data.get("image") or data.get("strDrinkThumb", "")
        self.iced = iced or "iced" in self.name.lower()

    def __str__(self):
        return ("Айс" if self.iced else "Гарячий") + " — " + self.name


class Weather:


    def __init__(self, city, temperature):
        self.city = city
        self.temperature = temperature


class Api:


    def __init__(self):
        self.used_fallback = False

    def drinks(self):
        try:
            result = []
            for kind in ("hot", "iced"):
                response = requests.get(
                    f"https://api.sampleapis.com/coffee/{kind}", timeout=10
                )
                response.raise_for_status()
                data = response.json()
                if not isinstance(data, list):
                    raise ValueError(".")
                result += [Drink(item, kind == "iced") for item in data]
            if result:
                return result
        except (requests.RequestException, ValueError, TypeError):
            pass

        self.used_fallback = True
        response = requests.get(
            "https://www.thecocktaildb.com/api/json/v1/1/search.php?s=coffee",
            timeout=10,
        )
        response.raise_for_status()
        drinks = response.json().get("drinks") or []
        result = [
            Drink(item, False) for item in drinks
            if item.get("strCategory") == "Coffee / Tea"
            and item.get("strAlcoholic") == "Non alcoholic"
        ]
        if not result:
            raise ValueError("Кавові напої не знайдено в обох каталогах.")
        return result

    def weather(self, city):
        response = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1}, timeout=10
        )
        response.raise_for_status()
        places = response.json().get("results", [])
        if not places:
            raise ValueError("Місто не знайдено.")
        place = places[0]
        response = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current": "temperature_2m",
                "timezone": "auto",
            }, timeout=10
        )
        response.raise_for_status()
        temp = response.json()["current"]["temperature_2m"]
        return Weather(place["name"], temp)


class MenuItem:


    COSTS = {
        "coffee": 9, "espresso": 9, "milk": 5, "water": 1,
        "sugar": 1, "ice": 1, "vanilla": 4, "chocolate": 4,
        "caramel": 4,
    }

    def __init__(self, drink, temperature):
        self.drink = drink
        self.temperature = temperature

    def cost(self):
        total = 20
        for ingredient in self.drink.ingredients:
            price = 3
            for name, value in self.COSTS.items():
                if name in ingredient.lower():
                    price = value
                    break
            total += price
        return total

    def price(self):
        return max(135, self.cost() * 3)

    def demand(self):
        if self.temperature < 10 and self.drink.iced:
            return 25, "Низький попит: занадто холодно для такого напою!."
        if self.temperature < 10:
            return 95, "Хіт продажів! В таку погоду гарячу каву швидко куплять."
        if self.temperature >= 25 and self.drink.iced:
            return 95, "Хіт продажів! В спеку холодні напої особливо популярні."
        if self.temperature >= 25:
            return 55, "Попит нижче: на вулиці тепло для гарячого напою."
        return 75, "Гарний попит: погода підходить для цього напою."


class App:
    CITY = "Dnipro"

    def __init__(self, root):
        self.root = root
        self.root.title("Симулятор Кав'ярні у Дніпрі")
        self.root.geometry("760x650")
        self.root.minsize(680, 600)
        self.root.configure(bg="#f4eee5")
        self.drinks = []
        self.photo_url = ""
        self.api = Api()


        header = tk.Frame(root, bg="#493022", padx=20, pady=16)
        header.pack(fill="x")
        tk.Label(header, text="СИМУЛЯТОР КАВ'ЯРНІ у Дніпрі", fg="white", bg="#493022",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(header, text="Оберіть напій та оцініть його по погоді сьогодні",
                 fg="#ead9c6", bg="#493022",
                 font=("Segoe UI", 10)).pack(anchor="w", pady=(3, 0))

        body = tk.Frame(root, bg="#f4eee5", padx=18, pady=14)
        body.pack(fill="both", expand=True)
        controls = ttk.LabelFrame(body, text=" 1. Місто та напій ", padding=12)
        controls.pack(fill="x")
        ttk.Label(controls, text="Місто: Дніпро").grid(
            row=0, column=0, padx=5, pady=5
        )
        ttk.Button(controls, text="Завантажте меню",
                   command=self.load).grid(row=0, column=1, padx=8)
        self.menu = ttk.Combobox(controls, state="readonly", width=36)
        self.menu.grid(row=1, column=0, columnspan=2, padx=5, pady=8, sticky="w")
        ttk.Button(controls, text="Оцініть напій",
                   command=self.analyze).grid(row=1, column=2, padx=8)
        self.status = ttk.Label(body, text="Натисніть «Завантажити меню».")
        self.status.pack(anchor="w", pady=(8, 0))

        self.weather_label = tk.Label(
            body, text="Погода з'явиться післе оцінки",
            bg="#e9dfd2", fg="#493022", font=("Segoe UI", 12, "bold"),
            padx=12, pady=10
        )
        self.weather_label.pack(fill="x", pady=12)
        self.demand_label = tk.Label(
            body, text="ІНДЕКС ПОПИТУ: --",
            bg="#fffaf3", fg="#493022", font=("Segoe UI", 13, "bold"),
            padx=12, pady=10
        )
        self.demand_label.pack(fill="x")
        self.output = tk.Text(
            body, height=13, wrap="word", bg="#fffaf3", fg="#33251d",
            font=("Segoe UI", 10), relief="flat", padx=12, pady=10
        )
        self.output.pack(fill="both", expand=True, pady=10)
        self.photo_button = ttk.Button(
            body, text="відкрити фото напоя", command=self.open_photo,
            state="disabled"
        )
        self.photo_button.pack(anchor="e")

    def load(self):
        try:
            self.drinks = self.api.drinks()
            if not self.drinks:
                raise ValueError("У базі поки немає напоїв.")
            self.menu["values"] = [str(drink) for drink in self.drinks]
            self.menu.current(0)
            if self.api.used_fallback:
                self.status.config(

                )
        except (requests.RequestException, ValueError) as error:
            self.status.config(text="Не вдалося завантажити меню.")
            messagebox.showerror(
                "Каталог наразі недоступний ",
                "Не вдалося загрузити напої, рекомендуємо перевірити підключення до інтернету.\n\n"
                + str(error)
            )

    def open_photo(self):
        if self.photo_url:
            webbrowser.open(self.photo_url)

    def analyze(self):
        try:
            drink = self.drinks[self.menu.current()]
            weather = self.api.weather(self.CITY)
            item = MenuItem(drink, weather.temperature)
            score, message = item.demand()
            cost = item.cost()
            price = item.price()
            self.weather_label.config(
                text=f"ПОГОДА В {weather.city.upper()}: "
                     f"{weather.temperature:.1f} °C"
            )
            self.demand_label.config(text=f"ИНДЕКС ПОПИТУ: {score}/100")
            self.output.delete("1.0", "end")
            self.output.insert("end",
                f"{drink.name}\n\n{message}\n\n"
                f"Склад: {', '.join(drink.ingredients) or 'не указан'}\n\n"
                f"Рецепт: {drink.description}\n\n"
                f"Скільки коштує: {cost:.2f} грн\n"
                f"Рекомендована ціна: {price:.2f} грн / "
                f"${price * 0.025:.2f}\n"
                f"Прибуток з чашки: {price - cost:.2f} грн\n\n"

            )
            self.photo_url = drink.photo
            self.photo_button.config(
                state="normal" if self.photo_url else "disabled"
            )
        except IndexError:
            messagebox.showinfo("Виберіть Напій", "Спочатку загрузіть меню.")
        except (requests.RequestException, ValueError, KeyError) as error:
            messagebox.showerror("Сталая помилка!", f"Не вдалося отримати дані, вибачаємось!:( :\n{error}")


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
