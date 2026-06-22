// ============================================================================
// Smart Coaster - Complete Production Firmware for ESP32-C3
// Zinzino Project - zinzino_system.ino
// ============================================================================

#include <WiFi.h>
#include <WebServer.h>
#include <DNSServer.h>
#include <PubSubClient.h>
#include <Preferences.h>
#include <ArduinoJson.h>
#include <ESPmDNS.h>

// ============================================================================
// CONFIGURATION
// ============================================================================

#define BUTTON_GLASS_PIN 4
#define BUTTON_PROVISION_PIN 5
#define LED_STATUS_PIN 8
#define LED_GLASS_PIN 10  // External LED: pulses 3s on each glass change

#define DEBOUNCE_DELAY 50
#define FACTORY_RESET_HOLD_TIME 10000
#define AP_TIMEOUT 300000
#define WIFI_CONNECT_TIMEOUT 10000
#define WIFI_RETRY_DELAY 5000

#define MQTT_PORT 1883
#define MQTT_KEEPALIVE 60
#define MQTT_RECONNECT_DELAY 5000
#define MQTT_PUBLISH_COOLDOWN 100

#define DNS_PORT 53

// ============================================================================
// GLOBAL OBJECTS
// ============================================================================

Preferences preferences;
WebServer webServer(80);
DNSServer dnsServer;
WiFiClient wifiClient;
PubSubClient mqttClient(wifiClient);

String deviceId;
String apSSID;

// FreeRTOS Task Handle
TaskHandle_t buttonTaskHandle = NULL;

enum SystemState {
  STATE_INIT,
  STATE_PROVISIONING,
  STATE_CONNECTING,
  STATE_CONNECTED,
  STATE_ERROR
};

SystemState currentState = STATE_INIT;
SystemState previousState = STATE_INIT;

// Flags set by the Core 0 button task and consumed by the main loop on Core 1.
// volatile so the cross-core writes are observed; both are single-writer
// (Core 0) / single-reader (Core 1), which keeps them safe without a lock.
volatile bool factoryResetRequested = false;
volatile bool provisionRequested = false;

// ============================================================================
// BUTTON MANAGER
// ============================================================================

class ButtonManager {
private:
  struct Button {
    uint8_t pin;
    volatile bool stateChanged;
    bool currentState;
    bool lastStableState;
    unsigned long lastDebounceTime;
    unsigned long pressStartTime;
    const unsigned long debounceDelay;

    Button(uint8_t p, unsigned long db)
      : pin(p), stateChanged(false), currentState(true), lastStableState(true),
        lastDebounceTime(0), pressStartTime(0), debounceDelay(db) {}
  };

  Button glassDetector;
  Button provisionButton;

  static ButtonManager* instance;

  static void IRAM_ATTR glassISR() {
    if (instance) instance->glassDetector.stateChanged = true;
  }
  // The provision button is polled by the Core 0 task, so it needs no ISR.

  bool processButton(Button& btn, bool& state) {
    if (!btn.stateChanged) return false;

    bool reading = digitalRead(btn.pin) == LOW;
    unsigned long now = millis();

    if (reading != btn.currentState) {
      btn.lastDebounceTime = now;
      btn.currentState = reading;
    }

    if ((now - btn.lastDebounceTime) > btn.debounceDelay) {
      if (btn.currentState != btn.lastStableState) {
        btn.lastStableState = btn.currentState;
        state = btn.lastStableState;
        btn.stateChanged = false;

        if (state) btn.pressStartTime = now;
        return true;
      }
    }
    return false;
  }

public:
  ButtonManager()
    : glassDetector(BUTTON_GLASS_PIN, DEBOUNCE_DELAY),
      provisionButton(BUTTON_PROVISION_PIN, DEBOUNCE_DELAY) {}

