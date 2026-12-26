;==============================================================================
;  5D ZONE  -  a red/cyan 3D journey for the ZX Spectrum Next
;  Build: ./build.sh (python3 + sjasmplus); see README.md
;==============================================================================
        DEVICE ZXSPECTRUMNEXT
        OPT --zxnext --syntax=abf

        INCLUDE "defs.asm"

;------------------------------------------------------------------------------
; Story + text: 16K bank 6 (8K pages 12,13) mapped at 0x4000-0x7FFF
;------------------------------------------------------------------------------
        MMU 2 3, 12
        ORG 0x4000
        INCLUDE "../build/story.asm"
story_end:
        ASSERT story_end <= 0x8000, "story too big for one 16K bank"

;------------------------------------------------------------------------------
; Code + data: banks 2 and 0 at 0x8000-0xFFFF
;------------------------------------------------------------------------------
        MMU 4 5, 4
        MMU 6 7, 0
        ORG 0x8000
start:
        di
        ld sp,STACK_TOP
        nextreg NR_TURBO,3                      ; 28 MHz
        ; peripheral 3: enable TurboSound (bit 1), disable contention (bit 6)
        ld bc,0x243B
        ld a,NR_PERIPH3
        out (c),a
        inc b
        in a,(c)
        or 0x42
        out (c),a

        nextreg NR_SPRCTRL,0x00                 ; sprites off, layer order S L U
        nextreg NR_TILECTL,0x00                 ; tilemap off
        nextreg NR_L2CTRL,0x00                  ; Layer 2 256x192x8
        nextreg NR_L2XOFF,0
        nextreg NR_L2YOFF,0
        nextreg NR_L2XMSB,0
        nextreg NR_CLIPCTL,1                    ; reset Layer 2 clip index
        nextreg NR_CLIPL2,0
        nextreg NR_CLIPL2,255
        nextreg NR_CLIPL2,0
        nextreg NR_CLIPL2,191
        nextreg NR_TRANSP,0xE3
        nextreg NR_FALLBACK,0
        nextreg NR_MMU2,12                      ; story bank
        nextreg NR_MMU3,13
        xor a
        out (0xFE),a                            ; black border

        ; interrupt vector table
        ld hl,IM2_TAB
        ld de,IM2_TAB+1
        ld bc,256
        ld (hl),high IM2_VEC
        ldir
        ld a,0xC3                               ; JP irq_handler
        ld (IM2_VEC),a
        ld hl,irq_handler
        ld (IM2_VEC+1),hl
        ld a,high IM2_TAB
        ld i,a
        im 2

        call music_init
        xor a
        ld (pal_bright),a
        call pal_update                         ; palette black

        ; first backdrop into all buffers
        xor a
        call load_backdrop_now
        nextreg NR_L2BANK,BANK_S0
        ld bc,0x123B
        ld a,0x02                               ; Layer 2 on
        out (c),a
        ld a,1
        ld (backbuf),a
        call set_backbuf_vars

        ld a,r
        ld (seed),a
        call stars_init
        ei
        jp vm_start

        INCLUDE "irq.asm"
        INCLUDE "gfx.asm"
        INCLUDE "text.asm"
        INCLUDE "scenes.asm"
        INCLUDE "keygame.asm"
        INCLUDE "vm.asm"
        INCLUDE "util.asm"

;------------------------------------------------------------------------------
; data
;------------------------------------------------------------------------------
        INCLUDE "../build/assets.inc"
        INCLUDE "../build/music.asm"
font:   INCBIN "../build/font.bin"
sprtab: INCBIN "../build/sprtab.bin"
tables:
persp_tab:  equ tables
size_tab:   equ tables+256
dl_tab:     equ tables+512
dr_tab:     equ tables+768
shade_tab:  equ tables+1024
sin_tab:    equ tables+1280
        INCBIN "../build/tables.bin"
tadv:       INCBIN "../build/tadv.bin"          ; title font advances [glyph*16 + size]
crawl_dir:  INCBIN "../build/crawl_dir.bin"     ; crawl glyphs: page, address [size*95 + char]
crawl_adv:  INCBIN "../build/crawl_adv.bin"     ; crawl advances [size*95 + char]
crawl_tab:  INCBIN "../build/crawl_tab.bin"     ; crawl plane: y, size, dl, dr, shade per u

        INCLUDE "vars.asm"
code_end:
        ASSERT code_end <= 0xF800, "code too big"

;------------------------------------------------------------------------------
; asset banks (backdrops, sprites)
;------------------------------------------------------------------------------
        INCLUDE "../build/assets_banks.asm"

;------------------------------------------------------------------------------
        SAVENEX OPEN "../build/5DZONE.nex", start, STACK_TOP
        SAVENEX CORE 2,0,28
        SAVENEX CFG 0, 0, 0, 0
        SAVENEX AUTO
        SAVENEX CLOSE
