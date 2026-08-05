#include <ArduinoJson.h>
#include <DHT.h>
#include <IRrecv.h>
#include <IRremoteESP8266.h>
#include <IRsend.h>
#include <IRutils.h>
#include <ir_Coolix.h>
#include <WebServer.h>
#include <WiFi.h>

#include "config.h"

#define DHT_PIN 4
#define IR_SEND_PIN 26
#define IR_RECV_PIN 27
#define LED_PIN 25
#define RADAR_PIN 13
#define DHT_TYPE DHT11

const char *DEVICE_ID = "smart_box_01";
const uint32_t CODE_ON = 0xB25F90;
const uint32_t CODE_OFF = 0xB27BE0;
const uint16_t COOLIX_BITS = 24;

const unsigned long SENSOR_INTERVAL = 3000;
const unsigned long WIFI_RECONNECT_INTERVAL = 5000;
const unsigned long IR_RECEIVE_DURATION = 30000;

WebServer server(80);
DHT dht(DHT_PIN, DHT_TYPE);
IRsend irsend(IR_SEND_PIN);
IRrecv irrecv(IR_RECV_PIN);
IRCoolixAC coolix(IR_SEND_PIN);
decode_results irResults;

bool acPowerState = false;
bool lightPowerState = false;
uint8_t currentTemp = 27;

float latestTemperature = NAN;
float latestHumidity = NAN;
bool latestPresence = false;
bool sensorValid = false;

unsigned long lastSensorRead = 0;
unsigned long lastSuccessfulSensorRead = 0;
unsigned long lastWiFiReconnectAttempt = 0;
bool wifiWasConnected = false;

bool irReceiveMode = false;
unsigned long irReceiveStartedAt = 0;
bool radarOutputEnabled = false;
bool lastPrintedPresence = false;

void sendJson(int statusCode, JsonDocument &document) {
  String body;
  serializeJson(document, body);
  server.send(statusCode, "application/json", body);
}

void sendError(int statusCode, const char *error, const char *message) {
  JsonDocument response;
  response["success"] = false;
  response["error"] = error;
  response["message"] = message;
  sendJson(statusCode, response);
}

void prepareSuccess(JsonDocument &response, const char *message) {
  response["success"] = true;
  response["message"] = message;
}

void pauseIrReceiverForSend() {
  if (irReceiveMode) {
    irrecv.disableIRIn();
  }
}

void resumeIrReceiverAfterSend() {
  if (irReceiveMode) {
    irrecv.enableIRIn();
  }
}

bool turnOnAC() {
  pauseIrReceiverForSend();
  irsend.sendCOOLIX(CODE_ON, COOLIX_BITS);
  resumeIrReceiverAfterSend();
  acPowerState = true;
  return true;
}

bool turnOffAC() {
  pauseIrReceiverForSend();
  irsend.sendCOOLIX(CODE_OFF, COOLIX_BITS);
  resumeIrReceiverAfterSend();
  acPowerState = false;
  return true;
}

bool setACTemperature(uint8_t temperature) {
  if (temperature < 17 || temperature > 30) {
    return false;
  }
  pauseIrReceiverForSend();
  coolix.on();
  coolix.setMode(kCoolixCool);
  coolix.setFan(kCoolixFanAuto);
  coolix.setTemp(temperature);
  coolix.send();
  resumeIrReceiverAfterSend();
  currentTemp = temperature;
  acPowerState = true;
  return true;
}

bool turnOnLight() {
  digitalWrite(LED_PIN, HIGH);
  lightPowerState = true;
  return true;
}

bool turnOffLight() {
  digitalWrite(LED_PIN, LOW);
  lightPowerState = false;
  return true;
}

void updateSensors() {
  const unsigned long now = millis();
  if (now - lastSensorRead < SENSOR_INTERVAL) {
    return;
  }
  lastSensorRead = now;

  const float temperature = dht.readTemperature();
  const float humidity = dht.readHumidity();
  latestPresence = digitalRead(RADAR_PIN) == HIGH;

  sensorValid = !isnan(temperature) && !isnan(humidity);
  if (sensorValid) {
    latestTemperature = temperature;
    latestHumidity = humidity;
    lastSuccessfulSensorRead = now;
  } else {
    Serial.println("DHT11 read failed; keeping the last valid values.");
  }
}

void handleRadar() {
  latestPresence = digitalRead(RADAR_PIN) == HIGH;
  if (radarOutputEnabled && latestPresence != lastPrintedPresence) {
    Serial.printf("LD2410 presence: %s\n", latestPresence ? "true" : "false");
    lastPrintedPresence = latestPresence;
  }
}