  void init() {
    instance = this;
    pinMode(glassDetector.pin, INPUT_PULLUP);
    pinMode(provisionButton.pin, INPUT_PULLUP);
    attachInterrupt(digitalPinToInterrupt(glassDetector.pin), glassISR, CHANGE);
    Serial.println("[BTN] Initialized");
  }

  bool checkGlassStatus(bool& glassPresent) {
    return processButton(glassDetector, glassPresent);
  }

  // Sole owner of provisionButton state, polled from the Core 0 task so the
  // main loop never touches it concurrently. Detects a short press
  // (re-provision request) and a 10s hold (factory reset).
  void monitorProvisionButton() {
    bool reading = digitalRead(provisionButton.pin) == LOW;
    unsigned long now = millis();

    // Update current state
    if (reading != provisionButton.currentState) {
      provisionButton.lastDebounceTime = now;
      provisionButton.currentState = reading;
    }

    // Check if debounced
    if ((now - provisionButton.lastDebounceTime) > provisionButton.debounceDelay) {
      if (provisionButton.currentState != provisionButton.lastStableState) {
        provisionButton.lastStableState = provisionButton.currentState;
        
        if (provisionButton.lastStableState) {
          // Button pressed
          provisionButton.pressStartTime = now;
          Serial.println("[BTN] Provision button pressed - hold for 10s to factory reset");
        } else {
          // Button released
          if (provisionButton.pressStartTime > 0) {
            unsigned long holdTime = now - provisionButton.pressStartTime;
            Serial.println("[BTN] Provision button released (held for " + String(holdTime) + "ms)");
            // A short press (not a factory-reset hold) requests (re-)provisioning
            if (holdTime < FACTORY_RESET_HOLD_TIME) {
              provisionRequested = true;
            }
            provisionButton.pressStartTime = 0;
          }
        }
      }
    }

    // Check if CURRENTLY held for factory reset duration
    if (provisionButton.lastStableState && provisionButton.pressStartTime > 0) {
      unsigned long holdTime = now - provisionButton.pressStartTime;
      
      // Show progress every second
      static unsigned long lastProgressReport = 0;
      if (holdTime >= 1000 && (now - lastProgressReport) >= 1000) {
        Serial.println("[BTN] Holding... " + String(holdTime / 1000) + "s / 10s");
        lastProgressReport = now;
      }
      
      // Trigger factory reset when threshold reached
      if (holdTime >= FACTORY_RESET_HOLD_TIME && !factoryResetRequested) {
        Serial.println("[BTN] *** FACTORY RESET TRIGGERED *** Hold time: " + String(holdTime) + "ms");
        factoryResetRequested = true;
        provisionButton.pressStartTime = 0; // Prevent multiple triggers
      }
    }
  }
};

ButtonManager* ButtonManager::instance = nullptr;
ButtonManager buttonManager;

// ============================================================================
// BUTTON MONITORING TASK (Runs on separate core)
// ============================================================================

void buttonMonitorTask(void* parameter) {
  Serial.println("[TASK] Button monitor started on core " + String(xPortGetCoreID()));
  
  while (true) {
    // Own and debounce the provision button (short press + factory-reset hold)
    buttonManager.monitorProvisionButton();

    // Check every 10ms for responsive button detection
    vTaskDelay(10 / portTICK_PERIOD_MS);
  }
}

// ============================================================================
// LED INDICATOR
// ============================================================================

class LEDIndicator {
private:
  uint8_t pin;
  unsigned long lastBlink;
  bool state;
  int blinkPattern;

public:
  LEDIndicator(uint8_t p) : pin(p), lastBlink(0), state(false), blinkPattern(0) {}

  void init() {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);
  }

  void setPattern(int pattern) {
    blinkPattern = pattern;
  }

  void update() {
    unsigned long now = millis();
    unsigned long interval = 1000;

    switch (blinkPattern) {
      case 0:
        digitalWrite(pin, LOW);
        return;
      case 1: interval = 1000; break;  // Slow - Provisioning
      case 2: interval = 200; break;   // Fast - Connecting
      case 3:
        digitalWrite(pin, HIGH);
        return;                        // Solid - Connected
      case 4: interval = 100; break;   // Very fast - Error
      case 5: interval = 50; break;    // Rapid - Factory Reset
    }

    if (now - lastBlink > interval) {
      state = !state;
      digitalWrite(pin, state);
      lastBlink = now;
    }
  }
};

