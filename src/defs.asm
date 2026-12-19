;------------------------------------------------------------------------------
; hardware
;------------------------------------------------------------------------------
NR_TURBO        equ 0x07
NR_PERIPH3      equ 0x08
NR_L2BANK       equ 0x12
NR_TRANSP       equ 0x14
NR_SPRCTRL      equ 0x15
NR_L2XOFF       equ 0x16
NR_L2YOFF       equ 0x17
NR_CLIPL2       equ 0x18
NR_CLIPCTL      equ 0x1C
NR_PALIDX       equ 0x40
NR_PALCTRL      equ 0x43
NR_PAL9         equ 0x44
NR_FALLBACK     equ 0x4A
NR_MMU0         equ 0x50
NR_MMU1         equ 0x51
NR_MMU2         equ 0x52
NR_MMU3         equ 0x53
NR_TILECTL      equ 0x6B
NR_L2CTRL       equ 0x70
NR_L2XMSB       equ 0x71

;------------------------------------------------------------------------------
; memory layout (8K page numbers)
;------------------------------------------------------------------------------
PG_S0           equ 32          ; screen buffer 0 (16K banks 16-18)
PG_S1           equ 38          ; screen buffer 1 (banks 19-21)
PG_BG           equ 44          ; background = backdrop + static overlays
PG_BD           equ 50          ; backdrops, 6 pages each
BANK_S0         equ 16
BANK_S1         equ 19

STACK_TOP       equ 0xFC00
IM2_TAB         equ 0xFC00      ; 257 bytes of 0xFD
IM2_VEC         equ 0xFDFD

;------------------------------------------------------------------------------
; pixel values: (left nibble << 4) | right nibble
;------------------------------------------------------------------------------
PX_BLACK        equ 0xBB
PX_OVL          equ 0xCC        ; overlay black (stars never draw over it)
PX_WHITE        equ 0xFF
PX_MID          equ 0xEE
PX_DIM          equ 0xDD

;------------------------------------------------------------------------------
; keys bitmask
;------------------------------------------------------------------------------
K_UP            equ 0x01
K_DOWN          equ 0x02
K_LEFT          equ 0x04
K_RIGHT         equ 0x08
K_FIRE          equ 0x10
K_1             equ 0x20
K_2             equ 0x40
K_3             equ 0x80

MAXDIRTY        equ 160
NSTARS          equ 44
VAR_DIFFICULTY  equ 0
