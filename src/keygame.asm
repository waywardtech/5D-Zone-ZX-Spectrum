;==============================================================================
; KEYGAME: catch the key in 3D, steer it into the lock, turn it, open the door
; Outcome: 0 = caught fast, 1 = medium, 2 = slow, 3 = never caught
;==============================================================================
ZHAND           equ 48          ; depth of the player's ring (just in front of the screen)
ZDOOR           equ 120         ; depth of the door (behind the screen)
HOTZ            equ 26
DOOR_X          equ 88
DOOR_Y          equ 36
DOOR_W          equ 80
DOOR_H          equ 150
LOCK_X          equ 152
LOCK_Y          equ 116
TB_X            equ 48
TB_Y            equ 22

op_keygame:
        ld (kg_targets),hl
        call keygame_run
        add a,a
        ld e,a
        ld d,0
        ld hl,(kg_targets)
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        jp vm_loop

keygame_run:
        ; ---------------------------------------------------------- catch
        ld a,CX
        ld (kg_hx),a
        ld a,160
        ld (kg_hy),a
        xor a
        ld (kg_caught),a
        ld (kg_hot),a
        ld hl,0
        ld (kg_a1),hl
        ld hl,0x4000
        ld (kg_a2),hl
        ld hl,0xC000
        ld (kg_a3),hl
        ld hl,ui_catch
        call tx_rec
        ; time bar: 20 one-second blocks
        ld de,TB_Y*256+TB_X
        ld bc,6*256+160
        ld a,0xFF
        ld (fr_mask),a
        ld a,PX_MID
        push de
        push bc
        call fill_bg
        pop bc
        pop de
        call sync_rect
        ld a,20
        ld (kg_secs),a
        ld hl,(frames)
        ld de,50
        add hl,de
        ld (kg_next),hl
        ld hl,kg_catch_hook
        ld (frame_hook),hl
.loop:  call run_frame
        ld a,(kg_caught)
        or a
        jr nz,.caught
        ; one second gone?
        ld hl,(frames)
        ld de,(kg_next)
        or a
        sbc hl,de
        bit 7,h
        jr nz,.loop
        ld hl,(kg_next)
        ld de,50
        add hl,de
        ld (kg_next),hl
        ld a,(kg_secs)
        dec a
        ld (kg_secs),a
        ; clear block at TB_X + secs*8
        add a,a
        add a,a
        add a,a
        add a,TB_X
        ld e,a
        ld d,TB_Y
        ld bc,6*256+8
        call clear_rect
        ld a,(kg_secs)
        or a
        jr nz,.loop
        ; ------------------------------------------------------ missed it
        ld a,SFX_WHIFF
        ld (sfx_req),a
        ld hl,kg_fail_hook
        ld (frame_hook),hl
        xor a
        ld (kg_t),a
        ld b,36
        call wait_frames
        ld hl,0
        ld (frame_hook),hl
        call clear_everything
        ld a,3
        ret

.caught:
        ld a,SFX_CATCH
        ld (sfx_req),a
        ld a,(kg_secs)
        ld c,0
        cp 14
        jr nc,.oc
        inc c
        cp 8
        jr nc,.oc
        inc c
.oc:    ld a,c
        ld (kg_outcome),a
        ld hl,0
        ld (frame_hook),hl
        ld de,0
        ld bc,32*256
        call clear_rect
        ; ---------------------------------------------------------- lock
        ld hl,ui_lock
        call tx_rec
        call draw_door
        xor a
        ld (kg_ins),a
        ld hl,kg_lock_hook
        ld (frame_hook),hl
.lk:    call run_frame
        ld a,(kg_ins)
        cp 12
        jr c,.lk
        ld a,SFX_CLUNK
        ld (sfx_req),a
        ld de,0
        ld bc,20*256
        call clear_rect
        ; ---------------------------------------------------------- turn
        ld hl,ui_turn
        call tx_rec
        xor a
        ld (kg_turn),a
        ld hl,kg_turn_hook
        ld (frame_hook),hl
.tn:    call run_frame
        ld a,(keys_now)
        and K_RIGHT
        jr z,.tn
        ld a,(kg_turn)
        inc a
        ld (kg_turn),a
        ld b,a
        and 15
        jr nz,.tq
        ld a,SFX_RATCHET
        ld (sfx_req),a