LEDIndicator statusLED(LED_STATUS_PIN);

// ============================================================================
// CONFIG MANAGER
// ============================================================================

class ConfigManager {
private:
  const char* NAMESPACE = "zinzino";

public:
  struct Config {
    String wifiSSID, wifiPassword, mqttBroker, mqttUser, mqttPassword;
    uint16_t mqttPort;
    bool configured;
  } config;

  void init() {
    preferences.begin(NAMESPACE, false);
    config.wifiSSID = preferences.getString("ssid", "");
    config.wifiPassword = preferences.getString("pass", "");
    config.mqttBroker = preferences.getString("broker", "");
    config.mqttPort = preferences.getUInt("port", MQTT_PORT);
    config.mqttUser = preferences.getString("mqttUser", "");
    config.mqttPassword = preferences.getString("mqttPass", "");
    config.configured = preferences.getBool("configured", false);
    Serial.println("[CFG] Loaded - SSID: " + config.wifiSSID);
  }

  void save() {
    preferences.putString("ssid", config.wifiSSID);
    preferences.putString("pass", config.wifiPassword);
    preferences.putString("broker", config.mqttBroker);
    preferences.putUInt("port", config.mqttPort);
    preferences.putString("mqttUser", config.mqttUser);
    preferences.putString("mqttPass", config.mqttPassword);
    preferences.putBool("configured", true);
    Serial.println("[CFG] Saved");
  }

  void clear() {
    preferences.clear();
    config = Config();
    Serial.println("[CFG] Cleared (factory reset)");
  }

  bool isConfigured() {
    return config.configured && config.wifiSSID.length() > 0 && config.mqttBroker.length() > 0;
  }
};

ConfigManager configManager;

// ============================================================================
// WIFI MANAGER
// ============================================================================

class WiFiManager {
private:
  bool apMode;
  unsigned long apStartTime, lastConnectAttempt;
  int connectRetries;

public:
  WiFiManager() : apMode(false), apStartTime(0), lastConnectAttempt(0), connectRetries(0) {}

  void startAccessPoint() {
    WiFi.mode(WIFI_AP);
    WiFi.softAP(apSSID.c_str());
    IPAddress IP = WiFi.softAPIP();
    dnsServer.start(DNS_PORT, "*", IP);
    apMode = true;
    apStartTime = millis();
    statusLED.setPattern(1);
    Serial.println("[WIFI] AP: " + apSSID + " IP: " + IP.toString());
  }

  void stopAccessPoint() {
    dnsServer.stop();
    WiFi.softAPdisconnect(true);
    apMode = false;
    Serial.println("[WIFI] AP Stopped");
  }

  bool connectToWiFi(const String& ssid, const String& password) {
    Serial.println("[WIFI] Connecting to: " + ssid);
    WiFi.mode(WIFI_STA);
    WiFi.begin(ssid.c_str(), password.c_str());

    unsigned long start = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - start < WIFI_CONNECT_TIMEOUT) {
      delay(100);
      statusLED.update();
      
      // Check for factory reset even during WiFi connection
      if (factoryResetRequested) {
        Serial.println("[WIFI] Factory reset requested during connection");
        return false;
      }
    }

    if (WiFi.status() == WL_CONNECTED) {
      Serial.println("[WIFI] Connected! IP: " + WiFi.localIP().toString());
      statusLED.setPattern(3);
      connectRetries = 0;
      return true;
    }

