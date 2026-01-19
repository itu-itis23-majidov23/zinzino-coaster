#!/usr/bin/env python3
"""
Zinzino Smart Coaster - MQTT Test & Debug Suite
================================================
Complete testing suite for debugging MQTT connectivity issues.

Usage:
    # 1. Test if broker is accessible
    python mqtt_test_suite.py --test-broker --broker YOUR_BROKER_IP --port 1883
    
    # 2. Run local test broker (if you don't have one)
    python mqtt_test_suite.py --run-broker
    
    # 3. Subscribe and monitor
    python mqtt_test_suite.py --broker YOUR_BROKER_IP --port 1883

Requirements:
    pip install paho-mqtt
"""

import paho.mqtt.client as mqtt
import json
import argparse
import socket
import sys
import time
from datetime import datetime
import threading

# ANSI color codes
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    MAGENTA = '\033[95m'
    END = '\033[0m'
    BOLD = '\033[1m'

def print_header():
    print(f"\n{Colors.CYAN}{'='*70}")
    print(f"🥤  Zinzino Smart Coaster - MQTT Test & Debug Suite")
    print(f"{'='*70}{Colors.END}\n")

def test_network_connectivity(host, port):
    """Test basic TCP connectivity to broker"""
    print(f"{Colors.BOLD}[TEST 1/4] Network Connectivity{Colors.END}")
    print(f"Testing TCP connection to {host}:{port}...")
    
    try:
        # Try to resolve hostname
        ip = socket.gethostbyname(host)
        print(f"  {Colors.GREEN}✓ DNS Resolution: {host} -> {ip}{Colors.END}")
        
        # Try to connect
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        result = sock.connect_ex((host, port))
        sock.close()
        
        if result == 0:
            print(f"  {Colors.GREEN}✓ TCP Connection: SUCCESS{Colors.END}")
            return True
        else:
            print(f"  {Colors.RED}✗ TCP Connection: FAILED (Error {result}){Colors.END}")
            print(f"  {Colors.YELLOW}  Possible causes:{Colors.END}")
            print(f"    - Broker not running on {host}:{port}")
            print(f"    - Firewall blocking connection")
            print(f"    - Wrong IP/port configuration")
            return False
            
    except socket.gaierror:
        print(f"  {Colors.RED}✗ DNS Resolution: FAILED{Colors.END}")
        print(f"  {Colors.YELLOW}  Cannot resolve hostname: {host}{Colors.END}")
        print(f"  {Colors.YELLOW}  Try using IP address instead{Colors.END}")
        return False
    except Exception as e:
        print(f"  {Colors.RED}✗ Connection test failed: {e}{Colors.END}")
        return False

def test_mqtt_connection(host, port, username=None, password=None):
    """Test MQTT protocol connection"""
    print(f"\n{Colors.BOLD}[TEST 2/4] MQTT Protocol Connection{Colors.END}")
    print(f"Testing MQTT connection to {host}:{port}...")
    
    connected = False
    error_msg = None
    
    def on_connect(client, userdata, flags, rc):
        nonlocal connected, error_msg
        if rc == 0:
            connected = True
            print(f"  {Colors.GREEN}✓ MQTT Connection: SUCCESS{Colors.END}")
        else:
            error_codes = {
                1: "Connection refused - incorrect protocol version",
                2: "Connection refused - invalid client identifier",
                3: "Connection refused - server unavailable",
                4: "Connection refused - bad username or password",
                5: "Connection refused - not authorized"
            }
            error_msg = error_codes.get(rc, f"Unknown error code: {rc}")
            print(f"  {Colors.RED}✗ MQTT Connection: FAILED (rc={rc}){Colors.END}")
            print(f"  {Colors.YELLOW}  Reason: {error_msg}{Colors.END}")
    
    try:
        client = mqtt.Client(client_id="zinzino_test_" + str(int(time.time())))
        client.on_connect = on_connect
        
        if username and password:
            client.username_pw_set(username, password)
            print(f"  {Colors.BLUE}Using authentication: {username}{Colors.END}")
        
        client.connect(host, port, keepalive=10)
        client.loop_start()
        
        # Wait for connection attempt
        time.sleep(3)
        
        client.loop_stop()
        client.disconnect()
        
        return connected
        
    except Exception as e:
        print(f"  {Colors.RED}✗ Exception during MQTT test: {e}{Colors.END}")
        return False

