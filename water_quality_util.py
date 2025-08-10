import time
import random


start_id = 10000

def create_water_quality_data():
    global start_id
    start_id += 1
    """Creates and returns a payload with water quality-related data."""
    water_quality_data = {
        'id': start_id,
        'location': 'Vancouver',  #example location
        'time': time.asctime(),
        'pH': round(random.uniform(6.5, 9.0), 1),  # pH value of water
        'Turbidity': round(random.uniform(0, 100), 1),  # Turbidity in NTU
        'Conductivity': round(random.uniform(0, 1500), 1),  # Conductivity in µS/cm
        'DissolvedOxygen': round(random.uniform(5, 14), 1),  # Dissolved Oxygen in mg/L
        'Temperature': round(random.uniform(0, 35), 1),  # Temperature in Celsius
        'WeatherConditions': random.choice(['Sunny', 'Cloudy', 'Rain', 'Clear'])
    }
    return water_quality_data

def print_water_quality_data(payload):
    """Prints the water quality data in the specified format."""
    print("Message ID: {}\n"
          "Location: {}\n"
          "Time: {}\n"
          "pH: {}\n"
          "Turbidity: {} NTU\n"
          "Conductivity: {} µS/cm\n"
          "Dissolved Oxygen: {} mg/L\n"
          "Temperature: {}°C\n"
          "Weather Conditions: {}\n"
          .format(payload.get("id"),
                  payload.get("location"),
                  payload.get("time"),
                  payload.get("pH"),
                  payload.get("Turbidity"),
                  payload.get("Conductivity"),
                  payload.get("DissolvedOxygen"),
                  payload.get("Temperature"),
                  payload.get("WeatherConditions")))

payload = create_water_quality_data()
print_water_quality_data(payload)