    Serial.println("[WIFI] Failed");
    connectRetries++;
    lastConnectAttempt = millis();
    return false;
  }

  bool isConnected() { return WiFi.status() == WL_CONNECTED; }
  bool isAPMode() { return apMode; }
  bool isAPTimeout() { return apMode && (millis() - apStartTime > AP_TIMEOUT); }
  bool canRetryConnection() { return millis() - lastConnectAttempt > WIFI_RETRY_DELAY; }
  int getRetryCount() { return connectRetries; }

  // Start a fresh connection cycle (call when entering CONNECTING) so a new
  // attempt — e.g. after re-provisioning — isn't blocked by old failures.
  void resetRetries() {
    connectRetries = 0;
    lastConnectAttempt = 0;
  }

  void update() {
    if (apMode) dnsServer.processNextRequest();
  }
};

WiFiManager wifiManager;

// ============================================================================
// MQTT MANAGER
// ============================================================================

class MQTTManager {
private:
  String statusTopic, commandTopic, onlineTopic;
  bool lastGlassState;
  unsigned long lastPublish, lastReconnectAttempt;

public:
  MQTTManager() : lastGlassState(false), lastPublish(0), lastReconnectAttempt(0) {}

  void init() {
    statusTopic = "zinzino/" + deviceId + "/status";
    commandTopic = "zinzino/" + deviceId + "/command";
    onlineTopic = "zinzino/" + deviceId + "/online";
    mqttClient.setServer(configManager.config.mqttBroker.c_str(), configManager.config.mqttPort);
    mqttClient.setKeepAlive(MQTT_KEEPALIVE);
    Serial.println("[MQTT] Init - Topic: " + statusTopic);
  }

  bool connect() {
    if (mqttClient.connected()) return true;
    if (millis() - lastReconnectAttempt < MQTT_RECONNECT_DELAY) return false;

    lastReconnectAttempt = millis();
    Serial.println("[MQTT] Connecting...");

    String clientId = "Zinzino_" + deviceId;
    String lwt = "{\"status\":\"offline\"}";

    bool connected = (configManager.config.mqttUser.length() > 0)
                         ? mqttClient.connect(clientId.c_str(),
                                              configManager.config.mqttUser.c_str(),
                                              configManager.config.mqttPassword.c_str(),
                                              onlineTopic.c_str(), 1, true, lwt.c_str())
                         : mqttClient.connect(clientId.c_str(), onlineTopic.c_str(), 1, true, lwt.c_str());

    if (connected) {
      Serial.println("[MQTT] Connected!");
      publishOnlineStatus(true);
      mqttClient.subscribe(commandTopic.c_str());
    } else {
      Serial.println("[MQTT] Failed, rc=" + String(mqttClient.state()));
    }
    return connected;
  }

  void publishGlassStatus(bool glassPresent) {
    if (!mqttClient.connected()) return;

    unsigned long now = millis();
    if (glassPresent == lastGlassState && (now - lastPublish) < MQTT_PUBLISH_COOLDOWN) return;

    StaticJsonDocument<128> doc;
    doc["glass"] = glassPresent ? "ON" : "OFF";
    doc["timestamp"] = now;
    doc["device_id"] = deviceId;

    char buffer[128];
    serializeJson(doc, buffer);

    if (mqttClient.publish(statusTopic.c_str(), buffer, true)) {
      lastGlassState = glassPresent;
      lastPublish = now;
      Serial.println("[MQTT] Published: " + String(buffer));
    }
  }

  void publishOnlineStatus(bool online) {
    StaticJsonDocument<64> doc;
    doc["status"] = online ? "online" : "offline";
    doc["timestamp"] = millis();
    char buffer[64];
    serializeJson(doc, buffer);
    mqttClient.publish(onlineTopic.c_str(), buffer, true);
  }

  void update() {
    if (mqttClient.connected()) mqttClient.loop();
  }

  bool isConnected() { return mqttClient.connected(); }
};

MQTTManager mqttManager;

// ============================================================================
// WEB SERVER SETUP
// ============================================================================

