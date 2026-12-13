#include "esp_camera.h"
#include "esp_http_server.h"
#include <WiFi.h>
#include <WebServer.h>
#include <Preferences.h>
#include <esp_heap_caps.h>
#include <freertos/FreeRTOS.h>
#include <freertos/semphr.h>
#include <freertos/task.h>
#include <string.h>
#include <HTTPClient.h>
#include <usb/usb_host.h>
#include <usb/usb_helpers.h>
#include <freertos/queue.h>

// ==================================================
// 1. CAU HINH WIFI VA MANG
// ==================================================
static Preferences networkPrefs;
static WebServer setupServer(8080);
static String wifiSsid;
static String wifiPassword;
static String flaskHost;
static bool setupPortalActive = false;
static uint32_t lastWifiAttempt = 0;
struct FrameCopy;
static bool copyLatestFrame(FrameCopy& destination);

// ==================================================
// 2. CAU HINH CAMERA
// ==================================================
// Keep one fresh frame per second; face recognition and sample saving run on Flask.
#define CAMERA_CAPTURE_INTERVAL_MS 1000
#define JPEG_QUALITY               20
#define FRAME_SIZE                 FRAMESIZE_VGA
#define FRAME_MAX_AGE_MS           3000
#define MAX_FRAME_SIZE_BYTES       (300U * 1024U)
#define CAM_FAIL_REINIT            5
#define WIFI_RESTART_AFTER_MS      60000

// ==================================================
// 3. CAU HINH CUA SERVO VA LED
// ==================================================
#define SERVO_PIN         1
#define LED_PIN           45
#define LED_GREEN_PIN     48
#define RELAY_PIN         14
#define SERVO_LOCK_ANGLE  0
#define SERVO_OPEN_ANGLE  90
#define SERVO_START_MS    1000
#define SERVO_END_MS      9000
#define DOOR_OPEN_MS      10000
#define SERVO_RESOLUTION  14     // ESP32-S3 LEDC ho tro toi da 14-bit
#define SERVO_LEDC_CHANNEL 2     // Timer 1; camera XCLK su dung channel 0 / timer 0.

// Doi API_KEY thanh chuoi rieng truoc khi dua thiet bi vao mang thuc te.
#define API_KEY           "doi-chuoi-nay"

// ==================================================
// 4. GIAO TIEP VOI FLASK
// ==================================================
// Windows Mobile Hotspot host/gateway address.
#define DEVICE_TOKEN       "123456"
#define STATUS_INTERVAL_MS 2000
#define KEYPAD_TIMEOUT_MS 10000

struct KeyEvent {
  char key;
  uint32_t session;
  uint32_t receivedAt;
};
static QueueHandle_t keyQueue = NULL;
static uint32_t usbSession = 0;
static usb_host_client_handle_t usbClient = NULL;
static usb_device_handle_t usbDevice = NULL;
static usb_transfer_t* usbRx = NULL;
static usb_transfer_t* usbControl = NULL;
static uint8_t usbInterface = 0;
static uint8_t usbBulkIn = 0;
static uint8_t usbAddress = 0;
static bool usbGone = false;
static bool usbDetached = false;
static uint8_t usbRetryAddress = 0;
static uint32_t usbRetryAt = 0;
static uint8_t usbRxFailures = 0;
static bool keypadConnected = false;
static volatile bool usbHostStarted = false;
static volatile uint32_t keypadKeysReceived = 0;
static uint32_t keypadDisconnects = 0;
static int keypadLastUsbStatus = 0;
static int keypadLastUsbError = 0;
static bool rxInFlight = false;
static bool controlInFlight = false;
static bool rxDone = false;
static bool controlDone = false;
static bool controlOk = false;
static uint8_t ftdiStep = 0;
static char usbLine[16];
static size_t usbLineLength = 0;
static bool usbLineInvalid = false;

static void usbControlComplete(usb_transfer_t* transfer) {
  controlOk = transfer->status == USB_TRANSFER_STATUS_COMPLETED;
  controlDone = true;
  controlInFlight = false;
}

static void usbRxComplete(usb_transfer_t* transfer) {
  if (transfer->status == USB_TRANSFER_STATUS_COMPLETED) {
    for (int i = 0; i < transfer->actual_num_bytes; ++i) {
      if (i % 64 < 2) continue; // FTDI status bytes precede each 64-byte packet.
      const char c = (char)transfer->data_buffer[i];
      if (c == '\r' || c == '\n') {
        if (!usbLineInvalid && usbLineLength == 5 &&
            memcmp(usbLine, "KEY:", 4) == 0 &&
            ((usbLine[4] >= '0' && usbLine[4] <= '9') ||
             usbLine[4] == '*' || usbLine[4] == '#')) {
          const KeyEvent event = {usbLine[4], __atomic_load_n(&usbSession, __ATOMIC_RELAXED), millis()};
          if (keyQueue && xQueueSend(keyQueue, &event, 0) != pdTRUE) {
            __atomic_add_fetch(&usbSession, 1, __ATOMIC_RELAXED);
          } else {
            __atomic_add_fetch(&keypadKeysReceived, 1, __ATOMIC_RELAXED);
          }
          Serial.println("[KEYPAD] Key received");
        }
        usbLineLength = 0;
        usbLineInvalid = false;
      } else if (c < 32 || c > 126 || usbLineLength >= sizeof(usbLine)) {
        usbLineInvalid = true;
      } else if (!usbLineInvalid) {
        usbLine[usbLineLength++] = c;
      }
    }
  } else {
    ++usbRxFailures;
    keypadLastUsbStatus = transfer->status;
    Serial.printf("[KEYPAD] USB read status=%d (retry %u)\n", transfer->status, usbRxFailures);
    if (transfer->status == USB_TRANSFER_STATUS_NO_DEVICE || usbRxFailures >= 3) {
      usbGone = true;
      __atomic_add_fetch(&usbSession, 1, __ATOMIC_RELAXED);
    }
  }
  if (transfer->status == USB_TRANSFER_STATUS_COMPLETED) usbRxFailures = 0;
  rxDone = true;
  rxInFlight = false;
}

static void usbClientEvent(const usb_host_client_event_msg_t* event, void*) {
  if (event->event == USB_HOST_CLIENT_EVENT_NEW_DEV) {
    usbAddress = event->new_dev.address;
    usbDetached = false;
    usbRetryAt = 0;
    Serial.printf("[KEYPAD] USB device address=%u\n", usbAddress);
  } else if (event->event == USB_HOST_CLIENT_EVENT_DEV_GONE &&
              event->dev_gone.dev_hdl == usbDevice) {
    keypadLastUsbStatus = USB_TRANSFER_STATUS_NO_DEVICE;
    usbDetached = true;
    usbRetryAddress = 0;
    usbGone = true;
    __atomic_add_fetch(&usbSession, 1, __ATOMIC_RELAXED);
  }
}

