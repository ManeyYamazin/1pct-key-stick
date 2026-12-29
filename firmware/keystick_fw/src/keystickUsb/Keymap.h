#ifndef __KEYMAP_H__
#define __KEYMAP_H__

#include <stdint.h>

#define LAYOUT_JIS  0
#define LAYOUT_US   1

#define MOD_NONE    0x00
#define MOD_LSHIFT  0x02

// Translate an ASCII byte ('\n', '\t', or 0x20..0x7E) into HID (modifier, keycode).
// Returns 1 if mappable, 0 if unsupported (caller should skip).
uint8_t KeymapTranslate(uint8_t ascii, uint8_t layout, uint8_t *outMod, uint8_t *outKey);

#endif  // __KEYMAP_H__
