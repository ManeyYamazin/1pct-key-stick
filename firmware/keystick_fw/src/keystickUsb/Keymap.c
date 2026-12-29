#include "Keymap.h"

typedef struct {
    uint8_t key;
    uint8_t mod;
} KeyMapEntry;

// ---------------------------------------------------------------------------
// US (ANSI 104) ASCII 0x20..0x7E Lookup Table (stored in Flash ROM __code)
// ---------------------------------------------------------------------------
static __code const KeyMapEntry kMapUS[95] = {
    // 0x20 ' ' .. 0x2F '/'
    {0x2C, MOD_NONE},    // ' '
    {0x1E, MOD_LSHIFT},  // '!'
    {0x34, MOD_LSHIFT},  // '"'
    {0x20, MOD_LSHIFT},  // '#'
    {0x21, MOD_LSHIFT},  // '$'
    {0x22, MOD_LSHIFT},  // '%'
    {0x24, MOD_LSHIFT},  // '&'
    {0x34, MOD_NONE},    // '\''
    {0x26, MOD_LSHIFT},  // '('
    {0x27, MOD_LSHIFT},  // ')'
    {0x25, MOD_LSHIFT},  // '*'
    {0x2E, MOD_LSHIFT},  // '+'
    {0x36, MOD_NONE},    // ','
    {0x2D, MOD_NONE},    // '-'
    {0x37, MOD_NONE},    // '.'
    {0x38, MOD_NONE},    // '/'
    // 0x30 '0' .. 0x39 '9'
    {0x27, MOD_NONE},    // '0'
    {0x1E, MOD_NONE},    // '1'
    {0x1F, MOD_NONE},    // '2'
    {0x20, MOD_NONE},    // '3'
    {0x21, MOD_NONE},    // '4'
    {0x22, MOD_NONE},    // '5'
    {0x23, MOD_NONE},    // '6'
    {0x24, MOD_NONE},    // '7'
    {0x25, MOD_NONE},    // '8'
    {0x26, MOD_NONE},    // '9'
    // 0x3A ':' .. 0x40 '@'
    {0x33, MOD_LSHIFT},  // ':'
    {0x33, MOD_NONE},    // ';'
    {0x36, MOD_LSHIFT},  // '<'
    {0x2E, MOD_NONE},    // '='
    {0x37, MOD_LSHIFT},  // '>'
    {0x38, MOD_LSHIFT},  // '?'
    {0x1F, MOD_LSHIFT},  // '@'
    // 0x41 'A' .. 0x5A 'Z'
    {0x04, MOD_LSHIFT}, {0x05, MOD_LSHIFT}, {0x06, MOD_LSHIFT}, {0x07, MOD_LSHIFT},
    {0x08, MOD_LSHIFT}, {0x09, MOD_LSHIFT}, {0x0A, MOD_LSHIFT}, {0x0B, MOD_LSHIFT},
    {0x0C, MOD_LSHIFT}, {0x0D, MOD_LSHIFT}, {0x0E, MOD_LSHIFT}, {0x0F, MOD_LSHIFT},
    {0x10, MOD_LSHIFT}, {0x11, MOD_LSHIFT}, {0x12, MOD_LSHIFT}, {0x13, MOD_LSHIFT},
    {0x14, MOD_LSHIFT}, {0x15, MOD_LSHIFT}, {0x16, MOD_LSHIFT}, {0x17, MOD_LSHIFT},
    {0x18, MOD_LSHIFT}, {0x19, MOD_LSHIFT}, {0x1A, MOD_LSHIFT}, {0x1B, MOD_LSHIFT},
    {0x1C, MOD_LSHIFT}, {0x1D, MOD_LSHIFT},
    // 0x5B '[' .. 0x60 '`'
    {0x2F, MOD_NONE},    // '['
    {0x31, MOD_NONE},    // '\\'
    {0x30, MOD_NONE},    // ']'
    {0x23, MOD_LSHIFT},  // '^'
    {0x2D, MOD_LSHIFT},  // '_'
    {0x35, MOD_NONE},    // '`'
    // 0x61 'a' .. 0x7A 'z'
    {0x04, MOD_NONE}, {0x05, MOD_NONE}, {0x06, MOD_NONE}, {0x07, MOD_NONE},
    {0x08, MOD_NONE}, {0x09, MOD_NONE}, {0x0A, MOD_NONE}, {0x0B, MOD_NONE},
    {0x0C, MOD_NONE}, {0x0D, MOD_NONE}, {0x0E, MOD_NONE}, {0x0F, MOD_NONE},
    {0x10, MOD_NONE}, {0x11, MOD_NONE}, {0x12, MOD_NONE}, {0x13, MOD_NONE},
    {0x14, MOD_NONE}, {0x15, MOD_NONE}, {0x16, MOD_NONE}, {0x17, MOD_NONE},
    {0x18, MOD_NONE}, {0x19, MOD_NONE}, {0x1A, MOD_NONE}, {0x1B, MOD_NONE},
    {0x1C, MOD_NONE}, {0x1D, MOD_NONE},
    // 0x7B '{' .. 0x7E '~'
    {0x2F, MOD_LSHIFT},  // '{'
    {0x31, MOD_LSHIFT},  // '|'
    {0x30, MOD_LSHIFT},  // '}'
    {0x35, MOD_LSHIFT}   // '~'
};

