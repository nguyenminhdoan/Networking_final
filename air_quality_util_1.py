import time
import random

# Initialize the start_id
start_id = 210

def create_air_quality_data():
    global start_id
    start_id += 1
    """Creates and returns a payload with air quality-related data."""
    air_quality_data = {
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
    return air_quality_data

def print_air_quality_data(payload):
    """Prints the air quality data in the specified format."""
    print("Message ID: {}\n"
          "Location: {}\n"
          "Time: {}\n"
          "AQI: {}\n"
          "PM2.5: {} µg/m3\n"
          "PM10: {} µg/m3\n"
          "NO2: {} µg/m3\n"
          "CO: {} µg/m3\n"
          "O3: {} µg/m3\n"
          "Weather Conditions: {}\n"
          .format(payload.get("id"),
                  payload.get("location"),
                  payload.get("time"),
                  payload.get("AQI"),
                  payload.get("PM2.5"),
                  payload.get("PM10"),
                  payload.get("NO2"),
                  payload.get("CO"),
                  payload.get("O3"),
                  payload.get("weather_conditions")))

# Testing
payload = create_air_quality_data()
print_air_quality_data(payload)