static void closeUsbDevice() {
  if (!usbDevice || rxInFlight || controlInFlight) return;
  const bool retry = !usbDetached;
  const uint8_t address = usbRetryAddress;
  if (usbRx) usb_host_transfer_free(usbRx);
  if (usbControl) usb_host_transfer_free(usbControl);
  usbRx = NULL;
  usbControl = NULL;
  usb_host_interface_release(usbClient, usbDevice, usbInterface);
  usb_host_device_close(usbClient, usbDevice);
  usbDevice = NULL;
  keypadConnected = false;
  ++keypadDisconnects;
  Serial.printf("[KEYPAD] FTDI disconnected: retry=%d error=%d rx=%d\n",
                retry, keypadLastUsbError, keypadLastUsbStatus);
  usbLineLength = 0;
  usbLineInvalid = false;
  usbGone = false;
  rxDone = false;
  controlDone = false;
  ftdiStep = 0;
  usbRxFailures = 0;
  if (retry) {
    usbAddress = address;
    usbRetryAt = millis() + 5000;
  } else {
    usbAddress = 0;
  }
}

static void openFtdi(uint8_t address) {
  usb_device_handle_t device = NULL;
  const esp_err_t openResult = usb_host_device_open(usbClient, address, &device);
  if (openResult != ESP_OK) {
    keypadLastUsbError = openResult;
    Serial.printf("[KEYPAD] USB open failed: %s\n", esp_err_to_name(openResult));
    return;
  }
  const usb_device_desc_t* descriptor = NULL;
  const usb_config_desc_t* config = NULL;
  if (usb_host_get_device_descriptor(device, &descriptor) != ESP_OK || !descriptor ||
      descriptor->idVendor != 0x0403 ||
      usb_host_get_active_config_descriptor(device, &config) != ESP_OK || !config) {
    keypadLastUsbError = descriptor ? descriptor->idVendor : -1;
    Serial.println("USB adapter unsupported or descriptor unavailable");
    usb_host_device_close(usbClient, device);
    return;
  }

  uint8_t interfaceNumber = 0xFF, alternate = 0, inEndpoint = 0;
  int offset = 0;
  const usb_standard_desc_t* current = (const usb_standard_desc_t*)config;
  while ((current = usb_parse_next_descriptor(current, config->wTotalLength, &offset)) != NULL) {
    if (current->bDescriptorType != USB_B_DESCRIPTOR_TYPE_INTERFACE ||
        current->bLength < sizeof(usb_intf_desc_t)) continue;
    const usb_intf_desc_t* iface = (const usb_intf_desc_t*)current;
    if (iface->bInterfaceClass != 0xFF) continue;
    uint8_t candidateIn = 0, candidateOut = 0;
    int endpointOffset = offset;
    const usb_standard_desc_t* endpointDesc = current;
    for (uint8_t i = 0; i < iface->bNumEndpoints; ++i) {
      endpointDesc = usb_parse_next_descriptor(endpointDesc, config->wTotalLength, &endpointOffset);
      if (!endpointDesc) break;
      if (endpointDesc->bDescriptorType != USB_B_DESCRIPTOR_TYPE_ENDPOINT ||
          endpointDesc->bLength < sizeof(usb_ep_desc_t)) continue;
      const usb_ep_desc_t* ep = (const usb_ep_desc_t*)endpointDesc;
      if ((ep->bmAttributes & USB_BM_ATTRIBUTES_XFERTYPE_MASK) != USB_BM_ATTRIBUTES_XFER_BULK) continue;
      if (ep->bEndpointAddress & USB_B_ENDPOINT_ADDRESS_EP_DIR_MASK) candidateIn = ep->bEndpointAddress;
      else candidateOut = ep->bEndpointAddress;
    }
    if (candidateIn && candidateOut) {
      interfaceNumber = iface->bInterfaceNumber;
      alternate = iface->bAlternateSetting;
      inEndpoint = candidateIn;
      break;
    }
  }
  const esp_err_t claimResult = inEndpoint ? usb_host_interface_claim(usbClient, device, interfaceNumber, alternate) : ESP_ERR_NOT_FOUND;
  if (claimResult != ESP_OK) {
    keypadLastUsbError = claimResult;
    Serial.println("FTDI bulk interface unavailable");
    usb_host_device_close(usbClient, device);
    return;
  }
  usbInterface = interfaceNumber;
  if (usb_host_transfer_alloc(64, 0, &usbRx) != ESP_OK ||
      usb_host_transfer_alloc(USB_SETUP_PACKET_SIZE, 0, &usbControl) != ESP_OK) {
    Serial.println("FTDI transfer allocation failed");
    if (usbRx) usb_host_transfer_free(usbRx);
    if (usbControl) usb_host_transfer_free(usbControl);
    usbRx = NULL;
    usbControl = NULL;
    usb_host_interface_release(usbClient, device, interfaceNumber);
    usb_host_device_close(usbClient, device);
    return;
  }
  usbDevice = device;
  usbRetryAddress = address;
  usbBulkIn = inEndpoint;
  ftdiStep = 0;
  keypadConnected = false;
  usbGone = false;
  usbLineLength = 0;
  usbLineInvalid = false;
  usbRxFailures = 0;
  keypadLastUsbStatus = 0;
  __atomic_add_fetch(&usbSession, 1, __ATOMIC_RELAXED);
  Serial.println("FTDI connected; configuring 9600 8N1");
}

static bool submitFtdiControl(uint8_t request, uint16_t value) {
  memset(usbControl->data_buffer, 0, usbControl->data_buffer_size);
  usb_setup_packet_t* setup = (usb_setup_packet_t*)usbControl->data_buffer;
  setup->bmRequestType = USB_BM_REQUEST_TYPE_DIR_OUT |
                         USB_BM_REQUEST_TYPE_TYPE_VENDOR |
                         USB_BM_REQUEST_TYPE_RECIP_DEVICE;
  setup->bRequest = request;
  setup->wValue = value;
  setup->wIndex = usbInterface;
  setup->wLength = 0;
  usbControl->device_handle = usbDevice;
  usbControl->bEndpointAddress = 0;
  usbControl->num_bytes = USB_SETUP_PACKET_SIZE;
  usbControl->callback = usbControlComplete;
  usbControl->context = NULL;
  const esp_err_t result = usb_host_transfer_submit_control(usbClient, usbControl);
  controlInFlight = result == ESP_OK;
  if (!controlInFlight) keypadLastUsbError = result;
  return controlInFlight;
}