.tq:    ld a,b
        cp 63
        jr c,.tn
        ld a,SFX_UNLOCK
        ld (sfx3_req),a
        ; ---------------------------------------------------------- open
        ld hl,0
        ld (frame_hook),hl
        ld de,0
        ld bc,20*256
        call clear_rect
        ld hl,ui_through
        call tx_rec
        ld a,SFX_CREAK
        ld (sfx_req),a
        ld a,(star_speed)
        ld (kg_ss),a
        ld hl,(pal_speed)
        ld (kg_ps),hl
        ld a,(pal_target)
        ld (kg_pt),a
        ld a,7
        ld (pal_target),a
        ld b,22                 ; door swings away in 4-pixel strips
        ld a,DOOR_X+DOOR_W+4
        ld (kg_strip),a
.op:    push bc
        ld a,(kg_strip)
        sub 4
        ld (kg_strip),a
        ld e,a
        ld d,DOOR_Y-2
        ld bc,(DOOR_H+4)*256+4
        call clear_rect
        ld hl,(pal_speed)
        ld de,10
        add hl,de
        ld (pal_speed),hl
        call run_frame
        pop bc
        djnz .op
        ; rush through
        ld a,SFX_WHOOSH
        ld (sfx_req),a
        ld a,9
        ld (star_speed),a
        ld hl,240
        ld (pal_speed),hl
        ld b,30
        call wait_frames
        ld a,12
        ld (pal_flash),a
        ld b,14
        call wait_frames
        ld a,(kg_ss)
        ld (star_speed),a
        ld hl,(kg_ps)
        ld (pal_speed),hl
        ld a,(kg_pt)
        ld (pal_target),a
        call clear_everything
        ld a,(kg_outcome)
        ret

;------------------------------------------------------------------------------
; move the hand ring with the keys
kg_move_hand:
        ld a,(keys_now)
        ld c,a
        ld a,(kg_hx)
        bit 2,c
        jr z,.nl
        sub 4
        cp 14
        jr nc,.nl
        ld a,14
.nl:    bit 3,c
        jr z,.nr
        add a,4
        cp 243
        jr c,.nr
        ld a,242
.nr:    ld (kg_hx),a
        ld a,(kg_hy)
        bit 0,c
        jr z,.nu
        sub 4
        cp 16
        jr nc,.nu
        ld a,16
.nu:    bit 1,c
        jr z,.nd
        add a,4
        cp 183
        jr c,.nd
        ld a,182
.nd:    ld (kg_hy),a
        ret

; advance one key-path angle. HL -> accumulator, DE = speed. returns A = angle
kg_adv: ld c,(hl)
        inc hl
        ld b,(hl)
        ex de,hl
        add hl,bc
        ex de,hl
        ld (hl),d
        dec hl
        ld (hl),e
        ld a,d
        ret

kg_catch_hook:
        call kg_move_hand
        ; speeds by difficulty
        ld a,(vars+VAR_DIFFICULTY)
        or a
        ld hl,kg_speeds
        jr z,.sp
        ld hl,kg_speeds+6
.sp:    ld (kg_sptr),hl
        ; x
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld hl,kg_a1
        call kg_adv
        call sin_a
        ld e,200
        call smul8
        add a,CX
        ld (kg_kx),a
        ; y
        ld hl,(kg_sptr)
        inc hl
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld hl,kg_a2
        call kg_adv
        call sin_a
        ld e,120
        call smul8
        add a,CY+30
        ld (kg_ky),a
        ; z
        ld hl,(kg_sptr)
        ld de,4
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld hl,kg_a3
        call kg_adv
        call sin_a
        ld e,216
        call smul8
        add a,130
        ld (kg_kz),a
        ; hot = |kz - ZHAND| < HOTZ
        sub ZHAND
        jr nc,.ab
        neg
.ab:    cp HOTZ
        ld a,0
        jr nc,.hs
        inc a
.hs:    ld hl,kg_hot            ; starts to glow: a shimmer
        cp (hl)
        ld (hl),a
        jr z,.same
        or a
        jr z,.same
        ld a,SFX_GLOW
        ld (sfx3_req),a
