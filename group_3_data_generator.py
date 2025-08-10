import numpy as np
#import random  # For generating random numbers
import math

class DataGenerator:
    def __init__(self, num_values, min, max):
        """Constructor: Initialize with number of values, minimum, and maximum values."""
        self.num_values = num_values  # Total number of data points to generate
        self.min = min  # Minimum value for generated data
        self.max = max  # Maximum value for generated data

    def generate_data(self, num_values, min, max):    

        start_date='2024-01-01'
    
        # Convert start date to datetime object
        import datetime
        start_date = datetime.datetime.strptime(start_date, '%Y-%m-%d')
        
        # Create an array of dates
        dates = [start_date + datetime.timedelta(days=i) for i in range(num_values)]
        
        # Calculate the seasonal effect for each day
        seasonal_effect = []
        for date in dates:
            # Calculate the day of the year
            day_of_year = date.timetuple().tm_yday
            
            # Calculate the seasonal effect based on the day of the year
            effect = 20 * math.sin(2 * math.pi * (day_of_year - 1) / 365) + 10
            
            # Add random fluctuations within a range of 5 degrees
            effect += np.random.uniform(-2.5, 2.5)
            
            seasonal_effect.append(effect)
        
        return np.array(seasonal_effect)


# # Instantiate the DataGenerator
# data_gen = DataGenerator(num_values=365, min=0, max=10)

# # Generate the data
# generated_data = data_gen.generate_data(num_values=365, min=0, max=10)

# # Print each value on a new line
# #for value in generated_data:
#     #print(value)
# print(generated_data)
