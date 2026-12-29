#include <string.h>
#include "USBhandler.h"

// ---------------------------------------------------------------------------
// Fixed-Address USB DMA Buffers (within 266B USER_USB_RAM: 0x0000..0x0109)
// ---------------------------------------------------------------------------
__xdata __at (EP0_ADDR) uint8_t Ep0Buffer[EP0_SIZE];
__xdata __at (EP1_ADDR) uint8_t Ep1Buffer[EP1_KBD_SIZE];
__xdata __at (EP2_ADDR) uint8_t Ep2Buffer[EP2_WEBHID_SIZE * 2];  // [0..63]=OUT, [64..127]=IN

// ---------------------------------------------------------------------------
// USB State Variables
// ---------------------------------------------------------------------------
volatile __xdata uint8_t UsbConfig = 0;
volatile __xdata uint8_t Ep1Busy = 0;
volatile __xdata uint8_t Ep2InBusy = 0;
volatile __xdata uint8_t WebHidRxReady = 0;
__xdata uint8_t WebHidRxBuf[EP2_WEBHID_SIZE];

static __xdata uint16_t SetupLen = 0;
static __xdata uint8_t SetupReq = 0;
static __code const uint8_t *pDescr = 0;

#define UsbSetupBuf ((PUSB_SETUP_REQ)Ep0Buffer)

// ---------------------------------------------------------------------------
// USB Initialization (CH552 Full-Speed Device)
// ---------------------------------------------------------------------------
void USBInit(void) {
    USB_CTRL = 0x00;
    USB_CTRL &= ~bUC_HOST_MODE;
    USB_CTRL |= bUC_DEV_PU_EN | bUC_INT_BUSY | bUC_DMA_EN;
    USB_DEV_AD = 0x00;

    USB_CTRL &= ~bUC_LOW_SPEED;
    UDEV_CTRL &= ~bUD_LOW_SPEED;
    UDEV_CTRL = bUD_PD_DIS;         // Disable DP/DM pull-down resistors
    UDEV_CTRL |= bUD_PORT_EN;       // Enable physical USB port

    // Configure Endpoint DMA addresses
    UEP0_DMA = (uint16_t)Ep0Buffer;
    UEP1_DMA = (uint16_t)Ep1Buffer;
    UEP2_DMA = (uint16_t)Ep2Buffer;

    // Endpoint modes:
    //   EP1: TX (IN) only
    //   EP2: RX (OUT) + TX (IN)
    UEP4_1_MOD = bUEP1_TX_EN;
    UEP2_3_MOD = bUEP2_TX_EN | bUEP2_RX_EN;

    // Initial endpoint control states
    UEP0_CTRL = UEP_R_RES_ACK | UEP_T_RES_NAK;
    UEP1_CTRL = bUEP_AUTO_TOG | UEP_T_RES_NAK;
    UEP2_CTRL = bUEP_AUTO_TOG | UEP_R_RES_ACK | UEP_T_RES_NAK;

    UEP1_T_LEN = 0;
    UEP2_T_LEN = 0;

    UsbConfig = 0;
    Ep1Busy = 0;
    Ep2InBusy = 0;
    WebHidRxReady = 0;

    // Enable USB interrupts
    USB_INT_EN |= bUIE_SUSPEND | bUIE_TRANSFER | bUIE_BUS_RST;
    USB_INT_FG |= 0x1F;
    IE_USB = 1;
    EA = 1;
}

extern void delayMicroseconds(__data uint16_t us);

// ---------------------------------------------------------------------------
// Software Jump to CH552 Built-in USB Bootloader (0x3800)
// Matches official ch55xduino USBCDC sequence (USB_CTRL=0, TMOD=0, 100ms wait)
// ---------------------------------------------------------------------------
void USBJumpToBootloader(void) {
    USB_CTRL = 0;
    UDEV_CTRL = 0;
    EA = 0;
    TMOD = 0;
    delayMicroseconds(50000);
    delayMicroseconds(50000);

    __asm__("lcall #0x3800");
    while (1) {
    }
}