void setupWebServer() {
  webServer.onNotFound([]() {
    webServer.sendHeader("Location", "http://192.168.4.1/", true);
    webServer.send(302, "text/plain", "");
  });

  webServer.on("/", HTTP_GET, []() {
    String html = "<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>*{margin:0;padding:0;box-sizing:border-box}body{font-family:Arial,sans-serif;background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);min-height:100vh;display:flex;align-items:center;justify-content:center;padding:20px}.container{background:white;border-radius:20px;padding:40px;max-width:400px;width:100%;box-shadow:0 20px 60px rgba(0,0,0,.3)}.logo{text-align:center;margin-bottom:30px;font-size:48px}.title{text-align:center;color:#333;margin-bottom:10px;font-size:24px}.subtitle{text-align:center;color:#666;margin-bottom:30px;font-size:14px}.device-id{background:#f0f0f0;padding:10px;border-radius:8px;text-align:center;margin-bottom:30px;font-size:12px;color:#666}.form-group{margin-bottom:20px}label{display:block;margin-bottom:8px;color:#333;font-weight:500;font-size:14px}input{width:100%;padding:12px;border:2px solid #e0e0e0;border-radius:8px;font-size:14px;transition:border-color .3s}input:focus{outline:none;border-color:#667eea}.btn{width:100%;padding:14px;background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);color:white;border:none;border-radius:8px;font-size:16px;font-weight:600;cursor:pointer;transition:transform .2s}.btn:hover{transform:translateY(-2px)}.btn:active{transform:translateY(0)}.status{margin-top:20px;padding:12px;border-radius:8px;text-align:center;font-size:14px;display:none}.status.success{background:#d4edda;color:#155724;display:block}.status.error{background:#f8d7da;color:#721c24;display:block}</style></head><body><div class='container'><div class='logo'>🥤</div><h1 class='title'>Zinzino Coaster</h1><p class='subtitle'>Configure your smart coaster</p><div class='device-id'>Device ID: " + deviceId + "</div><form id='configForm'><div class='form-group'><label>WiFi Network</label><input type='text' name='ssid' required placeholder='Enter WiFi SSID'></div><div class='form-group'><label>WiFi Password</label><input type='password' name='password' required placeholder='Enter WiFi password'></div><div class='form-group'><label>MQTT Broker</label><input type='text' name='broker' required placeholder='mqtt.example.com'></div><div class='form-group'><label>MQTT Port</label><input type='number' name='port' value='1883' required></div><div class='form-group'><label>MQTT Username (optional)</label><input type='text' name='mqttUser' placeholder='Leave blank if not required'></div><div class='form-group'><label>MQTT Password (optional)</label><input type='password' name='mqttPass' placeholder='Leave blank if not required'></div><button type='submit' class='btn'>Connect</button></form><div id='status' class='status'></div></div><script>document.getElementById('configForm').addEventListener('submit',async function(e){e.preventDefault();const btn=e.target.querySelector('.btn');const status=document.getElementById('status');btn.disabled=true;btn.textContent='Connecting...';const formData={ssid:e.target.ssid.value,password:e.target.password.value,broker:e.target.broker.value,port:parseInt(e.target.port.value),mqttUser:e.target.mqttUser.value,mqttPass:e.target.mqttPass.value};try{const response=await fetch('/config',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(formData)});const result=await response.json();if(result.success){status.className='status success';status.textContent='✓ Configuration saved! Device is connecting...';setTimeout(()=>{window.location.reload()},3000)}else{status.className='status error';status.textContent='✗ '+result.message;btn.disabled=false;btn.textContent='Connect'}}catch(error){status.className='status error';status.textContent='✗ Connection failed. Please try again.';btn.disabled=false;btn.textContent='Connect'}});</script></body></html>";
    webServer.send(200, "text/html", html);
  });

  webServer.on("/config", HTTP_POST, []() {
    String body = webServer.arg("plain");
    StaticJsonDocument<512> doc;

    if (deserializeJson(doc, body)) {
      webServer.send(400, "application/json", "{\"success\":false,\"message\":\"Invalid JSON\"}");
      return;
    }

    configManager.config.wifiSSID = doc["ssid"].as<String>();
    configManager.config.wifiPassword = doc["password"].as<String>();
    configManager.config.mqttBroker = doc["broker"].as<String>();
    configManager.config.mqttPort = doc["port"];
    configManager.config.mqttUser = doc["mqttUser"].as<String>();
    configManager.config.mqttPassword = doc["mqttPass"].as<String>();
    configManager.save();

    webServer.send(200, "application/json", "{\"success\":true,\"message\":\"Configuration saved\"}");
    Serial.println("[WEB] Config received");

    delay(1000);
    currentState = STATE_CONNECTING;
  });

  webServer.begin();
  Serial.println("[WEB] Started");
}

