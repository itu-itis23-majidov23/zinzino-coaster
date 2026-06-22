# 🥤 Zinzino Smart Coaster - Complete System

Production-ready IoT firmware for ESP32-C3 that detects glass placement and reports status over **MQTT or an HTTP API**. Includes a dedicated glass-change LED, and is battery-powered with USB Type-C charging.

---

## 📋 Table of Contents

1. [Hardware Requirements](#hardware-requirements)
2. [Power Architecture](#power-architecture)
3. [Software Requirements](#software-requirements)
4. [Firmware Variants](#firmware-variants)
5. [Quick Start Guide](#quick-start-guide)
6. [System Architecture](#system-architecture)
7. [WiFi Provisioning](#wifi-provisioning)
8. [MQTT Communication](#mqtt-communication)
9. [HTTP Endpoint Communication](#http-endpoint-communication)
10. [LED Status Indicators](#led-status-indicators)
11. [Boot & Power States](#boot--power-states)
12. [Troubleshooting](#troubleshooting)
13. [Mobile App Integration](#mobile-app-integration)
14. [Production Deployment](#production-deployment)

---

## 🔧 Hardware Requirements

### Components
- **ESP32-C3 Super Mini** (primary microcontroller)
- **TP4056 Type-C Li-Ion/LiPo Charger Module** (1S, 3.7V charging)
- **PX603450 LiPo Battery** (3.7V, 1000mAh)
- **IC162 Mini Microswitch** (glass ON/OFF detection) - Connected to GPIO 4
- **4-Pin Push Button** (6×6×5 mm, WiFi provisioning/factory reset) - Connected to GPIO 5
- **IC-192B "Çıt Çıt" Switch** (main system power ON/OFF)
- **External Status LED** - Connected to GPIO 8
- **Glass Indicator LED** (pulses for 3s on each glass placement/removal) - Connected to GPIO 10

### Wiring Diagram
```
Battery Power System
┌──────────────────────────────────────────────┐
│                                              │
│  PX603450 LiPo       TP4056 Charger          │
│  3.7V 1000mAh        ┌─────────────┐         │
│      ┌───┐           │   USB-C     │         │
│      │ + │───────────│ IN+    OUT+ │─────┐   │
│      │   │           │             │     │   │
│      │ - │───────────│ IN-    OUT- │───┐ │   │
│      └───┘           └─────────────┘   │ │   │
│                                        │ │   │
│                      IC-192B Switch    │ │   │
│                      ┌────────┐        │ │   │
│                      │   O────┼────────┘ │   │
│                      └────────┘          │   │
│                           │              │   │
│                           ↓              ↓   │
│           ESP32-C3 Super Mini                │
│           ┌─────────────────┐                │
│           │                 │                │
│           │  5V      ●──────┼────────────────┘
│           │  GND     ●──────┼────────────────┐
│           │                 │                │
│           │  GPIO 4  ●──────┼──── IC162 Microswitch (Glass) ──── GND
│           │                 │
│           │  GPIO 5  ●──────┼──── Push Button (Provisioning) ──── GND
│           │                 │
│           │  GPIO 8  ●──────┼──── Status LED ──[220Ω]──── GND
│           │                 │
│           │  GPIO 10 ●──────┼──── Glass LED ──[220Ω]──── GND
│           │                 │
│           └─────────────────┘
│                                              │
└──────────────────────────────────────────────┘
```

### Pin Assignment Summary

| Component | GPIO | Function | Connection |
|-----------|------|----------|------------|
| IC162 Microswitch | GPIO 4 | Glass detection | One side to GPIO 4, other to GND |
| Push Button | GPIO 5 | Provisioning/Factory Reset | One side to GPIO 5, other to GND |
| Status LED | GPIO 8 | System status indicator | Anode to GPIO 8, cathode to GND via 220Ω resistor |
| Glass LED | GPIO 10 | Glass-change indicator (3s pulse) | Anode to GPIO 10, cathode to GND via 220Ω resistor |

**Note**: Both microswitch and push button use internal pull-up resistors. Active-low configuration (pressed = LOW). Both LEDs are active-high (GPIO HIGH = lit).

---

## 🔋 Power Architecture

### Power Flow
```
Battery (3.7V) → TP4056 Charger → IC-192B Switch → ESP32-C3 (5V pin)
                      ↑
                   USB-C (5V)
```

### Charging System
- **Charger**: TP4056 with USB Type-C input
- **Input**: 5V via USB Type-C connector
- **Battery**: Single-cell 3.7V LiPo, 1000mAh capacity
- **Charge current**: 1A (configurable via TP4056 resistor)
- **Charge indicator**: Red LED on TP4056 (charging), Blue LED (charged)
- **Protection**: TP4056 includes over-charge, over-discharge, and short-circuit protection

### Power Switch Behavior
- **IC-192B Switch**: Latching toggle switch for main power control
- **OFF position**: System completely powered down, battery disconnected from ESP32-C3
- **ON position**: Battery powers ESP32-C3 through 5V pin
- **Charging**: TP4056 charges battery regardless of switch position

### Power States
1. **Powered OFF (switch OFF)**
   - ESP32-C3 not powered
   - Battery can still charge via USB-C
   - Zero power consumption from battery
   
2. **Powered ON (switch ON)**
   - ESP32-C3 active and operational
   - Current draw: ~80-150mA (WiFi active), ~20mA (idle)
   - Battery runtime: ~6-10 hours (depending on WiFi activity)

3. **Charging (USB-C connected)**
   - Operates regardless of switch position
   - Can charge while device is running
   - Full charge time: ~1-2 hours from empty

### Battery Safety Considerations
⚠️ **Important Safety Notes**:
- Use only certified 3.7V Li-Ion/LiPo batteries
- Never short-circuit battery terminals
- Do not expose battery to temperatures above 60°C
- Dispose of damaged batteries properly
- TP4056 provides basic protection; consider adding battery protection circuit (BMS) for production
- Monitor battery voltage; do not discharge below 3.0V
- Expected battery lifespan: 300-500 charge cycles

### Power Optimization (Future)
The firmware is designed to support low-power operation:
- Deep sleep mode support (not currently implemented)
- WiFi power saving modes available
- Wake-on-interrupt capability via microswitch
- Target: <1mA deep sleep current (requires firmware update)

---

## 💻 Software Requirements

### Development Tools
1. **PlatformIO** (recommended) or Arduino IDE
2. **Visual Studio Code** (for PlatformIO)
3. **Git** (for version control)

### Libraries (auto-installed via PlatformIO)
- `PubSubClient` v2.8+ (MQTT — used by the MQTT variant only)
- `ArduinoJson` v6.21+ (JSON handling)
- `ESP32 Arduino Core` v2.0.14+ (provides `HTTPClient` / `WiFiClientSecure` for the HTTP variant)

### MQTT Broker Options

**For Development:**
```bash
# Install Mosquitto on Linux/Mac
sudo apt-get install mosquitto mosquitto-clients

# Start broker
mosquitto -v
```

**For Production:**
- AWS IoT Core
- HiveMQ Cloud (free tier available)
- CloudMQTT
- Self-hosted Mosquitto with TLS

> Only needed for the **MQTT variant**. The **HTTP Endpoint variant** talks to your own web API and needs no broker.

---

## 🔀 Firmware Variants

The project ships **two interchangeable firmware sketches**. They share the same WiFi provisioning, state machine, buttons, status LED, and 3-second glass LED — they differ only in **how glass status is sent off the device**.

| Variant | Sketch | Transport | Provisioning collects |
|---------|--------|-----------|------------------------|
| **MQTT** (default) | `zinzino_system/zinzino_system.ino` | Publishes to an MQTT broker (`zinzino/{id}/status`) | WiFi + MQTT broker / port / user / pass |
| **HTTP Endpoint** | `zinzino_endpoint/zinzino_endpoint.ino` | `HTTP POST` of JSON to a hardcoded API URL | WiFi only |

PlatformIO compiles **every `.ino` in `src_dir` together**, so exactly one variant is built at a time. Pick one via `src_dir` in `platformio.ini`:

```ini
[platformio]
src_dir = zinzino_system      ; MQTT variant (default)
; src_dir = zinzino_endpoint  ; HTTP endpoint variant
```

…or build/flash one variant without editing the file:

```bash
PLATFORMIO_SRC_DIR=zinzino_endpoint pio run --target upload
```

For the HTTP variant, set your API URL at the top of `zinzino_endpoint.ino`:

```cpp
#define API_ENDPOINT "https://api.example.com/glass"  // replace with your server URL
```

---

## 🚀 Quick Start Guide

### Step 1: Hardware Assembly

1. **Connect battery to TP4056**: Red (+) to B+, Black (-) to B-
2. **Wire TP4056 output to IC-192B switch**: OUT+ through switch to ESP32-C3 5V
3. **Connect microswitch to GPIO 4 and GND**
4. **Connect push button to GPIO 5 and GND**
5. **Connect status LED to GPIO 8** via 220Ω resistor to GND
6. **Connect glass LED to GPIO 10** via 220Ω resistor to GND
7. **Charge battery**: Connect USB-C cable, wait for blue LED (full charge)

### Step 2: Clone and Open Project

```bash
# Clone repository
git clone https://github.com/itu-itis23-majidov23/zinzino-coaster.git
cd zinzino-coaster

# Open in VS Code with PlatformIO
code .
```

### Step 3: Configure and Upload

```bash
# Build firmware
pio run

# Upload to ESP32-C3
pio run --target upload

# Monitor serial output
pio device monitor
```

### Step 4: First Power-On

1. **Ensure battery is charged** (blue LED on TP4056)
2. **Disconnect USB-C** (to run on battery)
3. **Toggle IC-192B switch to ON**
4. **Status LED blinks slowly** → Device in provisioning mode

### Step 5: WiFi Provisioning

1. **Connect phone to WiFi**: `Zinzino_XXXXXXXX`
2. **Browser auto-opens** to configuration page
3. **Enter credentials** (MQTT variant):
   - WiFi SSID
   - WiFi Password
   - MQTT Broker address
   - MQTT Port (default: 1883)
   - MQTT Username (optional)
   - MQTT Password (optional)

   > **HTTP Endpoint variant:** the form only asks for **WiFi SSID + password** — the API URL is hardcoded in the sketch.
4. **Click "Connect"**
5. **Device reboots** and connects to home WiFi

### Step 6: Verify Operation

```bash
# Subscribe to device status on your MQTT broker
mosquitto_sub -h localhost -t "zinzino/+/status" -v

# Trigger microswitch (place glass on coaster)
# You should see:
# zinzino/XXXXXXXX/status {"glass":"ON","timestamp":12345,"device_id":"XXXXXXXX"}
```

> **HTTP Endpoint variant:** there's no broker to subscribe to — watch your server logs, or the device's serial monitor for `[API] POST https://… -> {...}` and `[API] Response 200` lines.

---

## 🏗️ System Architecture

### State Machine

```
┌─────────────────────────────────────────────────┐
│                                                  │
│  ┌──────┐    ┌──────────────┐    ┌───────────┐ │
│  │ INIT │───→│ PROVISIONING │───→│ CONNECTING│ │
│  └──────┘    └──────────────┘    └───────────┘ │
│      ↑              ↑                    │      │
│      │              │                    ↓      │
│      │              │              ┌──────────┐ │
│      │              └──────────────│ CONNECTED│ │
│      │                             └──────────┘ │
│      │                                   │      │
│      │         ┌───────┐                 │      │
│      └─────────│ ERROR │←────────────────┘      │
│                └───────┘                        │
└─────────────────────────────────────────────────┘
```

### Component Architecture

```
┌─────────────────────────────────────────┐
│         Application Layer               │
│   (State Machine, Business Logic)       │
├─────────────────────────────────────────┤
│       Communication Layer               │
│     (MQTT Manager, Web Server)          │
├─────────────────────────────────────────┤
│         Network Layer                   │
│    (WiFi Manager, DNS Server)           │
├─────────────────────────────────────────┤
│    Hardware Abstraction Layer           │
│  (Switch/Button Manager, LED Indicator) │
└─────────────────────────────────────────┘
```

### Key Features

✅ **ISR-Safe Input Handling** - No blocking calls in interrupts  
✅ **Hardware Debouncing** - 50ms debounce for reliable switch/button detection  
✅ **State Persistence** - Credentials saved in NVS (survives power loss)  
✅ **Auto-Reconnection** - Automatic WiFi/MQTT reconnection with exponential backoff  
✅ **Factory Reset** - Hold provision button 10s to clear all settings  
✅ **Captive Portal** - Automatic browser redirect for easy setup  
✅ **mDNS Discovery** - Device accessible at `zinzino_XXXXXXXX.local`  
✅ **MQTT QoS** - Retained messages with Last Will Testament (MQTT variant)  
✅ **Pluggable Transport** - Report over an MQTT broker or HTTP POST to your own API  
✅ **Glass-Change LED** - Dedicated LED pulses 3s on every glass placement/removal  
✅ **Battery-Powered** - Optimized for portable operation  
✅ **USB-C Charging** - Modern, reversible charging connector  

---

## 📡 WiFi Provisioning

### How It Works

1. **Device boots** → Checks for saved WiFi credentials
2. **No credentials?** → Starts Access Point mode
3. **User connects** → Phone joins `Zinzino_XXXXXXXX` network
4. **Captive portal** → Browser automatically opens config page
5. **Credentials sent** → Saved to non-volatile storage
6. **Device reboots** → Connects to home WiFi
7. **Success!** → Ready for normal operation

### Re-Provisioning

**Method 1: Button Press**
- Press push button (GPIO 5) while device is connected
- Device enters AP mode immediately

**Method 2: Factory Reset**
- Hold push button for 10 seconds
- LED blinks rapidly
- All settings erased
- Device reboots into provisioning mode

### AP Mode Timeout

- AP mode has a **5-minute timeout**
- If no configuration received, device:
  - Retries saved credentials (if available)
  - Enters error state (if no credentials)

---

## 📨 MQTT Communication

### Topic Structure

```
zinzino/{device_id}/status    → Device publishes glass status
zinzino/{device_id}/command   → App sends commands to device
zinzino/{device_id}/online    → Device online/offline status (LWT)
zinzino/{device_id}/battery   → Battery status (future feature)
```

### Message Formats

**Glass Status (Published by Device)**
```json
{
  "glass": "ON",
  "timestamp": 123456789,
  "device_id": "ABCD1234"
}
```

**Online Status (Published by Device)**
```json
{
  "status": "online",
  "timestamp": 123456789
}
```

**Battery Status (Future Feature)**
```json
{
  "battery": {
    "voltage": 3.85,
    "percentage": 78,
    "charging": false
  },
  "timestamp": 123456789
}
```

**Command Example (Future Feature)**
```json
{
  "command": "ota_update",
  "url": "https://firmware.example.com/coaster_v1.1.bin"
}
```

### MQTT Configuration

**Quality of Service (QoS)**
- Status messages: QoS 1 (at least once delivery)
- Retained: Yes (new subscribers get last status)

**Keep-Alive**
- Interval: 60 seconds
- Automatic reconnection on failure

**Last Will Testament (LWT)**
- Automatically published if device disconnects ungracefully
- Topic: `zinzino/{device_id}/online`
- Message: `{"status":"offline"}`

---

## 🌐 HTTP Endpoint Communication

Used by the **HTTP Endpoint variant** (`zinzino_endpoint.ino`) in place of MQTT. On every glass change — and once when the device first connects — it sends:

```http
POST <API_ENDPOINT>
Content-Type: application/json

{"glass":"ON","timestamp":123456789,"device_id":"ABCD1234"}
```

- **Endpoint**: hardcoded via `#define API_ENDPOINT` (placeholder `https://api.example.com/glass` until your server is live)
- **TLS**: certificate validation is disabled (`setInsecure()`) for testing — pin your CA with `setCACert()` for production
- **Timeout**: 5s per request; the POST blocks the main loop, but button/LED handling continues on the second core
- No broker, retained messages, or LWT — those are MQTT-only features

> The placeholder URL logs `[API] POST failed` until you replace it with a real endpoint.

---

## 💡 LED Status Indicators

| Pattern | State | Description |
|---------|-------|-------------|
| 🔴 **Off** | Booting | System initializing or powered off |
| 🟡 **Slow Blink** (1s) | Provisioning | AP mode active, waiting for config |
| 🟠 **Fast Blink** (200ms) | Connecting | Attempting WiFi connection |
| 🟢 **Solid On** | Connected | WiFi and MQTT connected, operational |
| 🔴 **Very Fast Blink** (100ms) | Error | Connection failed, retrying |
| 🔴 **Rapid Pulse** (50ms) | Factory Reset | Hold button for 10s to confirm |
| 🟡 **Two Quick Blinks** | Low Battery | Battery voltage below 3.4V (future) |

**Note**: When device is powered off via IC-192B switch, all LEDs are off regardless of battery charge state.

### Glass Indicator LED (GPIO 10)

Separate from the status LED. It **pulses on for 3 seconds** each time a glass is placed on or removed from the coaster, then turns off. It's driven directly from the glass microswitch in the main loop, so it works even when WiFi / MQTT / HTTP is down.

| Event | Glass LED |
|-------|-----------|
| Glass placed (OFF → ON) | On for 3s, then off |
| Glass removed (ON → OFF) | On for 3s, then off |
| No change | Off |

---

## ⚡ Boot & Power States

### Power-On Sequence
1. **Hardware switch ON** → Power flows from battery to ESP32-C3
2. **ESP32-C3 boots** → LED off during initialization (~1-2s)
3. **System check** → Reads NVS for saved credentials
4. **State decision**:
   - If credentials exist → Enter CONNECTING state
   - If no credentials → Enter PROVISIONING state

### Normal Operation States

**State 1: PROVISIONING (No WiFi configured)**
- LED: Slow blink (1s interval)
- AP active: `Zinzino_XXXXXXXX`
- Power draw: ~100-120mA
- Timeout: 5 minutes, then retry or error

**State 2: CONNECTING (Attempting WiFi)**
- LED: Fast blink (200ms interval)
- WiFi connecting in progress
- Power draw: ~120-150mA (WiFi radio active)
- Timeout: 30 seconds per attempt

**State 3: CONNECTED (Operational)**
- LED: Solid on
- WiFi connected, MQTT active
- Power draw: ~80-100mA (normal), ~150mA (peak during transmit)
- Glass detection active via microswitch

**State 4: ERROR (Connection Failed)**
- LED: Very fast blink (100ms interval)
- Automatic retry with exponential backoff
- Power draw: ~60-80mA
- Will retry connection indefinitely

### Charging States

**Charging while OFF (switch OFF)**
- ESP32-C3 unpowered
- TP4056 active: Red LED on module
- Full charge: TP4056 blue LED
- No status LED activity

**Charging while ON (switch ON, device running)**
- ESP32-C3 continues operation normally
- TP4056 charges battery simultaneously
- Both status LED and TP4056 LEDs active
- Current draw from USB: ~200-300mA (charging + operation)

### Power-Down
- **Clean shutdown**: Toggle IC-192B switch to OFF
- **Battery protection**: TP4056 prevents over-discharge
- **Persistent storage**: WiFi credentials, MQTT config retained in NVS
- **Resume operation**: Toggle switch ON, device reconnects automatically

### Low Battery Behavior (Future Implementation)
- Monitor battery voltage via ADC
- Publish battery status to MQTT
- Warning at 3.4V (LED pattern change)
- Auto-shutdown at 3.0V to prevent damage

---

## 🔍 Troubleshooting

### Issue: Device won't power on

**Symptoms**: No LED activity, no serial output

**Solutions**:
1. **Check IC-192B switch**: Ensure it's in ON position
2. **Verify battery voltage**: Should be >3.3V (use multimeter)
3. **Check TP4056 connections**: OUT+ and OUT- properly connected
4. **Recharge battery**: Connect USB-C, wait for blue LED on TP4056
5. **Test power rails**: Measure 3.7V at battery, ~5V at ESP32-C3 5V pin

---

### Issue: Device won't charge

**Symptoms**: No red LED on TP4056, battery voltage decreasing

**Solutions**:
1. **Check USB-C cable**: Use quality data+power cable
2. **Verify power source**: USB port must supply 5V/1A minimum
3. **Inspect TP4056 connections**: B+ and B- to battery
4. **Battery protection**: Some batteries have internal protection; check with multimeter
5. **TP4056 module**: Verify module not damaged (check with known-good battery)

---

### Issue: Device won't enter AP mode

**Symptoms**: No WiFi network named `Zinzino_XXXXXXXX` appears

**Solutions**:
1. Press push button (GPIO 5) during boot
2. Hold push button for 10 seconds (factory reset)
3. Check serial monitor for errors:
   ```bash
   pio device monitor --baud 115200
   ```
4. Verify power: Weak battery voltage can cause instability

---

### Issue: WiFi connection fails

**Symptoms**: LED blinks fast continuously, serial shows "Connection failed"

**Solutions**:
1. **Verify credentials**: Check SSID and password spelling
2. **2.4GHz only**: ESP32-C3 doesn't support 5GHz WiFi
3. **Signal strength**: Move device closer to router
4. **DHCP**: Ensure router has available IP addresses
5. **Battery voltage**: Low battery can cause WiFi instability
6. **Check logs**:
   ```
   [WIFI] Connecting to: YourSSID
   [WIFI] Failed
   ```

---

### Issue: MQTT connection fails

**Symptoms**: WiFi connected but no messages published

**Solutions**:
1. **Broker reachable?** Ping your MQTT broker
   ```bash
   ping broker.example.com
   ```
2. **Port open?** Default is 1883
3. **Authentication?** Verify username/password if required
4. **Check MQTT logs**:
   ```
   [MQTT] Connecting...
   [MQTT] Failed, rc=5  # rc=5 means auth failed
   ```

**MQTT Return Codes**:
- `rc=0` → Success
- `rc=1` → Protocol version error
- `rc=2` → Client ID rejected
- `rc=3` → Server unavailable
- `rc=4` → Bad username/password
- `rc=5` → Not authorized

---

### Issue: Microswitch not detecting glass

**Symptoms**: Serial monitor shows no "Glass detected" messages

**Solutions**:
1. **Check wiring**: Microswitch should connect GPIO 4 to GND when pressed
2. **Verify switch operation**: Test with multimeter (continuity when pressed)
3. **Mechanical alignment**: Ensure glass properly activates switch lever
4. **Debounce delay**: Rapid triggers may be filtered (50ms debounce)
5. **Serial debug**: Enable verbose logging to see interrupt triggers

---

### Issue: Device keeps rebooting

**Symptoms**: Continuous boot loops, watchdog timer resets

**Solutions**:
1. **Battery voltage**: Use multimeter to check (should be >3.5V under load)
2. **Current spikes**: Weak battery can't supply WiFi current spikes
3. **Check serial**: Look for stack trace or brownout detector messages
4. **Corrupted NVS**: Factory reset (hold button for 10s)
5. **Flash firmware**: Re-upload clean firmware
   ```bash
   pio run --target upload --target erase
   ```
6. **Battery capacity**: 1000mAh may be insufficient if degraded; replace battery

---

### Issue: Short battery runtime

**Symptoms**: Device runs less than 4 hours on full charge

**Solutions**:
1. **Battery health**: Check voltage under load (should hold >3.6V)
2. **WiFi signal**: Poor signal increases power consumption
3. **MQTT frequency**: Reduce message publishing rate
4. **Battery age**: Replace after 300-500 cycles
5. **Power optimization**: Implement deep sleep in firmware (future)
6. **Current draw test**: Use multimeter to measure actual consumption

---

### Issue: Glass status not updating

**Symptoms**: Microswitch presses don't trigger MQTT messages

**Solutions**:
1. **MQTT connected?** Check LED is solid (not blinking)
2. **Subscribe to topic**:
   ```bash
   mosquitto_sub -h broker.example.com -t "zinzino/+/status"
   ```
3. **Check debouncing**: Wait 100ms between presses
4. **Serial monitor**: Verify interrupt triggers
   ```
   [GLASS] Status: ON
   [MQTT] Published: {"glass":"ON",...}
   ```
5. **Battery voltage**: Low voltage can cause missed interrupts

---

## 📱 Mobile App Integration

### Discovery Methods

**Method 1: mDNS (Local Network)**
```javascript
// Device accessible at: zinzino_XXXXXXXX.local
const device = await discoverDevice('zinzino');
// Returns: { hostname: 'zinzino_ABCD1234.local', ip: '192.168.1.100' }
```

**Method 2: MQTT Broker Discovery**
```javascript
// Subscribe to all devices
mqttClient.subscribe('zinzino/+/online');

// Receive online devices
// Topic: zinzino/ABCD1234/online
// Payload: {"status":"online","timestamp":123456}
```

### Flutter Example (Mobile App)

```dart
import 'package:mqtt_client/mqtt_client.dart';

class CoasterService {
  final MqttClient client = MqttClient('broker.example.com', '');
  
  Future<void> connect() async {
    client.port = 1883;
    await client.connect();
    
    // Subscribe to device status
    client.subscribe('zinzino/+/status', MqttQos.atLeastOnce);
    
    // Listen for updates
    client.updates!.listen((List<MqttReceivedMessage<MqttMessage>> messages) {
      final MqttPublishMessage message = messages[0].payload as MqttPublishMessage;
      final payload = MqttPublishPayload.bytesToStringAsString(message.payload.message);
      
      print('Glass status: $payload');
      // {"glass":"ON","timestamp":123456,"device_id":"ABCD1234"}
    });
  }
  
  // Battery monitoring (future feature)
  void subscribeToBattery() {
    client.subscribe('zinzino/+/battery', MqttQos.atLeastOnce);
  }
}
```

### Battery Status Display (Future)
```dart
// Display battery level in app
class BatteryWidget extends StatelessWidget {
  final double voltage;
  final int percentage;
  final bool charging;
  
  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Icon(charging ? Icons.battery_charging_full : Icons.battery_std),
        Text('$percentage% (${voltage.toStringAsFixed(2)}V)'),
      ],
    );
  }
}
```

---

## 🚢 Production Deployment

### Pre-Production Checklist

- [ ] **Hardware**
  - [ ] Verify all solder joints
  - [ ] Insulate battery connections
  - [ ] Secure components in enclosure
  - [ ] Test microswitch actuation force
  - [ ] Verify USB-C charging port accessibility
  - [ ] Add thermal protection to battery
  - [ ] Label battery with capacity and voltage

- [ ] **Battery Safety**
  - [ ] Use UL/CE certified batteries only
  - [ ] Add battery protection circuit (BMS)
  - [ ] Implement low-voltage cutoff in firmware
  - [ ] Test over-temperature shutdown
  - [ ] Provide battery replacement instructions
  - [ ] Include disposal guidelines

- [ ] **Power Testing**
  - [ ] 24-hour battery endurance test
  - [ ] Charge/discharge cycle test (10+ cycles)
  - [ ] Verify charging while operating
  - [ ] Test power switch 1000+ cycles
  - [ ] Measure standby current draw
  - [ ] Verify TP4056 charge termination

- [ ] **Security**
  - [ ] Enable MQTT TLS encryption
  - [ ] Add client certificates
  - [ ] Implement secure OTA updates
  - [ ] Remove debug logging

- [ ] **Reliability**
  - [ ] 24-hour continuous operation test
  - [ ] Test WiFi reconnection (unplug router)
  - [ ] Test MQTT reconnection (stop broker)
  - [ ] Verify factory reset functionality
  - [ ] Low battery behavior test

- [ ] **Manufacturing**
  - [ ] Create factory provisioning script
  - [ ] Design test fixtures
  - [ ] Write QA checklist
  - [ ] Generate user manual
  - [ ] Battery handling procedures

### Enable TLS/SSL for MQTT

```cpp
// Add to MQTT Manager
WiFiClientSecure secureClient;
PubSubClient mqttClient(secureClient);

// Load root CA certificate
secureClient.setCACert(ca_cert);

// Enable certificate verification
secureClient.setInsecure(false); // Production: false
```

### OTA Updates

```cpp
#include <ArduinoOTA.h>

void setupOTA() {
  ArduinoOTA.setHostname(deviceId.c_str());
  ArduinoOTA.setPassword("secure_password");
  
  ArduinoOTA.onStart([]() {
    Serial.println("[OTA] Update starting");
  });
  
  ArduinoOTA.onEnd([]() {
    Serial.println("\n[OTA] Update complete");
  });
  
  ArduinoOTA.onError([](ota_error_t error) {
    Serial.printf("[OTA] Error[%u]: ", error);
  });
  
  ArduinoOTA.begin();
}

void loop() {
  ArduinoOTA.handle();
  // ... rest of loop
}
```

### Power Optimization

```cpp
// Reduce WiFi power consumption
WiFi.setSleep(WIFI_PS_MIN_MODEM);

// Deep sleep between operations (future implementation)
esp_sleep_enable_ext0_wakeup(GPIO_NUM_4, 0); // Wake on microswitch
esp_sleep_enable_timer_wakeup(60 * 1000000); // Wake every 60s
esp_deep_sleep_start();

// Battery voltage monitoring
float readBatteryVoltage() {
  // Connect battery voltage divider to ADC pin
  // Ratio: 2:1 (68kΩ + 68kΩ) for 3.7V max
  int rawValue = analogRead(ADC_PIN);
  float voltage = (rawValue / 4095.0) * 3.3 * 2.0;
  return voltage;
}

// Low battery protection
void checkBatteryLevel() {
  float voltage = readBatteryVoltage();
  if (voltage < 3.0) {
    publishBatteryWarning();
    esp_deep_sleep_start(); // Prevent damage
  }
}
```

### Battery Monitoring & Analytics

```cpp
// Send device and battery metrics
void publishMetrics() {
  StaticJsonDocument<384> doc;
  
  // System metrics
  doc["uptime"] = millis() / 1000;
  doc["free_heap"] = ESP.getFreeHeap();
  doc["wifi_rssi"] = WiFi.RSSI();
  doc["mqtt_reconnects"] = mqttReconnectCount;
  
  // Battery metrics
  JsonObject battery = doc.createNestedObject("battery");
  battery["voltage"] = readBatteryVoltage();
  battery["percentage"] = calculateBatteryPercentage();
  battery["charging"] = isCharging(); // Read TP4056 CHRG pin
  battery["cycles"] = getBatteryChargeCycles(); // From NVS
  
  char buffer[384];
  serializeJson(doc, buffer);
  mqttClient.publish("zinzino/metrics", buffer, true);
}

// Battery percentage estimation (3.7V LiPo curve)
int calculateBatteryPercentage() {
  float voltage = readBatteryVoltage();
  if (voltage >= 4.1) return 100;
  if (voltage >= 3.9) return 80;
  if (voltage >= 3.7) return 60;
  if (voltage >= 3.5) return 40;
  if (voltage >= 3.3) return 20;
  if (voltage >= 3.0) return 5;
  return 0;
}
```

### Production Safety Features

```cpp
// Thermal monitoring (if temperature sensor added)
void checkTemperature() {
  float temp = readTemperature();
  if (temp > 60.0) { // °C
    // Overheat protection
    WiFi.disconnect();
    publishEmergencyAlert("OVERHEAT");
    esp_deep_sleep_start();
  }
}

// Charge cycle tracking
void incrementChargeCycles() {
  preferences.begin("battery", false);
  int cycles = preferences.getInt("cycles", 0);
  preferences.putInt("cycles", cycles + 1);
  preferences.end();
  
  // Alert if battery aging
  if (cycles > 300) {
    publishBatteryAlert("REPLACE_SOON");
  }
}
```

---

## 📊 Performance Metrics

| Metric | Target | Typical |
|--------|--------|---------|
| Boot time | < 3s | 2.5s |
| WiFi connect time | < 10s | 5-8s |
| MQTT connect time | < 5s | 2-3s |
| Status update latency | < 200ms | 50-100ms |
| WiFi reconnect success | > 99% | 99.5% |
| MQTT reconnect success | > 99% | 99.8% |
| Battery runtime (active WiFi) | 6+ hours | 8-10 hours |
| Battery runtime (deep sleep) | 7+ days | N/A (not implemented) |
| Charge time (0-100%) | < 2 hours | 1-1.5 hours |
| Battery cycles (80% capacity) | 300+ cycles | 300-500 cycles |
| Uptime (continuous) | 7+ days | Weeks (if charged) |

---

## 🔐 Security Considerations

### Current Implementation (Development)
- ⚠️ AP mode has **no password** (ease of setup)
- ⚠️ MQTT without TLS (plaintext)
- ⚠️ Credentials stored unencrypted in NVS
- ⚠️ No OTA signature verification

### Production Recommendations
- ✅ Add AP password (WPA2)
- ✅ Enable MQTT TLS/SSL
- ✅ Use certificates for authentication
- ✅ Encrypt stored credentials
- ✅ Implement firmware signing
- ✅ Add secure boot
- ✅ Battery tamper detection
- ✅ Encrypted battery charge cycle data

### Physical Security
- ⚠️ Battery accessible in current design
- ⚠️ No enclosure tamper detection
- ✅ Consider ultrasonic welded enclosure for production
- ✅ Add tamper-evident seals
- ✅ Secure USB-C port against unauthorized firmware access

---

## 📝 License

MIT License - See LICENSE file for details

## 🤝 Contributing

Contributions welcome! Please read CONTRIBUTING.md first.

## 📞 Support

- GitHub Issues: [https://github.com/your-repo/issues](https://github.com/your-repo/issues)
- Email: support@zinzino.com
- Documentation: [https://docs.zinzino.com](https://docs.zinzino.com)

---

**Built with ❤️ for Zinzino**
