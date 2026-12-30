
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <math.h>

// ==================================================
// OLED CONFIGURATION
// ==================================================

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64

#define OLED_RESET -1
#define SDA_PIN 21
#define SCL_PIN 22
#define OLED_ADDRESS 0x3C

Adafruit_SSD1306 display(
  SCREEN_WIDTH,
  SCREEN_HEIGHT,
  &Wire,
  OLED_RESET
);

// ==================================================
// SCREEN SETTINGS
// ==================================================

const unsigned long SCREEN_DURATION = 5000;
const unsigned long VINYL_INTERVAL = 150;
const unsigned long OFFLINE_TIMEOUT = 5000;

unsigned long lastScreenChange = 0;
unsigned long lastVinylUpdate = 0;
unsigned long lastPacketTime = 0;

enum ScreenType {
  SYSTEM_SCREEN,
  CLOCK_SCREEN,
  MEDIA_SCREEN,
  GAME_SCREEN
};

ScreenType currentScreen = SYSTEM_SCREEN;

// ==================================================
// DATA FIELDS
// ==================================================

String fields[15];

int cpu = 0;
int ram = 0;
int gpu = 0;
int temperature = 0;
int vram = 0;
int fps = 0;

String dateValue = "--/--/----";
String timeValue = "--:--:--";
String mode = "IDLE";

String mediaTitle = "";
String mediaArtist = "";
String mediaApp = "";

String mediaPosition = "00:00";
String mediaDuration = "00:00";

String gameName = "";

bool dataReceived = false;
bool offlineScreenShown = false;

int vinylAngle = 0;

// ==================================================
// TEXT HELPER
// ==================================================

void drawCenteredText(
  const String &text,
  int y,
  uint8_t size
) {
  display.setTextSize(size);
  display.setTextColor(SSD1306_WHITE);

  int16_t x1, y1;
  uint16_t w, h;

  display.getTextBounds(
    text.c_str(),
    0,
    y,
    &x1,
    &y1,
    &w,
    &h
  );

  int x = (SCREEN_WIDTH - w) / 2;

  display.setCursor(x, y);
  display.print(text);
}

// ==================================================
// SERIAL PACKET PARSER
// Expected 15 fields separated by |
// ==================================================

void parsePacket(String input) {

  input.trim();

  int index = 0;
  int start = 0;

  for (int i = 0; i <= input.length(); i++) {

    if (
      input.charAt(i) == '|' ||
      i == input.length()
    ) {

      if (index < 15) {
        fields[index] = input.substring(start, i);
        index++;
      }

      start = i + 1;
    }
  }

  if (index != 15) {
    return;
  }

  cpu = fields[0].toInt();
  ram = fields[1].toInt();
  gpu = fields[2].toInt();

  temperature = fields[3].toInt();
  vram = fields[4].toInt();
  fps = fields[5].toInt();

  dateValue = fields[6];
  timeValue = fields[7];

  mode = fields[8];

  mediaTitle = fields[9];
  mediaArtist = fields[10];
  mediaApp = fields[11];

  mediaPosition = fields[12];
  mediaDuration = fields[13];

  gameName = fields[14];

  dataReceived = true;
  offlineScreenShown = false;

  lastPacketTime = millis();
}

// ==================================================
// RECEIVE SERIAL DATA
// ==================================================

bool receiveSerialData() {

  static String incoming = "";

  bool packetUpdated = false;

  while (Serial.available()) {

    char c = Serial.read();

    if (c == '\n') {

      parsePacket(incoming);

      incoming = "";

      packetUpdated = true;

    } else if (c != '\r') {

      if (incoming.length() < 600) {
        incoming += c;
      } else {
        incoming = "";
      }
    }
  }

  return packetUpdated;
}

// ==================================================
// AVAILABLE SCREENS
// ==================================================

int getAvailableScreens(ScreenType screens[]) {

  int count = 0;

  screens[count++] = SYSTEM_SCREEN;
  screens[count++] = CLOCK_SCREEN;

  if (mediaTitle.length() > 0) {
    screens[count++] = MEDIA_SCREEN;
  }

  if (gameName.length() > 0) {
    screens[count++] = GAME_SCREEN;
  }

  return count;
}

// ==================================================
// SCREEN ROTATION
// ==================================================

bool updateScreenRotation() {

  if (millis() - lastScreenChange < SCREEN_DURATION) {
    return false;
  }

  ScreenType screens[4];

  int count = getAvailableScreens(screens);

  int currentIndex = -1;

  for (int i = 0; i < count; i++) {

    if (screens[i] == currentScreen) {
      currentIndex = i;
      break;
    }
  }

  if (currentIndex == -1) {
    currentIndex = 0;
  } else {
    currentIndex++;
  }

  if (currentIndex >= count) {
    currentIndex = 0;
  }

  currentScreen = screens[currentIndex];

  lastScreenChange = millis();

  return true;
}

// ==================================================
// SYSTEM SCREEN
// ==================================================

