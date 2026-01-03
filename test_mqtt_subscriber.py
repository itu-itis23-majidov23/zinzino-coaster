#!/usr/bin/env python3
"""
Zinzino Smart Coaster - MQTT Test Subscriber
============================================
Simple Python script to test MQTT communication with the smart coaster.

Usage:
    python test_mqtt_subscriber.py --broker localhost --port 1883

Requirements:
    pip install paho-mqtt
"""

import paho.mqtt.client as mqtt
import json
import argparse
from datetime import datetime
import sys

# ANSI color codes for terminal output
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    END = '\033[0m'
    BOLD = '\033[1m'

def print_header():
    """Print application header"""
    print(f"\n{Colors.CYAN}{'='*60}")
    print(f"🥤  Zinzino Smart Coaster - MQTT Test Client")
    print(f"{'='*60}{Colors.END}\n")

def on_connect(client, userdata, flags, rc):
    """Callback when connected to MQTT broker"""
    if rc == 0:
        print(f"{Colors.GREEN}✓ Connected to MQTT broker{Colors.END}")
        print(f"{Colors.BLUE}Subscribing to: zinzino/+/status{Colors.END}")
        print(f"{Colors.BLUE}Subscribing to: zinzino/+/online{Colors.END}\n")
        
        # Subscribe to all device topics
        client.subscribe("zinzino/+/status", qos=1)
        client.subscribe("zinzino/+/online", qos=1)
        client.subscribe("zinzino/+/command", qos=1)
        
        print(f"{Colors.YELLOW}Waiting for messages... (Press Ctrl+C to exit){Colors.END}\n")
    else:
        print(f"{Colors.RED}✗ Connection failed with code {rc}{Colors.END}")
        sys.exit(1)

def on_message(client, userdata, msg):
    """Callback when message received"""
    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    topic = msg.topic
    
    try:
        # Try to parse JSON payload
        payload = json.loads(msg.payload.decode())
        payload_str = json.dumps(payload, indent=2)
        
        # Extract device ID from topic
        device_id = topic.split('/')[1]
        
        # Determine message type
        if '/status' in topic:
            glass_status = payload.get('glass', 'UNKNOWN')
            status_color = Colors.GREEN if glass_status == 'ON' else Colors.YELLOW
            
            print(f"{Colors.BOLD}[{timestamp}]{Colors.END} {status_color}GLASS STATUS{Colors.END}")
            print(f"  Device ID: {device_id}")
            print(f"  Status: {status_color}{glass_status}{Colors.END}")
            print(f"  Timestamp: {payload.get('timestamp', 'N/A')}")
            
        elif '/online' in topic:
            online_status = payload.get('status', 'UNKNOWN')
            status_color = Colors.GREEN if online_status == 'online' else Colors.RED
            
            print(f"{Colors.BOLD}[{timestamp}]{Colors.END} {status_color}DEVICE {online_status.upper()}{Colors.END}")
            print(f"  Device ID: {device_id}")
            
        elif '/command' in topic:
            print(f"{Colors.BOLD}[{timestamp}]{Colors.END} {Colors.CYAN}COMMAND{Colors.END}")
            print(f"  Device ID: {device_id}")
            print(f"  Command: {payload}")
            
        else:
            print(f"{Colors.BOLD}[{timestamp}]{Colors.END} Unknown topic: {topic}")
            print(f"  Payload: {payload_str}")
        
        print()  # Empty line for readability
        
    except json.JSONDecodeError:
        # Not JSON, print raw payload
        print(f"{Colors.BOLD}[{timestamp}]{Colors.END} {Colors.RED}RAW MESSAGE{Colors.END}")
        print(f"  Topic: {topic}")
        print(f"  Payload: {msg.payload.decode()}")
        print()
    
    except Exception as e:
        print(f"{Colors.RED}Error processing message: {e}{Colors.END}")

def on_disconnect(client, userdata, rc):
    """Callback when disconnected from broker"""
    if rc != 0:
        print(f"\n{Colors.RED}✗ Unexpected disconnect (code {rc}){Colors.END}")
        print(f"{Colors.YELLOW}Attempting to reconnect...{Colors.END}")

def send_test_command(client, device_id, command):
    """Send a test command to a device"""
    topic = f"zinzino/{device_id}/command"
    payload = json.dumps({"command": command, "timestamp": int(datetime.now().timestamp() * 1000)})
    
    result = client.publish(topic, payload, qos=1)
    
    if result.rc == mqtt.MQTT_ERR_SUCCESS:
        print(f"{Colors.GREEN}✓ Command sent to {device_id}: {command}{Colors.END}\n")
    else:
        print(f"{Colors.RED}✗ Failed to send command{Colors.END}\n")

def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='Zinzino Smart Coaster MQTT Test Client')
    parser.add_argument('--broker', default='localhost', help='MQTT broker address')
    parser.add_argument('--port', type=int, default=1883, help='MQTT broker port')
    parser.add_argument('--username', help='MQTT username (optional)')
    parser.add_argument('--password', help='MQTT password (optional)')
    parser.add_argument('--device-id', help='Device ID for sending test commands')
    parser.add_argument('--command', help='Test command to send (requires --device-id)')
    
    args = parser.parse_args()
    
    print_header()
    
    # Create MQTT client
    client = mqtt.Client(client_id="zinzino_test_client")
    
    # Set callbacks
    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect
    
    # Set credentials if provided
    if args.username and args.password:
        client.username_pw_set(args.username, args.password)
        print(f"{Colors.BLUE}Using authentication: {args.username}{Colors.END}")
    
    try:
        # Connect to broker
        print(f"{Colors.BLUE}Connecting to {args.broker}:{args.port}...{Colors.END}")
        client.connect(args.broker, args.port, keepalive=60)
        
        # Send test command if specified
        if args.device_id and args.command:
            print(f"{Colors.YELLOW}Sending test command after connection...{Colors.END}\n")
            client.loop_start()
            import time
            time.sleep(2)  # Wait for connection
            send_test_command(client, args.device_id, args.command)
        
        # Start listening loop
        client.loop_forever()
        
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}Shutting down gracefully...{Colors.END}")
        client.disconnect()
        print(f"{Colors.GREEN}✓ Disconnected{Colors.END}\n")
        
    except Exception as e:
        print(f"\n{Colors.RED}✗ Error: {e}{Colors.END}\n")
        sys.exit(1)

if __name__ == "__main__":
    main()


# Example usage commands:
# ========================
#
# Basic usage (local Mosquitto broker):
#   python test_mqtt_subscriber.py
#
# Remote broker:
#   python test_mqtt_subscriber.py --broker broker.hivemq.com --port 1883
#
# With authentication:
#   python test_mqtt_subscriber.py --broker broker.example.com --username user --password pass
#
# Send test command:
#   python test_mqtt_subscriber.py --device-id ABCD1234 --command "ota_update"
#
# Quick test with public broker:
#   python test_mqtt_subscriber.py --broker test.mosquitto.org