void startIrReceiveMode() {
  irReceiveMode = true;
  irReceiveStartedAt = millis();
  irrecv.enableIRIn();
  Serial.println("IR receive mode enabled for 30 seconds.");
}

void handleIrReceiver() {
  if (!irReceiveMode) {
    return;
  }
  if (millis() - irReceiveStartedAt >= IR_RECEIVE_DURATION) {
    irReceiveMode = false;
    irrecv.disableIRIn();
    Serial.println("IR receive mode stopped.");
    return;
  }
  if (irrecv.decode(&irResults)) {
    Serial.println(resultToHumanReadableBasic(&irResults));
    Serial.println(resultToSourceCode(&irResults));
    irrecv.resume();
  }
}

void printTemperatureAndHumidity() {
  if (isnan(latestTemperature) || isnan(latestHumidity)) {
    Serial.println("No valid DHT11 reading is available yet.");
    return;
  }
  Serial.printf(
      "Temperature: %.1f C, Humidity: %.1f %%, Valid: %s\n",
      latestTemperature, latestHumidity, sensorValid ? "true" : "false");
}

void printHelp() {
  Serial.println("Commands:");
  Serial.println("  n       Turn on AC");
  Serial.println("  f       Turn off AC");
  Serial.println("  ta 25   Set AC temperature (17-30 C)");
  Serial.println("  1       Turn on light/test LED");
  Serial.println("  0       Turn off light/test LED");
  Serial.println("  ir      Receive IR signals for 30 seconds");
  Serial.println("  th      Show latest temperature and humidity");
  Serial.println("  hd      Toggle radar change output");
  Serial.println("  help    Show this help");
}

void handleSerialCommands() {
  if (!Serial.available()) {
    return;
  }

  String command = Serial.readStringUntil('\n');
  command.trim();
  command.toLowerCase();

  if (command == "n") {
    turnOnAC();
    Serial.println("AC turned on.");
  } else if (command == "f") {
    turnOffAC();
    Serial.println("AC turned off.");
  } else if (command.startsWith("ta")) {
    String value = command.substring(2);
    value.trim();
    const int temperature = value.toInt();
    if (temperature >= 17 && temperature <= 30 && setACTemperature(temperature)) {
      Serial.printf("AC temperature set to %d C.\n", temperature);
    } else {
      Serial.println("Temperature must be between 17 and 30 C. Example: ta 25");
    }
  } else if (command == "1") {
    turnOnLight();
    Serial.println("Light/test LED turned on.");
  } else if (command == "0") {
    turnOffLight();
    Serial.println("Light/test LED turned off.");
  } else if (command == "ir") {
    startIrReceiveMode();
  } else if (command == "th") {
    printTemperatureAndHumidity();
  } else if (command == "hd") {
    radarOutputEnabled = !radarOutputEnabled;
    Serial.printf("Radar output: %s\n", radarOutputEnabled ? "enabled" : "disabled");
  } else if (command == "help") {
    printHelp();
  } else if (command.length() > 0) {
    Serial.println("Unknown command. Enter help for the command list.");
  }
}

void handleWiFiReconnect() {
  const bool connected = WiFi.status() == WL_CONNECTED;
  if (connected) {
    if (!wifiWasConnected) {
      wifiWasConnected = true;
      Serial.print("Wi-Fi connected. IP: ");
      Serial.println(WiFi.localIP());
    }
    return;
  }

  wifiWasConnected = false;
  const unsigned long now = millis();
  if (now - lastWiFiReconnectAttempt >= WIFI_RECONNECT_INTERVAL) {
    lastWiFiReconnectAttempt = now;
    Serial.println("Wi-Fi disconnected; reconnecting...");
    WiFi.disconnect();
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  }
}

void addSensorData(JsonObject data) {
  if (isnan(latestTemperature)) {
    data["temperature"] = nullptr;
  } else {
    data["temperature"] = latestTemperature;
  }
  if (isnan(latestHumidity)) {
    data["humidity"] = nullptr;
  } else {
    data["humidity"] = latestHumidity;
  }
  data["presence"] = latestPresence;
  data["sensor_valid"] = sensorValid;
  data["measured_at_ms"] = lastSuccessfulSensorRead;
}

void handleHealth() {
  JsonDocument response;
  prepareSuccess(response, "ESP32 gateway online");
  JsonObject data = response["data"].to<JsonObject>();
  data["device_id"] = DEVICE_ID;
  data["status"] = "online";
  data["uptime_seconds"] = millis() / 1000;
  data["wifi_rssi"] = WiFi.RSSI();
  data["ip_address"] = WiFi.localIP().toString();
  sendJson(200, response);
}