.same:  ; grab?
        ld a,(keys_new)
        and K_FIRE
        jr z,.draw
        ld a,(kg_hot)
        or a
        jr z,.miss
        ld a,(kg_kx)
        ld b,a
        ld a,(kg_hx)
        sub b
        jr nc,.dx
        neg
.dx:    cp 18
        jr nc,.miss
        ld a,(kg_ky)
        ld b,a
        ld a,(kg_hy)
        sub b
        jr nc,.dy
        neg
.dy:    cp 16
        jr nc,.miss
        ld a,1
        ld (kg_caught),a
        jr .draw
.miss:  ld a,SFX_WHIFF
        ld (sfx_req),a
.draw:  ; far one first
        ld a,(kg_kz)
        cp ZHAND
        jr c,.keyfront
        call kg_draw_key
        jp kg_draw_ring
.keyfront:
        call kg_draw_ring
        ; fall through
kg_draw_key:
        ld a,SPR_KEY
        ld (spr_id),a
        ld a,(kg_kx)
        ld l,a
        ld h,0
        ld (spr_x),hl
        ld a,(kg_ky)
        ld l,a
        ld (spr_y),hl
        ld a,(kg_kz)
        jp draw_sprite_z

kg_draw_ring:
        ld a,(kg_hot)
        add a,SPR_RING
        ld (spr_id),a
        ld a,(kg_hx)
        ld l,a
        ld h,0
        ld (spr_x),hl
        ld a,(kg_hy)
        ld l,a
        ld (spr_y),hl
        ld a,ZHAND
        jp draw_sprite_z

kg_speeds:
        dw 0x0150, 0x01D0, 0x0118       ; gentle
        dw 0x0210, 0x02C0, 0x01A0       ; one dimension too many

kg_fail_hook:
        ; the key spins back into the vortex
        ld hl,kg_t
        inc (hl)
        ld a,(kg_kz)
        add a,7
        jr nc,.z
        ld a,254
.z:     ld (kg_kz),a
        ld a,(kg_kx)
        ld b,a
        ld a,CX
        sub b
        sra a
        sra a
        add a,b
        ld (kg_kx),a
        ld a,(kg_ky)
        ld b,a
        ld a,CY
        sub b
        sra a
        sra a
        add a,b
        ld (kg_ky),a
        jp kg_draw_key

kg_lock_hook:
        ld a,(kg_ins)
        or a
        jr nz,.inserting
        call kg_move_hand
        ; aligned with the keyhole?
        ld a,(kg_hx)
        sub LOCK_X
        jr nc,.ax
        neg
.ax:    cp 6
        ld c,0
        jr nc,.al
        ld a,(kg_hy)
        sub LOCK_Y
        jr nc,.ay
        neg
.ay:    cp 6
        jr nc,.al
        inc c
.al:    ld a,c
        ld hl,kg_hot            ; lined up with the keyhole: a tick
        cp (hl)
        ld (hl),a
        jr z,.same
        or a
        jr z,.same
        ld a,SFX_ALIGN
        ld (sfx3_req),a
.same:  ld a,(kg_hot)
        ld c,a
        ld a,(keys_new)
        and K_FIRE
        jr z,.dr
        ld a,c
        or a
        jr nz,.go
        ld a,SFX_WHIFF
        ld (sfx_req),a
        jr .dr
.go:    ld a,1
        ld (kg_ins),a
        ld a,SFX_INSERT
        ld (sfx_req),a
        ld a,LOCK_X
        ld (kg_hx),a
        ld a,LOCK_Y
        ld (kg_hy),a
.dr:    ld a,(kg_hot)
        or a
        jr z,.nohot
        ld a,SPR_RINGHOT
        ld (spr_id),a
        ld hl,LOCK_X
        ld (spr_x),hl
        ld hl,LOCK_Y
        ld (spr_y),hl
        ld a,ZDOOR
        call draw_sprite_z
.nohot: ld a,ZHAND
        jr .bow
.inserting:
        inc a
        ld (kg_ins),a
        ; z from ZHAND to ZDOOR over 12 frames: ZHAND + ins*6
        ld b,a
        add a,a
        add a,b
        add a,a
        add a,ZHAND
