// SmartParcel arm - PCA9685 + Uno, microsecond control
// Serial 9600. One command per line:
//   HOME
//   90,90,90,90,90,25        six angles 0-180 (joint 1..6)
//   1 90                     single joint, angle
//
// Angle 0..180 maps to MIN_US..MAX_US. Widen these only if the arm needs more reach.

#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

Adafruit_PWMServoDriver pwm(0x40);

const int MIN_US = 600;
const int MAX_US = 2400;
const int HOME_POSE[6] = {90, 90, 90, 90, 90, 25};

int cur[6];

int angleToUs(int a) {
  if (a < 0) a = 0;
  if (a > 180) a = 180;
  return MIN_US + (long)(MAX_US - MIN_US) * a / 180;
}

void applyJoint(int i, int a) {
  if (i < 0 || i > 5) return;
  if (a < 0) a = 0;
  if (a > 180) a = 180;
  cur[i] = a;
  pwm.writeMicroseconds(i, angleToUs(a));
}

void applyAll(const int t[6]) {
  for (int i = 0; i < 6; i++) applyJoint(i, t[i]);
}

char buf[80];
uint8_t len = 0;

void handleLine(char *s) {
  while (*s == ' ' || *s == '\t') s++;
  int n = strlen(s);
  while (n > 0 && (s[n - 1] == '\r' || s[n - 1] == ' ')) s[--n] = 0;
  if (n == 0) return;

  if (strcasecmp(s, "HOME") == 0) {
    applyAll(HOME_POSE);
    Serial.println("OK HOME");
    return;
  }

  int v[6];
  int count = 0;
  char *p = s;
  while (count < 6 && *p) {
    while (*p == ' ' || *p == ',') p++;
    if (!*p) break;
    v[count++] = atoi(p);
    while (*p && *p != ',' && *p != ' ') p++;
  }

  if (count == 6) {
    applyAll(v);
    Serial.println("OK ALL");
    return;
  }
  if (count == 2) {
    applyJoint(v[0] - 1, v[1]);
    Serial.print("OK ");
    Serial.print(v[0]);
    Serial.print(" ");
    Serial.println(v[1]);
    return;
  }
  Serial.println("ERR");
}

void setup() {
  Serial.begin(9600);
  pwm.begin();
  pwm.setPWMFreq(50);
  delay(10);
  for (int i = 0; i < 6; i++) {
    cur[i] = HOME_POSE[i];
    pwm.writeMicroseconds(i, angleToUs(HOME_POSE[i]));
  }
  Serial.println("READY");
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      buf[len] = 0;
      if (len) handleLine(buf);
      len = 0;
    } else if (len < sizeof(buf) - 1) {
      buf[len++] = c;
    }
  }
}
