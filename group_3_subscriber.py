import paho.mqtt.client as mqtt
import json
import tkinter as tk
import random
import threading
import string
import time
import smtplib
import group_3_util
from group_3_util import print_data
from email_print import error_check_email, send_recovery_email
class GroupOneSubscriber(tk.Frame):
    def __init__(self):
        super().__init__()

        self.paused = False
        self.values = []
        self.topic = group_3_util.DEFAULT_TOPIC
        self.sender = group_3_util.DEFAULT_SENDER
        self.min = -10
        self.max = 30
        self.count = 0
        self.timeout_seconds = 5  # for timeout period with no data
        self.timeout_event = threading.Event()
        self.out_of_range_count = 0
        self.alert_threshold = 3  # Number of consecutive out-of-range values before alert
        self.last_data_time = None
        self.timeout_occurred = False
        self.connection_lost_time = None
        self.initUI()
        self.initClient()
        

    #
    # Subscribe part
    #

    def initClient(self):
         self.client_id = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
         self.client = mqtt.Client(client_id=self.client_id, clean_session=False)
         print(f" client_id : {self.client_id}")
         print(f" group_3_util.MQTT_HOST : {group_3_util.MQTT_HOST}")
         print(f" group_3_util.MQTT_PORT : {group_3_util.MQTT_PORT}")
         # Don't connect immediately - let the user connect when they click Start
        

    def on_message(self, client, userdata, msg):
        decoded_data = msg.payload.decode("utf-8")
        data_dict = json.loads(decoded_data)
        self.min = data_dict['min']
        self.max = data_dict['max']
        temp_value = data_dict['temp']
        
        # Check if value is out of range
        is_out_of_range = self.check_out_of_range(temp_value)
        
        self.values.append(temp_value)
        print(data_dict['temp'])
        self.draw_chart()
        self.count = self.count + 1
        self.update_values_textbox()
        
        # Update UI elements
        self.count_label.config(text=f"Messages: {self.count}")
        if is_out_of_range:
            self.last_value_label.config(text=f"Last Value: {temp_value}°C (OUT OF RANGE!)", fg='#e74c3c')
        else:
            self.last_value_label.config(text=f"Last Value: {temp_value}°C", fg='#27ae60')
        self.range_display.config(text=f"{self.min}°C to {self.max}°C")
        self.out_of_range_label.config(text=f"Out-of-range: {self.out_of_range_count}")
        
        # Check if this is a recovery from timeout
        if self.timeout_occurred:
            self.timeout_occurred = False
            recovery_duration = time.time() - self.connection_lost_time if self.connection_lost_time else 0
            recovery_time = time.strftime('%Y-%m-%d %H:%M:%S')
            self.alert_label.config(text=f"✓ Data stream recovered after {recovery_duration:.1f} seconds", fg='#27ae60')
            self.status_label.config(text="● Connected", fg='#27ae60')
            # Send recovery notification
            send_recovery_email(f"{recovery_duration:.1f} seconds")
            # Clear recovery message after 5 seconds
            threading.Timer(5.0, lambda: self.alert_label.config(text="")).start()
        
        self.last_data_time = time.time()
        
        # Reset the timeout event since data is received
        self.timeout_event.clear()
        # Cancel the existing timeout timer and start a new one
        if hasattr(self, 'timeout_timer') and self.timeout_timer.is_alive():
            self.timeout_timer.cancel()
        self.timeout_timer = threading.Timer(self.timeout_seconds, self.check_timeout)
        self.timeout_timer.start()

    def start_listening(self):
        try:
            self.status_label.config(text="● Connecting...", fg='#f39c12')
            self.client.on_message = self.on_message
            self.client.connect(group_3_util.MQTT_HOST, group_3_util.MQTT_PORT, 60)
            self.client.subscribe(self.topic_input_field.get())
            self.client.loop_start()
            self.start_button["state"] = tk.DISABLED
            self.stop_button["state"] = tk.NORMAL
            self.status_label.config(text="● Connected", fg='#27ae60')
            # Start timeout timer immediately after connection
            self.timeout_timer = threading.Timer(self.timeout_seconds, self.check_timeout)
            self.timeout_timer.start()
            print(f"Timeout monitoring started - will alert if no data received within {self.timeout_seconds} seconds")
            print("Successfully connected to MQTT broker")
        except Exception as e:
            self.status_label.config(text="● Connection Failed", fg='#e74c3c')
            self.alert_label.config(text=f"⚠ Connection Error: {str(e)}", fg='#e74c3c')
            print(f"Failed to connect to MQTT broker: {e}")

    def stop_listening(self):
        try:
            self.client.loop_stop()
            self.client.disconnect()
            # Cancel timeout timer if running
            if hasattr(self, 'timeout_timer') and self.timeout_timer.is_alive():
                self.timeout_timer.cancel()
        except Exception as e:
            print(f"Error during disconnect: {e}")
        finally:
            self.start_button["state"] = tk.NORMAL
            self.stop_button["state"] = tk.DISABLED
            self.status_label.config(text="● Disconnected", fg='#e74c3c')
            self.alert_label.config(text="")

    def check_timeout(self):
        # Update alert display for timeout
        if not self.timeout_occurred:
            self.timeout_occurred = True
            self.connection_lost_time = time.time()
            self.alert_label.config(text="⚠ ALERT: No data received for 5 seconds!", fg='#e74c3c')
            self.status_label.config(text="● Connection Lost", fg='#e74c3c')
            #calling the email function when no data is retrieved
            error_check_email()
    
    def check_out_of_range(self, value):
        try:
            temp_val = float(value)
            if temp_val < self.min or temp_val > self.max:
                self.out_of_range_count += 1
                # Send email alert for EVERY out-of-range value
                self.send_out_of_range_alert(temp_val)
                # Show alert if threshold reached
                if self.out_of_range_count >= self.alert_threshold:
                    self.alert_label.config(text=f"⚠ CRITICAL: {self.alert_threshold}+ consecutive out-of-range values!", fg='#e74c3c')
                else:
                    self.alert_label.config(text=f"⚠ WARNING: Temperature {temp_val}°C is out of range ({self.min}°C - {self.max}°C)", fg='#f39c12')
                return True
            else:
                # Clear alert if value is back in range
                if self.out_of_range_count > 0:
                    self.alert_label.config(text="✓ Temperature back in normal range", fg='#27ae60')
                    # Clear alert after 3 seconds
                    threading.Timer(3.0, lambda: self.alert_label.config(text="")).start()
                self.out_of_range_count = 0
                return False
        except ValueError:
            # Handle invalid temperature values
            self.alert_label.config(text=f"⚠ ERROR: Invalid temperature value received: {value}", fg='#e74c3c')
            return True
    
    def send_out_of_range_alert(self, value):
        # Send email alert for out-of-range values
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        
        try:
            msg = MIMEMultipart()
            msg['From'] = 'youremail@gmail.com'
            msg['To'] = 'youremail@gmail.com'
            msg['Subject'] = 'CRITICAL: Out-of-Range Temperature Alert'
            
            body = f"""
            CRITICAL TEMPERATURE ALERT
            
            Temperature: {value}°C
            Expected Range: {self.min}°C to {self.max}°C
            Consecutive Out-of-Range Count: {self.out_of_range_count}
            
            Time: {time.strftime('%Y-%m-%d %H:%M:%S')}
            Topic: {self.topic_input_field.get()}
            
            Please check the sensor immediately.
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            server = smtplib.SMTP('smtp.gmail.com', 587)
            server.starttls()
            server.login('youremail@gmail.com', 'orrn ataq xbce xgtz')  # Your Gmail App Password
            text = msg.as_string()
            server.sendmail('youremail@gmail.com', 'youremail@gmail.com', text)
            server.quit()
            print("Out-of-range alert email sent successfully")
        except Exception as e:
            print(f"Failed to send out-of-range alert email: {e}")

    #
    # UI part
    #

    def initUI(self):
        self.master.title("Environmental Data Subscriber")
        self.master.configure(bg='#f0f0f0')
        
        # Main container with padding
        main_container = tk.Frame(self, bg='#f0f0f0')
        main_container.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # Title label
        title_label = tk.Label(main_container, text="Environmental Data Monitor", 
                              font=('Arial', 16, 'bold'), bg='#f0f0f0', fg='#2c3e50')
        title_label.pack(pady=(0, 20))
        
        # Configuration Frame
        config_frame = tk.LabelFrame(main_container, text="Configuration", 
                                   font=('Arial', 12, 'bold'), bg='#f0f0f0', fg='#34495e',
                                   relief=tk.RAISED, bd=2)
        config_frame.pack(fill=tk.X, pady=(0, 15))
        
        # Topic configuration
        topic_frame = tk.Frame(config_frame, bg='#f0f0f0')
        topic_frame.pack(fill=tk.X, padx=15, pady=10)
        
        self.topic_label = tk.Label(topic_frame, text="MQTT Topic:", 
                                   font=('Arial', 10, 'bold'), bg='#f0f0f0')
        self.topic_label.pack(side=tk.LEFT)
        
        self.topic_input_field = tk.Entry(topic_frame, width=35, font=('Arial', 10),
                                         relief=tk.SUNKEN, bd=2)
        self.topic_input_field.pack(side=tk.RIGHT)
        self.topic_input_field.insert(0, self.topic)
        
        # Range configuration
        range_frame = tk.Frame(config_frame, bg='#f0f0f0')
        range_frame.pack(fill=tk.X, padx=15, pady=(0, 10))
        
        tk.Label(range_frame, text="Temperature Range:", 
                font=('Arial', 10, 'bold'), bg='#f0f0f0').pack(side=tk.LEFT)
        
        self.range_display = tk.Label(range_frame, text=f"{self.min}°C to {self.max}°C", 
                                     font=('Arial', 10), bg='#f0f0f0', fg='#27ae60')
        self.range_display.pack(side=tk.RIGHT)
        
        # Control buttons frame
        control_frame = tk.Frame(main_container, bg='#f0f0f0')
        control_frame.pack(fill=tk.X, pady=(0, 15))
        
        self.start_button = tk.Button(control_frame, text="▶ Start Monitoring", 
                                     command=self.start_listening, font=('Arial', 11, 'bold'),
                                     bg='#27ae60', fg='white', relief=tk.RAISED, bd=3,
                                     padx=20, pady=8)
        self.start_button.pack(side=tk.LEFT, padx=(0, 10))
        
        self.stop_button = tk.Button(control_frame, text="⏸ Stop Monitoring", 
                                    command=self.stop_listening, font=('Arial', 11, 'bold'),
                                    bg='#e74c3c', fg='white', relief=tk.RAISED, bd=3,
                                    padx=20, pady=8, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # Status indicator
        self.status_label = tk.Label(control_frame, text="● Disconnected", 
                                    font=('Arial', 10, 'bold'), bg='#f0f0f0', fg='#e74c3c')
        self.status_label.pack(side=tk.RIGHT)
        
        # Data display frame
        data_frame = tk.LabelFrame(main_container, text="Received Data", 
                                 font=('Arial', 12, 'bold'), bg='#f0f0f0', fg='#34495e',
                                 relief=tk.RAISED, bd=2)
        data_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 15))
        
        # Statistics frame
        stats_frame = tk.Frame(data_frame, bg='#f0f0f0')
        stats_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.count_label = tk.Label(stats_frame, text="Messages: 0", 
                                   font=('Arial', 10), bg='#f0f0f0')
        self.count_label.pack(side=tk.LEFT)
        
        self.last_value_label = tk.Label(stats_frame, text="Last Value: --", 
                                        font=('Arial', 10), bg='#f0f0f0')
        self.last_value_label.pack(side=tk.RIGHT)
        
        # Alert frame for out-of-range warnings
        self.alert_frame = tk.Frame(data_frame, bg='#f0f0f0')
        self.alert_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        self.alert_label = tk.Label(self.alert_frame, text="", 
                                   font=('Arial', 10, 'bold'), bg='#f0f0f0')
        self.alert_label.pack()
        
        self.out_of_range_label = tk.Label(stats_frame, text="Out-of-range: 0", 
                                          font=('Arial', 10), bg='#f0f0f0', fg='#e74c3c')
        self.out_of_range_label.pack()
        
        # Textbox to display values with scroll bar
        text_frame = tk.Frame(data_frame, bg='#f0f0f0')
        text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        self.values_textbox = tk.Text(text_frame, width=50, height=12, 
                                     font=('Courier', 9), bg='#ffffff',
                                     relief=tk.SUNKEN, bd=2)
        self.values_textbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    
        scrollbar = tk.Scrollbar(text_frame, command=self.values_textbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.values_textbox['yscrollcommand'] = scrollbar.set
        
        # Graph Frame
        graph_frame = tk.LabelFrame(main_container, text="Temperature Chart", 
                                  font=('Arial', 12, 'bold'), bg='#f0f0f0', fg='#34495e',
                                  relief=tk.RAISED, bd=2)
        graph_frame.pack(fill=tk.X, pady=(0, 10))
        
        chart_container = tk.Frame(graph_frame, bg='#f0f0f0')
        chart_container.pack(padx=15, pady=15)
        
        self.canvas_marker = tk.Canvas(chart_container, width=100, height=400, 
                                      bg='white', relief=tk.SUNKEN, bd=2)
        self.canvas_marker.pack(side=tk.LEFT, padx=(0, 10))
        
        self.canvas_degree = tk.Canvas(chart_container, width=400, height=400, 
                                     bg='white', relief=tk.SUNKEN, bd=2)
        self.canvas_degree.pack(side=tk.RIGHT)


    def draw_chart(self):

        # Limit the number of stored values if needed
        max_values = 50  # Set the desired maximum number of values
        if len(self.values) > max_values:
            self.values = self.values[-max_values:]

        self.canvas_degree.delete("line")  # Clear only the lines on the canvas
        self.canvas_degree.config(width=300, height=400)

        # Draw lines based on the values
        for i in range(len(self.values) - 1):
            try:
                tempData = float(self.values[i])
                tempNextDate = float(self.values[i + 1])
                x1, y1 = i * 5, 270 - tempData * 5
                x2, y2 = (i + 1) * 5, 270 - tempNextDate * 5
                self.canvas_degree.create_line(x1, y1, x2, y2, fill="blue", tags="line")
            except Exception as e:
                print()

        self.gen_line_degree()

    def gen_line_degree(self):
        # Draw lines for each 10 degree increment
        for degree in range(self.min - 5, self.max + 10, 5):
            y_position = 270 - (5 * degree)
            self.canvas_marker.create_line(80, y_position, 100, y_position)
            self.canvas_marker.create_text(65, y_position, text=f"{str(degree)}°C")

        for degree in range(-20, self.max + 10, 1):
            y_position = 270 - (5 * degree)
            self.canvas_marker.create_line(85, y_position, 100, y_position)

    def update_values_textbox(self):
        self.values_textbox.delete("1.0", tk.END)
        for i, value in enumerate(self.values, 1):
            timestamp = time.strftime("%H:%M:%S")
            try:
                temp_val = float(value)
                if temp_val < self.min or temp_val > self.max:
                    # Highlight out-of-range values in red
                    self.values_textbox.insert(tk.END, f"[{timestamp}] #{i:03d}: {value}°C ⚠ OUT OF RANGE\n")
                else:
                    self.values_textbox.insert(tk.END, f"[{timestamp}] #{i:03d}: {value}°C ✓\n")
            except ValueError:
                self.values_textbox.insert(tk.END, f"[{timestamp}] #{i:03d}: {value} ⚠ INVALID\n")
        # Auto-scroll to bottom
        self.values_textbox.see(tk.END)

if __name__ == "__main__":
    app = GroupOneSubscriber()
    app.pack(fill=tk.BOTH, expand=True)
    app.master.geometry('800x900+300+100')
    app.mainloop()
