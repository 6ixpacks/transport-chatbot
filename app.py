import os
from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
# Import the BRTSystem class logic from your previous script
# (Or paste the class definition here)

app = Flask(__name__)
bot = BRTSystem()

@app.route("/bot", methods=['POST'])
def whatsapp_bot():
    # 1. Get the message and the sender's number
    incoming_msg = request.values.get('Body', '').lower()
    resp = MessagingResponse()
    msg = resp.message()

    # 2. Logic: Route, Fare, or Schedule?
    if "to" in incoming_msg:
        try:
            parts = incoming_msg.split(" to ")
            origin = parts[0].split("from ")[-1]
            destination = parts[1]
            reply = bot.get_route_and_fare(origin, destination)
        except:
            reply = "Please say: 'From [Stop] to [Stop]'"
            
    elif "time" in incoming_msg or "when" in incoming_msg:
        reply = bot.get_schedule(incoming_msg)
    else:
        reply = "Hello! I am your BRT Assistant. Ask me for a route (e.g., 'From Ikeja to TBS') or a schedule (e.g., 'Bus time Maryland')."

    # 3. Send the reply back to Twilio
    msg.body(reply)
    return str(resp)

if __name__ == "__main__":
    # Render provides a PORT environment variable
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)