// ============================================================================
// HELPER FUNCTIONS
// ============================================================================

void checkFactoryReset() {
  if (factoryResetRequested) {
    Serial.println("\n========================================");
    Serial.println("   FACTORY RESET IN PROGRESS");
    Serial.println("========================================\n");
    
    statusLED.setPattern(5);
    
    // Stop all services
    Serial.println("[FACTORY RESET] Stopping WiFi...");
    if (wifiManager.isAPMode()) {
      wifiManager.stopAccessPoint();
    }
    WiFi.disconnect(true);
    WiFi.mode(WIFI_OFF);
    
    // Visual feedback - rapid blinking
    Serial.println("[FACTORY RESET] Clearing configuration...");
    for (int i = 0; i < 20; i++) {
      statusLED.update();
      delay(100);
    }
    
    configManager.clear();
    
    Serial.println("[FACTORY RESET] Configuration cleared!");
    Serial.println("[FACTORY RESET] Restarting device...\n");
    delay(1000);
    ESP.restart();
  }
}

// ============================================================================
// STATE HANDLERS
// ============================================================================

void handleStateInit() {
  if (previousState != currentState) {
    Serial.println("[STATE] INIT");
    previousState = currentState;
    statusLED.setPattern(2);
  }

  checkFactoryReset();

  configManager.init();

  if (provisionRequested) {
    provisionRequested = false;
    currentState = STATE_PROVISIONING;
    return;
  }

  currentState = configManager.isConfigured() ? STATE_CONNECTING : STATE_PROVISIONING;
}

void handleStateProvisioning() {
  if (previousState != currentState) {
    Serial.println("[STATE] PROVISIONING");
    previousState = currentState;
    wifiManager.startAccessPoint();
    setupWebServer();
  }

  checkFactoryReset();

  wifiManager.update();
  webServer.handleClient();

  if (wifiManager.isAPTimeout()) {
    Serial.println("[STATE] AP timeout");
    wifiManager.stopAccessPoint();
    currentState = configManager.isConfigured() ? STATE_CONNECTING : STATE_ERROR;
  }
}

void handleStateConnecting() {
  if (previousState != currentState) {
    Serial.println("[STATE] CONNECTING");
    previousState = currentState;
    statusLED.setPattern(2);
    if (wifiManager.isAPMode()) wifiManager.stopAccessPoint();
    provisionRequested = false;  // discard presses made while provisioning
    wifiManager.resetRetries();  // fresh attempts each time we (re)enter CONNECTING
  }

  checkFactoryReset();

  if (!wifiManager.isConnected()) {
    if (wifiManager.canRetryConnection()) {
      if (wifiManager.getRetryCount() >= 3) {
        currentState = STATE_PROVISIONING;
        return;
      }
      if (!wifiManager.connectToWiFi(configManager.config.wifiSSID, configManager.config.wifiPassword)) return;
    } else
      return;
  }

  mqttManager.init();

  if (MDNS.begin(deviceId.c_str())) {
    Serial.println("[MDNS] Started: " + deviceId + ".local");
    MDNS.addService("http", "tcp", 80);
  }

  currentState = STATE_CONNECTED;
}

