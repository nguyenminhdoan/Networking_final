import time
import random

MQTT_HOST = 'test.mosquitto.org'
MQTT_PORT = 1883

DEFAULT_TOPIC = 'COMP216_temperature'
DEFAULT_SENDER = 'Test_sender'

start_id = 210

def create_data(sender, temp, valueRange, min, max):
    global start_id
    data = {
        'sender': sender,
        'temp': temp,
        'valueRange': valueRange,
        'min': min,
        'max': max,
        'id': start_id,
        'location': 'Toronto',  # Example location
        'time': time.asctime(),
        'AQI': int(random.uniform(0, 500)),  # Air Quality Index
        'PM2.5': round(random.uniform(0, 500), 1),  # Particulate matter 2.5
        'PM10': round(random.uniform(0, 500), 1),  # Particulate matter 10
        'NO2': round(random.uniform(0, 200), 1),  # Nitrogen Dioxide in µg/m3
        'CO': round(random.uniform(0, 50), 1),  # Carbon Monoxide in µg/m3
        'O3': round(random.uniform(0, 240), 1),  # Ozone in µg/m3
        'weather_conditions': random.choice(['Sunny', 'Cloudy', 'Rain', 'Clear'])
    }
    start_id += 1
    return data

def print_data(payload):
    print(
          "sender: {}\n"
          "temp: {}\n"
          "valueRange: {}\n"
          "min: {}\n"
          "max: {}\n"
          "Message ID: {}\n"
          "Location: {}\n"
          "Time: {}\n"
          "AQI: {}\n"
          "PM2.5: {} µg/m3\n"
          "PM10: {} µg/m3\n"
          "NO2: {} µg/m3\n"
          "CO: {} µg/m3\n"
          "O3: {} µg/m3\n"
          "Weather Conditions: {}\n"
          .format(
                  payload.get("sender"),
                  payload.get("temp"),
                  payload.get("valueRange"),
                  payload.get("min"),
                  payload.get("max"),              
                  payload.get("id"),
                  payload.get("location"),
                  payload.get("time"),
                  payload.get("AQI"),
                  payload.get("PM2.5"),
                  payload.get("PM10"),
                  payload.get("NO2"),
                  payload.get("CO"),
                  payload.get("O3"),
                  payload.get("weather_conditions")))    
