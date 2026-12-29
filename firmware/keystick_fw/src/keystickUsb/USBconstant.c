#include "USBconstant.h"

// ---------------------------------------------------------------------------
// Device Descriptor (18 bytes)
// ---------------------------------------------------------------------------
__code const uint8_t DevDesc[DEV_DESC_LEN] = {
    0x12,                   // bLength
    0x01,                   // bDescriptorType (Device)
    0x10, 0x01,             // bcdUSB (1.10)
    0x00,                   // bDeviceClass (defined at interface level)
    0x00,                   // bDeviceSubClass
    0x00,                   // bDeviceProtocol
    EP0_SIZE,               // bMaxPacketSize0 (8)
    KS_USB_VID_L, KS_USB_VID_H,
    KS_USB_PID_L, KS_USB_PID_H,
    0x00, 0x01,             // bcdDevice (1.00)
    0x01,                   // iManufacturer
    0x02,                   // iProduct
    0x03,                   // iSerialNumber
    0x01                    // bNumConfigurations
};

// ---------------------------------------------------------------------------
// Configuration Descriptor (66 bytes):
//   Interface 0: Boot Keyboard HID (EP1 IN, 8B)
//   Interface 1: Vendor WebHID     (EP2 IN 64B + EP2 OUT 64B)
// ---------------------------------------------------------------------------
__code const uint8_t CfgDesc[CFG_DESC_LEN] = {
    // Configuration Descriptor (9B)
    0x09, 0x02,
    CFG_DESC_LEN, 0x00,     // wTotalLength (66)
    0x02,                   // bNumInterfaces (2)
    0x01,                   // bConfigurationValue
    0x00,                   // iConfiguration
    0xA0,                   // bmAttributes (Bus powered, Remote Wakeup)
    0x32,                   // bMaxPower (100 mA)

    // --- Interface 0: Standard Boot Keyboard (9 + 9 + 7 = 25B) ---
    0x09, 0x04,
    IFACE_KBD,              // bInterfaceNumber (0)
    0x00,                   // bAlternateSetting
    0x01,                   // bNumEndpoints (1: EP1 IN)
    0x03,                   // bInterfaceClass (HID)
    0x01,                   // bInterfaceSubClass (Boot Interface)
    0x01,                   // bInterfaceProtocol (Keyboard)
    0x00,                   // iInterface

    // HID Descriptor (Interface 0)
    0x09, 0x21,
    0x11, 0x01,             // bcdHID (1.11)
    0x00,                   // bCountryCode
    0x01,                   // bNumDescriptors
    0x22,                   // bDescriptorType (Report)
    KBD_REPORT_DESC_LEN, 0x00,

    // Endpoint 1 IN (Keyboard Interrupt IN)
    0x07, 0x05,
    0x81,                   // bEndpointAddress (EP1 IN)
    0x03,                   // bmAttributes (Interrupt)
    EP1_KBD_SIZE, 0x00,     // wMaxPacketSize (8)
    0x0A,                   // bInterval (10 ms)

    // --- Interface 1: Vendor-Defined WebHID (9 + 9 + 7 + 7 = 32B) ---
    0x09, 0x04,
    IFACE_WEBHID,           // bInterfaceNumber (1)
    0x00,                   // bAlternateSetting
    0x02,                   // bNumEndpoints (2: EP2 IN + EP2 OUT)
    0x03,                   // bInterfaceClass (HID)
    0x00,                   // bInterfaceSubClass (None)
    0x00,                   // bInterfaceProtocol (None)
    0x00,                   // iInterface

    // HID Descriptor (Interface 1)
    0x09, 0x21,
    0x11, 0x01,             // bcdHID (1.11)
    0x00,                   // bCountryCode
    0x01,                   // bNumDescriptors
    0x22,                   // bDescriptorType (Report)
    WEB_REPORT_DESC_LEN, 0x00,

    // Endpoint 2 IN (WebHID Interrupt IN, 64B)
    0x07, 0x05,
    0x82,                   // bEndpointAddress (EP2 IN)
    0x03,                   // bmAttributes (Interrupt)
    EP2_WEBHID_SIZE, 0x00,  // wMaxPacketSize (64)
    0x05,                   // bInterval (5 ms)

    // Endpoint 2 OUT (WebHID Interrupt OUT, 64B)
    0x07, 0x05,
    0x02,                   // bEndpointAddress (EP2 OUT)
    0x03,                   // bmAttributes (Interrupt)
    EP2_WEBHID_SIZE, 0x00,  // wMaxPacketSize (64)
    0x05                    // bInterval (5 ms)
};