void handleStatus() {
  JsonDocument response;
  prepareSuccess(response, "Current device status");
  JsonObject data = response["data"].to<JsonObject>();
  data["device_id"] = DEVICE_ID;
  addSensorData(data);
  JsonObject ac = data["ac"].to<JsonObject>();
  ac["power"] = acPowerState;
  ac["temperature"] = currentTemp;
  JsonObject light = data["light"].to<JsonObject>();
  light["power"] = lightPowerState;
  sendJson(200, response);
}

void handleSensors() {
  JsonDocument response;
  prepareSuccess(response, "Latest sensor values");
  JsonObject data = response["data"].to<JsonObject>();
  addSensorData(data);
  sendJson(200, response);
}

void handleAcOn() {
  turnOnAC();
  JsonDocument response;
  prepareSuccess(response, "Air conditioner turned on");
  JsonObject data = response["data"].to<JsonObject>();
  data["state"] = "on";
  data["temperature"] = currentTemp;
  sendJson(200, response);
}

void handleAcOff() {
  turnOffAC();
  JsonDocument response;
  prepareSuccess(response, "Air conditioner turned off");
  JsonObject data = response["data"].to<JsonObject>();
  data["state"] = "off";
  sendJson(200, response);
}

void handleAcTemperature() {
  if (!server.hasArg("plain") || server.arg("plain").length() == 0) {
    sendError(400, "MISSING_BODY", "JSON request body is required.");
    return;
  }
  if (!server.hasHeader("Content-Type") ||
      !server.header("Content-Type").startsWith("application/json")) {
    sendError(400, "INVALID_CONTENT_TYPE", "Content-Type must be application/json.");
    return;
  }

  JsonDocument request;
  const DeserializationError jsonError = deserializeJson(request, server.arg("plain"));
  if (jsonError) {
    sendError(400, "INVALID_JSON", "Request body must be valid JSON.");
    return;
  }
  if (!request["temperature"].is<int>()) {
    sendError(400, "INVALID_TEMPERATURE", "Temperature must be a number between 17 and 30.");
    return;
  }

  const int temperature = request["temperature"].as<int>();
  if (temperature < 17 || temperature > 30) {
    sendError(400, "INVALID_TEMPERATURE", "Temperature must be between 17 and 30.");
    return;
  }

  setACTemperature(static_cast<uint8_t>(temperature));
  JsonDocument response;
  prepareSuccess(response, "Air conditioner temperature updated");
  JsonObject data = response["data"].to<JsonObject>();
  data["state"] = "on";
  data["temperature"] = currentTemp;
  sendJson(200, response);
}

void handleLightOn() {
  turnOnLight();
  JsonDocument response;
  prepareSuccess(response, "Light turned on");
  JsonObject data = response["data"].to<JsonObject>();
  data["state"] = "on";
  sendJson(200, response);
}

void handleLightOff() {
  turnOffLight();
  JsonDocument response;
  prepareSuccess(response, "Light turned off");
  JsonObject data = response["data"].to<JsonObject>();
  data["state"] = "off";
  sendJson(200, response);
}

bool isKnownPath(const String &path) {
  return path == "/health" || path == "/status" || path == "/sensors" ||
         path == "/ac/on" || path == "/ac/off" ||
         path == "/ac/temperature" || path == "/light/on" ||
         path == "/light/off";
}

void handleNotFound() {
  if (isKnownPath(server.uri())) {
    sendError(405, "METHOD_NOT_ALLOWED", "HTTP method is not allowed for this endpoint.");
    return;
  }
  sendError(404, "NOT_FOUND", "API endpoint not found.");
}

void registerRoutes() {
  server.on("/health", HTTP_GET, handleHealth);
  server.on("/status", HTTP_GET, handleStatus);
  server.on("/sensors", HTTP_GET, handleSensors);
  server.on("/ac/on", HTTP_POST, handleAcOn);
  server.on("/ac/off", HTTP_POST, handleAcOff);
  server.on("/ac/temperature", HTTP_POST, handleAcTemperature);
  server.on("/light/on", HTTP_POST, handleLightOn);
  server.on("/light/off", HTTP_POST, handleLightOff);
  server.onNotFound(handleNotFound);
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(25);

  pinMode(LED_PIN, OUTPUT);
  pinMode(RADAR_PIN, INPUT);
  digitalWrite(LED_PIN, LOW);

  dht.begin();
  irsend.begin();
  coolix.begin();
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  lastWiFiReconnectAttempt = millis();

  const char *requestHeaders[] = {"Content-Type"};
  server.collectHeaders(requestHeaders, 1);
  registerRoutes();
  server.begin();

  Serial.println("ESP32 Smart Home HTTP Gateway starting.");
  printHelp();
}

void loop() {
  server.handleClient();
  handleWiFiReconnect();
  updateSensors();
  handleRadar();
  handleIrReceiver();
  handleSerialCommands();
}
