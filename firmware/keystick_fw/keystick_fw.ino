/*
 * 1% Key Stick — CH552G Composite USB HID Firmware (v1.0 Draft)
 *
 * Build environment: Arduino IDE + ch55xduino
 *   - Board       : CH552 Board
 *   - Clock       : 16 MHz (internal)  [or 24 MHz (internal)]
 *   - USB Settings: USER CODE w/ 266B USB ram
 *   - Upload      : USB
 *
 * Hardware pin mapping (matches 1pct_Key_Stick PCB rev 1.0):
 *   - P1.6 (Pin 4, Arduino pin 16): D1 Red LED cathode (Active LOW -> LOW = ON)
 *   - P1.7 (Pin 5, Arduino pin 17): SW1 tactile switch to GND (INPUT_PULLUP -> LOW = Pressed)
 *
 * Features:
 *   - Composite USB HID:
 *       * Interface 0: Standard 6KRO Boot Keyboard (EP1 IN, 8B)
 *       * Interface 1: Vendor WebHID Usage Page 0xFF00 / Usage 0x01 (EP2 IN+OUT, 64B)
 *   - 128B DataFlash storage (Magic 0x5A, Ver 0x01, JIS/US flag, Slot1 + Slot2 <= 123B)
 *   - Short press -> Slot 1 / Long press (>= 750ms) -> Slot 2 (with LED cue flash, no repeat)
 *   - Hold SW1 while plugging into USB (or send WebHID CMD_BOOTLOADER) -> jump to 0x3800 bootloader
 */

#ifndef USER_USB_RAM
#error "Select Tools > USB Settings > 'USER CODE w/ 266B USB ram' in Arduino IDE!"
#endif

#include <Arduino.h>
#include "src/keystickUsb/USBhandler.h"
#include "src/keystickUsb/Keymap.h"

// ---------------------------------------------------------------------------
// Hardware Pins (ch55xduino pin numbering: Port*10 + Bit)
// ---------------------------------------------------------------------------
#define PIN_LED             16   // P1.6 (Active LOW)
#define PIN_SW1             17   // P1.7 (INPUT_PULLUP, Active LOW)

// ---------------------------------------------------------------------------
// Timing & Behavior Constants
// ---------------------------------------------------------------------------
#define DEBOUNCE_MS         20
#define LONG_PRESS_MS       750

// Fast mode (practical everyday typing)
#define FAST_PRESS_MS       10
#define FAST_RELEASE_MS     10

// Slow mode (Lupin III typewriter cadence + synced LED flash)
#define SLOW_PRESS_MS       40   // Keystroke hold + LED flash ON
#define SLOW_RELEASE_MS     155  // Rhythm gap + LED OFF (~195ms/char)
#define ENTER_PRE_PAUSE_MS  220  // Dramatic beat before Enter
#define ENTER_LED_MS        180  // Final punchy LED flash on Enter

// ---------------------------------------------------------------------------
// DataFlash (128B) Memory Map (SPEC.md Section 5)
// ---------------------------------------------------------------------------
#define DF_SIZE             128
#define DF_MAGIC_1          0x5A
#define DF_MAGIC_2          0x01
#define DF_OFF_MAGIC1       0x00
#define DF_OFF_MAGIC2       0x01
#define DF_OFF_FLAGS        0x02  // Bit 0: 0=JIS, 1=US | Bit 1: 0=Slow(Typewriter), 1=Fast
#define DF_OFF_LEN1         0x03
#define DF_OFF_LEN2         0x04
#define DF_OFF_POOL         0x05
#define DF_POOL_MAX         123   // 128 - 5 = 123 bytes shared between Slot 1 & Slot 2

#define FLAG_LAYOUT_US      0x01
#define FLAG_SPEED_FAST     0x02
#define FLAG_VALID_MASK     0x03

// ---------------------------------------------------------------------------
// Factory Default Texts (edit before mass distribution!)
//   Constraint: strlen(DEFAULT_SLOT1) + strlen(DEFAULT_SLOT2) <= 123
// ---------------------------------------------------------------------------
#define DEFAULT_FLAGS       LAYOUT_JIS
static __code const char DEFAULT_SLOT1[] = "1% Key Stick - hello@example.com\n";
static __code const char DEFAULT_SLOT2[] = "https://maneyyamazin.github.io/1pct-key-stick/\n";

// ---------------------------------------------------------------------------
// WebHID 64-Byte Protocol Commands (Interface 1, Usage Page 0xFF00 / Usage 0x01)
// ---------------------------------------------------------------------------
#define FW_VER_MAJOR        1
#define FW_VER_MINOR        1

