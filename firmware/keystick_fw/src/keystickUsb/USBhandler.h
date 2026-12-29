#ifndef __USB_HANDLER_H__
#define __USB_HANDLER_H__

#include <stdint.h>
#include "include/ch5xx.h"
#include "include/ch5xx_usb.h"
#include "USBconstant.h"

// HID Class-Specific Request IDs (guarded in case ch5xx_usb.h omits any)
#ifndef HID_GET_REPORT
#define HID_GET_REPORT      0x01
#define HID_GET_IDLE        0x02
#define HID_GET_PROTOCOL    0x03
#define HID_SET_REPORT      0x09
#define HID_SET_IDLE        0x0A
#define HID_SET_PROTOCOL    0x0B
#endif

// Fixed XDATA USB DMA layout (fits within ch55xduino "USER CODE w/ 266B USB ram"):
//   0x0000 .. 0x0009 : Ep0Buffer[8]  (EP0 Control)
//   0x000A .. 0x0013 : Ep1Buffer[8]  (EP1 IN Boot Keyboard)
//   0x0040 .. 0x00BF : Ep2Buffer[128] (EP2 OUT [0..63] + EP2 IN [64..127] WebHID)
#define EP0_ADDR 0x0000
#define EP1_ADDR 0x000A
#define EP2_ADDR 0x0040

extern __xdata __at (EP0_ADDR) uint8_t Ep0Buffer[];
extern __xdata __at (EP1_ADDR) uint8_t Ep1Buffer[];
extern __xdata __at (EP2_ADDR) uint8_t Ep2Buffer[];

extern volatile __xdata uint8_t UsbConfig;
extern volatile __xdata uint8_t Ep1Busy;
extern volatile __xdata uint8_t Ep2InBusy;
extern volatile __xdata uint8_t WebHidRxReady;
extern __xdata uint8_t WebHidRxBuf[EP2_WEBHID_SIZE];

// Core USB lifecycle & ISR (linked by ch55xduino main.c)
void USBInit(void);
void USBInterrupt(void);
void USBJumpToBootloader(void);

// Keyboard HID report helpers (Interface 0 / EP1 IN)
uint8_t KbdSendReport(uint8_t modifier, uint8_t keycode);
uint8_t KbdReleaseAll(void);

// WebHID 64-byte report helpers (Interface 1 / EP2 IN & OUT)
uint8_t WebHidSendReport(const uint8_t *buf64);

#endif  // __USB_HANDLER_H__