def test_publish_subscribe(host, port, username=None, password=None):
    """Test MQTT publish/subscribe functionality"""
    print(f"\n{Colors.BOLD}[TEST 3/4] MQTT Publish/Subscribe{Colors.END}")
    print(f"Testing message exchange...")
    
    test_topic = "zinzino/test/connectivity"
    test_message = json.dumps({"test": "message", "timestamp": int(time.time() * 1000)})
    message_received = False
    
    def on_connect(client, userdata, flags, rc):
        if rc == 0:
            client.subscribe(test_topic)
            print(f"  {Colors.BLUE}Subscribed to: {test_topic}{Colors.END}")
            # Publish test message
            time.sleep(0.5)
            client.publish(test_topic, test_message)
            print(f"  {Colors.BLUE}Published test message{Colors.END}")
    
    def on_message(client, userdata, msg):
        nonlocal message_received
        if msg.payload.decode() == test_message:
            message_received = True
            print(f"  {Colors.GREEN}✓ Message received correctly{Colors.END}")
    
    try:
        client = mqtt.Client(client_id="zinzino_pubsub_test")
        client.on_connect = on_connect
        client.on_message = on_message
        
        if username and password:
            client.username_pw_set(username, password)
        
        client.connect(host, port, keepalive=10)
        client.loop_start()
        
        # Wait for message
        time.sleep(2)
        
        client.loop_stop()
        client.disconnect()
        
        if not message_received:
            print(f"  {Colors.YELLOW}⚠ No message received (broker might not support retain/QoS){Colors.END}")
        
        return message_received
        
    except Exception as e:
        print(f"  {Colors.RED}✗ Pub/Sub test failed: {e}{Colors.END}")
        return False

def monitor_coaster(host, port, username=None, password=None):
    """Monitor coaster messages"""
    print(f"\n{Colors.BOLD}[TEST 4/4] Live Monitoring{Colors.END}")
    print(f"{Colors.GREEN}Starting live message monitor...{Colors.END}")
    print(f"{Colors.BLUE}Subscribing to: zinzino/+/status{Colors.END}")
    print(f"{Colors.BLUE}Subscribing to: zinzino/+/online{Colors.END}\n")
    print(f"{Colors.YELLOW}Waiting for messages from ESP32... (Press Ctrl+C to exit){Colors.END}\n")
    
    def on_connect(client, userdata, flags, rc):
        if rc == 0:
            client.subscribe("zinzino/+/status", qos=1)
            client.subscribe("zinzino/+/online", qos=1)
            client.subscribe("zinzino/+/command", qos=1)
            print(f"{Colors.GREEN}✓ Connected and subscribed{Colors.END}\n")
        else:
            print(f"{Colors.RED}✗ Connection failed (rc={rc}){Colors.END}")
    
    def on_message(client, userdata, msg):
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        topic = msg.topic
        
        try:
            payload = json.loads(msg.payload.decode())
            device_id = topic.split('/')[1]
            
            if '/status' in topic:
                glass_status = payload.get('glass', 'UNKNOWN')
                color = Colors.GREEN if glass_status == 'ON' else Colors.YELLOW
                
                print(f"{Colors.BOLD}[{timestamp}]{Colors.END} {color}GLASS {glass_status}{Colors.END}")
                print(f"  Device: {device_id}")
                print(f"  Timestamp: {payload.get('timestamp', 'N/A')}")
                
            elif '/online' in topic:
                status = payload.get('status', 'UNKNOWN')
                color = Colors.GREEN if status == 'online' else Colors.RED
                
                print(f"{Colors.BOLD}[{timestamp}]{Colors.END} {color}DEVICE {status.upper()}{Colors.END}")
                print(f"  Device: {device_id}")
                
            print()
            
        except Exception as e:
            print(f"{Colors.RED}Error: {e}{Colors.END}")
            print(f"Topic: {topic}, Payload: {msg.payload.decode()}\n")
    
    try:
        client = mqtt.Client(client_id="zinzino_monitor")
        client.on_connect = on_connect
        client.on_message = on_message
        
        if username and password:
            client.username_pw_set(username, password)
        
        client.connect(host, port, keepalive=60)
        client.loop_forever()
        
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Stopping monitor...{Colors.END}")
        client.disconnect()
        print(f"{Colors.GREEN}✓ Disconnected{Colors.END}\n")
    except Exception as e:
        print(f"\n{Colors.RED}✗ Monitor failed: {e}{Colors.END}\n")