#define CMD_GET_INFO        0x01
#define CMD_READ_CHUNK      0x02
#define CMD_WRITE_CHUNK     0x03
#define CMD_WRITE_COMMIT    0x04
#define CMD_FACTORY_RESET   0x05
#define CMD_BOOTLOADER      0xF0

#define STATUS_OK           0x00
#define STATUS_ERR_CMD      0x01
#define STATUS_ERR_LEN      0x02
#define STATUS_ERR_AUTH     0x03

// ---------------------------------------------------------------------------
// RAM State (placed in __xdata to keep 8051 internal RAM free)
// ---------------------------------------------------------------------------
static __xdata uint8_t dfCache[DF_SIZE];
static __xdata uint8_t stagePool[DF_POOL_MAX];
static __xdata uint8_t txBuf[EP2_WEBHID_SIZE];

static uint8_t usbEnumNotified = 0;

// Debounced button state machine
static uint8_t swRawPrev = HIGH;
static uint8_t swStable = HIGH;
static uint32_t swDebounceTs = 0;
static uint32_t swPressStartTs = 0;
static uint8_t swActionFired = 0;

// ---------------------------------------------------------------------------
// LED Helpers (Active LOW on P1.6)
// ---------------------------------------------------------------------------
static void ledSet(uint8_t on) {
    digitalWrite(PIN_LED, on ? LOW : HIGH);
}

static void ledBlink(uint8_t count, uint16_t onMs, uint16_t offMs) {
    uint8_t i;
    for (i = 0; i < count; i++) {
        ledSet(1);
        delay(onMs);
        ledSet(0);
        if (i + 1 < count) {
            delay(offMs);
        }
    }
}

// ---------------------------------------------------------------------------
// DataFlash Helpers (only writes modified bytes to preserve Flash endurance)
// ---------------------------------------------------------------------------
static void dfWriteByteIfChanged(uint8_t addr, uint8_t val) {
    if (eeprom_read_byte(addr) != val) {
        eeprom_write_byte(addr, val);
    }
}

static void dfWriteDefaults(void) {
    uint8_t l1 = 0;
    uint8_t l2 = 0;
    uint8_t i;

    while (DEFAULT_SLOT1[l1] != '\0' && l1 < DF_POOL_MAX) l1++;
    while (DEFAULT_SLOT2[l2] != '\0' && (uint16_t)(l1 + l2) < DF_POOL_MAX) l2++;

    dfCache[DF_OFF_MAGIC1] = DF_MAGIC_1;
    dfCache[DF_OFF_MAGIC2] = DF_MAGIC_2;
    dfCache[DF_OFF_FLAGS]  = DEFAULT_FLAGS;
    dfCache[DF_OFF_LEN1]   = l1;
    dfCache[DF_OFF_LEN2]   = l2;

    for (i = 0; i < l1; i++) {
        dfCache[DF_OFF_POOL + i] = (uint8_t)DEFAULT_SLOT1[i];
    }
    for (i = 0; i < l2; i++) {
        dfCache[DF_OFF_POOL + l1 + i] = (uint8_t)DEFAULT_SLOT2[i];
    }
    for (i = l1 + l2; i < DF_POOL_MAX; i++) {
        dfCache[DF_OFF_POOL + i] = 0x00;
    }

    for (i = 0; i < DF_SIZE; i++) {
        dfWriteByteIfChanged(i, dfCache[i]);
    }
    for (i = 0; i < DF_POOL_MAX; i++) {
        stagePool[i] = dfCache[DF_OFF_POOL + i];
    }
}

static void dfLoadOrInit(void) {
    uint8_t i;
    for (i = 0; i < DF_SIZE; i++) {
        dfCache[i] = eeprom_read_byte(i);
    }

    uint8_t magicOk = (dfCache[DF_OFF_MAGIC1] == DF_MAGIC_1) &&
                      (dfCache[DF_OFF_MAGIC2] == DF_MAGIC_2);
    uint16_t totalLen = (uint16_t)dfCache[DF_OFF_LEN1] + (uint16_t)dfCache[DF_OFF_LEN2];

    if (!magicOk || totalLen > DF_POOL_MAX) {
        dfWriteDefaults();
    } else {
        for (i = 0; i < DF_POOL_MAX; i++) {
            stagePool[i] = dfCache[DF_OFF_POOL + i];
        }
    }
}

