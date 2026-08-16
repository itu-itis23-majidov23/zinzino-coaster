// ============================================================================
// Smart Coaster - HTTP Endpoint Firmware for ESP32-C3
// Zinzino Project - zinzino_endpoint.ino
//
// Variant of zinzino_system.ino that POSTs glass status to an HTTP API
// instead of publishing to an MQTT broker. WiFi provisioning, the state
// machine, buttons and the glass LED are unchanged.
//
// Build: set `src_dir = zinzino_endpoint` in platformio.ini, then
//        pio run / pio run --target upload / pio device monitor
//
// v1.0.2 fixes vs v1.0.1:
//  - Button initial state is now synced to the real pin reading at init()
//    instead of being hardcoded to `true`, so the very first glass placement
//    is no longer swallowed (previously the first real event was lost and a
//    spurious opposite event could be reported instead).
//  - The blocking HTTPS POST no longer runs on the main loop. Glass/API
//    events are pushed onto a FreeRTOS queue and sent from a dedicated task,
//    so the state machine and the glass-LED pulse never stall for up to
//    API_TIMEOUT_MS while waiting on the network. (Note: ESP32-C3 is a
//    single-core chip — pinning tasks to "core 0" only affects FreeRTOS
//    scheduling/priority, not real parallelism, so decoupling the blocking
//    call from loop() is what actually matters here.)
//  - deviceId now uses the full 6-byte efuse MAC (12 hex chars) instead of
//    truncating it to the low 32 bits, removing the unnecessary collision
//    risk.
// ============================================================================

#include <WiFi.h>
#include <WebServer.h>
#include <DNSServer.h>
#include <Preferences.h>
#include <ArduinoJson.h>
#include <ESPmDNS.h>
#include <HTTPClient.h>
#include <WiFiClientSecure.h>

// ============================================================================
// CONFIGURATION
// ============================================================================

#define BUTTON_GLASS_PIN 4
#define BUTTON_PROVISION_PIN 5
#define LED_STATUS_PIN 8
#define LED_GLASS_PIN 10  // External LED: pulses 3s on each glass change

// Production endpoint — Zinzino backend deployed on Hetzner behind Caddy,
// TLS terminated with a real Let's Encrypt certificate (see ISRG_ROOT_X1
// below, pinned via setCACert() instead of setInsecure()).
#define API_ENDPOINT "https://zinzino.vcamp.tech/device-events/glass"
#define API_TIMEOUT_MS 5000

