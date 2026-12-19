;==============================================================================
; keyboard, random numbers, maths
;==============================================================================

; reads the keyboard into keys_now, and new presses into keys_new
read_keys:
        ld hl,key_map
        ld e,0
.l:     ld a,(hl)
        or a
        jr z,.done
        ld b,a
        ld c,0xFE
        in a,(c)
        cpl
        inc hl
        and (hl)
        inc hl
        jr z,.no
        ld a,e
        or (hl)
        ld e,a
.no:    inc hl
        jr .l
.done:  ld a,(keys_now)
        cpl
        and e
        ld (keys_new),a
        ld a,e
        ld (keys_now),a
        ret

; port high byte, key bit, game bit
key_map:
        db 0xFB,0x01,K_UP       ; Q
        db 0xEF,0x08,K_UP       ; 7 / cursor up
        db 0xFD,0x01,K_DOWN     ; A
        db 0xEF,0x10,K_DOWN     ; 6 / cursor down
        db 0xDF,0x02,K_LEFT     ; O
        db 0xF7,0x10,K_LEFT     ; 5 / cursor left
        db 0xDF,0x01,K_RIGHT    ; P
        db 0xEF,0x04,K_RIGHT    ; 8 / cursor right
        db 0x7F,0x01,K_FIRE     ; SPACE
        db 0xBF,0x01,K_FIRE     ; ENTER
        db 0xEF,0x01,K_FIRE     ; 0
        db 0xF7,0x01,K_1
        db 0xF7,0x02,K_2
        db 0xF7,0x04,K_3
        db 0

; 16-bit xorshift, returns A (keeps BC, DE)
rnd:    push hl
        ld hl,(seed)
        ld a,h
        rra
        ld a,l
        rra
        xor h
        ld h,a
        ld a,l
        rra
        ld a,h
        rra
        xor l
        ld l,a
        xor h
        ld h,a
        ld (seed),hl
        pop hl
        ret

; A = angle -> A = 127*sin (signed). Keeps BC, DE, HL.
sin_a:  push hl
        push de
        ld e,a
        ld d,0
        ld hl,sin_tab
        add hl,de
        ld a,(hl)
        pop de
        pop hl
        ret

; A signed, E unsigned -> A = (A*E) >> 8, signed. Uses D, E.
smul8:  bit 7,a
        jr nz,.neg
        ld d,a
        mul d,e
        ld a,d
        ret
.neg:   neg
        ld d,a
        mul d,e
        ld a,d
        neg
        ret
