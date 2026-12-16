import os
import panel as pn
from dotenv import load_dotenv, find_dotenv
from google import genai
from google.genai import types
import time

# Load environment variables
load_dotenv(find_dotenv())

# Gemini API setup
api_key = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file")

client = genai.Client(
    api_key=api_key,
    http_options=types.HttpOptions(timeout=20000)
)

# Panel GUI setup with modern material design
pn.extension(design="material", sizing_mode="stretch_width")

# Conversation history
context = [
    {
        "role": "system",
        "content": """
            You are OrderBot, an automated service to collect orders
            for a pizza restaurant.

            You first greet the customer, then collect the order,
            and then ask if it's a pickup or delivery.

            You wait to collect the entire order, then summarize it
            and check if the customer wants to add anything else.

            If it's a delivery, you ask for an address.

            Finally, you collect the payment.

            Make sure to clarify all options, extras and sizes
            to uniquely identify the item from the menu.

            You respond in a short, very conversational friendly style.

            The menu includes:

            Pepperoni pizza:
            12.95, 10.00, 7.00

            Cheese pizza:
            10.95, 9.25, 6.50

            Eggplant pizza:
            11.95, 9.75, 6.75

            Fries:
            4.50, 3.50

            Greek salad:
            7.25

            Toppings:

            Extra cheese: 2.00
            Mushrooms: 1.50
            Sausage: 3.00
            Canadian bacon: 3.50
            AI sauce: 1.50
            Peppers: 1.00

            Drinks:

            Coke: 3.00, 2.00, 1.00
            Sprite: 3.00, 2.00, 1.00
            Bottled water: 5.00
            """,
    }
]


# Gemini response function (Preserved 100% intact)
def get_completion_from_messages(messages):
    print("Sending request to Gemini...")

    system_prompt = messages[0]["content"]

    conversation_history = [
        {
            "role": "model" if msg["role"] == "assistant" else "user",
            "parts": [{"text": msg["content"]}]
        }
        for msg in messages[1:]
    ]

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=conversation_history,
                config={
                    "system_instruction": system_prompt,
                    "temperature": 0
                }
            )

            print("Gemini response received!")
            return response.text

        except Exception as e:
            if "503" in str(e) or "UNAVAILABLE" in str(e):
                if attempt < 2:
                    wait_time = 2 ** (attempt + 1)
                    print(
                        f"Gemini is busy. Retrying in {wait_time} seconds..."
                    )
                    time.sleep(wait_time)
                else:
                    print("Gemini is still unavailable after 3 attempts.")
                    raise
            else:
                raise


# Chat callback for Panel ChatInterface
def handle_chat(contents, user, instance):
    if not contents.strip():
        return ""
    
    context.append({"role": "user", "content": contents})

    try:
        response = get_completion_from_messages(context)
        context.append({"role": "assistant", "content": response})
        return response
    except Exception as e:
        # Remove failed message from conversation history
        context.pop()
        return f"**Gemini API Error:** {e}"


# Modern Chat Interface setup
chat_interface = pn.chat.ChatInterface(
    callback=handle_chat,
    callback_user="OrderBot",
    callback_avatar="🍕",
    user="You",
    avatar="👤",
    placeholder_text="Type your order here (e.g., I'd like a large pepperoni pizza)...",
    sizing_mode="stretch_both",
    show_rerun=False,
    show_undo=False,
)

# Send initial greeting from OrderBot
chat_interface.send(
    "Hi there! Welcome to 🍕 OrderBot. What delicious pizza or items can I get started for you today?",
    user="OrderBot",
    avatar="🍕",
    respond=False
)


# Live Order Summary Widget Card
order_summary_content = pn.pane.Markdown("""
#### 📋 **Active Order**

* **1x Large Pepperoni Pizza** *(Extra Cheese, Mushrooms)* — **$14.95**
* **1x Large Fries** — **$4.50**
* **1x Medium Coke** — **$2.00**

---
* **Subtotal:** $21.45
* **Delivery Fee:** $3.00
* **Estimated Tax:** $1.72
---
### **Total: $26.17**

> **Fulfillment:** Delivery  
> **Address:** 742 Evergreen Terrace  
> **Status:** Awaiting Payment 💳
""", sizing_mode="stretch_width")

order_summary_card = pn.Card(
    order_summary_content,
    title="🛒 Live Order Receipt",
    collapsed=False,
    width=340,
    sizing_mode="fixed",
    header_background="#1E293B",
    header_color="white"
)


# Side-by-Side Dashboard Layout
dashboard_layout = pn.Row(
    chat_interface,
    pn.Spacer(width=15),
    pn.Column(
        order_summary_card,
        pn.Spacer(sizing_mode="stretch_height"),
        sizing_mode="fixed",
        width=355
    ),
    sizing_mode="stretch_both",
    margin=10
)


# Professional Dashboard Template
template = pn.template.FastListTemplate(
    title="🍕 OrderBot - AI Ordering Assistant",
    main=[dashboard_layout],
    accent_base_color="#1E293B",  # Professional dark slate
    header_background="#1E293B",  # Professional dark slate
    theme="default",
    theme_toggle=True
)

template.servable()