static bool submitFtdiRx() {
  usbRx->device_handle = usbDevice;
  usbRx->bEndpointAddress = usbBulkIn;
  usbRx->num_bytes = 64;
  usbRx->callback = usbRxComplete;
  usbRx->context = NULL;
  const esp_err_t result = usb_host_transfer_submit(usbRx);
  rxInFlight = result == ESP_OK;
  if (!rxInFlight) keypadLastUsbError = result;
  return rxInFlight;
}

static void usbHostDaemon(void*) {
  for (;;) {
    uint32_t flags = 0;
    usb_host_lib_handle_events(pdMS_TO_TICKS(20), &flags);
  }
}

static void usbClientTask(void*) {
  for (;;) {
    usb_host_client_handle_events(usbClient, pdMS_TO_TICKS(20));
    if (usbGone) {
      if (!rxInFlight && !controlInFlight) closeUsbDevice();
      continue;
    }
    if (!usbDevice) {
      if (usbAddress && (int32_t)(millis() - usbRetryAt) >= 0) {
        const uint8_t address = usbAddress;
        usbAddress = 0;
        openFtdi(address);
      }
      continue;
    }
    if (controlDone) {
      controlDone = false;
      if (!controlOk) {
        keypadLastUsbError = -100 - ftdiStep;
        usbGone = true;
        __atomic_add_fetch(&usbSession, 1, __ATOMIC_RELAXED);
      } else if (ftdiStep == 4 && !keypadConnected) {
        keypadConnected = true;
        Serial.println("[KEYPAD] FTDI ready (9600 baud)");
      }
    }
    if (rxDone) rxDone = false;
    if (usbGone) {
      __atomic_add_fetch(&usbSession, 1, __ATOMIC_RELAXED);
      continue;
    }
    if (ftdiStep < 4 && !controlInFlight) {
      static const uint8_t requests[] = {0, 3, 4, 1};
      static const uint16_t values[] = {0, 0x4138, 0x0008, 0x0303};
      if (submitFtdiControl(requests[ftdiStep], values[ftdiStep])) ++ftdiStep;
      else {
        usbGone = true;
        __atomic_add_fetch(&usbSession, 1, __ATOMIC_RELAXED);
      }
    } else if (ftdiStep == 4 && !controlInFlight && !rxInFlight && !submitFtdiRx()) {
      usbGone = true;
      __atomic_add_fetch(&usbSession, 1, __ATOMIC_RELAXED);
    }
  }
}

static void keypadTask(void*) {
  char pin[13] = {};
  size_t length = 0;
  uint32_t lastKeyAt = 0;
  uint32_t session = __atomic_load_n(&usbSession, __ATOMIC_RELAXED);
  KeyEvent event;
  for (;;) {
    const bool received = xQueueReceive(keyQueue, &event, pdMS_TO_TICKS(100)) == pdTRUE;
    const uint32_t currentSession = __atomic_load_n(&usbSession, __ATOMIC_RELAXED);
    if (session != currentSession) {
      memset(pin, 0, sizeof(pin));
      length = 0;
      session = currentSession;
    }
    if (length && (uint32_t)(millis() - lastKeyAt) >= KEYPAD_TIMEOUT_MS) {
      memset(pin, 0, sizeof(pin));
      length = 0;
    }
    if (!received || event.session != session ||
        (uint32_t)(millis() - event.receivedAt) >= KEYPAD_TIMEOUT_MS) continue;
    if (length && (uint32_t)(event.receivedAt - lastKeyAt) >= KEYPAD_TIMEOUT_MS) {
      memset(pin, 0, sizeof(pin));
      length = 0;
    }
    lastKeyAt = event.receivedAt;
    if (event.key == '*') {
      memset(pin, 0, sizeof(pin));
      length = 0;
    } else if (event.key >= '0' && event.key <= '9') {
      if (length < 12) pin[length++] = event.key;
      else {
        memset(pin, 0, sizeof(pin));
        length = 0;
      }
    } else if (event.key == '#') {
      if (!length || WiFi.status() != WL_CONNECTED ||
          session != __atomic_load_n(&usbSession, __ATOMIC_RELAXED)) {
        memset(pin, 0, sizeof(pin));
        length = 0;
        continue;
      }
      char body[32];
      snprintf(body, sizeof(body), "{\"password\":\"%s\"}", pin);
      memset(pin, 0, sizeof(pin));
      length = 0;
      HTTPClient http;
      http.setConnectTimeout(1500);
      http.setTimeout(2500);
      if (http.begin("http://" + flaskHost + ":5000/api/device/keypad")) {
        http.addHeader("Content-Type", "application/json");
        http.addHeader("X-Token", DEVICE_TOKEN);
        http.addHeader("Connection", "close");
        const int code = http.POST((uint8_t*)body, strlen(body));
        Serial.printf("[KEYPAD] Flask HTTP=%d\n", code);
        http.end();
      } else {
        Serial.println("[KEYPAD] Flask connection unavailable");
      }
      memset(body, 0, sizeof(body));
    }
  }
}

static void startKeypadUsb() {
  keyQueue = xQueueCreate(32, sizeof(KeyEvent));
  if (!keyQueue) {
    Serial.println("Keypad queue allocation failed");
    return;
  }
  const usb_host_config_t hostConfig = {
    .skip_phy_setup = false, .intr_flags = ESP_INTR_FLAG_LEVEL1, .enum_filter_cb = nullptr
  };
  if (usb_host_install(&hostConfig) != ESP_OK) {
    Serial.println("USB host install failed");
    return;
  }
  const usb_host_client_config_t clientConfig = {
    .is_synchronous = false, .max_num_event_msg = 5,
    .async = {.client_event_callback = usbClientEvent, .callback_arg = nullptr}
  };
  if (usb_host_client_register(&clientConfig, &usbClient) != ESP_OK) {
    Serial.println("USB host client registration failed");
    usb_host_uninstall();
    return;
  }
  usbHostStarted = true;
  Serial.println("[KEYPAD] USB host started; waiting for FTDI adapter");
  if (xTaskCreate(usbHostDaemon, "usbHostDaemon", 4096, NULL, 5, NULL) != pdPASS ||
      xTaskCreate(usbClientTask, "usbClient", 6144, NULL, 5, NULL) != pdPASS ||
      xTaskCreate(keypadTask, "keypad", 6144, NULL, 1, NULL) != pdPASS) {
    Serial.println("Keypad USB task startup failed");
  }
}

// ==================================================
// 5. BIEN TOAN CUC
// ==================================================
httpd_handle_t httpd_main = NULL;

volatile bool camEnabled = true;
volatile uint32_t camReinitCount = 0;
volatile bool doorOpen = false;

static uint32_t doorOpenedAt = 0;
static bool servoPwmReady = false;
static int servoAngle = SERVO_LOCK_ANGLE;
static bool servoOpened = false;
static bool servoClosed = false;

