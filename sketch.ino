// Smart Greenhouse - Arduino Uno (Wokwi simulation)
// Sensors: NTC temperature (A0), potentiometer as soil moisture (A1), photoresistor module (A2)
// Actuators (LEDs stand for relay loads): fan D5, pump D6, lamp D7

const int T_PIN = A0, SOIL_PIN = A1, LDR_PIN = A2;
const int FAN = 5, PUMP = 6, LAMP = 7;
bool fan = false, pump = false, lamp = false;

const float BETA = 3950;  // NTC constant (Wokwi default)

float readTemp() {
  int a = analogRead(T_PIN);
  return 1 / (log(1 / (1023.0 / a - 1)) / BETA + 1.0 / 298.15) - 273.15;
}
float readSoil() {  // 0..100 %
  return analogRead(SOIL_PIN) * 100.0 / 1023.0;
}
float readLux() {   // formula from Wokwi photoresistor documentation
  const float GAMMA = 0.7, RL10 = 50;
  int a = analogRead(LDR_PIN);
  float v = a / 1024.0 * 5;
  float r = 2000 * v / (1 - v / 5);
  return pow(RL10 * 1e3 * pow(10, GAMMA) / r, (1 / GAMMA));
}

void setup() {
  pinMode(FAN, OUTPUT); pinMode(PUMP, OUTPUT); pinMode(LAMP, OUTPUT);
  Serial.begin(9600);
  Serial.println("temp_C,soil_pct,light_lux,fan,pump,lamp");
}

void loop() {
  float t = readTemp(), s = readSoil(), l = readLux();
  bool day = true;  // no real-time clock in this simulation

  if (t > 30) fan = true;   else if (t < 27) fan = false;     // hysteresis
  if (s < 30) pump = true;  else if (s > 45) pump = false;
  if (l < 300 && day) lamp = true;
  else if (l > 600 || !day) lamp = false;

  digitalWrite(FAN, fan); digitalWrite(PUMP, pump); digitalWrite(LAMP, lamp);

  Serial.print(t); Serial.print(',');
  Serial.print(s); Serial.print(',');
  Serial.print(l); Serial.print(',');
  Serial.print(fan); Serial.print(',');
  Serial.print(pump); Serial.print(',');
  Serial.println(lamp);
  delay(1000);
}