// Let's Encrypt's root CA (ISRG Root X1), used to validate the server's
// certificate chain. This is the same root for any Let's Encrypt-issued
// cert, so it doesn't need to change if the leaf certificate is renewed —
// only if the backend ever migrates off Let's Encrypt.
static const char ISRG_ROOT_X1[] PROGMEM = R"EOF(
-----BEGIN CERTIFICATE-----
MIIFazCCA1OgAwIBAgIRAIIQz7DSQONZRGPgu2OCiwAwDQYJKoZIhvcNAQELBQAw
TzELMAkGA1UEBhMCVVMxKTAnBgNVBAoTIEludGVybmV0IFNlY3VyaXR5IFJlc2Vh
cmNoIEdyb3VwMRUwEwYDVQQDEwxJU1JHIFJvb3QgWDEwHhcNMTUwNjA0MTEwNDM4
WhcNMzUwNjA0MTEwNDM4WjBPMQswCQYDVQQGEwJVUzEpMCcGA1UEChMgSW50ZXJu
ZXQgU2VjdXJpdHkgUmVzZWFyY2ggR3JvdXAxFTATBgNVBAMTDElTUkcgUm9vdCBY
MTCCAiIwDQYJKoZIhvcNAQEBBQADggIPADCCAgoCggIBAK3oJHP0FDfzm54rVygc
h77ct984kIxuPOZXoHj3dcKi/vVqbvYATyjb3miGbESTtrFj/RQSa78f0uoxmyF+
0TM8ukj13Xnfs7j/EvEhmkvBioZxaUpmZmyPfjxwv60pIgbz5MDmgK7iS4+3mX6U
A5/TR5d8mUgjU+g4rk8Kb4Mu0UlXjIB0ttov0DiNewNwIRt18jA8+o+u3dpjq+sW
T8KOEUt+zwvo/7V3LvSye0rgTBIlDHCNAymg4VMk7BPZ7hm/ELNKjD+Jo2FR3qyH
B5T0Y3HsLuJvW5iB4YlcNHlsdu87kGJ55tukmi8mxdAQ4Q7e2RCOFvu396j3x+UC
B5iPNgiV5+I3lg02dZ77DnKxHZu8A/lJBdiB3QW0KtZB6awBdpUKD9jf1b0SHzUv
KBds0pjBqAlkd25HN7rOrFleaJ1/ctaJxQZBKT5ZPt0m9STJEadao0xAH0ahmbWn
OlFuhjuefXKnEgV4We0+UXgVCwOPjdAvBbI+e0ocS3MFEvzG6uBQE3xDk3SzynTn
jh8BCNAw1FtxNrQHusEwMFxIt4I7mKZ9YIqioymCzLq9gwQbooMDQaHWBfEbwrbw
qHyGO0aoSCqI3Haadr8faqU9GY/rOPNk3sgrDQoo//fb4hVC1CLQJ13hef4Y53CI
rU7m2Ys6xt0nUW7/vGT1M0NPAgMBAAGjQjBAMA4GA1UdDwEB/wQEAwIBBjAPBgNV
HRMBAf8EBTADAQH/MB0GA1UdDgQWBBR5tFnme7bl5AFzgAiIyBpY9umbbjANBgkq
hkiG9w0BAQsFAAOCAgEAVR9YqbyyqFDQDLHYGmkgJykIrGF1XIpu+ILlaS/V9lZL
ubhzEFnTIZd+50xx+7LSYK05qAvqFyFWhfFQDlnrzuBZ6brJFe+GnY+EgPbk6ZGQ
3BebYhtF8GaV0nxvwuo77x/Py9auJ/GpsMiu/X1+mvoiBOv/2X/qkSsisRcOj/KK
NFtY2PwByVS5uCbMiogziUwthDyC3+6WVwW6LLv3xLfHTjuCvjHIInNzktHCgKQ5
ORAzI4JMPJ+GslWYHb4phowim57iaztXOoJwTdwJx4nLCgdNbOhdjsnvzqvHu7Ur
TkXWStAmzOVyyghqpZXjFaH3pO3JLF+l+/+sKAIuvtd7u+Nxe5AW0wdeRlN8NwdC
jNPElpzVmbUq4JUagEiuTDkHzsxHpFKVK7q4+63SM1N95R1NbdWhscdCb+ZAJzVc
oyi3B43njTOQ5yOf+1CceWxG1bQVs5ZufpsMljq4Ui0/1lvh+wjChP4kqKOJ2qxq
4RgqsahDYVvTH9w7jXbyLeiNdd8XM2w9U/t7y0Ff/9yi0GE44Za4rF2LN9d11TPA
mRGunUHBcnWEvgJBQl9nJEiU0Zsnvgc/ubhPgXRR4Xq37Z0j4r7g1SgEEzwxA57d
emyPxgcYxn/eR44/KJ4EBs+lVDR3veyJm+kXQ99b21/+jh5Xos1AnX5iItreGCc=
-----END CERTIFICATE-----
)EOF";

#define DEBOUNCE_DELAY 50
#define FACTORY_RESET_HOLD_TIME 10000
#define AP_TIMEOUT 300000
#define WIFI_CONNECT_TIMEOUT 10000
#define WIFI_RETRY_DELAY 5000

#define DNS_PORT 53

#define API_QUEUE_LENGTH 10
#define API_TASK_STACK_SIZE 8192  // HTTPClient + TLS needs a generous stack

// ============================================================================
// GLOBAL OBJECTS
// ============================================================================

Preferences preferences;
WebServer webServer(80);
DNSServer dnsServer;

String deviceId;
String apSSID;

// FreeRTOS Task Handles
TaskHandle_t buttonTaskHandle = NULL;
TaskHandle_t apiTaskHandle = NULL;
QueueHandle_t apiQueue = NULL;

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

// Payload queued for the API sender task.
struct ApiRequest {
  bool glassPresent;
  unsigned long timestamp;
};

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

    // Sync initial state to the real pin reading instead of the hardcoded
    // `true` default, otherwise the very first real transition on either
    // pin gets swallowed (and for the glass pin, a spurious opposite event
    // could be reported the first time it actually changes).
    glassDetector.currentState = glassDetector.lastStableState =
        (digitalRead(glassDetector.pin) == LOW);
    provisionButton.currentState = provisionButton.lastStableState =
        (digitalRead(provisionButton.pin) == LOW);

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
// CONFIG MANAGER  (WiFi only — the API endpoint is hardcoded above)
// ============================================================================

class ConfigManager {
private:
  const char* NAMESPACE = "zinzino";

public:
  struct Config {
    String wifiSSID, wifiPassword;
    bool configured;
  } config;