static String configPage(const String& message = "") {
  String page = F("<!doctype html><html lang='vi'><meta name='viewport' content='width=device-width,initial-scale=1'>"
                  "<meta charset='utf-8'><title>SmartDoor Wi-Fi</title><style>body{font:16px system-ui;max-width:480px;margin:30px auto;padding:0 16px}"
                  "input,button{box-sizing:border-box;width:100%;padding:12px;margin:7px 0}button{background:#14532d;color:white;border:0;border-radius:8px}</style>"
                  "<h2>Cấu hình Wi-Fi SmartDoor</h2><p>Nhập Wi-Fi mà ESP32 và laptop chạy Flask cùng truy cập được.</p><form method='post' action='/save'>"
                  "<label>Tên Wi-Fi (SSID)</label><input name='ssid' value='TripT Gaming Zone' required maxlength='32'>"
                  "<label>Mật khẩu Wi-Fi</label><input name='password' type='password' maxlength='64'>"
                  "<label>IP laptop chạy Flask</label><input name='host' value='192.168.1.27' required>"
                  "<button type='submit'>Lưu và khởi động lại</button></form>");
  if (message.length()) page += "<p>" + message + "</p>";
  page += F("</html>");
  return page;
}

static void startSetupPortal() {
  if (setupPortalActive) return;
  WiFi.mode(WIFI_AP_STA);
  String suffix = WiFi.softAPmacAddress();
  suffix.replace(":", "");
  const String apName = "SmartDoor-" + suffix.substring(suffix.length() - 4);
  if (!WiFi.softAP(apName.c_str(), "DoorSetup8")) {
    Serial.println("Wi-Fi setup AP FAILED; check power and Wi-Fi initialization.");
    return;
  }
  setupPortalActive = true;
  setupServer.on("/", HTTP_GET, []() {
    if (setupServer.client().remoteIP() != WiFi.softAPIP() &&
        !setupServer.client().remoteIP().toString().startsWith("192.168.4.")) {
      setupServer.send(403, "text/plain", "Connect to SmartDoor setup Wi-Fi first");
      return;
    }
    setupServer.send(200, "text/html; charset=utf-8", configPage());
  });
  setupServer.on("/save", HTTP_POST, []() {
    if (!setupServer.client().remoteIP().toString().startsWith("192.168.4.")) {
      setupServer.send(403, "text/plain", "Connect to SmartDoor setup Wi-Fi first");
      return;
    }
    const String ssid = setupServer.arg("ssid");
    const String password = setupServer.arg("password");
    const String host = setupServer.arg("host");
    IPAddress flaskIp;
    if (!ssid.length() || password.length() < 8 || password.length() > 63 ||
        !flaskIp.fromString(host)) {
      setupServer.send(400, "text/plain; charset=utf-8", "Check SSID, Wi-Fi password (8-63 characters) and laptop IPv4 address.");
      return;
    }
    networkPrefs.begin("network", false);
    networkPrefs.putString("ssid", ssid);
    networkPrefs.putString("password", password);
    networkPrefs.putString("flask", host);
    networkPrefs.end();
    setupServer.send(200, "text/html; charset=utf-8", "Đã lưu cấu hình. ESP32 đang khởi động lại...");
    delay(700);
    ESP.restart();
  });
  setupServer.begin();
  Serial.printf("Wi-Fi setup AP: %s, IP=%s, page: http://%s:8080/\n",
                apName.c_str(), WiFi.softAPIP().toString().c_str(), WiFi.softAPIP().toString().c_str());
}

static bool connectConfiguredWifi() {
  networkPrefs.begin("network", true);
  wifiSsid = networkPrefs.getString("ssid", "TripT Gaming Zone");
  wifiPassword = networkPrefs.getString("password", "");
  flaskHost = networkPrefs.getString("flask", "192.168.1.27");
  networkPrefs.end();

  if (wifiPassword.isEmpty()) {
    Serial.println("No Wi-Fi password saved; starting configuration portal.");
    startSetupPortal();
    return false;
  }

  WiFi.mode(WIFI_STA);
  WiFi.persistent(false);
  WiFi.setSleep(false);
  WiFi.setAutoReconnect(true);
  WiFi.begin(wifiSsid.c_str(), wifiPassword.c_str());
  lastWifiAttempt = millis();
  Serial.printf("Connecting Wi-Fi '%s'", wifiSsid.c_str());
  const uint32_t startedAt = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - startedAt < 20000) {
    delay(500);
    Serial.print('.');
  }
  Serial.println();
  if (WiFi.status() == WL_CONNECTED) {
    // Windows Mobile Hotspot uses its own gateway, not the laptop's upstream Wi-Fi IP.
    if (wifiSsid == "tt") flaskHost = WiFi.gatewayIP().toString();
    Serial.printf("Wi-Fi connected: ESP32=%s, Flask=%s\n",
                  WiFi.localIP().toString().c_str(), flaskHost.c_str());
    return true;
  }
  Serial.println("Wi-Fi unavailable; starting configuration portal.");
  startSetupPortal();
  return false;
}

SemaphoreHandle_t frameMutex = NULL;

// Anh moi nhat do cameraTask cap nhat.
struct Frame {
  uint8_t* buf = NULL;
  size_t cap = 0;
  size_t len = 0;
  uint32_t seq = 0;
  uint32_t ts = 0;
};
static Frame latest;

// Buffer rieng de handler /capture sao chep anh truoc khi gui qua HTTP.
struct FrameCopy {
  uint8_t* buf = NULL;
  size_t cap = 0;
  size_t len = 0;
  uint32_t seq = 0;
  uint32_t ts = 0;
};
static FrameCopy capBuf;

// ==================================================
// 6. QUAN LY BO NHO
// ==================================================
static bool ensureCapacity(uint8_t** buffer, size_t* capacity, size_t required) {
  if (required == 0) return false;
  if (*capacity >= required) return true;

  const size_t newCapacity = required + required / 4 + 1024;

  // Uu tien PSRAM de tranh chiem bo nho RAM trong cua ESP32-S3.
  uint8_t* newBuffer = (uint8_t*)heap_caps_realloc(
    *buffer,
    newCapacity,
    MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT
  );

  // Neu khong cap phat duoc tren PSRAM, thu bo nho 8-bit lam phuong an du phong.
  // Neu realloc that bai, buffer cu van con nguyen nen co the sao chep sang buffer moi.
  if (!newBuffer) {
    newBuffer = (uint8_t*)heap_caps_malloc(newCapacity, MALLOC_CAP_8BIT);
    if (!newBuffer) return false;

    if (*buffer && *capacity > 0) {
      const size_t copyLength = (*capacity < newCapacity) ? *capacity : newCapacity;
      memcpy(newBuffer, *buffer, copyLength);
      heap_caps_free(*buffer);
    }
  }

  *buffer = newBuffer;
  *capacity = newCapacity;
  return true;
}

