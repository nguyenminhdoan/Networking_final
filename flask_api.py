from flask import Flask, jsonify, request
from flask_cors import CORS
import json
import sqlite3
import threading
import time
from datetime import datetime, timedelta
import paho.mqtt.client as mqtt
import group_3_util
import os

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Global variables for data storage
latest_data = {}
data_history = []
system_status = {
    'broker_connected': False,
    'last_data_time': None,
    'total_messages': 0,
    'out_of_range_count': 0,
    'uptime_start': datetime.now()
}

# MQTT Client for API
api_client = None
client_lock = threading.Lock()

def init_database():
    """Initialize SQLite database for storing historical data"""
    conn = sqlite3.connect('environmental_data.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sensor_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            sender TEXT,
            temperature REAL,
            min_temp REAL,
            max_temp REAL,
            location TEXT,
            aqi INTEGER,
            pm25 REAL,
            pm10 REAL,
            no2 REAL,
            co REAL,
            o3 REAL,
            weather_conditions TEXT,
            is_out_of_range BOOLEAN DEFAULT FALSE
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS system_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            event_type TEXT,
            description TEXT,
            severity TEXT
        )
    ''')
    
    conn.commit()
    conn.close()

def store_data_to_db(data):
    """Store received data to database"""
    conn = sqlite3.connect('environmental_data.db')
    cursor = conn.cursor()
    
    is_out_of_range = (float(data.get('temp', 0)) < float(data.get('min', -10)) or 
                      float(data.get('temp', 0)) > float(data.get('max', 30)))
    
    cursor.execute('''
        INSERT INTO sensor_data 
        (sender, temperature, min_temp, max_temp, location, aqi, pm25, pm10, no2, co, o3, weather_conditions, is_out_of_range)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        data.get('sender'),
        float(data.get('temp', 0)),
        float(data.get('min', -10)),
        float(data.get('max', 30)),
        data.get('location'),
        int(data.get('AQI', 0)),
        float(data.get('PM2.5', 0)),
        float(data.get('PM10', 0)),
        float(data.get('NO2', 0)),
        float(data.get('CO', 0)),
        float(data.get('O3', 0)),
        data.get('weather_conditions'),
        is_out_of_range
    ))
    
    conn.commit()
    conn.close()

