import datetime
import math

class BRTSystem:
    def __init__(self):
        self.stops = {}
        self.load_stops_from_csv('stops.csv')
        
        # Route logic remains a list of stop IDs or keys
        self.routes = {
            "Route_A": ["ikeja", "maryland", "fadeyi", "ojuelegba", "stadium", "tbs"]
        }
        
        self.base_fare = 200
        self.per_stop_fare = 100

    def load_stops_from_csv(self, filename):
        try:
            with open(filename, mode='r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Use the lowercase name as the primary key
                    key = row['name'].split()[0].lower() 
                    
                    self.stops[key] = {
                        "id": row['id'],
                        "name": row['name'],
                        # Split aliases string into a list
                        "aliases": [a.strip().lower() for a in row['aliases'].split(',')],
                        "lat": float(row['latitude']),
                        "lon": float(row['longitude']),
                        "zone": row['zone']
                    }
            print(f"✅ Loaded {len(self.stops)} stops from database.")
        except FileNotFoundError:
            print("⚠️ Error: stops.csv not found. Using empty database.")

    # --- 2. HELPER FUNCTIONS ---
    
    def normalize_input(self, user_text):
        """Matches user slang/typos to official stop keys."""
        text = user_text.lower().strip()
        for key, data in self.stops.items():
            if text in data['aliases'] or key in text:
                return key
        return None

    # --- 3. CORE FEATURES ---

    def get_route_and_fare(self, start_input, end_input):
        start_key = self.normalize_input(start_input)
        end_key = self.normalize_input(end_input)

        if not start_key or not end_key:
            return "❌ I couldn't recognize one of those stops. Please try again (e.g., 'Ikeja', 'TBS')."

        # Simple Logic: Check if both stops are on the main route
        route = self.routes["Route_A"]
        
        if start_key in route and end_key in route:
            start_idx = route.index(start_key)
            end_idx = route.index(end_key)

            # Check direction
            if start_idx == end_idx:
                return "You are already at your destination!"
            
            direction = "Inbound (Island)" if start_idx < end_idx else "Outbound (Mainland)"
            stops_count = abs(end_idx - start_idx)
            
            # List intermediate stops
            path = route[start_idx:end_idx+1] if start_idx < end_idx else route[end_idx:start_idx+1][::-1]
            path_names = [self.stops[k]['name'] for k in path]

            # Calculate Fare
            total_fare = self.base_fare + (stops_count * self.per_stop_fare)

            return (
                f"🚌 **Route Found!**\n"
                f"From: {self.stops[start_key]['name']}\n"
                f"To: {self.stops[end_key]['name']}\n"
                f"Direction: {direction}\n"
                f"Stops: {stops_count} stops ({' -> '.join(path_names)})\n"
                f"💰 **Total Fare:** ₦{total_fare}"
            )
        else:
            return "Sorry, there is no direct bus route between these locations yet."

    def get_schedule(self, stop_input):
        stop_key = self.normalize_input(stop_input)
        if not stop_key:
            return "❌ Unknown stop."

        now = datetime.datetime.now()
        current_hour = now.hour
        current_minute = now.minute
        
        # Check operating hours
        if current_hour < self.schedule_config["start_time"] or current_hour >= self.schedule_config["end_time"]:
            return "🌙 Buses are currently closed. Operations run from 6:00 AM to 10:00 PM."

        # Calculate next bus
        # This is a simplified logic. Real logic would check GTFS data.
        minutes_since_hour = current_minute
        freq = self.schedule_config["frequency"]
        
        next_bus_minute = (math.ceil(minutes_since_hour / freq) * freq)
        
        if next_bus_minute == 60:
             wait_time = 60 - current_minute
             next_time_str = f"{current_hour + 1}:00"
        else:
             wait_time = next_bus_minute - current_minute
             next_time_str = f"{current_hour}:{next_bus_minute:02d}"

        return (
            f"🕒 **Schedule for {self.stops[stop_key]['name']}**\n"
            f"Next Bus: {next_time_str}\n"
            f"Wait Time: ~{wait_time} minutes\n"
            f"Frequency: Every {freq} mins"
        )

# --- 4. THE INTERFACE LOOP (Simulating WhatsApp) ---
def main():
    bot = BRTSystem()
    print("🤖 BRT BOT: Welcome! (Type 'exit' to stop)")
    print("Examples: 'Fare from Ikeja to TBS', 'When is bus at Maryland?'")
    print("-" * 40)

    while True:
        user_input = input("You: ").lower()
        
        if user_input == 'exit':
            break
        
        response = ""
        
        # Simple Keyword Intent Detection
        if "fare" in user_input or "cost" in user_input or "price" in user_input or "route" in user_input or "go to" in user_input:
            # Simple extraction: assumes user types "from [A] to [B]"
            try:
                parts = user_input.split(" to ")
                origin_part = parts[0].split("from ")[-1]
                dest_part = parts[1]
                response = bot.get_route_and_fare(origin_part, dest_part)
            except:
                response = "Please format your request like: 'From Ikeja to TBS'"
        
        elif "when" in user_input or "time" in user_input or "schedule" in user_input:
             # Extract stop name (very basic extraction)
             words = user_input.split()
             # Try to match the last word as the stop for simplicity
             response = bot.get_schedule(user_input)
             
        elif "help" in user_input:
            response = "I can help with Routes, Fares, and Schedules.\nTry: 'From Fadeyi to Stadium'"
            
        else:
            response = "I didn't understand. Try asking for a Route or Schedule."

        print(f"Bot: {response}\n")

if __name__ == "__main__":
    main()