.bow:   push af
        ld a,SPR_BOW0
        ld (spr_id),a
        ld a,(kg_hx)
        ld l,a
        ld h,0
        ld (spr_x),hl
        ld a,(kg_hy)
        ld l,a
        ld (spr_y),hl
        pop af
        jp draw_sprite_z

kg_turn_hook:
        ld a,(kg_turn)
        srl a
        srl a
        srl a
        srl a                   ; 0..2 while turning, 3 when done
        cp 4
        jr c,.f
        ld a,3
.f:     add a,SPR_BOW0
        ld (spr_id),a
        ld hl,LOCK_X
        ld (spr_x),hl
        ld hl,LOCK_Y
        ld (spr_y),hl
        ld a,ZDOOR-8
        jp draw_sprite_z

;------------------------------------------------------------------------------
; the door: zero-parallax black panel, stereo frame, panels and keyhole
draw_door:
        ld a,0xFF
        ld (fr_mask),a
        ld de,DOOR_Y*256+DOOR_X-3
        ld bc,DOOR_H*256+DOOR_W+6
        ld a,PX_OVL
        call fill_bg
        ; left eye
        ld e,ZDOOR
        ld d,0
        ld hl,dl_tab
        add hl,de
        ld a,(hl)
        ld (dd_off),a
        ld a,0xF0
        ld (fr_mask),a
        call door_eye
        ld e,ZDOOR
        ld d,0
        ld hl,dr_tab
        add hl,de
        ld a,(hl)
        ld (dd_off),a
        ld a,0x0F
        ld (fr_mask),a
        call door_eye
        ld a,0xFF
        ld (fr_mask),a
        ld de,(DOOR_Y-2)*256+DOOR_X-6
        ld bc,(DOOR_H+4)*256+DOOR_W+12
        jp sync_rect

; draw one eye's door details at x offset (dd_off), mask in fr_mask
door_eye:
        ld hl,door_rects
.l:     ld a,(hl)
        cp 0xFF
        ret z
        ld b,a                  ; x
        ld a,(dd_off)
        add a,b
        ld e,a
        inc hl
        ld d,(hl)               ; y
        inc hl
        ld c,(hl)               ; w
        inc hl
        ld b,(hl)               ; h
        inc hl
        ld a,(hl)               ; value
        inc hl
        push hl
        call fill_bg
        pop hl
        jr .l

; x, y, w, h, value
door_rects:
        db DOOR_X, DOOR_Y, DOOR_W, 3, PX_WHITE                  ; frame
        db DOOR_X, DOOR_Y+DOOR_H-3, DOOR_W, 3, PX_WHITE
        db DOOR_X, DOOR_Y, 3, DOOR_H, PX_WHITE
        db DOOR_X+DOOR_W-3, DOOR_Y, 3, DOOR_H, PX_WHITE
        db DOOR_X+12, DOOR_Y+14, DOOR_W-24, 1, PX_MID          ; upper panel
        db DOOR_X+12, DOOR_Y+60, DOOR_W-24, 1, PX_MID
        db DOOR_X+12, DOOR_Y+14, 1, 47, PX_MID
        db DOOR_X+DOOR_W-13, DOOR_Y+14, 1, 47, PX_MID
        db DOOR_X+12, DOOR_Y+90, DOOR_W-24, 1, PX_MID          ; lower panel
        db DOOR_X+12, DOOR_Y+DOOR_H-14, DOOR_W-24, 1, PX_MID
        db DOOR_X+12, DOOR_Y+90, 1, DOOR_H-103, PX_MID
        db DOOR_X+DOOR_W-13, DOOR_Y+90, 1, DOOR_H-103, PX_MID
        db LOCK_X-6, LOCK_Y-10, 12, 22, PX_MID                 ; lock plate
        db LOCK_X-3, LOCK_Y-6, 6, 6, PX_OVL                    ; keyhole
        db LOCK_X-1, LOCK_Y, 2, 7, PX_OVL
        db LOCK_X-14, LOCK_Y-3, 5, 5, PX_WHITE                 ; knob
        db 0xFF
