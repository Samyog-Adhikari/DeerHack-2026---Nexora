const uint8_t SENSOR_A_PIN = D5;
const uint8_t SENSOR_B_PIN = D6;

const bool SENSOR_ACTIVE_LOW = true;
const unsigned long DEBOUNCE_MS = 30;
const unsigned long PASS_TIMEOUT_MS = 1500;

struct Sensor {
  uint8_t pin;
  bool active;
  bool lastRaw;
  unsigned long changedAt;
};

Sensor sensorA, sensorB;

int directionCandidate = 0;  // 1 = enter, 2 = exit
bool waitForClear = false;
unsigned long candidateStartedAt = 0;

uint32_t countIn = 0;
uint32_t countOut = 0;
uint32_t sequenceId = 0;

bool readActive(uint8_t pin) {
  int value = digitalRead(pin);
  return SENSOR_ACTIVE_LOW ? value == LOW : value == HIGH;
}

void beginSensor(Sensor &s, uint8_t pin) {
  s.pin = pin;
  pinMode(pin, INPUT);
  s.active = readActive(pin);
  s.lastRaw = s.active;
  s.changedAt = millis();
}

bool updateSensor(Sensor &s) {
  bool raw = readActive(s.pin);

  if (raw != s.lastRaw) {
    s.lastRaw = raw;
    s.changedAt = millis();
  }

  if (raw != s.active && millis() - s.changedAt >= DEBOUNCE_MS) {
    s.active = raw;
    return true;
  }
  return false;
}

void finishPass() {
  if (directionCandidate == 1) countIn++;
  if (directionCandidate == 2) countOut++;

  directionCandidate = 0;
  waitForClear = true;
}

void setup() {
  Serial.begin(115200);
  beginSensor(sensorA, SENSOR_A_PIN);
  beginSensor(sensorB, SENSOR_B_PIN);
  Serial.println("SAJAK serial counter ready");
}

void loop() {
  bool aChanged = updateSensor(sensorA);
  bool bChanged = updateSensor(sensorB);

  if (waitForClear) {
    if (!sensorA.active && !sensorB.active) waitForClear = false;
  } else if (directionCandidate == 0) {
    if (aChanged && sensorA.active) {
      directionCandidate = 1;  // A then B = enter
      candidateStartedAt = millis();
    } else if (bChanged && sensorB.active) {
      directionCandidate = 2;  // B then A = exit
      candidateStartedAt = millis();
    }
  } else if (directionCandidate == 1 && bChanged && sensorB.active) {
    finishPass();
  } else if (directionCandidate == 2 && aChanged && sensorA.active) {
    finishPass();
  }

  if (directionCandidate != 0 &&
      millis() - candidateStartedAt > PASS_TIMEOUT_MS) {
    directionCandidate = 0;
  }

  // Send count deltas as one JSON line; the computer bridge reads each line.
  if (countIn > 0 || countOut > 0) {
    sequenceId++;

    Serial.print("{\"device_id\":\"node-door-1\",");
    Serial.print("\"sequence_id\":");
    Serial.print(sequenceId);
    Serial.print(",\"door_id\":\"door1\",");
    Serial.print("\"count_in\":");
    Serial.print(countIn);
    Serial.print(",\"count_out\":");
    Serial.print(countOut);
    Serial.print(",\"interval_ms\":1000,");
    Serial.print("\"sensor_ok\":true,");
    Serial.print("\"uptime_s\":");
    Serial.print(millis() / 1000);
    Serial.println("}");

    countIn = 0;
    countOut = 0;
  }

  delay(2);
}