  void init() {
    preferences.begin(NAMESPACE, false);
    config.wifiSSID = preferences.getString("ssid", "");
    config.wifiPassword = preferences.getString("pass", "");
    config.configured = preferences.getBool("configured", false);
    Serial.println("[CFG] Loaded - SSID: " + config.wifiSSID);
  }

  void save() {
    preferences.putString("ssid", config.wifiSSID);
    preferences.putString("pass", config.wifiPassword);
    preferences.putBool("configured", true);
    Serial.println("[CFG] Saved");
  }

  void clear() {
    preferences.clear();
    config = Config();
    Serial.println("[CFG] Cleared (factory reset)");
  }

  bool isConfigured() {
    return config.configured && config.wifiSSID.length() > 0;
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
// API CLIENT  (POSTs glass status to the HTTP endpoint)
//
// sendGlassStatus() is now only ever called from apiSenderTask, never from
// the main loop, so its blocking network I/O can't stall the state machine
// or the glass LED pulse.
// ============================================================================

class ApiClient {
private:
  bool lastGlassState;
  bool lastStateValid;

public:
  ApiClient() : lastGlassState(false), lastStateValid(false) {}

  // POST {"glass":"ON|OFF","timestamp":<ms>,"device_id":"..."} to API_ENDPOINT.
  // Blocking (up to API_TIMEOUT_MS) — runs on the dedicated API sender task.
  void sendGlassStatus(bool glassPresent, unsigned long timestamp) {
    if (WiFi.status() != WL_CONNECTED) return;

    StaticJsonDocument<128> doc;
    doc["glass"] = glassPresent ? "ON" : "OFF";
    doc["timestamp"] = timestamp;
    doc["device_id"] = deviceId;

    char payload[128];
    serializeJson(doc, payload);

    // Validate the server's certificate chain against Let's Encrypt's root CA
    // instead of skipping validation (setInsecure()) — the backend is now a
    // real deployment with a Let's Encrypt-issued certificate.
    WiFiClientSecure client;
    client.setCACert(ISRG_ROOT_X1);

    HTTPClient http;
    http.setConnectTimeout(API_TIMEOUT_MS);
    http.setTimeout(API_TIMEOUT_MS);

    if (!http.begin(client, API_ENDPOINT)) {
      Serial.println("[API] begin() failed for " + String(API_ENDPOINT));
      return;
    }

    http.addHeader("Content-Type", "application/json");
    Serial.println("[API] POST " + String(API_ENDPOINT) + " -> " + String(payload));

    int code = http.POST(String(payload));
    if (code > 0) {
      Serial.println("[API] Response " + String(code));
      lastGlassState = glassPresent;
      lastStateValid = true;
    } else {
      Serial.println("[API] POST failed: " + http.errorToString(code));
    }

    http.end();
  }
};

ApiClient apiClient;

// Queue a glass-status POST instead of sending it inline. Safe to call from
// the main loop (Core 1 / loop task) at any time.
void queueGlassStatus(bool glassPresent) {
  ApiRequest req{ glassPresent, millis() };
  if (apiQueue == NULL || xQueueSend(apiQueue, &req, 0) != pdTRUE) {
    Serial.println("[API] Queue full or not ready, dropping event");
  }
}

// Dedicated task that owns all outbound HTTP calls. Runs at low priority so
// it never starves the button/state-machine tasks; it simply blocks on the
// queue until there's something to send.
void apiSenderTask(void* parameter) {
  Serial.println("[TASK] API sender started on core " + String(xPortGetCoreID()));
  ApiRequest req;
  while (true) {
    if (xQueueReceive(apiQueue, &req, portMAX_DELAY) == pdTRUE) {
      apiClient.sendGlassStatus(req.glassPresent, req.timestamp);
    }
  }
}

// ============================================================================
// WEB SERVER SETUP  (WiFi-only provisioning)
// ============================================================================

void setupWebServer() {
  webServer.onNotFound([]() {
    webServer.sendHeader("Location", "http://192.168.4.1/", true);
    webServer.send(302, "text/plain", "");
  });

  webServer.on("/", HTTP_GET, []() {
    String html = "<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>*{margin:0;padding:0;box-sizing:border-box}body{font-family:Arial,sans-serif;background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);min-height:100vh;display:flex;align-items:center;justify-content:center;padding:20px}.container{background:white;border-radius:20px;padding:40px;max-width:400px;width:100%;box-shadow:0 20px 60px rgba(0,0,0,.3)}.logo{text-align:center;margin-bottom:30px;font-size:48px}.title{text-align:center;color:#333;margin-bottom:10px;font-size:24px}.subtitle{text-align:center;color:#666;margin-bottom:30px;font-size:14px}.device-id{background:#f0f0f0;padding:10px;border-radius:8px;text-align:center;margin-bottom:30px;font-size:12px;color:#666}.form-group{margin-bottom:20px}label{display:block;margin-bottom:8px;color:#333;font-weight:500;font-size:14px}input{width:100%;padding:12px;border:2px solid #e0e0e0;border-radius:8px;font-size:14px;transition:border-color .3s}input:focus{outline:none;border-color:#667eea}.btn{width:100%;padding:14px;background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);color:white;border:none;border-radius:8px;font-size:16px;font-weight:600;cursor:pointer;transition:transform .2s}.btn:hover{transform:translateY(-2px)}.btn:active{transform:translateY(0)}.status{margin-top:20px;padding:12px;border-radius:8px;text-align:center;font-size:14px;display:none}.status.success{background:#d4edda;color:#155724;display:block}.status.error{background:#f8d7da;color:#721c24;display:block}</style></head><body><div class='container'><div class='logo'>🥤</div><h1 class='title'>Zinzino Coaster</h1><p class='subtitle'>Configure your smart coaster</p><div class='device-id'>Device ID: " + deviceId + "</div><form id='configForm'><div class='form-group'><label>WiFi Network</label><input type='text' name='ssid' required placeholder='Enter WiFi SSID'></div><div class='form-group'><label>WiFi Password</label><input type='password' name='password' required placeholder='Enter WiFi password'></div><button type='submit' class='btn'>Connect</button></form><div id='status' class='status'></div></div><script>document.getElementById('configForm').addEventListener('submit',async function(e){e.preventDefault();const btn=e.target.querySelector('.btn');const status=document.getElementById('status');btn.disabled=true;btn.textContent='Connecting...';const formData={ssid:e.target.ssid.value,password:e.target.password.value};try{const response=await fetch('/config',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(formData)});const result=await response.json();if(result.success){status.className='status success';status.textContent='✓ Configuration saved! Device is connecting...';setTimeout(()=>{window.location.reload()},3000)}else{status.className='status error';status.textContent='✗ '+result.message;btn.disabled=false;btn.textContent='Connect'}}catch(error){status.className='status error';status.textContent='✗ Connection failed. Please try again.';btn.disabled=false;btn.textContent='Connect'}});</script></body></html>";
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
    // Send the current glass state once so the server has an initial value.
    queueGlassStatus(digitalRead(BUTTON_GLASS_PIN) == LOW);
  }

  checkFactoryReset();

  if (!wifiManager.isConnected()) {
    Serial.println("[STATE] WiFi lost");
    currentState = STATE_CONNECTING;
    return;
  }

  // Check provision button for re-provisioning (flag set by the Core 0 task)
  if (provisionRequested) {
    provisionRequested = false;
    Serial.println("[STATE] Manual re-provisioning");
    currentState = STATE_PROVISIONING;
    return;
  }

  // Monitor glass status and queue it for the API sender task on change
  bool glassPresent = false;
  if (buttonManager.checkGlassStatus(glassPresent)) {
    Serial.println("[GLASS] Status: " + String(glassPresent ? "ON" : "OFF"));
    queueGlassStatus(glassPresent);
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
  Serial.println("Zinzino Smart Coaster (HTTP) v1.0.2");
  Serial.println("=================================\n");

  // Use the full 6-byte efuse MAC (12 hex chars) instead of truncating to
  // the low 32 bits, to avoid unnecessary device_id collisions.
  uint64_t mac = ESP.getEfuseMac();
  char idBuf[13];
  snprintf(idBuf, sizeof(idBuf), "%04X%08X",
           (uint16_t)(mac >> 32), (uint32_t)mac);
  deviceId = String(idBuf);
  apSSID = "Zinzino_" + deviceId;

  Serial.println("Device ID: " + deviceId);
  Serial.println("AP SSID: " + apSSID);
  Serial.println("API endpoint: " + String(API_ENDPOINT));

  statusLED.init();
  buttonManager.init();

  // Glass LED: pulses for 3s whenever a glass is placed or removed
  pinMode(LED_GLASS_PIN, OUTPUT);
  digitalWrite(LED_GLASS_PIN, LOW);

  // Queue + task for outbound API calls, decoupled from the main loop so a
  // slow/blocking POST never stalls the state machine or the glass LED.
  apiQueue = xQueueCreate(API_QUEUE_LENGTH, sizeof(ApiRequest));

  xTaskCreatePinnedToCore(
    apiSenderTask,
    "ApiSender",
    API_TASK_STACK_SIZE,
    NULL,
    1,                     // Priority (low — never starves button handling)
    &apiTaskHandle,
    0
  );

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
  // then off. Non-blocking (millis-based) and independent of WiFi/API.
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