// ---------------------------------------------------------------------------
// JIS (Japanese 109A) ASCII 0x20..0x7E Lookup Table (stored in Flash ROM __code)
// Verified against USB HID Usage Tables 1.12 (0x87 = Int1 '_', 0x89 = Int3 '\'/'|', 0x32 = ']'/'}')
// ---------------------------------------------------------------------------
static __code const KeyMapEntry kMapJIS[95] = {
    // 0x20 ' ' .. 0x2F '/'
    {0x2C, MOD_NONE},    // ' '
    {0x1E, MOD_LSHIFT},  // '!'
    {0x1F, MOD_LSHIFT},  // '"'  (Shift + 2)
    {0x20, MOD_LSHIFT},  // '#'
    {0x21, MOD_LSHIFT},  // '$'
    {0x22, MOD_LSHIFT},  // '%'
    {0x23, MOD_LSHIFT},  // '&'  (Shift + 6)
    {0x24, MOD_LSHIFT},  // '\'' (Shift + 7)
    {0x25, MOD_LSHIFT},  // '('  (Shift + 8)
    {0x26, MOD_LSHIFT},  // ')'  (Shift + 9)
    {0x34, MOD_LSHIFT},  // '*'  (Shift + ':')
    {0x33, MOD_LSHIFT},  // '+'  (Shift + ';')
    {0x36, MOD_NONE},    // ','
    {0x2D, MOD_NONE},    // '-'
    {0x37, MOD_NONE},    // '.'
    {0x38, MOD_NONE},    // '/'
    // 0x30 '0' .. 0x39 '9'
    {0x27, MOD_NONE},    // '0'
    {0x1E, MOD_NONE},    // '1'
    {0x1F, MOD_NONE},    // '2'
    {0x20, MOD_NONE},    // '3'
    {0x21, MOD_NONE},    // '4'
    {0x22, MOD_NONE},    // '5'
    {0x23, MOD_NONE},    // '6'
    {0x24, MOD_NONE},    // '7'
    {0x25, MOD_NONE},    // '8'
    {0x26, MOD_NONE},    // '9'
    // 0x3A ':' .. 0x40 '@'
    {0x34, MOD_NONE},    // ':'
    {0x33, MOD_NONE},    // ';'
    {0x36, MOD_LSHIFT},  // '<'
    {0x2D, MOD_LSHIFT},  // '='  (Shift + '-')
    {0x37, MOD_LSHIFT},  // '>'
    {0x38, MOD_LSHIFT},  // '?'
    {0x2F, MOD_NONE},    // '@'
    // 0x41 'A' .. 0x5A 'Z'
    {0x04, MOD_LSHIFT}, {0x05, MOD_LSHIFT}, {0x06, MOD_LSHIFT}, {0x07, MOD_LSHIFT},
    {0x08, MOD_LSHIFT}, {0x09, MOD_LSHIFT}, {0x0A, MOD_LSHIFT}, {0x0B, MOD_LSHIFT},
    {0x0C, MOD_LSHIFT}, {0x0D, MOD_LSHIFT}, {0x0E, MOD_LSHIFT}, {0x0F, MOD_LSHIFT},
    {0x10, MOD_LSHIFT}, {0x11, MOD_LSHIFT}, {0x12, MOD_LSHIFT}, {0x13, MOD_LSHIFT},
    {0x14, MOD_LSHIFT}, {0x15, MOD_LSHIFT}, {0x16, MOD_LSHIFT}, {0x17, MOD_LSHIFT},
    {0x18, MOD_LSHIFT}, {0x19, MOD_LSHIFT}, {0x1A, MOD_LSHIFT}, {0x1B, MOD_LSHIFT},
    {0x1C, MOD_LSHIFT}, {0x1D, MOD_LSHIFT},
    // 0x5B '[' .. 0x60 '`'
    {0x30, MOD_NONE},    // '['
    {0x89, MOD_NONE},    // '\\' (International3 / Yen)
    {0x32, MOD_NONE},    // ']'  (Non-US # / ']')
    {0x2E, MOD_NONE},    // '^'
    {0x87, MOD_LSHIFT},  // '_'  (Shift + International1 / Ro)
    {0x2F, MOD_LSHIFT},  // '`'  (Shift + '@')
    // 0x61 'a' .. 0x7A 'z'
    {0x04, MOD_NONE}, {0x05, MOD_NONE}, {0x06, MOD_NONE}, {0x07, MOD_NONE},
    {0x08, MOD_NONE}, {0x09, MOD_NONE}, {0x0A, MOD_NONE}, {0x0B, MOD_NONE},
    {0x0C, MOD_NONE}, {0x0D, MOD_NONE}, {0x0E, MOD_NONE}, {0x0F, MOD_NONE},
    {0x10, MOD_NONE}, {0x11, MOD_NONE}, {0x12, MOD_NONE}, {0x13, MOD_NONE},
    {0x14, MOD_NONE}, {0x15, MOD_NONE}, {0x16, MOD_NONE}, {0x17, MOD_NONE},
    {0x18, MOD_NONE}, {0x19, MOD_NONE}, {0x1A, MOD_NONE}, {0x1B, MOD_NONE},
    {0x1C, MOD_NONE}, {0x1D, MOD_NONE},
    // 0x7B '{' .. 0x7E '~'
    {0x30, MOD_LSHIFT},  // '{'
    {0x89, MOD_LSHIFT},  // '|'  (Shift + International3 / Yen)
    {0x32, MOD_LSHIFT},  // '}'
    {0x2E, MOD_LSHIFT}   // '~'  (Shift + '^')
};

uint8_t KeymapTranslate(uint8_t ascii, uint8_t layout, uint8_t *outMod, uint8_t *outKey) {
    if (ascii == '\n' || ascii == '\r') {
        *outMod = MOD_NONE;
        *outKey = 0x28;  // Enter
        return 1;
    }
    if (ascii == '\t') {
        *outMod = MOD_NONE;
        *outKey = 0x2B;  // Tab
        return 1;
    }
    if (ascii < 0x20 || ascii > 0x7E) {
        return 0;
    }
    uint8_t idx = ascii - 0x20;
    if (layout == LAYOUT_US) {
        *outKey = kMapUS[idx].key;
        *outMod = kMapUS[idx].mod;
    } else {
        *outKey = kMapJIS[idx].key;
        *outMod = kMapJIS[idx].mod;
    }
    return 1;
}