// Camera task goi ham nay de cap nhat anh moi nhat.
static bool storeFrame(camera_fb_t* fb) {
  if (!fb || !fb->buf || fb->len == 0 || fb->len > MAX_FRAME_SIZE_BYTES) {
    return false;
  }

  if (xSemaphoreTake(frameMutex, pdMS_TO_TICKS(200)) != pdTRUE) {
    return false;
  }

  const bool allocated = ensureCapacity(&latest.buf, &latest.cap, fb->len);
  if (allocated) {
    memcpy(latest.buf, fb->buf, fb->len);
    latest.len = fb->len;
    latest.ts = millis();
    latest.seq++;
  }

  xSemaphoreGive(frameMutex);
  return allocated;
}

// Sao chep anh moi nhat sang buffer cua HTTP handler.
// Khong giu mutex trong luc gui anh qua mang.
static bool copyLatestFrame(FrameCopy& destination) {
  if (xSemaphoreTake(frameMutex, pdMS_TO_TICKS(200)) != pdTRUE) {
    return false;
  }

  bool copied = false;
  const bool hasFreshFrame =
    latest.len > 0 &&
    (uint32_t)(millis() - latest.ts) <= FRAME_MAX_AGE_MS;

  if (hasFreshFrame && ensureCapacity(&destination.buf, &destination.cap, latest.len)) {
    memcpy(destination.buf, latest.buf, latest.len);
    destination.len = latest.len;
    destination.seq = latest.seq;
    destination.ts = latest.ts;
    copied = true;
  }

  xSemaphoreGive(frameMutex);
  return copied;
}

static void readFrameStats(uint32_t& sequence, uint32_t& timestamp, size_t& length) {
  sequence = 0;
  timestamp = 0;
  length = 0;

  if (frameMutex && xSemaphoreTake(frameMutex, pdMS_TO_TICKS(100)) == pdTRUE) {
    sequence = latest.seq;
    timestamp = latest.ts;
    length = latest.len;
    xSemaphoreGive(frameMutex);
  }
}

// ==================================================
// 7. KHOI TAO CAMERA
// ==================================================
static void applySensorSettings() {
  sensor_t* sensor = esp_camera_sensor_get();
  if (!sensor) return;

  sensor->set_vflip(sensor, 1);
  sensor->set_hmirror(sensor, 0);
  sensor->set_whitebal(sensor, 1);
  sensor->set_awb_gain(sensor, 1);
  sensor->set_wb_mode(sensor, 0);
  sensor->set_brightness(sensor, 1);
}

static bool initCamera() {
  camera_config_t config = {};

  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;

  // Pinout giu theo file code ban dau cua ban.
  config.pin_d0 = 11;
  config.pin_d1 = 9;
  config.pin_d2 = 8;
  config.pin_d3 = 10;
  config.pin_d4 = 12;
  config.pin_d5 = 18;
  config.pin_d6 = 17;
  config.pin_d7 = 16;

  config.pin_xclk = 15;
  config.pin_pclk = 13;
  config.pin_vsync = 6;
  config.pin_href = 7;

  config.pin_sccb_sda = 4;
  config.pin_sccb_scl = 5;

  config.pin_pwdn = -1;
  config.pin_reset = -1;

  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;
  const bool hasPsram = psramFound();
  config.frame_size = hasPsram ? FRAME_SIZE : FRAMESIZE_QVGA;
  config.jpeg_quality = JPEG_QUALITY;

  // Without PSRAM, a single framebuffer avoids a second DRAM allocation.
  config.fb_count = hasPsram ? 2 : 1;
  config.fb_location = hasPsram ? CAMERA_FB_IN_PSRAM : CAMERA_FB_IN_DRAM;
  config.grab_mode = hasPsram ? CAMERA_GRAB_LATEST : CAMERA_GRAB_WHEN_EMPTY;

  esp_err_t error = esp_camera_init(&config);
  if (error != ESP_OK && !hasPsram) {
    Serial.printf("Camera QVGA init failed (0x%x), falling back to QQVGA\n", error);
    config.frame_size = FRAMESIZE_QQVGA;
    error = esp_camera_init(&config);
  }
  if (error != ESP_OK) {
    Serial.printf("Camera init that bai: 0x%x. Kiem tra PSRAM va pin camera.\n", error);
    return false;
  }

  applySensorSettings();
  return true;
}

// Chi task nay duoc phep goi esp_camera_fb_get().
static void cameraTask(void* argument) {
  int consecutiveFailures = 0;

  for (;;) {
    if (!camEnabled) {
      vTaskDelay(pdMS_TO_TICKS(200));
      continue;
    }

    camera_fb_t* fb = esp_camera_fb_get();

    if (!fb || fb->len == 0 || fb->format != PIXFORMAT_JPEG) {
      if (fb) esp_camera_fb_return(fb);

      consecutiveFailures++;
      Serial.printf("Khong lay duoc anh tu camera (%d/%d)\n",
                    consecutiveFailures, CAM_FAIL_REINIT);
      vTaskDelay(pdMS_TO_TICKS(100));

      if (consecutiveFailures >= CAM_FAIL_REINIT) {
        Serial.println("Camera loi lien tuc -> dang khoi tao lai camera");
        esp_camera_deinit();
        vTaskDelay(pdMS_TO_TICKS(500));

        const bool recovered = initCamera();
        consecutiveFailures = 0;

        if (recovered) {
          camReinitCount++;
          Serial.println("Khoi tao lai camera thanh cong");
        } else {
          Serial.println("Khoi tao lai camera that bai, se thu lai sau");
          vTaskDelay(pdMS_TO_TICKS(2000));
        }
      }
      continue;
    }

    if (fb->len > MAX_FRAME_SIZE_BYTES) {
      Serial.printf("Bo qua anh qua lon: %u bytes (gioi han %u bytes)\n",
                    (unsigned int)fb->len,
                    (unsigned int)MAX_FRAME_SIZE_BYTES);
    } else if (!storeFrame(fb)) {
      Serial.println("Khong the sao chep anh vao buffer; kiem tra bo nho");
    }

    esp_camera_fb_return(fb);
    consecutiveFailures = 0;

    // Do not capture continuously while USB host and Wi-Fi are active.
    vTaskDelay(pdMS_TO_TICKS(CAMERA_CAPTURE_INTERVAL_MS));
  }
}

// ==================================================
// 8. CAC HTTP HANDLER
// ==================================================
static esp_err_t sendCameraOff(httpd_req_t* request) {
  httpd_resp_set_status(request, "503 Service Unavailable");
  return httpd_resp_send(request, "camera off", HTTPD_RESP_USE_STRLEN);
}

