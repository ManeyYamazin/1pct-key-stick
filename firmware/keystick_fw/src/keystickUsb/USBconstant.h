#ifndef __USB_CONSTANT_H__
#define __USB_CONSTANT_H__

#include <stdint.h>
#include "include/ch5xx.h"
#include "include/ch5xx_usb.h"

// USB VID / PID (pid.codes development placeholder — update if reserving an official PID)
#define KS_USB_VID_L        0x09
#define KS_USB_VID_H        0x12  // 0x1209
#define KS_USB_PID_L        0x21
#define KS_USB_PID_H        0x55  // 0x5521

// Interface numbers
#define IFACE_KBD           0
#define IFACE_WEBHID        1

// Endpoint packet sizes
#define EP0_SIZE            DEFAULT_ENDP0_SIZE  // 8 bytes
#define EP1_KBD_SIZE        8                   // Boot Keyboard 8-byte report
#define EP2_WEBHID_SIZE     64                  // WebHID 64-byte fixed report

// Descriptor sizes
#define DEV_DESC_LEN        18
#define CFG_DESC_LEN        66
#define KBD_REPORT_DESC_LEN 63
#define WEB_REPORT_DESC_LEN 29

extern __code const uint8_t DevDesc[DEV_DESC_LEN];
extern __code const uint8_t CfgDesc[CFG_DESC_LEN];
extern __code const uint8_t KbdReportDesc[KBD_REPORT_DESC_LEN];
extern __code const uint8_t WebHidReportDesc[WEB_REPORT_DESC_LEN];

extern __code const uint8_t LangDesc[];
extern __code const uint8_t ManufDesc[];
extern __code const uint8_t ProdDesc[];
extern __code const uint8_t SerialDesc[];

#endif  // __USB_CONSTANT_H__
