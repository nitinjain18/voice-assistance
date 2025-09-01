import os
import time
import threading
import json
from datetime import datetime, timedelta
import queue

import speech_recognition as sr
import pyttsx3

from dotenv import load_dotenv
import requests
import dateparser

from skills.reminders import ReminderManager
from skills.weather import get_weather
from skills.news import get_headlines

load_dotenv()

NEWS_API_KEY = os.getenv("NEWS_API_KEY", "")
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")
DEFAULT_CITY = os.getenv("DEFAULT_CITY", "New York")
LANG = os.getenv("LANG", "en")

DATA_DIR = os.getenv("DATA_DIR", "data")
os.makedirs(DATA_DIR, exist_ok=True)

class Assistant:
    def __init__(self):
        self.tts = pyttsx3.init()
        self.tts.setProperty("rate", 180)

        self.recognizer = sr.Recognizer()
        try:
            self.mic = sr.Microphone()
        except Exception:
            self.mic = None

        self.running = True
        self.reminders = ReminderManager(storage_path=os.path.join(DATA_DIR, "reminders.json"),
                                         speak=self.say)

        self._reminder_thread = threading.Thread(target=self.reminders.run_loop, daemon=True)
        self._reminder_thread.start()

        self.say("Assistant ready. Say a command after the beep.")

    def say(self, text: str):
        print(f"[Assistant] {text}")
        self.tts.say(text)
        self.tts.runAndWait()

    def listen(self, timeout=5, phrase_time_limit=8):
        if self.mic is None:
            return ""
        with self.mic as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
            print("[Assistant] Listening...")
            audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
        try:
            text = self.recognizer.recognize_google(audio, language=LANG)
            print(f"[You] {text}")
            return text.lower().strip()
        except sr.UnknownValueError:
            self.say("Sorry, I didn't catch that.")
        except sr.RequestError:
            self.say("Speech service unavailable. You can type your command instead.")
        return ""

    def handle_command(self, cmd: str):
        if not cmd:
            return

        if any(w in cmd for w in ["quit", "exit", "stop", "goodbye"]):
            self.say("Goodbye!")
            self.running = False
            return

        if "help" in cmd or "what can you do" in cmd:
            self.say("I can set reminders, tell the weather, and read the news. "
                     "Try: 'set a reminder in 10 minutes to check the oven', "
                     "'what's the weather in London', or 'read the top news'")
            return

        if "remind" in cmd or "reminder" in cmd or "set a reminder" in cmd:
            self.create_reminder_from_text(cmd)
            return

        if "weather" in cmd or "temperature" in cmd:
            city = DEFAULT_CITY
            if " in " in cmd:
                city = cmd.split(" in ", 1)[1].strip().rstrip("? .!")
            if not OPENWEATHER_API_KEY:
                self.say("Weather requires an OpenWeather API key in your .env file.")
                return
            try:
                desc, temp_c, feels_c = get_weather(city, OPENWEATHER_API_KEY)
                self.say(f"The weather in {city} is {desc}, {temp_c:.0f} degrees, feels like {feels_c:.0f}.")
            except Exception as e:
                self.say(f"Sorry, I couldn't fetch the weather. {e}")
            return

        if "news" in cmd or "headlines" in cmd:
            if not NEWS_API_KEY:
                self.say("News requires a News API key in your .env file.")
                return
            try:
                headlines = get_headlines(NEWS_API_KEY, country=os.getenv("NEWS_COUNTRY", "us"), limit=5)
                if not headlines:
                    self.say("No headlines found.")
                else:
                    self.say("Here are the top headlines.")
                    for i, h in enumerate(headlines, 1):
                        self.say(f"{i}. {h}")
            except Exception as e:
                self.say(f"Sorry, I couldn't fetch the news. {e}")
            return

        self.say("I didn't understand. Say 'help' to hear what I can do.")

    def create_reminder_from_text(self, text: str):
        msg = ""
        if " to " in text:
            msg = text.split(" to ", 1)[1].strip()
        elif " for " in text:
            msg = text.split(" for ", 1)[1].strip()

        time_phrase = text.replace(msg, "")
        when = dateparser.parse(time_phrase, settings={"PREFER_DATES_FROM": "future"})
        if when is None:
            import re
            from datetime import timedelta, datetime
            m = re.search(r"in (\\d+)\\s*(minute|minutes|min|hour|hours|hr|hrs)", text)
            if m:
                n = int(m.group(1))
                unit = m.group(2)
                delta = timedelta(minutes=n) if "min" in unit or "minute" in unit else timedelta(hours=n)
                when = datetime.now() + delta

        if when is None:
            self.say("I couldn't understand the time for the reminder. Please try like 'in 10 minutes' or 'at 6 pm'.")
            return

        if not msg:
            self.say("What should I remind you about?")
            follow = self.listen() or input("Type reminder message: ").strip()
            msg = follow if follow else "your reminder"

        self.reminders.add_reminder(when, msg)
        delta = when - datetime.now()
        mins = max(1, int(delta.total_seconds() // 60))
        self.say(f"Reminder set for {when.strftime('%Y-%m-%d %I:%M %p')}: {msg}. That's in about {mins} minutes.")

    def loop(self):
        typed_mode = os.getenv("TYPED_MODE", "false").lower() == "true"
        if typed_mode:
            self.say("Typed mode enabled. Type your commands.")

        while self.running:
            try:
                if typed_mode or self.mic is None:
                    cmd = input("\\nType a command (or 'exit'): ").strip().lower()
                else:
                    cmd = self.listen()
                self.handle_command(cmd)
            except KeyboardInterrupt:
                self.say("Interrupted. Goodbye!")
                break
            except Exception as e:
                print("Error:", e)
                self.say("Something went wrong.")

if __name__ == "__main__":
    a = Assistant()
    a.loop()