// GET /capture: Flask goi de lay anh JPEG moi nhat.
static esp_err_t captureHandler(httpd_req_t* request) {
  if (!camEnabled) return sendCameraOff(request);

  if (!copyLatestFrame(capBuf)) {
    httpd_resp_set_status(request, "503 Service Unavailable");
    return httpd_resp_send(request, "no fresh frame", HTTPD_RESP_USE_STRLEN);
  }

  char sequenceHeader[20];
  char timestampHeader[20];
  snprintf(sequenceHeader, sizeof(sequenceHeader), "%lu", (unsigned long)capBuf.seq);
  snprintf(timestampHeader, sizeof(timestampHeader), "%lu", (unsigned long)capBuf.ts);

  httpd_resp_set_type(request, "image/jpeg");
  httpd_resp_set_hdr(request, "Cache-Control", "no-store, no-cache, must-revalidate");
  httpd_resp_set_hdr(request, "Pragma", "no-cache");
  httpd_resp_set_hdr(request, "X-Frame-Seq", sequenceHeader);
  httpd_resp_set_hdr(request, "X-Frame-Timestamp", timestampHeader);

  // Buffer capBuf rieng, khong giu frameMutex trong luc gui du lieu.
  return httpd_resp_send(request, (const char*)capBuf.buf, capBuf.len);
}

// GET /status: thong tin debug camera, Wi-Fi va bo nho.
static esp_err_t statusHandler(httpd_req_t* request) {
  uint32_t sequence, timestamp;
  size_t frameLength;
  readFrameStats(sequence, timestamp, frameLength);

  char json[504];
  snprintf(
    json, sizeof(json),
    "{\"cam\":%s,\"door\":\"%s\",\"keypad_usb\":%s,\"keypad_connected\":%s,\"keypad_keys\":%lu,\"keypad_disconnects\":%lu,\"keypad_last_usb_status\":%d,\"keypad_usb_error\":%d,\"rssi\":%d,\"uptime_s\":%lu,\"frames\":%lu,"
    "\"frame_ts\":%lu,\"frame_bytes\":%u,\"cam_reinit\":%lu,"
    "\"reset_reason\":%d,\"servo_pwm\":%s,\"servo_angle\":%d,\"free_heap\":%u,\"min_free_heap\":%u,\"free_psram\":%u}",
    camEnabled ? "true" : "false",
    doorOpen ? "open" : "locked",
    usbHostStarted ? "true" : "false",
    keypadConnected ? "true" : "false",
    (unsigned long)__atomic_load_n(&keypadKeysReceived, __ATOMIC_RELAXED),
    (unsigned long)keypadDisconnects,
    keypadLastUsbStatus,
    keypadLastUsbError,
    WiFi.status() == WL_CONNECTED ? WiFi.RSSI() : 0,
    (unsigned long)(millis() / 1000),
    (unsigned long)sequence,
    (unsigned long)timestamp,
    (unsigned int)frameLength,
    (unsigned long)camReinitCount,
    (int)esp_reset_reason(),
    servoPwmReady ? "true" : "false",
    servoAngle,
    (unsigned int)ESP.getFreeHeap(),
    (unsigned int)ESP.getMinFreeHeap(),
    (unsigned int)heap_caps_get_free_size(MALLOC_CAP_SPIRAM)
  );

  httpd_resp_set_type(request, "application/json");
  httpd_resp_set_hdr(request, "Cache-Control", "no-store");
  return httpd_resp_send(request, json, HTTPD_RESP_USE_STRLEN);
}

// GET /cam?on=1 hoac /cam?on=0: bat/tat viec chup anh.
static esp_err_t camHandler(httpd_req_t* request) {
  char query[32];
  char value[8];

  if (httpd_req_get_url_query_str(request, query, sizeof(query)) == ESP_OK &&
      httpd_query_key_value(query, "on", value, sizeof(value)) == ESP_OK) {
    camEnabled = (value[0] == '1');
  }

  return httpd_resp_send(
    request,
    camEnabled ? "camera on" : "camera off",
    HTTPD_RESP_USE_STRLEN
  );
}

// ==================================================
// 9. DIEU KHIEN CUA SERVO VA LED
// ==================================================
static void servoWrite(int angle) {
  angle = constrain(angle, 0, 180);
  if (!servoPwmReady) return;

  // Servo 50 Hz, xung dieu khien khoang 500-2400 us.
  const uint32_t pulseUs = 500 + (uint32_t)angle * 1900 / 180;
  const uint32_t maxDuty = (1UL << SERVO_RESOLUTION) - 1UL;
  const uint32_t duty = (uint32_t)((uint64_t)pulseUs * maxDuty / 20000ULL);

  ledcWrite(SERVO_PIN, duty);
  servoAngle = angle;
  Serial.printf("Servo GPIO1: %d degrees, PWM duty=%lu\n", angle, (unsigned long)duty);
}

static void setDoor(bool open) {
  doorOpen = open;
  if (open) {
    doorOpenedAt = millis();
    servoOpened = false;
    servoClosed = false;
    servoWrite(SERVO_LOCK_ANGLE);
  } else {
    servoWrite(SERVO_LOCK_ANGLE);
  }
  digitalWrite(RELAY_PIN, open ? HIGH : LOW);
  digitalWrite(LED_PIN, open ? LOW : HIGH);
  digitalWrite(LED_GREEN_PIN, open ? HIGH : LOW);
  Serial.printf("Door %s: relay GPIO14 %s\n", open ? "open" : "locked",
                open ? "HIGH" : "LOW");
}

// Kiem tra key trong query string de han che lenh dieu khien cua/LED.
static bool authOk(httpd_req_t* request) {
  char query[128];
  char key[40];

  if (httpd_req_get_url_query_str(request, query, sizeof(query)) != ESP_OK) {
    return false;
  }
  if (httpd_query_key_value(query, "key", key, sizeof(key)) != ESP_OK) {
    return false;
  }

  return strcmp(key, API_KEY) == 0;
}

static esp_err_t unauthorized(httpd_req_t* request) {
  httpd_resp_set_status(request, "401 Unauthorized");
  return httpd_resp_send(request, "unauthorized", HTTPD_RESP_USE_STRLEN);
}

// GET /door?open=1&key=... mo cua; tu dong khoa lai sau DOOR_OPEN_MS.
// GET /door?open=0&key=... khoa cua ngay.
static esp_err_t doorHandler(httpd_req_t* request) {
  if (!authOk(request)) return unauthorized(request);

  char query[128];
  char value[8];
  if (httpd_req_get_url_query_str(request, query, sizeof(query)) == ESP_OK &&
      httpd_query_key_value(query, "open", value, sizeof(value)) == ESP_OK) {
    setDoor(value[0] == '1');
  }

  return httpd_resp_send(
    request,
    doorOpen ? "open" : "locked",
    HTTPD_RESP_USE_STRLEN
  );
}

