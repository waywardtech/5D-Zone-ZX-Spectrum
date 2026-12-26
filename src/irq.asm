;==============================================================================
; IM2 interrupt: page flip, palette cycling, music + sfx
; Only NEXTREG instructions (atomic) are used for Next registers, so the main
; program's MMU switching is never disturbed.
;==============================================================================
irq_handler:
        push af
        push bc
        push de
        push hl
        push ix
        ld a,(flip_req)
        or a
        jr z,.noflip
        ld a,(flip_bank)
        nextreg NR_L2BANK,a
        xor a
        ld (flip_req),a
.noflip:
        call flat_key
        call pal_update
        call music_tick
        ld hl,(frames)
        inc hl
        ld (frames),hl
        pop ix
        pop hl
        pop de
        pop bc
        pop af
        ei
        reti

;------------------------------------------------------------------------------
; G (for glasses) toggles 3D off and on. Read here so it works on every screen.
;------------------------------------------------------------------------------
flat_key:
        ld a,0xFD               ; half-row A S D F G
        in a,(0xFE)
        cpl
        and 0x10                ; G
        ld hl,flat_held
        cp (hl)
        ret z
        ld (hl),a
        or a
        ret z                   ; released
        ld a,(flat_mode)
        xor 1
        ld (flat_mode),a
        ret

;------------------------------------------------------------------------------
; palette: nibble n -> level; left nibble = red, right nibble = cyan
;------------------------------------------------------------------------------
pal_update:
        ; advance phase (8.8 fixed point, wraps at NPH)
        ld hl,(pal_phase)
        ld de,(pal_speed)
        add hl,de
        ld a,h
        cp 0x80
        jr c,.pos
        ld de,NPH*256
        add hl,de
        jr .st
.pos:   ld de,NPH*256
        or a
        sbc hl,de
        jr nc,.st
        add hl,de
.st:    ld (pal_phase),hl

        ; ease brightness toward target
        ld a,(frames)
        and 3
        jr nz,.noease
        ld a,(pal_target)
        ld b,a
        ld a,(pal_bright)
        cp b
        jr z,.noease
        jr c,.up
        dec a
        jr .se
.up:    inc a
.se:    ld (pal_bright),a
.noease:
        ; levels for the animated phases
        ld a,(pal_phase+1)
        ld e,a
        ld d,0
        ld hl,wave_tab
        add hl,de
        ld a,(pal_bright)
        add a,a
        add a,a
        add a,a
        ld c,a
        ld ix,lev_rh
        ld b,NPH
.lv:    ld a,(pal_flash)
        or a
        ld a,7
        jr nz,.flash
        ld a,(hl)
        add a,c
        push hl
        ld e,a
        ld d,0
        ld hl,scale_tab
        add hl,de
        ld a,(hl)
        pop hl
.flash: inc hl
        call store_lev
        djnz .lv
        ld hl,fixed_lev
        ld b,5
.fx:    ld a,(hl)
        inc hl
        call store_lev
        djnz .fx
        ld a,(pal_flash)
        or a
        jr z,.nofl
        dec a
        ld (pal_flash),a
.nofl:
        ; upload 256 entries
        nextreg NR_PALCTRL,0x10
        nextreg NR_PALIDX,0
        ld hl,lev_rh
        ld e,16
        ld a,(flat_mode)
        or a
        jr nz,.flat
.lL:    ld c,(hl)
        inc hl
        ld ix,lev_ch
        ld b,16
.lR:    ld a,(ix+0)
        or c
        nextreg NR_PAL9,a
        ld a,(ix+16)
        nextreg NR_PAL9,a
        inc ix
        djnz .lR
        dec e
        jr nz,.lL
        ret

        ; 2D: the left eye's level on red, green and blue (grey)
.flat:  ld ix,lev_ch
.fL:    ld a,(ix+0)
        or (hl)
        ld c,a
        ld d,(ix+16)
        inc hl
        inc ix
        ld b,16
.fR:    ld a,c
        nextreg NR_PAL9,a
        ld a,d
        nextreg NR_PAL9,a
        djnz .fR
        dec e
        jr nz,.fL
        ret

; A = level 0..7 -> lev_rh[ix], lev_ch[ix+16], lev_cb[ix+32]; ix++
store_lev:
        ld e,a
        rrca
        rrca
        rrca
        and 0xE0
        ld (ix+0),a
        ld a,e
        add a,a
        add a,a
        ld d,a
        ld a,e
        srl a
        or d
        ld (ix+16),a
        ld a,e
        and 1
        ld (ix+32),a
        inc ix
        ret

