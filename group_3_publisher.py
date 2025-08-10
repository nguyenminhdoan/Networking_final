import paho.mqtt.client as mqtt
import json
import tkinter as tk
from tkinter import ttk, messagebox
import time
import threading
import random
import group_3_util

from datetime import datetime
from group_3_util import create_data, print_data
from group_3_data_generator import DataGenerator

class GroupOnePublisher(tk.Frame):

    def __init__(self):
        super().__init__()

        self.paused = False
        self.running = False
        self.data = []
        self.topic = group_3_util.DEFAULT_TOPIC
        self.sender = group_3_util.DEFAULT_SENDER
        self.min = -10
        self.max = 30
        self.valueRange = 365
        self.transmission_count = 0
        self.missed_transmissions = 0
        self.wild_data_enabled = tk.BooleanVar(value=False)
        self.block_skip_enabled = tk.BooleanVar(value=False)

        self.initUI()
        self.generateData()

    def initClient(self):
        mqtt_host = self.mqtt_host_input_field.get()
        mqtt_port = int(self.mqtt_port_input_field.get())
        # self.client = mqtt.Client(protocol=mqtt.MQTTv311)
        self.client = mqtt.Client()
        self.client.connect(mqtt_host, mqtt_port)
        # self.client = mqtt.Client(protocol=mqtt.MQTTv311)
        # self.client.connect(group_3_util.MQTT_HOST, group_3_util.MQTT_PORT)

    def initUI(self):
        self.master.title("IoT Temperature Publisher - Group 3")
        self.master.configure(bg='#f0f0f0')
        
        # Main container with padding
        main_container = tk.Frame(self, bg='#f0f0f0')
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Configuration Frame with improved styling
        config_frame = tk.LabelFrame(main_container, text="MQTT Configuration", 
                                   font=('Arial', 10, 'bold'), bg='#f0f0f0', fg='#333333')
        config_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew", columnspan=2)

        mqtt_host_label = tk.Label(config_frame, text="MQTT Host:")
        mqtt_host_label.grid(row=0, column=0, padx=(10, 0), pady=10, sticky="e")

        self.mqtt_host_input_field = tk.Entry(config_frame, width=30)
        self.mqtt_host_input_field.grid(row=0, column=1, pady=10, padx=(0, 10), sticky="w")
        self.mqtt_host_input_field.insert(0, group_3_util.MQTT_HOST)

        mqtt_port_label = tk.Label(config_frame, text="MQTT Port:")
        mqtt_port_label.grid(row=1, column=0, padx=(10, 0), pady=10, sticky="e")

        self.mqtt_port_input_field = tk.Entry(config_frame, width=30)
        self.mqtt_port_input_field.grid(row=1, column=1, pady=10, padx=(0, 10), sticky="w")
        self.mqtt_port_input_field.insert(0, group_3_util.MQTT_PORT)

        # Topic and Sender Frame with improved styling
        topic_sender_frame = tk.LabelFrame(main_container, text="Topic & Sender Configuration", 
                                         font=('Arial', 10, 'bold'), bg='#f0f0f0', fg='#333333')
        topic_sender_frame.grid(row=1, column=0, padx=10, pady=10, sticky="nsew", columnspan=2)

        self.topic_label = tk.Label(topic_sender_frame, text="Topic:")
        self.topic_label.grid(row=0, column=0, padx=(10, 0), pady=10, sticky="e")

        self.topic_input_field = tk.Entry(topic_sender_frame, width=30)
        self.topic_input_field.grid(row=0, column=1, pady=10, padx=(0, 10), sticky="w")
        self.topic_input_field.insert(0, self.topic)

        self.sender_label = tk.Label(topic_sender_frame, text="Sender:")
        self.sender_label.grid(row=1, column=0, padx=(10, 0), pady=10, sticky="e")

        self.sender_input_field = tk.Entry(topic_sender_frame, width=30)
        self.sender_input_field.grid(row=1, column=1, pady=10, padx=(0, 10), sticky="w")
        self.sender_input_field.insert(0, self.sender)

        # Prediction Range Frame with improved styling
        prediction_range_frame = tk.LabelFrame(main_container, text="Data Generation Parameters", 
                                              font=('Arial', 10, 'bold'), bg='#f0f0f0', fg='#333333')
        prediction_range_frame.grid(row=2, column=0, padx=10, pady=10, sticky="nsew", columnspan=2)

        self.number_of_days_label = tk.Label(prediction_range_frame, text="Days:")
        self.number_of_days_label.grid(row=0, column=0, padx=(10, 0), pady=10, sticky="e")

        self.number_of_days_input_field = tk.Entry(prediction_range_frame, width=30)
        self.number_of_days_input_field.grid(row=0, column=1, pady=10, padx=(0, 10), sticky="w")
        self.number_of_days_input_field.insert(0, self.valueRange)

        # Temperature Range with improved styling
        temperature_frame = tk.LabelFrame(main_container, text="Temperature Range (°C)", 
                                         font=('Arial', 10, 'bold'), bg='#f0f0f0', fg='#333333')
        temperature_frame.grid(row=3, column=0, padx=10, pady=10, sticky="nsew", columnspan=2)

        self.min_temp_label = tk.Label(temperature_frame, text="Min. temperature:")
        self.min_temp_label.grid(row=0, column=0, padx=(10, 0), pady=10, sticky="e")

        self.min_temp_input_field = tk.Entry(temperature_frame, width=30)
        self.min_temp_input_field.grid(row=0, column=1, pady=10, padx=(0, 10), sticky="w")
        self.min_temp_input_field.insert(0, self.min)

        self.max_temp_label = tk.Label(temperature_frame, text="Max. temperature:")
        self.max_temp_label.grid(row=1, column=0, padx=(10, 0), pady=10, sticky="e")

        self.max_temp_input_field = tk.Entry(temperature_frame, width=30)
        self.max_temp_input_field.grid(row=1, column=1, pady=10, padx=(0, 10), sticky="w")
        self.max_temp_input_field.insert(0, self.max)

        # Advanced Features Frame
        advanced_frame = tk.LabelFrame(main_container, text="Advanced Features", 
                                      font=('Arial', 10, 'bold'), bg='#f0f0f0', fg='#333333')
        advanced_frame.grid(row=4, column=0, padx=10, pady=10, sticky="nsew", columnspan=2)
        
        # Wild data checkbox
        wild_data_check = tk.Checkbutton(advanced_frame, text="Enable Wild Data Transmission", 
                                        variable=self.wild_data_enabled, bg='#f0f0f0')
        wild_data_check.grid(row=0, column=0, padx=10, pady=5, sticky="w")
        
        # Block skip checkbox
        block_skip_check = tk.Checkbutton(advanced_frame, text="Enable Block Transmission Skipping", 
                                         variable=self.block_skip_enabled, bg='#f0f0f0')
        block_skip_check.grid(row=0, column=1, padx=10, pady=5, sticky="w")

        # Button Frame with improved styling
        button_frame = tk.Frame(main_container, bg='#f0f0f0')
        button_frame.grid(row=5, column=0, padx=10, pady=10, sticky="nsew", columnspan=2)

        # Improved button styling
        self.generate_data_button = tk.Button(button_frame, text="Generate Data", command=self.generateData,
                                            bg='#4CAF50', fg='white', font=('Arial', 9, 'bold'), 
                                            relief='raised', padx=15, pady=5)
        self.generate_data_button.grid(row=0, column=0, pady=10, padx=5)

        self.start_button = tk.Button(button_frame, text="Start Publishing", command=self.toggle_start,
                                    bg='#2196F3', fg='white', font=('Arial', 9, 'bold'), 
                                    relief='raised', padx=15, pady=5)
        self.start_button.grid(row=0, column=1, pady=10, padx=5)

        self.pause_button = tk.Button(button_frame, text="Resume / Pause", command=self.toggle_pause,
                                    bg='#FF9800', fg='white', font=('Arial', 9, 'bold'), 
                                    relief='raised', padx=15, pady=5)
        self.pause_button.grid(row=0, column=2, pady=10, padx=5)
        self.pause_button["state"] = tk.DISABLED

        self.skip_button = tk.Button(button_frame, text="Manual Skip", command=self.skip_data,
                                   bg='#9C27B0', fg='white', font=('Arial', 9, 'bold'), 
                                   relief='raised', padx=15, pady=5)
        self.skip_button.grid(row=0, column=3, pady=10, padx=5)
        
        self.wild_data_button = tk.Button(button_frame, text="Send Wild Data", command=self.send_wild_data,
                                         bg='#F44336', fg='white', font=('Arial', 9, 'bold'), 
                                         relief='raised', padx=15, pady=5)
        self.wild_data_button.grid(row=0, column=4, pady=10, padx=5)

        # Statistics Frame
        stats_frame = tk.LabelFrame(main_container, text="Transmission Statistics", 
                                   font=('Arial', 10, 'bold'), bg='#f0f0f0', fg='#333333')
        stats_frame.grid(row=6, column=0, padx=10, pady=10, sticky="nsew", columnspan=2)
        
        self.stats_label = tk.Label(stats_frame, text="Total: 0 | Successful: 0 | Missed: 0 | Success Rate: 100%", 
                                   bg='#f0f0f0', font=('Arial', 9))
        self.stats_label.grid(row=0, column=0, padx=10, pady=5)

        # Publish Log Frame with improved styling
        publish_log_frame = tk.LabelFrame(main_container, text="Transmission Log", 
                                        font=('Arial', 10, 'bold'), bg='#f0f0f0', fg='#333333')
        publish_log_frame.grid(row=7, column=0, padx=10, pady=10, sticky="nsew", columnspan=2)

        # Create text widget with better styling
        self.publish_log_textbox = tk.Text(publish_log_frame, width=80, height=12, 
                                         font=('Courier', 8), bg='#ffffff', fg='#333333')
        self.publish_log_textbox.grid(row=0, column=0, pady=10, padx=10, sticky="nsew")

        scrollbar = tk.Scrollbar(publish_log_frame, command=self.publish_log_textbox.yview)
        scrollbar.grid(row=0, column=1, sticky='nsew', pady=10, padx=(0, 10))
        self.publish_log_textbox['yscrollcommand'] = scrollbar.set
        
        # Configure grid weights for proper resizing
        publish_log_frame.grid_columnconfigure(0, weight=1)
        main_container.grid_columnconfigure(0, weight=1)
        main_container.grid_rowconfigure(7, weight=1)

    def generateData(self):
        try:
            self.valueRange = int(self.number_of_days_input_field.get())
            self.min = int(self.min_temp_input_field.get())
            self.max = int(self.max_temp_input_field.get())
            self.data = DataGenerator(self.valueRange, self.min, self.max).generate_data(self.valueRange, self.min, self.max)

        except ValueError as e:
            # Handle the case where conversion to int fails (e.g., empty or non-numeric input)
            print(f"Error: {e}")

    def on_publish(self, client, userdata, mid):
        log_message = f"Message Published (Mid: {mid})\n"
        #print(log_message)
        self.publish_log_textbox.insert(tk.END, log_message)
        self.publish_log_textbox.see(tk.END)  # Scroll to the end of the textbox

    def update_data(self):
        data_iterator = iter(self.data)
        block_skip_counter = 0
        in_block_skip = False

        while self.running:
            try:
                while self.paused and self.running:
                    time.sleep(0.1)
                    
                if not self.running:
                    break
                    
                self.topic = self.topic_input_field.get()
                self.sender = self.sender_input_field.get()
                tempData = next(data_iterator)
                
                # Check for block skipping (simulate network outages)
                if self.block_skip_enabled.get() and not in_block_skip:
                    if random.random() < 0.02:  # 2% chance to start block skip
                        in_block_skip = True
                        block_skip_counter = random.randint(3, 8)  # Skip 3-8 consecutive transmissions
                        
                if in_block_skip:
                    block_skip_counter -= 1
                    if block_skip_counter <= 0:
                        in_block_skip = False
                    self.log_transmission(f"[BLOCK SKIP] Transmission skipped due to simulated network outage")
                    self.transmission_count += 1
                    self.missed_transmissions += 1
                    self.update_statistics()
                    time.sleep(4)
                    continue
                
                # Automatic transmission failure (1 in 100)
                if random.randint(1, 100) == 1:
                    self.log_transmission(f"[AUTO SKIP] Transmission automatically skipped (1/100 failure rate)")
                    self.transmission_count += 1
                    self.missed_transmissions += 1
                    self.update_statistics()
                    time.sleep(4)
                    continue
                
                # Check for wild data transmission
                if self.wild_data_enabled.get() and random.random() < 0.05:  # 5% chance for wild data
                    tempData = self.generate_wild_data()
                    
                dataarrray = create_data(self.sender, tempData, self.valueRange, self.min, self.max)
                json_data = json.dumps(dataarrray, indent=2)
                
                result = self.client.publish(self.topic, json_data)
                
                if result.rc == mqtt.MQTT_ERR_SUCCESS:
                    self.log_transmission(f"[SUCCESS] Data published: Temp={tempData}°C")
                    self.transmission_count += 1
                else:
                    self.log_transmission(f"[ERROR] Failed to publish data: {result.rc}")
                    self.transmission_count += 1
                    self.missed_transmissions += 1
                    
                self.update_statistics()
                time.sleep(4)

            except StopIteration:
                data_iterator = iter(self.data)
            except Exception as e:
                self.log_transmission(f"[ERROR] Exception occurred: {str(e)}")
                time.sleep(1)

    def skip_data(self):
        self.topic = self.topic_input_field.get()
        self.sender = self.sender_input_field.get()
        tempData = 'N/A'
        json_data = json.dumps(create_data(self.sender, tempData, self.valueRange, self.min, self.max))
        self.client.publish(self.topic, json_data)
        print_data(create_data(self.sender, tempData, self.valueRange, self.min, self.max))
        time.sleep(4)

    def toggle_start(self):
        if not self.running:
            try:
                # Reinitialize client connection
                self.initClient()
                self.running = True
                
                # Start the update_data thread
                self.update_thread = threading.Thread(target=self.update_data)
                self.update_thread.daemon = True
                self.update_thread.start()
                
                self.start_button["text"] = "Stop Publishing"
                self.start_button.configure(bg='#F44336')
                self.generate_data_button["state"] = tk.DISABLED
                self.pause_button["state"] = tk.NORMAL
                
                self.log_transmission("[INFO] Publisher started successfully")
                
            except Exception as e:
                messagebox.showerror("Connection Error", f"Failed to connect to broker: {str(e)}")
        else:
            self.running = False
            self.start_button["text"] = "Start Publishing"
            self.start_button.configure(bg='#2196F3')
            self.generate_data_button["state"] = tk.NORMAL
            self.pause_button["state"] = tk.DISABLED
            self.paused = False
            
            self.log_transmission("[INFO] Publisher stopped")

    def toggle_pause(self):
        self.paused = not self.paused
        if self.paused:
            self.pause_button.configure(text="Resume", bg='#4CAF50')
            self.log_transmission("[INFO] Publisher paused")
        else:
            self.pause_button.configure(text="Pause", bg='#FF9800')
            self.log_transmission("[INFO] Publisher resumed")

    def send_wild_data(self):
        if not self.running:
            messagebox.showwarning("Warning", "Please start the publisher first")
            return
            
        wild_temp = self.generate_wild_data()
        self.topic = self.topic_input_field.get()
        self.sender = self.sender_input_field.get()
        
        dataarrray = create_data(self.sender, wild_temp, self.valueRange, self.min, self.max)
        json_data = json.dumps(dataarrray, indent=2)
        
        result = self.client.publish(self.topic, json_data)
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            self.log_transmission(f"[WILD DATA] Sent extreme value: {wild_temp}°C")
        else:
            self.log_transmission(f"[ERROR] Failed to send wild data: {result.rc}")
            
        self.transmission_count += 1
        self.update_statistics()

    def generate_wild_data(self):
        wild_options = [
            random.uniform(-50, -40),  # Extremely cold
            random.uniform(60, 80),    # Extremely hot
            999,                       # Error value
            -999,                      # Error value
            float('inf'),              # Infinity
            float('-inf')              # Negative infinity
        ]
        return random.choice(wild_options)

    def log_transmission(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        self.publish_log_textbox.insert(tk.END, log_entry)
        self.publish_log_textbox.see(tk.END)

    def update_statistics(self):
        success_rate = 0 if self.transmission_count == 0 else ((self.transmission_count - self.missed_transmissions) / self.transmission_count) * 100
        stats_text = f"Total: {self.transmission_count} | Successful: {self.transmission_count - self.missed_transmissions} | Missed: {self.missed_transmissions} | Success Rate: {success_rate:.1f}%"
        self.stats_label.config(text=stats_text)

if __name__ == "__main__":
    app = GroupOnePublisher()
    app.pack(fill=tk.BOTH, expand=True)
    app.master.geometry('1000x1100+200+50')
    app.mainloop()