// GET /led?on=1&key=... hoac /led?on=0&key=...
static esp_err_t ledHandler(httpd_req_t* request) {
  if (!authOk(request)) return unauthorized(request);

  char query[128];
  char value[8];
  if (httpd_req_get_url_query_str(request, query, sizeof(query)) == ESP_OK &&
      httpd_query_key_value(query, "on", value, sizeof(value)) == ESP_OK) {
    digitalWrite(LED_PIN, value[0] == '1' ? HIGH : LOW);
  }

  return httpd_resp_send(request, "ok", HTTPD_RESP_USE_STRLEN);
}

// GET /green?on=1&key=... controls the external active-HIGH LED on GPIO48.
static esp_err_t greenHandler(httpd_req_t* request) {
  if (!authOk(request)) return unauthorized(request);

  char query[128];
  char value[8];
  const bool on = httpd_req_get_url_query_str(request, query, sizeof(query)) == ESP_OK &&
                  httpd_query_key_value(query, "on", value, sizeof(value)) == ESP_OK &&
                  value[0] == '1';
  digitalWrite(LED_GREEN_PIN, on ? HIGH : LOW);
  return httpd_resp_send(request, on ? "green on" : "green off", HTTPD_RESP_USE_STRLEN);
}

// ==================================================
// 10. KHOI DONG MOT HTTP SERVER DUY NHAT TREN PORT 80
// ==================================================
static bool startHttpServer() {
  httpd_config_t config = HTTPD_DEFAULT_CONFIG();
  config.server_port = 80;
  config.ctrl_port = 32768;
  config.max_open_sockets = 4;
  config.lru_purge_enable = true;
  config.recv_wait_timeout = 5;
  config.send_wait_timeout = 5;
  config.stack_size = 6144;

  if (httpd_start(&httpd_main, &config) != ESP_OK) {
    Serial.println("Loi khoi dong HTTP server tren port 80");
    httpd_main = NULL;
    return false;
  }

  httpd_uri_t captureUri = {};
  captureUri.uri = "/capture";
  captureUri.method = HTTP_GET;
  captureUri.handler = captureHandler;

  httpd_uri_t statusUri = {};
  statusUri.uri = "/status";
  statusUri.method = HTTP_GET;
  statusUri.handler = statusHandler;

  httpd_uri_t camUri = {};
  camUri.uri = "/cam";
  camUri.method = HTTP_GET;
  camUri.handler = camHandler;

  httpd_uri_t doorUri = {};
  doorUri.uri = "/door";
  doorUri.method = HTTP_GET;
  doorUri.handler = doorHandler;

  httpd_uri_t ledUri = {};
  ledUri.uri = "/led";
  ledUri.method = HTTP_GET;
  ledUri.handler = ledHandler;

  httpd_uri_t greenUri = {};
  greenUri.uri = "/green";
  greenUri.method = HTTP_GET;
  greenUri.handler = greenHandler;

  bool registered = true;
  if (httpd_register_uri_handler(httpd_main, &captureUri) != ESP_OK) registered = false;
  if (httpd_register_uri_handler(httpd_main, &statusUri) != ESP_OK) registered = false;
  if (httpd_register_uri_handler(httpd_main, &camUri) != ESP_OK) registered = false;
  if (httpd_register_uri_handler(httpd_main, &doorUri) != ESP_OK) registered = false;
  if (httpd_register_uri_handler(httpd_main, &ledUri) != ESP_OK) registered = false;
  if (httpd_register_uri_handler(httpd_main, &greenUri) != ESP_OK) registered = false;

  if (!registered) {
    Serial.println("Canh bao: co endpoint dang ky that bai");
  }

  Serial.println("HTTP server OK - chi su dung port 80");
  Serial.println("Endpoints: /capture /status /cam /door /led /green");
  return registered;
}

// ==================================================
// 11. GUI TRANG THAI LEN FLASK VA NHAN LENH CAMERA
// ==================================================
static bool parseCameraCommand(const String& response, bool& command) {
  const int keyPosition = response.indexOf("\"cam\"");
  if (keyPosition < 0) return false;

  const int colonPosition = response.indexOf(':', keyPosition);
  if (colonPosition < 0) return false;

  int valuePosition = colonPosition + 1;
  while (valuePosition < (int)response.length() &&
         (response[valuePosition] == ' ' || response[valuePosition] == '\t' ||
          response[valuePosition] == '\r' || response[valuePosition] == '\n')) {
    valuePosition++;
  }

  if (response.startsWith("true", valuePosition)) {
    command = true;
    return true;
  }
  if (response.startsWith("false", valuePosition)) {
    command = false;
    return true;
  }

  return false;
}

static void statusTask(void* argument) {
  uint32_t lastStatusLog = 0;
  for (;;) {
    vTaskDelay(pdMS_TO_TICKS(STATUS_INTERVAL_MS));

    if (WiFi.status() != WL_CONNECTED) {
      continue;
    }

    HTTPClient http;
    http.setConnectTimeout(1500);
    http.setTimeout(2500);

    const String statusUrl = "http://" + flaskHost + ":5000/api/device/status";
    if (http.begin(statusUrl)) {
      http.addHeader("Content-Type", "application/json");
      http.addHeader("X-Token", DEVICE_TOKEN);
      http.addHeader("Connection", "close");

      char body[192];
      snprintf(
        body, sizeof(body),
        "{\"cam_on\":%s,\"door\":\"%s\",\"keypad_usb\":%s,\"keypad_connected\":%s,\"keypad_keys\":%lu,\"rssi\":%d,\"uptime\":%lu,\"ip\":\"%s\"}",
        camEnabled ? "true" : "false",
        doorOpen ? "open" : "locked",
        usbHostStarted ? "true" : "false",
        keypadConnected ? "true" : "false",
        (unsigned long)__atomic_load_n(&keypadKeysReceived, __ATOMIC_RELAXED),
        WiFi.RSSI(),
        (unsigned long)(millis() / 1000),
        WiFi.localIP().toString().c_str()
      );

      const int responseCode = http.POST((uint8_t*)body, strlen(body));
      const String response = responseCode > 0 ? http.getString() : "";
      if (responseCode == HTTP_CODE_OK) {
        bool requestedCameraState = camEnabled;

        // Flask tra ve truong {"cam": true/false} theo giao tiep hien tai.
        if (parseCameraCommand(response, requestedCameraState)) {
          camEnabled = requestedCameraState;
        }
      }

      const uint32_t now = millis();
      const uint32_t logInterval = responseCode == HTTP_CODE_OK ? 10000 : 5000;
      if (lastStatusLog == 0 || (uint32_t)(now - lastStatusLog) >= logInterval) {
        Serial.printf("[STATUS] Flask HTTP=%d rssi=%d cam=%s",
                      responseCode, WiFi.RSSI(), camEnabled ? "on" : "off");
        if (responseCode < 0) {
          Serial.printf(" error=%s", http.errorToString(responseCode).c_str());
        } else if (responseCode != HTTP_CODE_OK && response.length() > 0) {
          Serial.printf(" response=%s", response.c_str());
        }
        Serial.println();
        lastStatusLog = now;
      }

      http.end();
    } else {
      Serial.println("[STATUS] Khong mo duoc ket noi toi Flask status URL");
    }
  }
}