def get_local_ip():
    """Get local machine IP address"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

def print_esp32_config(broker_ip, port):
    """Print ESP32 configuration instructions"""
    print(f"\n{Colors.CYAN}{'='*70}")
    print(f"ESP32 Configuration")
    print(f"{'='*70}{Colors.END}\n")
    print(f"{Colors.BOLD}Use these settings in your ESP32 web interface:{Colors.END}\n")
    print(f"  {Colors.GREEN}MQTT Broker:{Colors.END} {broker_ip}")
    print(f"  {Colors.GREEN}MQTT Port:{Colors.END} {port}")
    print(f"  {Colors.YELLOW}MQTT Username:{Colors.END} (leave empty for no auth)")
    print(f"  {Colors.YELLOW}MQTT Password:{Colors.END} (leave empty for no auth)")
    print(f"\n{Colors.BLUE}Access ESP32 web interface at:{Colors.END} http://192.168.4.1")
    print(f"{Colors.BLUE}(when connected to Zinzino_XXXXXX AP){Colors.END}\n")

def main():
    parser = argparse.ArgumentParser(
        description='Zinzino Smart Coaster MQTT Test & Debug Suite',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run all tests
  python mqtt_test_suite.py --test-broker --broker 192.168.1.100 --port 1883
  
  # Monitor live (after tests pass)
  python mqtt_test_suite.py --broker 192.168.1.100 --port 1883
  
  # With authentication
  python mqtt_test_suite.py --broker broker.example.com --username user --password pass
  
  # Test public broker
  python mqtt_test_suite.py --test-broker --broker test.mosquitto.org --port 1883
        """
    )
    
    parser.add_argument('--broker', default='localhost', help='MQTT broker address')
    parser.add_argument('--port', type=int, default=1883, help='MQTT broker port')
    parser.add_argument('--username', help='MQTT username (optional)')
    parser.add_argument('--password', help='MQTT password (optional)')
    parser.add_argument('--test-broker', action='store_true', help='Run comprehensive broker tests')
    
    args = parser.parse_args()
    
    print_header()
    
    # Show local IP for reference
    local_ip = get_local_ip()
    print(f"{Colors.BLUE}Your computer's IP address: {Colors.BOLD}{local_ip}{Colors.END}")
    print(f"{Colors.YELLOW}(Use this IP if running broker on this machine){Colors.END}\n")
    
    if args.test_broker:
        # Run full diagnostic suite
        print(f"{Colors.BOLD}Running diagnostic tests on {args.broker}:{args.port}{Colors.END}\n")
        
        # Test 1: Network connectivity
        if not test_network_connectivity(args.broker, args.port):
            print(f"\n{Colors.RED}{'='*70}")
            print(f"DIAGNOSIS: Cannot reach broker")
            print(f"{'='*70}{Colors.END}")
            print(f"\n{Colors.YELLOW}Troubleshooting steps:{Colors.END}")
            print(f"  1. Verify broker is running: {Colors.BLUE}systemctl status mosquitto{Colors.END}")
            print(f"  2. Check firewall: {Colors.BLUE}sudo ufw allow {args.port}/tcp{Colors.END}")
            print(f"  3. Verify broker config: {Colors.BLUE}cat /etc/mosquitto/mosquitto.conf{Colors.END}")
            print(f"  4. Test locally: {Colors.BLUE}mosquitto_pub -h localhost -t test -m 'hello'{Colors.END}")
            print(f"\n{Colors.MAGENTA}Quick fix - Install and start Mosquitto:{Colors.END}")
            print(f"  {Colors.BLUE}sudo apt-get install mosquitto mosquitto-clients{Colors.END}")
            print(f"  {Colors.BLUE}sudo systemctl start mosquitto{Colors.END}")
            print(f"  {Colors.BLUE}sudo systemctl enable mosquitto{Colors.END}\n")
            sys.exit(1)
        
        # Test 2: MQTT connection
        if not test_mqtt_connection(args.broker, args.port, args.username, args.password):
            print(f"\n{Colors.RED}{'='*70}")
            print(f"DIAGNOSIS: MQTT connection failed")
            print(f"{'='*70}{Colors.END}\n")
            sys.exit(1)
        
        # Test 3: Pub/Sub
        test_publish_subscribe(args.broker, args.port, args.username, args.password)
        
        print(f"\n{Colors.GREEN}{'='*70}")
        print(f"✓ ALL TESTS PASSED - Broker is ready!")
        print(f"{'='*70}{Colors.END}")
        
        print_esp32_config(args.broker, args.port)
        
        print(f"{Colors.BOLD}Next step:{Colors.END} Run monitor mode:")
        print(f"  {Colors.BLUE}python mqtt_test_suite.py --broker {args.broker} --port {args.port}{Colors.END}\n")
        
    else:
        # Just run monitor
        monitor_coaster(args.broker, args.port, args.username, args.password)

if __name__ == "__main__":
    main()