void drawSystemScreen() {

  display.clearDisplay();

  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);

  display.setCursor(0, 0);
  display.println("SYSTEM MONITOR");

  display.drawLine(0, 11, 127, 11, SSD1306_WHITE);

  display.setCursor(0, 16);
  display.print("CPU : ");
  display.print(cpu);
  display.println("%");

  display.setCursor(0, 27);
  display.print("RAM : ");
  display.print(ram);
  display.println("%");

  display.setCursor(0, 38);
  display.print("GPU : ");
  display.print(gpu);
  display.println("%");

  display.setCursor(0, 49);
  display.print("TEMP:");
  display.print(temperature);
  display.print("C");

  display.setCursor(67, 49);
  display.print("VRAM:");
  display.print(vram);
  display.print("%");

  display.display();
}

// ==================================================
// DATE AND TIME SCREEN
// ==================================================

void drawClockScreen() {

  display.clearDisplay();

  display.setTextColor(SSD1306_WHITE);

  drawCenteredText("DATE & TIME", 3, 1);

  display.drawLine(10, 16, 118, 16, SSD1306_WHITE);

  drawCenteredText(dateValue, 25, 1);
  drawCenteredText(timeValue, 39, 2);

  display.display();
}

// ==================================================
// VINYL ANIMATION
// ==================================================

void drawVinyl(int centerX, int centerY) {

  display.drawCircle(
    centerX, centerY, 16, SSD1306_WHITE
  );

  display.drawCircle(
    centerX, centerY, 11, SSD1306_WHITE
  );

  display.fillCircle(
    centerX, centerY, 3, SSD1306_WHITE
  );

  float angle = vinylAngle * 0.0174533f;

  int endX = centerX + (int)(14 * cos(angle));
  int endY = centerY + (int)(14 * sin(angle));

  display.drawLine(
    centerX,
    centerY,
    endX,
    endY,
    SSD1306_WHITE
  );
}

// ==================================================
// MEDIA SCREEN
// ==================================================

void drawMediaScreen() {

  display.clearDisplay();

  display.setTextColor(SSD1306_WHITE);
  display.setTextSize(1);

  display.setCursor(0, 0);
  display.println("NOW PLAYING");

  display.drawLine(0, 10, 127, 10, SSD1306_WHITE);

  drawVinyl(108, 31);

  display.setCursor(0, 14);
  display.println(mediaTitle.substring(0, 16));

  display.setCursor(0, 26);
  display.println(mediaArtist.substring(0, 16));

  display.setCursor(0, 38);
  display.print("APP:");
  display.println(mediaApp.substring(0, 10));

  display.setCursor(0, 52);
  display.print(mediaPosition);
  display.print("/");
  display.print(mediaDuration);

  display.display();
}

// ==================================================
// GAME SCREEN
// ==================================================

void drawGameScreen() {

  display.clearDisplay();

  display.setTextColor(SSD1306_WHITE);
  display.setTextSize(1);

  display.setCursor(0, 0);
  display.println("GAMING MODE");

  display.drawLine(0, 11, 127, 11, SSD1306_WHITE);

  display.setCursor(0, 16);
  display.print("GAME:");

  display.setCursor(0, 27);
  display.println(gameName.substring(0, 20));

  display.setCursor(0, 40);
  display.print("FPS: ");
  display.println(fps);

  display.setCursor(0, 52);
  display.print("CPU:");
  display.print(cpu);
  display.print("% GPU:");
  display.print(gpu);
  display.print("%");

  display.display();
}

// ==================================================
// OFFLINE SCREEN
// ==================================================

void drawOfflineScreen() {

  display.clearDisplay();

  drawCenteredText("LAPTOP MONITOR", 15, 1);
  drawCenteredText("WAITING FOR PC", 30, 1);
  drawCenteredText("CONNECTION...", 43, 1);

  display.display();
}

// ==================================================
// RENDER SCREEN
// ==================================================

void renderScreen() {

  switch (currentScreen) {

    case SYSTEM_SCREEN:
      drawSystemScreen();
      break;

    case CLOCK_SCREEN:
      drawClockScreen();
      break;

    case MEDIA_SCREEN:
      drawMediaScreen();
      break;

    case GAME_SCREEN:
      drawGameScreen();
      break;
  }
}

// ==================================================
// SETUP
// ==================================================

void setup() {

  Serial.begin(115200);

  Wire.begin(SDA_PIN, SCL_PIN);

  if (!display.begin(
    SSD1306_SWITCHCAPVCC,
    OLED_ADDRESS
  )) {

    while (true) {
      delay(100);
    }
  }

  display.clearDisplay();

  display.setTextColor(SSD1306_WHITE);

  drawCenteredText("LAPTOP MONITOR", 20, 1);
  drawCenteredText("STARTING...", 36, 1);

  display.display();

  lastScreenChange = millis();

  delay(1000);
}

// ==================================================
// MAIN LOOP
// ==================================================

void loop() {

  bool newData = receiveSerialData();

  bool screenChanged = updateScreenRotation();

  // Check connection timeout.
  if (
    !dataReceived ||
    millis() - lastPacketTime > OFFLINE_TIMEOUT
  ) {

    if (!offlineScreenShown) {
      drawOfflineScreen();
      offlineScreenShown = true;
    }

    return;
  }

  // Animate vinyl every 150 milliseconds.
  bool animateMedia =
    currentScreen == MEDIA_SCREEN &&
    millis() - lastVinylUpdate >= VINYL_INTERVAL;

  if (animateMedia) {

    vinylAngle = (vinylAngle + 30) % 360;

    lastVinylUpdate = millis();
  }

  // Refresh display only when necessary.
  if (newData || screenChanged || animateMedia) {
    renderScreen();
  }
}