;==============================================================================
; music player: 9 channels over three AY chips (TurboSound).
; ch0-4 music, ch5 main effects (sfx_req), ch6 teletype (sfx2_req),
; ch7 effect layer (sfx3_req), ch8 spare.
;==============================================================================
CH_PTR          equ 0
CH_LOOP         equ 2
CH_WAIT         equ 4
CH_NOTE         equ 5
CH_ENV          equ 6
CH_VIBP         equ 8
CH_SLIDE        equ 9
CH_INS          equ 11
CH_VOL          equ 13
CH_ACT          equ 14
CH_PER          equ 15
CH_SIZE         equ 17
NCHAN           equ 9

music_init:
        ld hl,chan_state
        ld de,chan_state+1
        ld bc,CH_SIZE*NCHAN-1
        ld (hl),0
        ldir
        ld ix,chan_state
        ld b,NCHAN
.l:     ld hl,(instr_table)
        ld (ix+CH_INS),l
        ld (ix+CH_INS+1),h
        ld de,CH_SIZE
        add ix,de
        djnz .l
        ret

; A = song number (0 = silence). Safe to call with interrupts on.
music_start:
        di
        push af
        ld ix,chan_state
        ld b,5
.off:   ld (ix+CH_ACT),0
        ld (ix+CH_VOL),0
        ld de,CH_SIZE
        add ix,de
        djnz .off
        pop af
        or a
        jr z,.done
        dec a
        ld l,a
        ld h,0
        add hl,hl               ; *10 bytes per song
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        ld de,song_table
        add hl,de
        ld ix,chan_state
        ld b,5
.on:    ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (ix+CH_PTR),e
        ld (ix+CH_PTR+1),d
        ld (ix+CH_LOOP),e
        ld (ix+CH_LOOP+1),d
        ld (ix+CH_WAIT),1
        ld (ix+CH_NOTE),0
        ld (ix+CH_ACT),1
        push hl
        ld hl,(instr_table)
        ld (ix+CH_INS),l
        ld (ix+CH_INS+1),h
        ld de,5
        add hl,de
        ld (ix+CH_ENV),l
        ld (ix+CH_ENV+1),h
        pop hl
        ld de,CH_SIZE
        add ix,de
        djnz .on
.done:  ei
        ret

music_tick:
        ; pending sound effects?
        ld hl,sfx_req
        ld ix,chan_state+5*CH_SIZE
        call sfx_start
        ld hl,sfx2_req
        ld ix,chan_state+6*CH_SIZE
        call sfx_start
        ld hl,sfx3_req
        ld ix,chan_state+7*CH_SIZE
        call sfx_start
        ld ix,chan_state
        ld b,NCHAN
.ch:    push bc
        ld a,(ix+CH_ACT)
        or a
        jr z,.silent
        dec (ix+CH_WAIT)
        call z,ch_next_event
        ld a,(ix+CH_ACT)
        or a
        jr z,.silent
        call ch_compute
        jr .nx
.silent:
        ld (ix+CH_VOL),0
.nx:    ld de,CH_SIZE
        add ix,de
        pop bc
        djnz .ch
        jp ay_output

; HL -> request byte, IX -> channel: start that effect on the channel
sfx_start:
        ld a,(hl)
        or a
        ret z
        ld (hl),0
        add a,a
        ld e,a
        ld d,0
        ld hl,sfx_table
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (ix+CH_PTR),e
        ld (ix+CH_PTR+1),d
        ld (ix+CH_LOOP),e
        ld (ix+CH_LOOP+1),d
        ld (ix+CH_WAIT),1
        ld (ix+CH_ACT),1
        ret

ch_next_event:
        ld l,(ix+CH_PTR)
        ld h,(ix+CH_PTR+1)
.rd:    ld a,(hl)
        inc hl
        cp 0xFF
        jr z,.end
        cp 0xFE
        jr z,.jump
        cp 0xFD
        jr z,.mark
        cp 0x80
        jr nc,.instr
        ld (ix+CH_NOTE),a
        ld a,(hl)
        inc hl
        ld (ix+CH_WAIT),a
        ld (ix+CH_PTR),l
        ld (ix+CH_PTR+1),h
        ld l,(ix+CH_INS)
        ld h,(ix+CH_INS+1)
        ld de,5
        add hl,de
        ld (ix+CH_ENV),l
        ld (ix+CH_ENV+1),h
        xor a
        ld (ix+CH_VIBP),a
        ld (ix+CH_SLIDE),a
        ld (ix+CH_SLIDE+1),a
        ret
.end:   ld (ix+CH_ACT),0
        ld (ix+CH_VOL),0
        ret
.jump:  ld l,(ix+CH_LOOP)
        ld h,(ix+CH_LOOP+1)
        jr .rd
.mark:  ld (ix+CH_LOOP),l
        ld (ix+CH_LOOP+1),h
        jr .rd
.instr: and 0x3F
        add a,a
        ld e,a
        ld d,0
        push hl
        ld hl,instr_table
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        pop hl
        ld (ix+CH_INS),e
        ld (ix+CH_INS+1),d
        jr .rd