// ---------------------------------------------------------------------------
// Keyboard Report Helper (EP1 IN, 8 bytes)
// ---------------------------------------------------------------------------
uint8_t KbdSendReport(uint8_t modifier, uint8_t keycode) {
    uint16_t timeout = 0;
    if (!UsbConfig) return 0;

    while (Ep1Busy) {
        if (++timeout > 60000) return 0;
    }

    Ep1Buffer[0] = modifier;
    Ep1Buffer[1] = 0x00;
    Ep1Buffer[2] = keycode;
    Ep1Buffer[3] = 0x00;
    Ep1Buffer[4] = 0x00;
    Ep1Buffer[5] = 0x00;
    Ep1Buffer[6] = 0x00;
    Ep1Buffer[7] = 0x00;

    Ep1Busy = 1;
    UEP1_T_LEN = EP1_KBD_SIZE;
    UEP1_CTRL = (UEP1_CTRL & ~MASK_UEP_T_RES) | UEP_T_RES_ACK;
    return 1;
}

uint8_t KbdReleaseAll(void) {
    return KbdSendReport(0x00, 0x00);
}

// ---------------------------------------------------------------------------
// WebHID Report Helper (EP2 IN, 64 bytes)
// ---------------------------------------------------------------------------
uint8_t WebHidSendReport(const uint8_t *buf64) {
    uint16_t timeout = 0;
    uint8_t i;
    if (!UsbConfig) return 0;

    while (Ep2InBusy) {
        if (++timeout > 60000) return 0;
    }

    for (i = 0; i < EP2_WEBHID_SIZE; i++) {
        Ep2Buffer[EP2_WEBHID_SIZE + i] = buf64[i];
    }

    Ep2InBusy = 1;
    UEP2_T_LEN = EP2_WEBHID_SIZE;
    UEP2_CTRL = (UEP2_CTRL & ~MASK_UEP_T_RES) | UEP_T_RES_ACK;
    return 1;
}

// ---------------------------------------------------------------------------
// Control Transfer Helper: Load Next EP0 Chunk
// ---------------------------------------------------------------------------
static void Ep0LoadChunk(void) {
    uint8_t len = (SetupLen >= EP0_SIZE) ? EP0_SIZE : (uint8_t)SetupLen;
    uint8_t i;
    for (i = 0; i < len; i++) {
        Ep0Buffer[i] = pDescr[i];
    }
    SetupLen -= len;
    pDescr += len;
    UEP0_T_LEN = len;
}