void handleStateConnected() {
  if (previousState != currentState) {
    Serial.println("[STATE] CONNECTED");
    previousState = currentState;
    statusLED.setPattern(3);
  }

  checkFactoryReset();

  if (!wifiManager.isConnected()) {
    Serial.println("[STATE] WiFi lost");
    currentState = STATE_CONNECTING;
    return;
  }

  if (!mqttManager.isConnected()) mqttManager.connect();
  mqttManager.update();

  // Check provision button for re-provisioning (flag set by the Core 0 task)
  if (provisionRequested) {
    provisionRequested = false;
    Serial.println("[STATE] Manual re-provisioning");
    currentState = STATE_PROVISIONING;
    return;
  }

  // Monitor glass status and publish
  bool glassPresent = false;
  if (buttonManager.checkGlassStatus(glassPresent)) {
    Serial.println("[GLASS] Status: " + String(glassPresent ? "ON" : "OFF"));
    mqttManager.publishGlassStatus(glassPresent);
  }
}

void handleStateError() {
  if (previousState != currentState) {
    Serial.println("[STATE] ERROR");
    previousState = currentState;
    statusLED.setPattern(4);
  }

  checkFactoryReset();

  delay(5000);
  currentState = STATE_INIT;
}

// ============================================================================
// MAIN SETUP & LOOP
// ============================================================================

void setup() {
  Serial.begin(115200);
  delay(2000);

  Serial.println("\n\n=================================");
  Serial.println("Zinzino Smart Coaster v1.0.1");
  Serial.println("=================================\n");

  deviceId = String((uint32_t)ESP.getEfuseMac(), HEX);
  deviceId.toUpperCase();
  apSSID = "Zinzino_" + deviceId;

  Serial.println("Device ID: " + deviceId);
  Serial.println("AP SSID: " + apSSID);

  statusLED.init();
  buttonManager.init();

  // Glass LED: pulses for 3s whenever a glass is placed or removed
  pinMode(LED_GLASS_PIN, OUTPUT);
  digitalWrite(LED_GLASS_PIN, LOW);

  // Create button monitoring task on Core 0 with high priority
  xTaskCreatePinnedToCore(
    buttonMonitorTask,    // Task function
    "ButtonMonitor",      // Task name
    4096,                 // Stack size
    NULL,                 // Parameters
    10,                   // Priority (high)
    &buttonTaskHandle,    // Task handle
    0                     // Core 0 (main loop runs on Core 1)
  );

  Serial.println("\n[SYS] System ready\n");
}

void loop() {
  statusLED.update();

  // Glass LED: pulse on for 3s on every glass change (placed or removed),
  // then off. Non-blocking (millis-based) and independent of WiFi/MQTT.
  static bool glassLast = (digitalRead(BUTTON_GLASS_PIN) == LOW);
  static unsigned long glassLedStart = 0;
  static bool glassLedOn = false;
  bool glassNow = (digitalRead(BUTTON_GLASS_PIN) == LOW);
  if (glassNow != glassLast) {
    glassLast = glassNow;
    glassLedOn = true;
    glassLedStart = millis();
    digitalWrite(LED_GLASS_PIN, HIGH);
  }
  if (glassLedOn && (millis() - glassLedStart >= 3000)) {
    glassLedOn = false;
    digitalWrite(LED_GLASS_PIN, LOW);
  }

  switch (currentState) {
    case STATE_INIT:
      handleStateInit();
      break;
    case STATE_PROVISIONING:
      handleStateProvisioning();
      break;
    case STATE_CONNECTING:
      handleStateConnecting();
      break;
    case STATE_CONNECTED:
      handleStateConnected();
      break;
    case STATE_ERROR:
      handleStateError();
      break;
  }

  delay(10);
}