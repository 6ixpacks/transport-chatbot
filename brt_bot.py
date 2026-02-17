import datetime
import math
import csv
import difflib
from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse


# --- 1. CORE SYSTEM CLASS ---
class BRTSystem:
    def __init__(self):
        self.stops = {}
        self.load_stops_from_csv('stops.csv')

        self.routes = {
            "Route_A": ["ikeja", "maryland", "fadeyi", "ojuelegba", "stadium", "tbs"]
        }

        self.base_fare = 200
        self.per_stop_fare = 100

        self.schedule_config = {
            "start_time": 6,
            "end_time": 22,
            "frequency": 15
        }

    # --- LOAD CSV DATABASE ---
    def load_stops_from_csv(self, filename):
        try:
            with open(filename, mode='r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    key = row['name'].split()[0].lower()

                    self.stops[key] = {
                        "id": row['id'],
                        "name": row['name'],
                        "aliases": [
                            a.strip().lower()
                            for a in row.get('aliases', '').split(',')
                            if a
                        ],
                        "lat": float(row['latitude']),
                        "lon": float(row['longitude']),
                        "zone": row['zone']
                    }

            print(f"Loaded {len(self.stops)} stops.")

        except FileNotFoundError:
            print("stops.csv not found.")

    # --- SMART STOP MATCHING ---
    def normalize_input(self, user_text):
        text = user_text.lower().strip()

        for key, data in self.stops.items():
            if text == key or text in data["aliases"]:
                return key

        possible = list(self.stops.keys())
        match = difflib.get_close_matches(text, possible, n=1, cutoff=0.6)
        return match[0] if match else None

    # --- AUTO EXTRACT TWO STOPS ---
    def extract_stops(self, text):
        text = text.lower()
        found = []

        for key in self.stops:
            if key in text:
                found.append(key)

        return found[:2]

    # --- ROUTE + FARE ---
    def get_route_and_fare(self, start_input, end_input):
        start_key = self.normalize_input(start_input)
        end_key = self.normalize_input(end_input)

        if not start_key or not end_key:
            return "I couldn't recognise those stops."

        route = self.routes["Route_A"]

        if start_key in route and end_key in route:
            start_idx = route.index(start_key)
            end_idx = route.index(end_key)

            if start_idx == end_idx:
                return "You are already there."

            direction = (
                "Inbound (Island)"
                if start_idx < end_idx
                else "Outbound (Mainland)"
            )

            stops_count = abs(end_idx - start_idx)
            path = (
                route[start_idx:end_idx+1]
                if start_idx < end_idx
                else route[end_idx:start_idx+1][::-1]
            )

            names = [self.stops[k]["name"] for k in path]
            total_fare = self.base_fare + stops_count * self.per_stop_fare

            return (
                f"Route Found\n"
                f"From: {self.stops[start_key]['name']}\n"
                f"To: {self.stops[end_key]['name']}\n"
                f"Direction: {direction}\n"
                f"Stops: {' -> '.join(names)}\n"
                f"Fare: ₦{total_fare}"
            )

        return "No direct route yet."

    # --- BUS SCHEDULE ---
    def get_schedule(self, stop_input):
        stop_key = self.normalize_input(stop_input)

        if not stop_key:
            return "Unknown stop."

        now = datetime.datetime.now()
        hour = now.hour
        minute = now.minute

        if hour < self.schedule_config["start_time"] or hour >= self.schedule_config["end_time"]:
            return "Buses run 6AM - 10PM."

        freq = self.schedule_config["frequency"]
        next_minute = math.ceil(minute / freq) * freq

        if next_minute == 60:
            wait = 60 - minute
            next_time = f"{hour+1}:00"
        else:
            wait = next_minute - minute
            next_time = f"{hour}:{next_minute:02d}"

        return (
            f"Next bus at {self.stops[stop_key]['name']}\n"
            f"Time: {next_time}\n"
            f"Wait: {wait} mins\n"
            f"Frequency: {freq} mins"
        )


# --- 2. INTENT DETECTION ---
def detect_intent(text):
    text = text.lower()

    if any(w in text for w in ["fare", "cost", "price"]):
        return "fare"

    if any(w in text for w in ["route", "go", "travel"]):
        return "route"

    if any(w in text for w in ["when", "time", "schedule"]):
        return "schedule"

    return "unknown"


# --- 3. WHATSAPP SERVER ---
app = Flask(__name__)
bot = BRTSystem()


@app.route("/whatsapp", methods=["POST"])
def whatsapp_bot():
    incoming = request.form.get("Body", "").lower()
    resp = MessagingResponse()
    msg = resp.message()

    intent = detect_intent(incoming)

    if intent in ["fare", "route"]:
        stops = bot.extract_stops(incoming)

        if len(stops) == 2:
            reply = bot.get_route_and_fare(stops[0], stops[1])
        else:
            reply = "Say something like: Fare from Ikeja to TBS."

    elif intent == "schedule":
        reply = bot.get_schedule(incoming)

    else:
        reply = (
            "BRT Bot Help:\n"
            "- Fare from Ikeja to TBS\n"
            "- When is bus at Maryland?"
        )

    msg.body(reply)
    return str(resp)


# --- 4. RUN SERVER ---
if __name__ == "__main__":
    app.run(port=5000)