// ---------------------------------------------------------------------------
// Keyboard Text Typing Engine
// ---------------------------------------------------------------------------
static void typeSlot(uint8_t slotIndex) {
    uint8_t start = 0;
    uint8_t len = 0;
    uint8_t layout = (dfCache[DF_OFF_FLAGS] & FLAG_LAYOUT_US) ? LAYOUT_US : LAYOUT_JIS;
    uint8_t fastMode = (dfCache[DF_OFF_FLAGS] & FLAG_SPEED_FAST) ? 1 : 0;
    uint8_t i;

    if (slotIndex == 1) {
        start = 0;
        len = dfCache[DF_OFF_LEN1];
    } else {
        start = dfCache[DF_OFF_LEN1];
        len = dfCache[DF_OFF_LEN2];
        // Fallback to Slot 1 if Slot 2 is empty
        if (len == 0) {
            start = 0;
            len = dfCache[DF_OFF_LEN1];
        }
    }

    if (len == 0 || !UsbConfig) return;

    if (fastMode) {
        ledSet(1);
        for (i = 0; i < len; i++) {
            uint8_t ch = dfCache[DF_OFF_POOL + start + i];
            uint8_t mod = 0;
            uint8_t key = 0;
            if (KeymapTranslate(ch, layout, &mod, &key)) {
                KbdSendReport(mod, key);
                delay(FAST_PRESS_MS);
                KbdReleaseAll();
                delay(FAST_RELEASE_MS);
            }
        }
        KbdReleaseAll();
        ledSet(0);
    } else {
        for (i = 0; i < len; i++) {
            uint8_t ch = dfCache[DF_OFF_POOL + start + i];
            uint8_t mod = 0;
            uint8_t key = 0;
            if (KeymapTranslate(ch, layout, &mod, &key)) {
                if (ch == '\n' || ch == '\r') {
                    delay(ENTER_PRE_PAUSE_MS);
                    ledSet(1);
                    KbdSendReport(mod, key);
                    delay(SLOW_PRESS_MS);
                    KbdReleaseAll();
                    delay(ENTER_LED_MS);
                    ledSet(0);
                } else {
                    ledSet(1);
                    KbdSendReport(mod, key);
                    delay(SLOW_PRESS_MS);
                    KbdReleaseAll();
                    ledSet(0);
                    delay(SLOW_RELEASE_MS);
                }
            }
        }
        KbdReleaseAll();
        ledSet(0);
    }
}

// ---------------------------------------------------------------------------
// WebHID 64-Byte Command Dispatcher
// ---------------------------------------------------------------------------
static void clearTxBuf(void) {
    uint8_t i;
    for (i = 0; i < EP2_WEBHID_SIZE; i++) txBuf[i] = 0;
}

static void handleWebHidCommand(void) {
    uint8_t cmd = WebHidRxBuf[0];
    uint8_t i;
    uint8_t jumpBoot = 0;

    clearTxBuf();
    txBuf[0] = cmd;

    switch (cmd) {
        case CMD_GET_INFO:
            txBuf[1] = STATUS_OK;
            txBuf[2] = FW_VER_MAJOR;
            txBuf[3] = FW_VER_MINOR;
            txBuf[4] = dfCache[DF_OFF_FLAGS];
            txBuf[5] = dfCache[DF_OFF_LEN1];
            txBuf[6] = dfCache[DF_OFF_LEN2];
            txBuf[7] = DF_POOL_MAX;
            break;

        case CMD_READ_CHUNK: {
            uint8_t offset = WebHidRxBuf[1];
            uint8_t reqLen = WebHidRxBuf[2];
            if (offset >= DF_SIZE || reqLen == 0) {
                txBuf[1] = STATUS_ERR_LEN;
                break;
            }
            if (reqLen > 60) reqLen = 60;
            if ((uint16_t)offset + reqLen > DF_SIZE) {
                reqLen = DF_SIZE - offset;
            }
            ledSet(1);
            txBuf[1] = STATUS_OK;
            txBuf[2] = offset;
            txBuf[3] = reqLen;
            for (i = 0; i < reqLen; i++) {
                txBuf[4 + i] = dfCache[offset + i];
            }
            ledSet(0);
            break;
        }

        case CMD_WRITE_CHUNK: {
            uint8_t offset = WebHidRxBuf[1];
            uint8_t chunkLen = WebHidRxBuf[2];
            if (chunkLen == 0 || chunkLen > 60 || (uint16_t)offset + chunkLen > DF_POOL_MAX) {
                txBuf[1] = STATUS_ERR_LEN;
                break;
            }
            ledSet(1);
            for (i = 0; i < chunkLen; i++) {
                stagePool[offset + i] = WebHidRxBuf[3 + i];
            }
            txBuf[1] = STATUS_OK;
            txBuf[2] = offset;
            txBuf[3] = chunkLen;
            ledSet(0);
            break;
        }

        case CMD_WRITE_COMMIT: {
            uint8_t flags = WebHidRxBuf[1] & FLAG_VALID_MASK;
            uint8_t len1 = WebHidRxBuf[2];
            uint8_t len2 = WebHidRxBuf[3];
            if ((uint16_t)len1 + (uint16_t)len2 > DF_POOL_MAX) {
                txBuf[1] = STATUS_ERR_LEN;
                break;
            }
            ledSet(1);
            dfCache[DF_OFF_MAGIC1] = DF_MAGIC_1;
            dfCache[DF_OFF_MAGIC2] = DF_MAGIC_2;
            dfCache[DF_OFF_FLAGS]  = flags;
            dfCache[DF_OFF_LEN1]   = len1;
            dfCache[DF_OFF_LEN2]   = len2;
            for (i = 0; i < DF_POOL_MAX; i++) {
                dfCache[DF_OFF_POOL + i] = (i < (len1 + len2)) ? stagePool[i] : 0x00;
            }
            for (i = 0; i < DF_SIZE; i++) {
                dfWriteByteIfChanged(i, dfCache[i]);
            }
            txBuf[1] = STATUS_OK;
            txBuf[2] = flags;
            txBuf[3] = len1;
            txBuf[4] = len2;
            ledBlink(3, 35, 35);
            break;
        }

        case CMD_FACTORY_RESET:
            if (WebHidRxBuf[1] == 0xA5 && WebHidRxBuf[2] == 0x5A) {
                ledSet(1);
                dfWriteDefaults();
                txBuf[1] = STATUS_OK;
                ledBlink(3, 50, 50);
            } else {
                txBuf[1] = STATUS_ERR_AUTH;
            }
            break;

        case CMD_BOOTLOADER:
            if (WebHidRxBuf[1] == 0xB0 && WebHidRxBuf[2] == 0x07) {
                txBuf[1] = STATUS_OK;
                jumpBoot = 1;
            } else {
                txBuf[1] = STATUS_ERR_AUTH;
            }
            break;

        default:
            txBuf[1] = STATUS_ERR_CMD;
            break;
    }

    // Release RX buffer before sending response
    WebHidRxReady = 0;
    WebHidSendReport(txBuf);

    if (jumpBoot) {
        ledBlink(3, 40, 40);
        delay(100);  // Give host time to receive STATUS_OK before USB disconnect
        USBJumpToBootloader();
    }
}