def log_system_event(event_type, description, severity='INFO'):
    """Log system events to database"""
    conn = sqlite3.connect('environmental_data.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO system_events (event_type, description, severity)
        VALUES (?, ?, ?)
    ''', (event_type, description, severity))
    conn.commit()
    conn.close()

def on_message(client, userdata, msg):
    """MQTT message callback for API"""
    global latest_data, data_history, system_status
    
    try:
        decoded_data = msg.payload.decode("utf-8")
        data_dict = json.loads(decoded_data)
        
        latest_data = data_dict
        data_history.append({
            'timestamp': datetime.now().isoformat(),
            'data': data_dict
        })
        
        # Keep only last 100 records in memory
        if len(data_history) > 100:
            data_history = data_history[-100:]
        
        # Update system status
        system_status['last_data_time'] = datetime.now().isoformat()
        system_status['total_messages'] += 1
        
        # Check if out of range
        temp = float(data_dict.get('temp', 0))
        min_temp = float(data_dict.get('min', -10))
        max_temp = float(data_dict.get('max', 30))
        
        if temp < min_temp or temp > max_temp:
            system_status['out_of_range_count'] += 1
        
        # Store to database
        store_data_to_db(data_dict)
        
    except Exception as e:
        log_system_event('ERROR', f'Failed to process MQTT message: {str(e)}', 'ERROR')

def init_mqtt_client():
    """Initialize MQTT client for API"""
    global api_client, system_status
    
    try:
        api_client = mqtt.Client(client_id='flask_api_client', clean_session=False)
        api_client.on_message = on_message
        api_client.connect(group_3_util.MQTT_HOST, group_3_util.MQTT_PORT)
        api_client.subscribe(group_3_util.DEFAULT_TOPIC)
        api_client.loop_start()
        
        system_status['broker_connected'] = True
        log_system_event('CONNECTION', 'API MQTT client connected successfully')
        
    except Exception as e:
        system_status['broker_connected'] = False
        log_system_event('ERROR', f'Failed to connect API MQTT client: {str(e)}', 'ERROR')

# API Routes

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    uptime = datetime.now() - system_status['uptime_start']
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'uptime_seconds': int(uptime.total_seconds()),
        'broker_connected': system_status['broker_connected']
    })

@app.route('/api/status', methods=['GET'])
def get_system_status():
    """Get comprehensive system status"""
    uptime = datetime.now() - system_status['uptime_start']
    return jsonify({
        'system_status': system_status,
        'uptime': str(uptime),
        'data_points_in_memory': len(data_history),
        'has_latest_data': bool(latest_data)
    })

@app.route('/api/data/latest', methods=['GET'])
def get_latest_data():
    """Get the most recent sensor data"""
    if not latest_data:
        return jsonify({'error': 'No data available'}), 404
    
    return jsonify({
        'timestamp': system_status.get('last_data_time'),
        'data': latest_data
    })

@app.route('/api/data/history', methods=['GET'])
def get_data_history():
    """Get historical sensor data"""
    limit = request.args.get('limit', 50, type=int)
    offset = request.args.get('offset', 0, type=int)
    
    # Limit the maximum records returned
    limit = min(limit, 100)
    
    history_slice = data_history[offset:offset+limit] if offset < len(data_history) else []
    
    return jsonify({
        'total_records': len(data_history),
        'returned_records': len(history_slice),
        'offset': offset,
        'limit': limit,
        'data': history_slice
    })

@app.route('/api/data/database', methods=['GET'])
def get_database_data():
    """Get data from database with filtering options"""
    try:
        conn = sqlite3.connect('environmental_data.db')
        cursor = conn.cursor()
        
        # Parse query parameters
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        out_of_range_only = request.args.get('out_of_range_only', 'false').lower() == 'true'
        
        # Build query
        query = "SELECT * FROM sensor_data"
        params = []
        conditions = []
        
        if start_date:
            conditions.append("timestamp >= ?")
            params.append(start_date)
        
        if end_date:
            conditions.append("timestamp <= ?")
            params.append(end_date)
        
        if out_of_range_only:
            conditions.append("is_out_of_range = 1")
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " ORDER BY timestamp DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        # Get column names
        columns = [description[0] for description in cursor.description]
        
        # Convert to list of dictionaries
        data = []
        for row in rows:
            data.append(dict(zip(columns, row)))
        
        conn.close()
        
        return jsonify({
            'records': data,
            'count': len(data),
            'filters_applied': {
                'limit': limit,
                'offset': offset,
                'start_date': start_date,
                'end_date': end_date,
                'out_of_range_only': out_of_range_only
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics/summary', methods=['GET'])
def get_analytics_summary():
    """Get analytics summary of the data"""
    try:
        conn = sqlite3.connect('environmental_data.db')
        cursor = conn.cursor()
        
        # Get basic statistics
        cursor.execute('''
            SELECT 
                COUNT(*) as total_records,
                AVG(temperature) as avg_temp,
                MIN(temperature) as min_temp,
                MAX(temperature) as max_temp,
                COUNT(CASE WHEN is_out_of_range = 1 THEN 1 END) as out_of_range_count,
                AVG(aqi) as avg_aqi,
                AVG(pm25) as avg_pm25
            FROM sensor_data
        ''')
        
        stats = cursor.fetchone()
        
        # Get recent trend (last 24 hours)
        cursor.execute('''
            SELECT 
                COUNT(*) as recent_records,
                AVG(temperature) as recent_avg_temp
            FROM sensor_data 
            WHERE timestamp > datetime('now', '-24 hours')
        ''')
        
        recent_stats = cursor.fetchone()
        
        conn.close()
        
        return jsonify({
            'overall_statistics': {
                'total_records': stats[0],
                'average_temperature': round(stats[1], 2) if stats[1] else 0,
                'min_temperature': stats[2],
                'max_temperature': stats[3],
                'out_of_range_percentage': round((stats[4] / stats[0] * 100), 2) if stats[0] > 0 else 0,
                'average_aqi': round(stats[5], 1) if stats[5] else 0,
                'average_pm25': round(stats[6], 1) if stats[6] else 0
            },
            'recent_24h_statistics': {
                'records_count': recent_stats[0],
                'average_temperature': round(recent_stats[1], 2) if recent_stats[1] else 0
            },
            'system_health': {
                'total_messages_received': system_status['total_messages'],
                'out_of_range_alerts': system_status['out_of_range_count'],
                'broker_status': 'connected' if system_status['broker_connected'] else 'disconnected'
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/events', methods=['GET'])
def get_system_events():
    """Get system events/logs"""
    try:
        conn = sqlite3.connect('environmental_data.db')
        cursor = conn.cursor()
        
        limit = request.args.get('limit', 20, type=int)
        severity = request.args.get('severity')
        
        query = "SELECT * FROM system_events"
        params = []
        
        if severity:
            query += " WHERE severity = ?"
            params.append(severity.upper())
        
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        columns = [description[0] for description in cursor.description]
        events = [dict(zip(columns, row)) for row in rows]
        
        conn.close()
        
        return jsonify({
            'events': events,
            'count': len(events)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/config', methods=['GET'])
def get_configuration():
    """Get current system configuration"""
    return jsonify({
        'mqtt_config': {
            'host': group_3_util.MQTT_HOST,
            'port': group_3_util.MQTT_PORT,
            'default_topic': group_3_util.DEFAULT_TOPIC,
            'default_sender': group_3_util.DEFAULT_SENDER
        },
        'api_config': {
            'version': '1.0.0',
            'database_file': 'environmental_data.db',
            'max_history_records': 100
        }
    })

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

# Initialize on startup
if __name__ == '__main__':
    print("Initializing Environmental Data API...")
    
    # Initialize database
    init_database()
    log_system_event('STARTUP', 'API server starting up')
    
    # Initialize MQTT client
    init_mqtt_client()
    
    # Start Flask app
    print("Starting Flask API server...")
    print("Available endpoints:")
    print("  GET /api/health - Health check")
    print("  GET /api/status - System status")
    print("  GET /api/data/latest - Latest sensor data")
    print("  GET /api/data/history - Historical data (in-memory)")
    print("  GET /api/data/database - Database data with filtering")
    print("  GET /api/analytics/summary - Analytics summary")
    print("  GET /api/events - System events/logs")
    print("  GET /api/config - System configuration")
    
    app.run(host='0.0.0.0', port=5000, debug=True)