// ---------------------------------------------------------------------------
// USB Interrupt Service Routine (called by ch55xduino main.c INT_NO_USB)
// ---------------------------------------------------------------------------
void USBInterrupt(void) {
    uint8_t len;
    uint8_t i;

    if (UIF_TRANSFER) {
        switch (USB_INT_ST & (MASK_UIS_TOKEN | MASK_UIS_ENDP)) {
            // --- EP1 IN: Keyboard report sent ---
            case UIS_TOKEN_IN | 1:
                UEP1_T_LEN = 0;
                UEP1_CTRL = (UEP1_CTRL & ~MASK_UEP_T_RES) | UEP_T_RES_NAK;
                Ep1Busy = 0;
                break;

            // --- EP2 IN: WebHID 64B response sent ---
            case UIS_TOKEN_IN | 2:
                UEP2_T_LEN = 0;
                UEP2_CTRL = (UEP2_CTRL & ~MASK_UEP_T_RES) | UEP_T_RES_NAK;
                Ep2InBusy = 0;
                break;

            // --- EP2 OUT: WebHID 64B command received ---
            case UIS_TOKEN_OUT | 2:
                if (U_TOG_OK) {
                    len = USB_RX_LEN;
                    if (len > EP2_WEBHID_SIZE) len = EP2_WEBHID_SIZE;
                    if (!WebHidRxReady) {
                        for (i = 0; i < len; i++) {
                            WebHidRxBuf[i] = Ep2Buffer[i];
                        }
                        for (; i < EP2_WEBHID_SIZE; i++) {
                            WebHidRxBuf[i] = 0;
                        }
                        WebHidRxReady = 1;
                    }
                }
                break;

            // --- EP0 SETUP ---
            case UIS_TOKEN_SETUP | 0:
                len = USB_RX_LEN;
                if (len == sizeof(USB_SETUP_REQ)) {
                    SetupLen = ((uint16_t)UsbSetupBuf->wLengthH << 8) | UsbSetupBuf->wLengthL;
                    len = 0;
                    SetupReq = UsbSetupBuf->bRequest;

                    if ((UsbSetupBuf->bRequestType & USB_REQ_TYP_MASK) != USB_REQ_TYP_STANDARD) {
                        // HID Class-Specific Requests
                        switch (SetupReq) {
                            case HID_GET_REPORT:
                                // Return 8 zero bytes for Boot Keyboard GET_REPORT
                                for (i = 0; i < EP0_SIZE; i++) Ep0Buffer[i] = 0;
                                len = (SetupLen > EP0_SIZE) ? EP0_SIZE : (uint8_t)SetupLen;
                                SetupLen = 0;
                                break;
                            case HID_GET_IDLE:
                                Ep0Buffer[0] = 0;
                                len = 1;
                                SetupLen = 0;
                                break;
                            case HID_GET_PROTOCOL:
                                Ep0Buffer[0] = 1;  // Report Protocol
                                len = 1;
                                SetupLen = 0;
                                break;
                            case HID_SET_REPORT:
                            case HID_SET_IDLE:
                            case HID_SET_PROTOCOL:
                                len = 0;
                                break;
                            default:
                                len = 0xFF;  // STALL unsupported class request
                                break;
                        }
                    } else {
                        // Standard USB Device Requests
                        switch (SetupReq) {
                            case USB_GET_DESCRIPTOR:
                                switch (UsbSetupBuf->wValueH) {
                                    case 1:  // Device Descriptor
                                        pDescr = DevDesc;
                                        len = DEV_DESC_LEN;
                                        break;
                                    case 2:  // Configuration Descriptor
                                        pDescr = CfgDesc;
                                        len = CFG_DESC_LEN;
                                        break;
                                    case 3:  // String Descriptors
                                        switch (UsbSetupBuf->wValueL) {
                                            case 0: pDescr = LangDesc;   len = LangDesc[0];   break;
                                            case 1: pDescr = ManufDesc;  len = ManufDesc[0];  break;
                                            case 2: pDescr = ProdDesc;   len = ProdDesc[0];   break;
                                            case 3: pDescr = SerialDesc; len = SerialDesc[0]; break;
                                            default: len = 0xFF; break;
                                        }
                                        break;
                                    case 0x21:  // HID Class Descriptor (per interface)
                                        if (UsbSetupBuf->wIndexL == IFACE_KBD) {
                                            pDescr = CfgDesc + 18;
                                            len = 9;
                                        } else if (UsbSetupBuf->wIndexL == IFACE_WEBHID) {
                                            pDescr = CfgDesc + 43;
                                            len = 9;
                                        } else {
                                            len = 0xFF;
                                        }
                                        break;
                                    case 0x22:  // HID Report Descriptor (per interface!)
                                        if (UsbSetupBuf->wIndexL == IFACE_KBD) {
                                            pDescr = KbdReportDesc;
                                            len = KBD_REPORT_DESC_LEN;
                                        } else if (UsbSetupBuf->wIndexL == IFACE_WEBHID) {
                                            pDescr = WebHidReportDesc;
                                            len = WEB_REPORT_DESC_LEN;
                                        } else {
                                            len = 0xFF;
                                        }
                                        break;
                                    default:
                                        len = 0xFF;
                                        break;
                                }
                                if (len != 0xFF) {
                                    if (SetupLen > len) SetupLen = len;
                                    Ep0LoadChunk();
                                    len = UEP0_T_LEN;
                                }
                                break;

                            case USB_SET_ADDRESS:
                                SetupLen = UsbSetupBuf->wValueL;
                                len = 0;
                                break;

                            case USB_GET_CONFIGURATION:
                                Ep0Buffer[0] = UsbConfig;
                                len = (SetupLen >= 1) ? 1 : 0;
                                SetupLen = 0;
                                break;

                            case USB_SET_CONFIGURATION:
                                UsbConfig = UsbSetupBuf->wValueL;
                                len = 0;
                                break;

                            case USB_GET_INTERFACE:
                                Ep0Buffer[0] = 0;
                                len = 1;
                                SetupLen = 0;
                                break;

                            case USB_CLEAR_FEATURE:
                                if ((UsbSetupBuf->bRequestType & USB_REQ_RECIP_MASK) == USB_REQ_RECIP_ENDP) {
                                    switch (UsbSetupBuf->wIndexL) {
                                        case 0x81:
                                            UEP1_CTRL = (UEP1_CTRL & ~(bUEP_T_TOG | MASK_UEP_T_RES)) | UEP_T_RES_NAK;
                                            Ep1Busy = 0;
                                            break;
                                        case 0x82:
                                            UEP2_CTRL = (UEP2_CTRL & ~(bUEP_T_TOG | MASK_UEP_T_RES)) | UEP_T_RES_NAK;
                                            Ep2InBusy = 0;
                                            break;
                                        case 0x02:
                                            UEP2_CTRL = (UEP2_CTRL & ~(bUEP_R_TOG | MASK_UEP_R_RES)) | UEP_R_RES_ACK;
                                            break;
                                        default:
                                            len = 0xFF;
                                            break;
                                    }
                                } else {
                                    len = 0xFF;
                                }
                                break;

                            case USB_SET_FEATURE:
                                if ((UsbSetupBuf->bRequestType & 0x1F) == 0x00 && UsbSetupBuf->wValueL == 0x01) {
                                    len = 0;  // Remote Wakeup accepted
                                } else {
                                    len = 0xFF;
                                }
                                break;

                            case USB_GET_STATUS:
                                Ep0Buffer[0] = 0x00;
                                Ep0Buffer[1] = 0x00;
                                len = (SetupLen >= 2) ? 2 : (uint8_t)SetupLen;
                                SetupLen = 0;
                                break;

                            default:
                                len = 0xFF;
                                break;
                        }
                    }
                } else {
                    len = 0xFF;
                }

                if (len == 0xFF) {
                    SetupReq = 0xFF;
                    UEP0_CTRL = bUEP_R_TOG | bUEP_T_TOG | UEP_R_RES_STALL | UEP_T_RES_STALL;
                } else {
                    UEP0_T_LEN = len;
                    UEP0_CTRL = bUEP_R_TOG | bUEP_T_TOG | UEP_R_RES_ACK | UEP_T_RES_ACK;
                }
                break;

            // --- EP0 IN ---
            case UIS_TOKEN_IN | 0:
                switch (SetupReq) {
                    case USB_GET_DESCRIPTOR:
                        Ep0LoadChunk();
                        UEP0_CTRL ^= bUEP_T_TOG;
                        break;
                    case USB_SET_ADDRESS:
                        USB_DEV_AD = (USB_DEV_AD & bUDA_GP_BIT) | (uint8_t)SetupLen;
                        UEP0_CTRL = UEP_R_RES_ACK | UEP_T_RES_NAK;
                        break;
                    default:
                        UEP0_T_LEN = 0;
                        UEP0_CTRL = UEP_R_RES_ACK | UEP_T_RES_NAK;
                        break;
                }
                break;

            // --- EP0 OUT ---
            case UIS_TOKEN_OUT | 0:
                // Accept status stage or Keyboard LED SET_REPORT payload cleanly
                UEP0_T_LEN = 0;
                UEP0_CTRL = UEP_R_RES_ACK | UEP_T_RES_ACK;
                break;

            default:
                break;
        }
        UIF_TRANSFER = 0;
    } else if (UIF_BUS_RST) {
        UEP0_CTRL = UEP_R_RES_ACK | UEP_T_RES_NAK;
        UEP1_CTRL = bUEP_AUTO_TOG | UEP_T_RES_NAK;
        UEP2_CTRL = bUEP_AUTO_TOG | UEP_R_RES_ACK | UEP_T_RES_NAK;
        USB_DEV_AD = 0x00;
        UIF_SUSPEND = 0;
        UIF_TRANSFER = 0;
        UIF_BUS_RST = 0;
        UsbConfig = 0;
        Ep1Busy = 0;
        Ep2InBusy = 0;
        WebHidRxReady = 0;
    } else if (UIF_SUSPEND) {
        UIF_SUSPEND = 0;
    } else {
        USB_INT_FG = 0xFF;
    }
}
