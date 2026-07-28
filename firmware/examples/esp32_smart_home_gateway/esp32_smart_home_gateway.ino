#include <ArduinoJson.h>
#include <WebServer.h>

WebServer server(80);

void sendJson(int status, JsonDocument &document) {
  String body;
  serializeJson(document, body);
  server.send(status, "application/json", body);
}

void handleHealth() {
  JsonDocument response;
  response["success"] = true;
  response["status"] = "ready";
  sendJson(200, response);
}

void handleStatus() {
  JsonDocument response;
  response["success"] = true;
  response["firmware_version"] = "example";
  response["timestamp"] = "UTC_ISO_8601_REQUIRED";
  sendJson(200, response);
}

void handleSensors() {
  JsonDocument response;
  response["success"] = false;
  response["error_code"] = "NOT_CONFIGURED";
  response["message"] = "Sensor Port Mapping must be configured by Hardware Developer.";
  sendJson(503, response);
}

void handleDeviceAction() {
  JsonDocument response;
  response["success"] = false;
  response["error_code"] = "NOT_CONFIGURED";
  response["message"] = "Device action mapping is not configured.";
  sendJson(503, response);
}

void setup() {
  // Wi-Fi credentials, API token, GPIO and IR mappings are intentionally omitted.
  server.on("/health", HTTP_GET, handleHealth);
  server.on("/status", HTTP_GET, handleStatus);
  server.on("/sensors", HTTP_GET, handleSensors);
  server.onNotFound(handleDeviceAction);
  server.begin();
}

void loop() {
  server.handleClient();
}