// ---------------------------------------------------------------------------
// Button State Machine (Debounced Short / Long Press)
// ---------------------------------------------------------------------------
static void pollSwitch(void) {
    uint8_t raw = digitalRead(PIN_SW1);
    uint32_t now = millis();

    if (raw != swRawPrev) {
        swRawPrev = raw;
        swDebounceTs = now;
    }

    if ((now - swDebounceTs) >= DEBOUNCE_MS) {
        if (raw != swStable) {
            swStable = raw;
            if (swStable == LOW) {
                // Button just pressed
                swPressStartTs = now;
                swActionFired = 0;

                // Snappy stamp mode: if Slot 2 is empty, fire Slot 1 immediately on press!
                if (dfCache[DF_OFF_LEN2] == 0) {
                    swActionFired = 1;
                    typeSlot(1);
                }
            } else {
                // Button released
                if (!swActionFired) {
                    swActionFired = 1;
                    typeSlot(1);  // Short press -> Slot 1
                }
            }
        }
    }

    // Check long-press threshold while held down (when Slot 2 is configured)
    if (swStable == LOW && !swActionFired && dfCache[DF_OFF_LEN2] > 0) {
        if ((now - swPressStartTs) >= LONG_PRESS_MS) {
            swActionFired = 1;
            // Crisp cue blink to notify long-press triggered
            ledBlink(1, 45, 45);
            typeSlot(2);
        }
    }
}

// ---------------------------------------------------------------------------
// Arduino Entry Points
// ---------------------------------------------------------------------------
void setup() {
    pinMode(PIN_LED, OUTPUT);
    ledSet(0);
    pinMode(PIN_SW1, INPUT_PULLUP);

    // Hold SW1 while plugging into USB -> software jump to 0x3800 bootloader
    delay(15);
    if (digitalRead(PIN_SW1) == LOW) {
        delay(25);
        if (digitalRead(PIN_SW1) == LOW) {
            ledBlink(3, 50, 50);
            USBJumpToBootloader();
        }
    }

    dfLoadOrInit();
    USBInit();
}

void loop() {
    // One-time normal USB enumeration sign (2 short blinks)
    if (!usbEnumNotified && UsbConfig != 0) {
        usbEnumNotified = 1;
        ledBlink(2, 70, 70);
    }

    // Handle incoming WebHID 64-byte configuration packets
    if (WebHidRxReady) {
        handleWebHidCommand();
    }

    // Handle tactile switch input
    pollSwitch();
}