ch_compute:
        ; envelope -> volume
        ld l,(ix+CH_ENV)
        ld h,(ix+CH_ENV+1)
        ld a,(hl)
        cp 0xFF
        jr nz,.v
        dec hl
        ld a,(hl)
        jr .v2
.v:     inc hl
        ld (ix+CH_ENV),l
        ld (ix+CH_ENV+1),h
.v2:    ld c,a
        ld a,(ix+CH_NOTE)
        or a
        jr nz,.hn
        ld c,0
.hn:    ld (ix+CH_VOL),c
        ; base period
        add a,a
        ld e,a
        ld d,0
        ld hl,note_periods
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ; slide
        ld l,(ix+CH_INS)
        ld h,(ix+CH_INS+1)
        inc hl
        inc hl
        inc hl
        ld a,(hl)
        push hl
        ld c,a
        rla
        sbc a,a
        ld b,a
        ld l,(ix+CH_SLIDE)
        ld h,(ix+CH_SLIDE+1)
        add hl,bc
        ld (ix+CH_SLIDE),l
        ld (ix+CH_SLIDE+1),h
        add hl,de
        ex de,hl                ; DE = period + slide
        pop hl
        dec hl
        ld b,(hl)               ; vib speed
        dec hl
        ld a,(hl)               ; vib depth
        or a
        jr z,.novib
        ld c,a
        ld a,(ix+CH_VIBP)
        add a,b
        ld (ix+CH_VIBP),a
        bit 7,a
        jr z,.tri
        cpl
.tri:   rrca
        rrca
        rrca
        and 15
        sub 8                   ; -8..7
        ld b,a                  ; keep sign
        bit 7,a
        jr z,.p
        neg
.p:     push de
        ld d,a
        ld e,c
        mul d,e                 ; |v|*depth
        ld a,e
        pop de
        push de
        ; (period>>4) * m >> 6
        ld h,d
        ld l,e
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        ld d,l
        ld e,a
        mul d,e
        ld a,e                  ; DE >> 6
        rlca
        rlca
        and 3
        ld l,a
        ld a,d
        add a,a
        add a,a
        or l
        ld l,a
        ld h,0
        pop de
        bit 7,b
        jr z,.addv
        ex de,hl
        or a
        sbc hl,de
        ex de,hl
        jr .novib
.addv:  add hl,de
        ex de,hl
.novib: ; clamp 1..4095
        bit 7,d
        jr z,.nn
        ld de,1
.nn:    ld a,d
        cp 16
        jr c,.ok
        ld de,4095
.ok:    ld (ix+CH_PER),e
        ld (ix+CH_PER+1),d
        ret

ay_output:
        ld a,0xFF
        call ay_select
        ld ix,chan_state
        call ay_chip
        ld a,0xFE
        call ay_select
        ld ix,chan_state+3*CH_SIZE
        call ay_chip
        ld a,0xFD
        call ay_select
        ld ix,chan_state+6*CH_SIZE
        call ay_chip
        ld a,0xFF
        jp ay_select

ay_select:
        ld bc,0xFFFD
        out (c),a
        ret

; ix -> 3 channels of one chip
ay_chip:
        ld a,0x3F
        ld (ay_mixer),a
        ld c,0                  ; register number
        ld b,3
.ch:    push bc
        ld d,c
        ld e,(ix+CH_PER)
        call ay_write
        inc d
        ld e,(ix+CH_PER+1)
        call ay_write
        ; mixer + noise from instrument flags
        ld l,(ix+CH_INS)
        ld h,(ix+CH_INS+1)
        ld a,(hl)
        ld e,a
        ld a,(ix+CH_VOL)
        or a
        jr z,.mx
        pop bc
        push bc
        ld a,c
        srl a                   ; channel index 0..2
        ld b,a
        ld a,0xFE
        inc b
        jr .rot1
.rl1:   rlca
.rot1:  djnz .rl1
        ld d,a                  ; tone mask (bit clear for channel)
        bit 0,e
        jr z,.nt
        ld a,(ay_mixer)
        and d
        ld (ay_mixer),a
.nt:    bit 1,e
        jr z,.mx
        ld a,d
        rlca
        rlca
        rlca
        or 7
        ld d,a
        ld a,(ay_mixer)
        and d
        ld (ay_mixer),a
        inc hl
        inc hl
        inc hl
        inc hl
        ld a,(hl)
        ld (ay_noise),a
.mx:    pop bc
        push bc
        ld a,c
        srl a
        add a,8
        ld d,a
        ld e,(ix+CH_VOL)
        call ay_write
        ld de,CH_SIZE
        add ix,de
        pop bc
        inc c
        inc c
        djnz .ch
        ld d,6
        ld a,(ay_noise)
        ld e,a
        call ay_write
        ld d,7
        ld a,(ay_mixer)
        ld e,a
        ; fall through
ay_write:                       ; D = register, E = value
        ld bc,0xFFFD
        out (c),d
        ld b,0xBF
        out (c),e
        ret