// ---------------------------------------------------------------------------
// Interface 0 Report Descriptor: Standard 6KRO Boot Keyboard (63 bytes)
// ---------------------------------------------------------------------------
__code const uint8_t KbdReportDesc[KBD_REPORT_DESC_LEN] = {
    0x05, 0x01,             // Usage Page (Generic Desktop)
    0x09, 0x06,             // Usage (Keyboard)
    0xA1, 0x01,             // Collection (Application)
    // Modifier byte (8 bits)
    0x05, 0x07,             //   Usage Page (Keyboard/Keypad)
    0x19, 0xE0,             //   Usage Minimum (Left Control)
    0x29, 0xE7,             //   Usage Maximum (Right GUI)
    0x15, 0x00,             //   Logical Minimum (0)
    0x25, 0x01,             //   Logical Maximum (1)
    0x75, 0x01,             //   Report Size (1)
    0x95, 0x08,             //   Report Count (8)
    0x81, 0x02,             //   Input (Data, Variable, Absolute)
    // Reserved byte
    0x95, 0x01,             //   Report Count (1)
    0x75, 0x08,             //   Report Size (8)
    0x81, 0x01,             //   Input (Constant)
    // LED output report (5 LEDs + 3 padding bits)
    0x95, 0x05,             //   Report Count (5)
    0x75, 0x01,             //   Report Size (1)
    0x05, 0x08,             //   Usage Page (LEDs)
    0x19, 0x01,             //   Usage Minimum (Num Lock)
    0x29, 0x05,             //   Usage Maximum (Kana)
    0x91, 0x02,             //   Output (Data, Variable, Absolute)
    0x95, 0x01,             //   Report Count (1)
    0x75, 0x03,             //   Report Size (3)
    0x91, 0x01,             //   Output (Constant)
    // 6-key rollover array (6 bytes)
    0x95, 0x06,             //   Report Count (6)
    0x75, 0x08,             //   Report Size (8)
    0x15, 0x00,             //   Logical Minimum (0)
    0x25, 0xE7,             //   Logical Maximum (231 — covers JIS 0x87/0x89!)
    0x05, 0x07,             //   Usage Page (Keyboard/Keypad)
    0x19, 0x00,             //   Usage Minimum (0)
    0x29, 0xE7,             //   Usage Maximum (231)
    0x81, 0x00,             //   Input (Data, Array)
    0xC0                    // End Collection
};

// ---------------------------------------------------------------------------
// Interface 1 Report Descriptor: Vendor-Defined WebHID 64B IN/OUT (29 bytes)
// Usage Page 0xFF00, Usage 0x01, No Report ID (WebHID reportId = 0)
// ---------------------------------------------------------------------------
__code const uint8_t WebHidReportDesc[WEB_REPORT_DESC_LEN] = {
    0x06, 0x00, 0xFF,       // Usage Page (Vendor Defined 0xFF00)
    0x09, 0x01,             // Usage (0x01)
    0xA1, 0x01,             // Collection (Application)
    0x15, 0x00,             //   Logical Minimum (0)
    0x26, 0xFF, 0x00,       //   Logical Maximum (255)
    0x75, 0x08,             //   Report Size (8 bits)
    0x95, 0x40,             //   Report Count (64 bytes)
    0x09, 0x02,             //   Usage (0x02 - Input Report)
    0x81, 0x02,             //   Input (Data, Variable, Absolute)
    0x75, 0x08,             //   Report Size (8 bits)
    0x95, 0x40,             //   Report Count (64 bytes)
    0x09, 0x03,             //   Usage (0x03 - Output Report)
    0x91, 0x02,             //   Output (Data, Variable, Absolute)
    0xC0                    // End Collection
};

// ---------------------------------------------------------------------------
// String Descriptors (UTF-16LE)
// ---------------------------------------------------------------------------
__code const uint8_t LangDesc[] = {
    0x04, 0x03, 0x09, 0x04  // English (US)
};

// "1% Key Stick" (12 chars -> 2 + 24 = 26 bytes)
__code const uint8_t ManufDesc[] = {
    26, 0x03,
    '1', 0, '%', 0, ' ', 0, 'K', 0, 'e', 0, 'y', 0,
    ' ', 0, 'S', 0, 't', 0, 'i', 0, 'c', 0, 'k', 0
};

// "1% Key Stick" (12 chars -> 26 bytes)
__code const uint8_t ProdDesc[] = {
    26, 0x03,
    '1', 0, '%', 0, ' ', 0, 'K', 0, 'e', 0, 'y', 0,
    ' ', 0, 'S', 0, 't', 0, 'i', 0, 'c', 0, 'k', 0
};

// "KS10" (4 chars -> 10 bytes)
__code const uint8_t SerialDesc[] = {
    10, 0x03,
    'K', 0, 'S', 0, '1', 0, '0', 0
};
