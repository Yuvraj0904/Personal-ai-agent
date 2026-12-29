from datetime import datetime
import ast
import json
from pathlib import Path

def get_current_datetime():
    return datetime.now().strftime("%A, %d-%m-%Y %H:%M:%S")


def calculate(expression):
    try:
        tree = ast.parse(expression, mode="eval")
        node = tree.body

        if not isinstance(node, ast.BinOp):
            return "Invalid expression"

        if not isinstance(node.left, ast.Constant) or not isinstance(node.right, ast.Constant):
            return "Only two operands are supported"

        left = node.left.value
        right = node.right.value

        if type(left) not in (int, float) or type(right) not in (int, float):
            return "Only numbers are allowed"

        if isinstance(node.op, ast.Add):
            return left + right

        elif isinstance(node.op, ast.Sub):
            return left - right

        elif isinstance(node.op, ast.Mult):
            return left * right

        elif isinstance(node.op, ast.Div):
            return left / right

        else:
            return "Unsupported operator"

    except ZeroDivisionError:
        return "Cannot divide by zero"

    except (SyntaxError, ValueError):
        return "Invalid expression"

def get_weather(city):
    import requests
    from urllib.parse import quote
    city_name = quote(city, safe="")
    try:
        url = f"https://wttr.in/{city_name}?format=j1"

        response = requests.get(url, timeout=10)
        response.raise_for_status()

        data = response.json()
        weather = data["current_condition"][0]

        temp = weather["temp_C"]
        feels_like = weather["FeelsLikeC"]
        humidity = weather["humidity"]
        description = weather["weatherDesc"][0]["value"]
        wind_speed = weather["windspeedKmph"]

        return (
            f"City: {city}\n"
            f"Temperature: {temp}°C\n"
            f"Feels Like: {feels_like}°C\n"
            f"Humidity: {humidity}%\n"
            f"Weather: {description}\n"
            f"Wind Speed: {wind_speed} km/h"
        )

    except requests.exceptions.RequestException:
        return "Unable to fetch weather information."

    except (KeyError, IndexError, TypeError, ValueError):
        return "Invalid weather data received."

def web_search(query):
    from ddgs import DDGS
    try:
        results = DDGS(timeout=10).text(query, max_results=3)

        if not results:
            return "No results found."

        output = ""

        for result in results:
            output += (
                f"Title: {result['title']}\n"
                f"Description: {result['body']}\n"
                f"URL: {result['href']}\n\n"
            )

        return output

    except Exception as e:
        return f"Search failed: {e}"


NOTES_FILE = Path(__file__).with_name("notes.json")


def save_note(title, content):
    try:
        notes = []

        if NOTES_FILE.exists():
            with open(NOTES_FILE, "r", encoding="utf-8") as file:
                notes = json.load(file)

        note = {
            "title": title,
            "content": content,
            "created_at": get_current_datetime()
        }

        notes.append(note)

        temp = NOTES_FILE.with_suffix(".json.tmp")
        with open(temp, "w", encoding="utf-8") as file:
            json.dump(notes, file, indent=4, ensure_ascii=False)
        temp.replace(NOTES_FILE)

        return "Note saved successfully."

    except (OSError, ValueError, AttributeError) as e:
        return f"Failed to save note: {e}"


def get_notes():
    
    try:
        if not NOTES_FILE.exists():
            return "No notes found."

        with open(NOTES_FILE, "r", encoding="utf-8") as file:
            notes = json.load(file)

        if not notes:
            return "No notes found."

        return json.dumps(notes, indent=4, ensure_ascii=False)

    except (OSError, ValueError) as e:
        return f"Failed to retrieve notes: {e}"