// ==================================================
// 12. SETUP
// ==================================================
void setup() {
  Serial.begin(115200);
  pinMode(RELAY_PIN, OUTPUT);
  digitalWrite(RELAY_PIN, LOW);
  delay(1000);
  Serial.println();
  Serial.println("===== ESP32-S3-CAM KHOI DONG =====");

  WiFi.setTxPower(WIFI_POWER_11dBm);
  connectConfiguredWifi();

  if (psramFound()) {
    Serial.printf("PSRAM OK: %u bytes\n", (unsigned int)ESP.getPsramSize());
  } else {
    Serial.println("Canh bao: khong phat hien PSRAM");
  }

  frameMutex = xSemaphoreCreateMutex();
  if (!frameMutex) {
    Serial.println("Khong tao duoc frameMutex -> restart");
    delay(2000);
    ESP.restart();
  }

  // Thu khoi dong camera toi da 3 lan.
  bool cameraReady = false;
  for (int attempt = 1; attempt <= 3 && !cameraReady; attempt++) {
    Serial.printf("Khoi dong camera lan %d/3...\n", attempt);
    cameraReady = initCamera();

    if (!cameraReady) {
      esp_camera_deinit();
      delay(500);
    }
  }

  if (!cameraReady) Serial.println("Camera unavailable; Wi-Fi setup remains accessible.");
  else Serial.println("Camera OK");

  // Khoi tao LED va servo sau camera.
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  pinMode(LED_GREEN_PIN, OUTPUT);
  digitalWrite(LED_GREEN_PIN, LOW);

  servoPwmReady = ledcAttachChannel(SERVO_PIN, 50, SERVO_RESOLUTION, SERVO_LEDC_CHANNEL);
  if (!servoPwmReady) {
    Serial.println("Canh bao: khong attach duoc LEDC cho servo GPIO1");
  }
  setDoor(false);  // Mac dinh khoa cua khi cap nguon.

  // Tao camera task tren core 1.
  if (cameraReady) {
    const BaseType_t cameraTaskResult = xTaskCreatePinnedToCore(
      cameraTask, "cameraTask", 8192, NULL, 2, NULL, 1
    );
    if (cameraTaskResult != pdPASS) {
      Serial.println("Khong tao duoc cameraTask");
    }
  }

  // HTTP server chi co mot instance tren port 80.
  if (!startHttpServer()) {
    Serial.println("Can kiem tra lai viec dang ky HTTP endpoint");
  }

  // Task gui trang thai len Flask chay rieng, khong chan loop().
  const BaseType_t statusTaskResult = xTaskCreatePinnedToCore(
    statusTask,
    "statusTask",
    8192,
    NULL,
    1,
    NULL,
    0
  );

  if (statusTaskResult != pdPASS) {
    Serial.println("Canh bao: khong tao duoc statusTask");
  }

  startKeypadUsb();

  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("IP camera: ");
    Serial.println(WiFi.localIP());
    Serial.printf("Capture: http://%s/capture\n", WiFi.localIP().toString().c_str());
    Serial.printf("Status:  http://%s/status\n", WiFi.localIP().toString().c_str());
    Serial.println("Khong con endpoint /stream va port 81");
  } else {
    Serial.println("ESP32 dang mo Wi-Fi setup portal neu can doi mang.");
  }

  Serial.println("===== ESP32-S3-CAM SAN SANG =====");
}

// ==================================================
// 13. LOOP: TU KHOA CUA, NHAN WIFI VA GHI LOG
// ==================================================
void loop() {
  static uint32_t lastWifiCheck = 0;
  static uint32_t lastLog = 0;
  static uint32_t wifiDownSince = 0;

  const uint32_t now = millis();

  if (setupPortalActive) setupServer.handleClient();

  // Keep relay HIGH for 10 s; move the servo only during seconds 1-9.
  if (doorOpen) {
    const uint32_t elapsed = (uint32_t)(now - doorOpenedAt);
    if (elapsed >= DOOR_OPEN_MS) {
      setDoor(false);
    } else if (elapsed >= SERVO_END_MS) {
      if (!servoClosed) {
        servoClosed = true;
        servoWrite(SERVO_LOCK_ANGLE);
      }
    } else if (elapsed >= SERVO_START_MS && !servoOpened) {
      servoOpened = true;
      servoWrite(SERVO_OPEN_ANGLE);
    }
  }

  // Kiem tra Wi-Fi moi 2 giay.
  if ((uint32_t)(now - lastWifiCheck) >= 2000) {
    lastWifiCheck = now;

    if (WiFi.status() != WL_CONNECTED) {
      if (wifiDownSince == 0) wifiDownSince = now;

      // Auto reconnect is enabled; do not interrupt an in-progress association.
      if (!setupPortalActive && WiFi.status() == WL_DISCONNECTED &&
          (uint32_t)(now - lastWifiAttempt) >= 30000) {
        lastWifiAttempt = now;
        Serial.println("Retrying Wi-Fi connection");
        WiFi.reconnect();
      }

      if (!setupPortalActive && (uint32_t)(now - wifiDownSince) > WIFI_RESTART_AFTER_MS) {
        Serial.println("Wi-Fi unavailable -> configuration portal");
        startSetupPortal();
      }
    } else {
      wifiDownSince = 0;
    }
  }

  // Ghi thong tin tong quat moi 10 giay.
  if ((uint32_t)(now - lastLog) >= 10000) {
    lastLog = now;

    uint32_t sequence, timestamp;
    size_t frameLength;
    readFrameStats(sequence, timestamp, frameLength);

    Serial.printf(
      "[%lus] wifi=%s rssi=%d frames=%lu frame_bytes=%u cam_reinit=%lu heap=%u psram=%u\n",
      (unsigned long)(now / 1000),
      WiFi.status() == WL_CONNECTED ? "ok" : "down",
      WiFi.status() == WL_CONNECTED ? WiFi.RSSI() : 0,
      (unsigned long)sequence,
      (unsigned int)frameLength,
      (unsigned long)camReinitCount,
      (unsigned int)ESP.getFreeHeap(),
      (unsigned int)heap_caps_get_free_size(MALLOC_CAP_SPIRAM)
    );
  }

  delay(100);
}
